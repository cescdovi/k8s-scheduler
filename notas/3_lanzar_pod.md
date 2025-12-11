# 1. Creación del pod con `kubectl run`

```
kubectl run test --image=nginx --restart=Never
pod/test created
```

## 1.1. ¿Qué hace este comando?

* `kubectl run` crea un **pod** llamado `test`.
* `--image=nginx` indica que el contenedor usará la imagen oficial de Nginx.
* `--restart=Never` indica que **no se creará un Deployment ni un ReplicaSet**, sino un **pod autónomo**.

Equivalente a decir: “Ejecuta un único pod simple llamado `test`”.

---

# 2. Primera consulta: el pod está en `ContainerCreating`

```
kubectl get pods
NAME   READY   STATUS              RESTARTS   AGE
test   0/1     ContainerCreating   0          3s
```

## 2.1. ¿Qué significa `ContainerCreating`?

El pod **ya ha sido programado** por el kube-scheduler y se está inicializando.
En esta fase Kubernetes:

* descarga la imagen de nginx (si no está en cache),
* crea el contenedor,
* asigna red (IP, CNI),
* monta volúmenes si los hay.

Por eso:

* `READY 0/1`: el contenedor aún no está preparado.
* `STATUS ContainerCreating`: el contenedor está arrancando.

Todo normal.

---

# 3. Segunda consulta: el pod pasa a `Running`

```
kubectl get pods
NAME   READY   STATUS    RESTARTS   AGE
test   1/1     Running   0          13s
```

## 3.1. ¿Qué indica esto?

* `1/1`: el único contenedor del pod ya está listo.
* `STATUS Running`: Kubernetes ha completado:

  * scheduling,
  * creación del contenedor,
  * networking.

El pod ya está funcionando.

---

# 4. Consulta extendida: `kubectl get pods -o wide`

```
kubectl get pods -o wide
NAME   READY   STATUS    RESTARTS   AGE   IP           NODE                      NOMINATED NODE   READINESS GATES
test   1/1     Running   0          27s   10.244.0.5   sched-lab-control-plane   <none>           <none>
```

## 4.1. Explicación de cada campo relevante

### IP

```
IP: 10.244.0.5
```

* IP interna del pod asignada por el CNI (en Kind suele ser Flannel o la CNI por defecto de Kind).

### NODE

```
NODE: sched-lab-control-plane
```

* El pod fue programado en el **único nodo** del clúster:

  * `sched-lab-control-plane`
* Esto confirma que el scheduler ha hecho su trabajo.

### NOMINATED NODE

```
<none>
```

* Campo utilizado cuando un pod está pendiente de ser reprogramado o requiere preemption.
* No aplica aquí.

### READINESS GATES

```
<none>
```

* No tienes condiciones adicionales de readiness configuradas.

---

# 5. Resumen claro para tus apuntes

* `kubectl run test` crea un pod simple con Nginx.
* Inicialmente aparece como `ContainerCreating` mientras Kubernetes descarga la imagen y prepara el contenedor.
* En pocos segundos pasa a `Running`, indicando que está operativo.
* `kubectl get pods -o wide` muestra detalles adicionales:

  * IP interna asignada al pod,
  * nodo donde fue programado,
  * estado completo.

El proceso demuestra que:

1. El scheduler funciona correctamente (asigna el pod al nodo).
2. El CNI funciona correctamente (asigna IP).
3. El kubelet del nodo crea y arranca el contenedor sin problemas.