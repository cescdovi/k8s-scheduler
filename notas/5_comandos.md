Aquí tienes **unos apuntes completos y claros**, explicando **cada comando** que aparece en el documento relativo a Kubernetes, tanto del *deck* como del *handout*.
Todos los comandos están explicados **en lenguaje sencillo**, indicando qué hacen, para qué sirven y cuándo los usas.

---

# 🧾 **APUNTES — Explicación de todos los comandos de K8s que aparecen en tus documentos**

A continuación encontrarás secciones agrupadas por temática:

---

# 🟦 **1. Comandos de creación y observación del clúster (kind + kubectl)**

### **`kind create cluster --name sched-lab`**

Crea un clúster local de Kubernetes usando Kind (Kubernetes in Docker).

* `--name sched-lab`: nombre del clúster.


---

### **`kubectl cluster-info`**

Muestra información del clúster al que está conectado `kubectl`:

* URL del API Server
* Componentes principales


---

### **`kubectl get nodes`**

Lista todos los nodos del clúster, su estado (`Ready`), roles y versión.


---

### **`kubectl -n kube-system get pods -l component=kube-scheduler`**

Busca pods dentro del espacio de nombres `kube-system` que tengan la etiqueta `component=kube-scheduler`.
Sirve para ver el **scheduler por defecto**.


---

### **`kubectl -n kube-system logs -l component=kube-scheduler`**

Muestra los logs del scheduler oficial.


---

### **`kubectl run test --image=nginx --restart=Never`**

Crea un Pod simple llamado `test` usando la imagen `nginx`.

* `--restart=Never` → lo convierte en un Pod (no Deployment).


---

### **`kubectl get pods -o wide`**

Lista pods con información extendida:

* nodo asignado
* IP
* imagen
* estado
  Es vital para ver si tu scheduler asignó un Pod.


---

# 🟨 **3. Comandos para crear y cargar la imagen Docker**

### **`docker build -t my-py-scheduler:latest .`**

Construye una imagen Docker usando el Dockerfile del proyecto.

* `-t my-py-scheduler:latest` → le asigna una etiqueta a la imagen.


---

### **`kind load docker-image my-py-scheduler:latest --name sched-lab`**

Carga la imagen Docker en el clúster Kind (ya que Kind usa sus propios nodos dentro de Docker).


---

# 🟧 **4. Comandos para aplicar manifestos YAML y validar**

### **`kubectl apply -f rbac-deploy.yaml`**

Aplica un archivo YAML que contiene:

* ServiceAccount
* ClusterRoleBinding
* Deployment del scheduler


---

### **`kubectl -n kube-system get pods -l app=my-scheduler`**

Comprueba que el Deployment del scheduler se creó y está ejecutándose.


---

### **`kubectl apply -f test-pod.yaml`**

Crea un Pod que usa **tu scheduler** gracias a:

```yaml
schedulerName: my-scheduler
```



---

### **`kubectl -n kube-system logs deploy/my-scheduler -f`**

Muestra los logs de tu scheduler en tiempo real.

* Muy útil para ver:
  `"Bound test-pod -> kind-control-plane"`


---

### **`kubectl describe pod test-pod`**

Muestra detalles completos del Pod:

* eventos
* por qué está pendiente
* quién lo ha schedulado


---

### **`kubectl get events --sort-by=.lastTimestamp`**

Muestra eventos del clúster ordenados cronológicamente.

* Excelente para observar decisiones del scheduler.


---

# 🟥 **5. Comandos adicionales sobre taints / tolerations**

### **`kubectl taint nodes <node> <key>=<value>:<effect>`**

Aplica un taint a un nodo.
Ejemplo del documento:

```
kubectl taint nodes gpu-node dedicated=gpu:NoSchedule
```

Esto significa:

* Solo los Pods que toleren "dedicated=gpu" pueden ejecutarse en ese nodo.


---

# 🟪 **6. Comandos de limpieza**

### **`kubectl delete -f test-pod.yaml`**

Elimina el Pod de prueba.


---

### **`kubectl delete -f rbac-deploy.yaml`**

Elimina el scheduler y su RBAC.


---

### **`kind delete cluster --name sched-lab`**

Borra el clúster Kind creado inicialmente.


---

# 🟫 **7. Explicación de funciones Python del scheduler (no comandos pero importantes)**

Estas funciones aparecen en tus documentos y son claves.

### **`config.load_incluster_config()`**

Carga las credenciales de Kubernetes cuando el programa corre **dentro del clúster**.


---

### **`client.CoreV1Api()`**

Crea un cliente para hablar con el API Server y manipular Pods, Nodes, Bindings, etc.


---

### **`api.list_pod_for_all_namespaces()`**

Lista todos los Pods del clúster.


---

### **`api.list_node()`**

Lista los nodos del clúster.


---

### **`api.create_namespaced_binding(namespace, body)`**

Crea un objeto Binding que indica al API Server que un Pod debe ejecutarse en un nodo.
Es la forma oficial de "schedulear" un Pod.


---

### **`watch.Watch().stream(...)`**

Abre un stream que emite eventos de Kubernetes (ADDED, MODIFIED).
Sirve para implementar la versión **event-driven** del scheduler.


---

# ✅ **¿Quieres que convierta estos apuntes en un PDF, o quieres una versión resumida tipo chuleta?**
