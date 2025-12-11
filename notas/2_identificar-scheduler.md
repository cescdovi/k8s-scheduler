# 1. Inspección del kube-scheduler: comandos y análisis de salidas

* Este apartado describe los comandos utilizados para verificar el estado del kube-scheduler y analizar sus registros.
* Incluye el significado de cada parte de la salida observada.

---

## 1.1. Comando: `kubectl -n kube-system get pods -l component=kube-scheduler`

* Permite listar el pod del scheduler dentro del namespace `kube-system`.
* El selector `-l component=kube-scheduler` busca específicamente el pod responsable del scheduling.

### 1.1.1. Salida del comando

```
NAME                                     READY   STATUS    RESTARTS   AGE
kube-scheduler-sched-lab-control-plane   1/1     Running   0          6m56s
```

### 1.1.2. Interpretación de la salida

* `kube-scheduler-sched-lab-control-plane`

  * Nombre del pod del scheduler desplegado en el nodo de control del clúster Kind.

* `READY 1/1`

  * El pod tiene un único contenedor y está preparado.

* `STATUS Running`

  * El scheduler se está ejecutando correctamente.

* `RESTARTS 0`

  * No se ha reiniciado, indicando estabilidad del proceso.

* `AGE 6m56s`

  * Tiempo transcurrido desde que el pod fue creado.

* Conclusión: el kube-scheduler está **activo y funcionando correctamente** en el clúster.

---

## 1.2. Comando: `kubectl -n kube-system logs -l component=kube-scheduler`

* Muestra los registros del pod correspondiente al scheduler.
* Permite detectar problemas de permisos, funcionamiento interno y procesos como la elección de líder.

### 1.2.1. Salida del comando

```
E1211 12:07:16.268102       1 reflector.go:205] "Failed to watch" err="failed to list *v1.ResourceSlice: resourceslices.resource.k8s.io is forbidden: User \"system:kube-scheduler\" cannot list resource \"resourceslices\" in API group \"resource.k8s.io\" at the cluster scope" logger="UnhandledError" reflector="k8s.io/client-go/informers/factory.go:160" type="*v1.ResourceSlice"
E1211 12:07:17.178169       1 reflector.go:205] "Failed to watch" err="failed to list *v1.PersistentVolumeClaim: persistentvolumeclaims is forbidden: User \"system:kube-scheduler\" cannot list resource \"persistentvolumeclaims\" in API group \"\" at the cluster scope" logger="UnhandledError" reflector="k8s.io/client-go/informers/factory.go:160" type="*v1.PersistentVolumeClaim"
E1211 12:07:17.194004       1 reflector.go:205] "Failed to watch" err="failed to list *v1.PodDisruptionBudget: poddisruptionbudgets.policy is forbidden: User \"system:kube-scheduler\" cannot list resource \"poddisruptionbudgets\" in API group \"policy\" at the cluster scope" logger="UnhandledError" reflector="k8s.io/client-go/informers/factory.go:160" type="*v1.PodDisruptionBudget"
E1211 12:07:17.260306       1 reflector.go:205] "Failed to watch" err="failed to list *v1.ReplicationController: replicationcontrollers is forbidden: User \"system:kube-scheduler\" cannot list resource \"replicationcontrollers\" in API group \"\" at the cluster scope" logger="UnhandledError" reflector="k8s.io/client-go/informers/factory.go:160" type="*v1.ReplicationController"
E1211 12:07:17.268326       1 reflector.go:205] "Failed to watch" err="failed to list *v1.PersistentVolume: persistentvolumes is forbidden: User \"system:kube-scheduler\" cannot list resource \"persistentvolumes\" in API group \"\" at the cluster scope" logger="UnhandledError" reflector="k8s.io/client-go/informers/factory.go:160" type="*v1.PersistentVolume"
E1211 12:07:17.268349       1 reflector.go:205] "Failed to watch" err="failed to list *v1.StatefulSet: statefulsets.apps is forbidden: User \"system:kube-scheduler\" cannot list resource \"statefulsets\" in API group \"apps\" at the cluster scope" logger="UnhandledError" reflector="k8s.io/client-go/informers/factory.go:160" type="*v1.StatefulSet"
E1211 12:07:17.310165       1 reflector.go:205] "Failed to watch" err="failed to list *v1.ResourceSlice: resourceslices.resource.k8s.io is forbidden: User \"system:kube-scheduler\" cannot list resource \"resourceslices\" in API group \"resource.k8s.io\" at the cluster scope" logger="UnhandledError" reflector="k8s.io/client-go/informers/factory.go:160" type="*v1.ResourceSlice"
I1211 12:07:17.866761       1 shared_informer.go:356] "Caches are synced" controller="client-ca::kube-system::extension-apiserver-authentication::client-ca-file"
I1211 12:07:20.069708       1 leaderelection.go:257] attempting to acquire leader lease kube-system/kube-scheduler...
I1211 12:07:20.073408       1 leaderelection.go:271] successfully acquired lease kube-system/kube-scheduler
```

---

### 1.2.2. Interpretación de los mensajes de error

* Todos los errores siguen la misma estructura:
  `"Failed to watch" err="failed to list ... is forbidden"`

* Significado:

  * El scheduler intenta leer ciertos recursos del clúster mediante informers.
  * El usuario `system:kube-scheduler` **no tiene permisos RBAC** para listar esos recursos.
  * Recursos afectados:

    * `ResourceSlice`
    * `PersistentVolumeClaim`
    * `PodDisruptionBudget`
    * `ReplicationController`
    * `PersistentVolume`
    * `StatefulSet`

* Conclusión:

  * El scheduler carece de permisos para observar esos objetos, lo cual puede limitar sus decisiones en escenarios avanzados.
  * No obstante, esto **no impide el scheduling básico**.

---

### 1.2.3. Mensajes informativos posteriores

```
I1211 12:07:17.866761       1 shared_informer.go:356] "Caches are synced"
```

* Indica que los informers han terminado de sincronizar la información de los recursos para los cuales sí tienen permisos.

```
I1211 12:07:20.069708       1 leaderelection.go:257] attempting to acquire leader lease kube-system/kube-scheduler...
I1211 12:07:20.073408       1 leaderelection.go:271] successfully acquired lease kube-system/kube-scheduler
```

* Describe el proceso de elección de líder.
* El scheduler adquiere el "lease" y se convierte en el **scheduler activo** del clúster.

---

## 1.3. Conclusión general

* El scheduler está **ejecutándose correctamente**, sin reinicios y ha adquirido el liderazgo.
* Los errores observados corresponden únicamente a **falta de permisos RBAC** sobre ciertos recursos del clúster.
* Su funcionalidad básica no se ve afectada, pero algunos mecanismos avanzados (PDBs, PV/PVC, StatefulSets) podrían no ser considerados por este scheduler.