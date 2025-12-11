# 1. Comandos utilizados y explicación de sus salidas

* Este apartado recoge los comandos ejecutados para crear y verificar un clúster local de Kubernetes utilizando Kind y kubectl.
* Se describen sus salidas y el significado de cada una.

## 1.1. `kind create cluster --name sched-lab`

* Comando utilizado para crear un clúster de Kubernetes local con Kind.
* El parámetro `--name` asigna el nombre `sched-lab` al clúster.

### 1.1.1. Salidas del comando

```
Creating cluster "sched-lab" ...
Ensuring node image (kindest/node:v1.34.0)
Preparing nodes
Writing configuration
Starting control-plane
Installing CNI
Installing StorageClass
Set kubectl context to "kind-sched-lab"
```

* `Creating cluster "sched-lab"`

  * Indica que Kind comienza el proceso de creación del clúster.

* `Ensuring node image (kindest/node:v1.34.0)`

  * Verifica o descarga la imagen necesaria para los nodos del clúster.

* `Preparing nodes`

  * Prepara los contenedores Docker que representan los nodos.

* `Writing configuration`

  * Genera los archivos de configuración del clúster.

* `Starting control-plane`

  * Arranca el nodo principal que gestiona el clúster.

* `Installing CNI`

  * Instala el plugin de red requerido.

* `Installing StorageClass`

  * Añade una clase de almacenamiento por defecto.

* `Set kubectl context to "kind-sched-lab"`

  * Configura `kubectl` para usar automáticamente este clúster.

---

## 1.2. `kubectl cluster-info`

* Comando utilizado para obtener información general del clúster Kubernetes.

### 1.2.1. Salidas del comando

```
Kubernetes control plane is running at https://127.0.0.1:XXXXX
CoreDNS is running at https://127.0.0.1:XXXXX/api/v1/namespaces/kube-system/services/kube-dns:dns/proxy
To further debug and diagnose cluster problems, use 'kubectl cluster-info dump'.
```

* `Kubernetes control plane is running at https://127.0.0.1:XXXXX`

  * Muestra que el plano de control está activo.

* `CoreDNS is running at ...`

  * Indica que el servicio DNS interno del clúster está funcionando.

* `kubectl cluster-info dump`

  * Comando recomendado para obtener un volcado completo del estado del clúster si hay problemas.

---

## 1.3. `kubectl get nodes`

* Comando utilizado para listar los nodos del clúster y comprobar su estado.

### 1.3.1. Salidas del comando

```
NAME                      STATUS   ROLES           AGE   VERSION
sched-lab-control-plane   Ready    control-plane   80s   v1.34.0
```

* `NAME: sched-lab-control-plane`

  * Identifica el nodo del clúster.

* `STATUS: Ready`

  * Indica que el nodo está operativo.

* `ROLES: control-plane`

  * Especifica que es el nodo maestro.

* `AGE: 80s`

  * Tiempo desde que el nodo fue creado.

* `VERSION: v1.34.0`

  * Versión de Kubernetes en ejecución.
