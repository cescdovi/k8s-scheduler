import os
import argparse, time, math, logging
from typing import Dict, Tuple
from kubernetes import client, config

# ----------------------
# Logging y cliente K8s
# ----------------------

def setup_logging(level: str = None):
    logging.basicConfig(
        level=(level or os.getenv("LOG_LEVEL", "INFO")).upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logging.getLogger(__name__).info("Logging inicializado")


def load_client(kubeconfig=None) -> client.CoreV1Api:
    try:
        if kubeconfig:
            config.load_kube_config(kubeconfig)
            logging.getLogger(__name__).info("Cliente fuera de cluster (kubeconfig)")
        else:
            config.load_incluster_config()
            logging.getLogger(__name__).info("Cliente in-cluster")
        return client.CoreV1Api()
    except Exception:
        logging.getLogger(__name__).exception("Error al cargar el cliente de Kubernetes")
        raise


# ----------------------
# Helpers: quantities
# ----------------------

CPU_M = 1000  # millicores en 1 vCPU

MEM_BIN = {
    "Ki": 1024,
    "Mi": 1024 ** 2,
    "Gi": 1024 ** 3,
    "Ti": 1024 ** 4,
    "Pi": 1024 ** 5,
    "Ei": 1024 ** 6,
}

MEM_DEC = {
    "K": 10 ** 3,
    "M": 10 ** 6,
    "G": 10 ** 9,
    "T": 10 ** 12,
    "P": 10 ** 15,
    "E": 10 ** 18,
}


def cpu_to_millicores(q) -> int:
    if q is None:
        return 0
    if isinstance(q, (int, float)):
        return int(float(q) * CPU_M)
    s = str(q).strip()
    if not s:
        return 0
    if s.endswith("m"):
        # 100m
        try:
            return int(float(s[:-1]))
        except ValueError:
            return 0
    # "1", "2.5"
    try:
        return int(float(s) * CPU_M)
    except ValueError:
        return 0


def mem_to_bytes(q) -> int:
    if q is None:
        return 0
    if isinstance(q, (int, float)):
        return int(float(q))
    s = str(q).strip()
    if not s:
        return 0
    # Binario primero (Ki, Mi, Gi...)
    for suf, mul in MEM_BIN.items():
        if s.endswith(suf):
            try:
                return int(float(s[:-len(suf)]) * mul)
            except ValueError:
                return 0
    # Decimal (K, M, G...)
    for suf, mul in MEM_DEC.items():
        if s.endswith(suf):
            try:
                return int(float(s[:-len(suf)]) * mul)
            except ValueError:
                return 0
    # Sin sufijo => bytes
    try:
        return int(float(s))
    except ValueError:
        return 0


# ----------------------
# Recursos de Pod / Nodo
# ----------------------

class PodResources:
    def __init__(self, cpu_req=0, mem_req=0, cpu_lim=0, mem_lim=0):
        self.cpu_req = int(cpu_req)  # millicores
        self.mem_req = int(mem_req)  # bytes
        self.cpu_lim = int(cpu_lim)  # millicores
        self.mem_lim = int(mem_lim)  # bytes

    def __repr__(self):
        return f"PodResources(req: cpu={self.cpu_req}m mem={self.mem_req}B, lim: cpu={self.cpu_lim}m mem={self.mem_lim}B)"


def aggregate_pod_resources(pod) -> PodResources:
    cpu_r = mem_r = cpu_l = mem_l = 0
    if not pod or not pod.spec or not pod.spec.containers:
        return PodResources()
    for c in pod.spec.containers:
        # requests
        if c.resources and c.resources.requests:
            cpu_r += cpu_to_millicores(c.resources.requests.get("cpu"))
            mem_r += mem_to_bytes(c.resources.requests.get("memory"))
        # limits
        if c.resources and c.resources.limits:
            cpu_l += cpu_to_millicores(c.resources.limits.get("cpu"))
            mem_l += mem_to_bytes(c.resources.limits.get("memory"))
    return PodResources(cpu_r, mem_r, cpu_l, mem_l)


def node_allocatable(n) -> Tuple[int, int]:
    """Devuelve (cpu_m, mem_B) allocatable del nodo."""
    alloc = getattr(n.status, "allocatable", {}) or {}
    cpu = cpu_to_millicores(alloc.get("cpu"))
    mem = mem_to_bytes(alloc.get("memory"))
    return cpu, mem


def pod_phase(p) -> str:
    try:
        return (p.status.phase or "").strip()
    except Exception:
        return ""


def list_node_used_resources(api: client.CoreV1Api) -> Dict[str, Tuple[int, int]]:
    """
    Suma requests de CPU/memoria por nodo en millicores/bytes.
    Ignora pods Succeeded/Failed para aproximar el uso "activo".
    """
    used: Dict[str, Tuple[int, int]] = {}
    pods = api.list_pod_for_all_namespaces().items
    for p in pods:
        nname = getattr(p.spec, "node_name", None)
        if not nname:
            continue
        phase = pod_phase(p)
        if phase in ("Succeeded", "Failed"):
            continue
        pr = aggregate_pod_resources(p)
        cur_cpu, cur_mem = used.get(nname, (0, 0))
        used[nname] = (cur_cpu + pr.cpu_req, cur_mem + pr.mem_req)
    return used


# ----------------------
# Binding (Pod -> Node)
# ----------------------

def bind_pod(api: client.CoreV1Api, pod, node_name: str):
    try:

        target = client.V1ObjectReference()
        target.kind = "Node"
        target.api_version = "v1"
        target.name = node_name
        
        meta = client.V1ObjectMeta()
        meta.name = pod.metadata.name
        
        body = client.V1Binding(metadata=meta, target=target)
        
        # Workaround: usar _preload_content=False para evitar el bug de deserialización
        api.create_namespaced_binding(
            namespace=pod.metadata.namespace, 
            body=body,
            _preload_content=False
        )
        logging.getLogger(__name__).info("bind_pod: creado binding para %s/%s a %s",
                                        pod.metadata.namespace, pod.metadata.name, node_name)

    except Exception:
        logging.getLogger(__name__).exception(
            "Error creando binding para %s/%s -> %s",
            pod.metadata.namespace,
            pod.metadata.name,
            node_name,
        )
        raise


# ----------------------
# Política de selección
# ----------------------

def choose_node(api: client.CoreV1Api, pod) -> str | None:
    """
    Elige un nodo basado en recursos:
    1) Calcula requests del Pod (CPU millicores, Mem bytes).
    2) Obtiene allocatable por nodo y el uso actual (suma de requests de pods asignados).
    3) Filtra nodos donde (used + pod_req) <= allocatable para CPU y Memoria.
    4) Entre los factibles, prioriza el que deja mayor "slack" mínimo (min(cpu_free, mem_free)).
    """
    nodes = api.list_node().items
    if not nodes:
        logging.getLogger(__name__).warning(
            "No hay nodos disponibles. El Pod quedará en Pending hasta que haya capacidad."
        )
        return None

    pod_res = aggregate_pod_resources(pod)
    # Si el Pod no tiene requests, lo tratamos como 0 para no bloquear scheduling
    req_cpu = max(0, pod_res.cpu_req)
    req_mem = max(0, pod_res.mem_req)

    used_by_node = list_node_used_resources(api)

    feasible = []  # (node_name, cpu_free_after, mem_free_after)
    for n in nodes:
        name = n.metadata.name
        alloc_cpu, alloc_mem = node_allocatable(n)
        used_cpu, used_mem = used_by_node.get(name, (0, 0))
        cpu_free_after = alloc_cpu - (used_cpu + req_cpu)
        mem_free_after = alloc_mem - (used_mem + req_mem)
        logging.getLogger(__name__).debug(
            "Node %s alloc(cpu=%sm, mem=%sB) used(cpu=%sm, mem=%sB) -> after(cpu=%sm, mem=%sB)",
            name, alloc_cpu, alloc_mem, used_cpu, used_mem, cpu_free_after, mem_free_after,
        )
        if cpu_free_after >= 0 and mem_free_after >= 0:
            feasible.append((name, cpu_free_after, mem_free_after))

    if not feasible:
        logging.getLogger(__name__).info(
            "Sin nodo factible para %s/%s: req cpu=%sm mem=%sB. Pod permanece en Pending",
            pod.metadata.namespace,
            pod.metadata.name,
            req_cpu,
            req_mem,
        )
        return None

    # Política: maximizar el mínimo slack para balancear CPU y Mem sin agotar un recurso.
    feasible.sort(key=lambda t: min(t[1], t[2]), reverse=True)
    pick = feasible[0][0]
    logging.getLogger(__name__).info(
        "Nodo elegido para %s/%s: %s (req: cpu=%sm mem=%sB)",
        pod.metadata.namespace, pod.metadata.name, pick, req_cpu, req_mem
    )
    return pick


# ----------------------
# Main loop (polling)
# ----------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scheduler-name", default="my-scheduler")
    parser.add_argument("--kubeconfig", default=None)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--log-level", default=os.getenv("LOG_LEVEL", "INFO"))
    args = parser.parse_args()

    setup_logging(args.log_level)
    api = load_client(args.kubeconfig)
    logging.getLogger(__name__).info("[polling][requests-limits] scheduler starting… name=%s", args.scheduler_name)

    while True:
        pods = api.list_pod_for_all_namespaces(field_selector="spec.nodeName=").items
        for pod in pods:
            if pod.spec.scheduler_name != args.scheduler_name:
                continue
            try:
                node = choose_node(api, pod)
                if node:
                    bind_pod(api, pod, node)
                else:
                    # No hay nodo adecuado: dejar en Pending y seguir
                    logging.getLogger(__name__).debug(
                        "Pod %s/%s sigue en Pending (no hay nodo factible ahora)",
                        pod.metadata.namespace,
                        pod.metadata.name,
                    )
            except Exception:
                # Cualquier otro error operativo se registra, pero no aborta el bucle
                logging.getLogger(__name__).exception(
                    "Error inesperado al planificar %s/%s", pod.metadata.namespace, pod.metadata.name
                )
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
