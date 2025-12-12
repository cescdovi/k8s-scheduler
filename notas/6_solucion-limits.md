# Solución propuesta: gestión de requests y limits en el scheduler (y Pods en Pending)

Este documento describe la solución de scheduling basada en recursos en la variante `variants/requests-limits`, con especial foco en cómo tratamos los `limits` y qué sucede cuando no hay nodos adecuados: el Pod permanece en estado Pending sin provocar errores.

## Objetivo

- Ajustar (fit) Pods en nodos considerando CPU y memoria de forma robusta.
- Usar los `requests` como criterio de ajuste (alineado con el scheduler oficial de Kubernetes).
- Dejar el Pod en `Pending` cuando no exista un nodo factible, evitando excepciones y manteniendo el bucle del scheduler sano.
- Proveer señales claras mediante logs.

## Resumen de diseño

- Se agregan recursos del Pod por contenedor: `requests` y `limits` de CPU y memoria.
- Se obtienen los recursos `allocatable` de cada nodo y el "uso" actual como suma de `requests` de los Pods ya asignados (excluyendo `Succeeded/Failed`).
- Filtro de factibilidad: `(used + pod.requests) <= allocatable` en CPU y memoria.
- Elección del nodo: se prioriza el que deja mayor “slack” mínimo entre CPU y memoria para balancear.
- Si no hay nodo factible o no hay nodos, NO se lanza error: el Pod queda en `Pending` y se registran logs informativos.

## ¿Por qué `requests` y no `limits` para el ajuste?

- Kubernetes utiliza `requests` para reservar capacidad y garantizar un mínimo de recursos; esta es la semántica que asegura encaje estable y predecible.
- Los `limits` pueden ser mayores que los `requests` y están orientados al control de cgroups/oomkiller y throttling; usarlos para el ajuste estricto puede infrautilizar el clúster o generar falsas negativas.
- En esta variante:
  - Los `limits` se calculan y se registran de forma informativa.
  - El criterio de encaje y ordenación usa únicamente `requests`.

## Algoritmo (simplificado)

1. `aggregate_pod_resources(pod)` suma `cpu.request`, `mem.request`, `cpu.limit`, `mem.limit` de todos los contenedores.
2. `list_node_used_resources(api)` suma `requests` de los Pods ya asignados (excepto `Succeeded/Failed`) por nodo.
3. Para cada nodo:
   - `alloc = node.allocatable`
   - `used = sum(requests)`
   - `after = alloc - (used + pod.requests)`
   - Es factible si `after.cpu >= 0` y `after.mem >= 0`.
4. Elegir el nodo factible con mayor `min(after.cpu, after.mem)`.
5. Si no existe, devolver `None` (Pod queda en Pending).

## Comportamiento cuando no hay nodo adecuado (Pending)

Cambios clave en `variants/requests-limits/scheduler.py`:

- `choose_node(...)` devuelve `None` si:
  - No hay nodos disponibles, o
  - No hay nodos factibles por CPU/Memoria.
- En el bucle principal, si `node is None`, NO se hace `bind`. Se deja el Pod en `Pending` y se registran logs de diagnóstico. El scheduler sigue sondeando y reintenta más tarde.

Ventajas:
- Evita excepciones recurrentes en el loop.
- El estado `Pending` es coherente con Kubernetes y permite que el scheduler reintente cuando cambie la capacidad (p.ej. llega un nodo o se evicta otro Pod).

## Manifiesto de prueba

Archivo: `test-heavy-pod.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: test-pod-heavy
spec:
  schedulerName: my-scheduler
  containers:
  - name: pause
    image: registry.k8s.io/pause:3.9
    resources:
      requests:
        memory: "20000000000Mi"
        cpu: "50m"
      # limits:
      #   memory: "30Mi"
      #   cpu: "100m"
```

Este Pod solicita una memoria desproporcionada para forzar que no haya nodos factibles; con la solución actual, permanecerá en `Pending` y se registrará un log indicando la falta de nodo.

## Cómo desplegar y probar (opcional)

- Construir y desplegar el scheduler (si usas kind + Makefile del repo):

```bash
make build
make kind-load
make deploy
```

- Crear un Pod de prueba con el scheduler custom:

```bash
kubectl apply -f test-heavy-pod.yaml
```

- Verificar estado y logs (debería quedar en Pending y aparecer logs informativos):

```bash
kubectl get pods -o wide
kubectl -n kube-system logs deploy/my-scheduler
```

- Limpiar:

```bash
kubectl delete -f test-heavy-pod.yaml
```

## Logs esperados

- Cuando no hay nodos: `WARNING` indicando que no hay nodos disponibles.
- Cuando no hay nodo factible: `INFO` indicando que el Pod permanece en Pending, mostrando `req cpu` y `mem`.
- Bucle principal: `DEBUG` indicando que el Pod sigue en Pending.

## Casos límite contemplados

- Sin nodos en el clúster: el Pod queda en Pending, sin excepciones.
- Pod sin `requests`: se asume 0 para no bloquear el scheduling.
- Diferentes sufijos de cantidades (Mi vs M, Ki vs K) correctamente interpretados.
- Pods `Succeeded/Failed` no cuentan para uso actual.

## Mejoras futuras

- Modo opcional "strict limits" para clústeres que quieran encajar con `limits`.
- Scoring que tenga en cuenta límites de forma suave (p.ej., evitar colocar Pods cuyos `limits` saturen de golpe un nodo con burst).
- Emisión de `Event` en el Pod explicando la causa del Pending (además de los logs).
- Estrategias de backoff en el bucle para reducir ruido de logs cuando no hay capacidad.

## Referencias de archivos

- Scheduler por requests/limits: `variants/requests-limits/scheduler.py`
- Manifiesto de prueba pesado: `test-heavy-pod.yaml`
- Makefile y despliegue: `Makefile`, `rbac-deploy.yaml`

---
Actualizado: 11 de diciembre de 2025.
