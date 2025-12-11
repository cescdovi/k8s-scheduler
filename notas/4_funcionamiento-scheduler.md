# 1. ¿Qué es un scheduler en Kubernetes? (Visión general)

Kubernetes está construido alrededor de **bucles de control** (*control loops*):

* Cada componente observa el estado deseado y el estado real
* Actúa para reconciliarlos

El **scheduler** es uno de esos bucles.

## 1.1. ¿Qué problema resuelve?

* Cuando se crea un Pod, no tiene asignado un nodo (`spec.nodeName` vacío).
* El Pod queda en estado **Pending**.

El scheduler se encarga de:

* Detectar Pods pendientes (sin nodo).
* Elegir un nodo adecuado según reglas o preferencias.
* Comunicar al API Server cuál es el nodo elegido (binding).
* Luego el kubelet del nodo arranca los contenedores.

El scheduler solo decide **dónde** va un Pod.
No ejecuta contenedores, no crea nodos, no gestiona redes, etc.

---

# 2. Flujo de trabajo de un scheduler (alto nivel)

El ciclo de vida general es:

## 2.1. Observar

El scheduler consulta al API Server:

* ¿Hay Pods sin nodo asignado?
* ¿Cuántos nodos hay?
* ¿Qué recursos tiene cada nodo?
* ¿Qué Pods corren en cada nodo?

Esto le da una visión del estado del clúster.

## 2.2. Decidir

Con esa información, aplica una política de planificación, por ejemplo:

* Elegir el nodo menos cargado
* Elegir nodos con ciertos labels
* Evitar nodos con taints
* Balanceo por disponibilidad
* Etc.

El scheduler solo actúa sobre Pods cuyo `spec.schedulerName` coincide con el suyo.

## 2.3. Actuar

Una vez elegido un nodo:

* Envía al API Server un Binding indicando:

  * “Este Pod debe ejecutarse en el Node X”.

## 2.4. El kubelet toma el control

Cuando se escribe el binding:

* El API Server actualiza el Pod (`spec.nodeName = X`).
* El kubelet del nodo X detecta el cambio.
* Descarga la imagen y arranca los contenedores.

---

# 3. ¿Cómo funciona tu scheduler en Python?

Sigue el mismo patrón pero de forma simplificada.

## 3.1. Encuentra Pods pendientes

Cada cierto intervalo (por ejemplo, cada 2 segundos):

* Lista todos los Pods sin `spec.nodeName`.
* Filtra los que usan tu `schedulerName` (ej. `"my-scheduler"`).

## 3.2. Elige un nodo

Usa una política muy simple:

* Seleccionar el nodo con menos Pods asignados.

No mira recursos reales, solo cuenta Pods.

## 3.3. Fija el Pod al nodo (binding)

Construye un objeto del tipo:

* Pod → Node
  y lo envía al API Server para actualizar el Pod definitivamente.

## 3.4. Repite el proceso

Como es un scheduler basado en *polling*, cada cierto tiempo repite el ciclo:

* Revisar Pods pendientes
* Aplicar política
* Hacer bindings

---

# 4. Modelos de ejecución del scheduler

## 4.1. Pull-based (tu scheduler)

* Revisa periódicamente.
* Consulta al API Server si hay trabajo.

## 4.2. Event-driven (scheduler real de Kubernetes)

* Reacciona instantáneamente a nuevos Pods pendientes.
* Mayor eficiencia y velocidad.

Conceptualmente ambos hacen lo mismo.

---

# 5. Resumen en una frase

Un scheduler **observa** qué Pods están sin nodo, **decide** dónde colocarlos según reglas, y **actúa** asignándolos formalmente al nodo elegido.

Tu scheduler en Python implementa exactamente este ciclo, pero de forma minimalista y comprensible.