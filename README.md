# Custom Kubernetes Scheduler

This repository provides a minimal custom scheduler written in **Python** using the
`kubernetes` Python client. It includes three variants:

- **main (polling)**: simple polling loop that finds Pending pods and binds them.
- **(watch-based)**: skeleton using the watch stream with TODOs.
- **variants/requests-limits**: scheduler que decide el nodo basándose en los recursos solicitados (requests) y la capacidad allocatable de los nodos. Filtra nodos factibles por CPU/mem y elige el que deja mayor margen.

Use `scripts/init_branches.sh` to create Git branches locally: `main`, `student`, `solution`, or use
your own approach for that.

## Quickstart

```bash
# 0) Prereqs
#    kind, kubectl, Docker

# 1) Create a kind cluster
kind create cluster --name sched-lab

# 2) Build & load image
make build
make kind-load

# 3) Deploy ServiceAccount/RBAC + Deployment
make deploy

# 4) Schedule a test Pod using your scheduler
make test

# 5) Watch logs for binding output
make logs
```

Cleanup:
```bash
make undeploy
kind delete cluster --name sched-lab
```

## Local run (optional)
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scheduler.py --scheduler-name my-scheduler --kubeconfig ~/.kube/config
```

### Variante: scheduling por requests/limits

Esta variante calcula los requests totales del Pod (CPU en millicores y memoria en bytes),
obtiene los recursos allocatable de cada nodo y el uso actual (suma de requests de los Pods ya
asignados), y filtra los nodos donde el Pod cabe. Entre los factibles, selecciona el que deja
mayor “slack” mínimo entre CPU y memoria.

Ejecución local de la variante:

```bash
python variants/requests-limits/scheduler.py \
	--scheduler-name my-scheduler \
	--kubeconfig ~/.kube/config \
	--log-level INFO
```

Notas:
- Se usan los requests para el ajuste (“fit”), como hace el scheduler oficial.
- Los limits se agregan e informan pero no se usan para el ajuste por defecto.
- Si un contenedor no define requests, se asume 0 para no bloquear el planificador.
