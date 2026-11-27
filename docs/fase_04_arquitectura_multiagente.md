# Fase 04 — Arquitectura Multi-Agente (SMA) para Automatización de Tareas

**Requisito Oficial:** *Opción 1: Implementación de Arquitectura Multi Agente para automatización de tareas (de libre implementación).*

---

## 1. Fundamentos y Justificación Arquitectónica

Una **Arquitectura Multi-Agente (SMA / MAS - *Multi-Agent System*)** está compuesta por entidades de software autónomas que perciben su entorno a través de sensores/eventos, toman decisiones basadas en reglas u objetivos, y actúan sobre el sistema de manera coordinada.

En el contexto del **KDS Pizzerías**, los agentes liberan a los operadores humanos de tareas repetitivas y de monitoreo crítico:
* Ningún cocinero debe perder tiempo calculando qué pedido está a punto de retrasarse.
* Ningún administrador debe supervisar manualmente los insumos consumidos.
* Ningún despachador debe teclear manualmente facturas electrónicas.

```mermaid
flowchart TD
    subgraph EventBus ["Bus de Eventos (Apache Kafka)"]
        T1["pedidos.eventos"]
        T2["agentes.alertas"]
        T3["agentes.decisiones"]
    end

    subgraph Agentes ["Ecosistema de Agentes Autónomos"]
        A1["Agente Asignador de Cocina<br/>(Dispatcher Agent)"]
        A2["Agente Supervisor de Tiempos & SLA<br/>(SLA Monitor Agent)"]
        A3["Agente de Insumos & Stock<br/>(Inventory Agent)"]
        A4["Agente de Facturación SOAP<br/>(Billing Agent)"]
    end

    subgraph Actuadores ["Actuadores / Servicios Afectados"]
        API["Backend KDS (REST / WebSockets)"]
        SOAP["Servicio SOAP DIAN (:8081)"]
        UI["Tableros KDS (Angular)"]
    end

    T1 -->|order:created| A1 & A2 & A3
    T1 -->|order:dispatched| A4

    A1 -->|Asigna estación de cocción| API
    A2 -->|Escala a VIP / Alerta retraso| API
    A2 -->|Publica alerta| T2
    A3 -->|Alerta insumo bajo| T2
    A4 -->|Solicita emisión SOAP XML| SOAP

    API -->|Notificación en tiempo real| UI
    T2 -->|Alerta visual / Sonido| UI
```

---

## 2. Catálogo de Agentes Autónomos

### 2.1 Agente Asignador de Cocina (`DispatcherAgent`)
* **Misión:** Optimizar el flujo de trabajo de la cocina balanceando la carga entre estaciones (ej. Estación Masas, Estación Hornos, Estación Armado).
* **Entrada (Percepción):** Evento `order:created`.
* **Regla de Decisión:**
  * Si la orden contiene más de 3 pizzas familiares → Asignar a estación principal de hornos con tag `#HORNO-1`.
  * Si contiene productos de despacho rápido (bebidas, entradas) → Enrutar en paralelo a estación rápida `#EXPRESS`.
* **Actuación:** Envía metadata de estación a la API y notifica por WebSockets.

### 2.2 Agente Supervisor de Tiempos y SLA (`SLAMonitorAgent`)
* **Misión:** Garantizar que ninguna orden sobrepase los estándares de servicio al cliente.
* **Entrada (Percepción):** Temporizador periódico (cron cada 30 segundos) y estado de pedidos activos en base de datos.
* **Reglas de Decisión:**
  * Si una orden en estado `PENDING` lleva más de **5 minutos** sin ser tomada por un cocinero:
    * Emitir alerta: `"Pedido en espera prolongada"`.
  * Si una orden lleva más de **8 minutos** en `PENDING` o `IN_PREPARATION`:
    * **Acción Autónoma:** Escalar la prioridad de la orden: `NORMAL` → `HIGH`.
  * Si sobrepasa **12 minutos**:
    * **Acción Autónoma:** Escalar a `VIP` y enviar evento de alarma prioritaria al tablero KDS para cambiar el color de la tarjeta a rojo parpadeante.

### 2.3 Agente de Gestión de Insumos (`InventoryAgent`)
* **Misión:** Prevenir paradas de producción por desabastecimiento de insumos críticos.
* **Entrada (Percepción):** Evento `order:created` con desglose de `items`.
* **Regla de Decisión:**
  * Descuenta cantidades del inventario virtual (gramos de queso mozzarella, porciones de salsa, pepperoni, masa).
  * Si el stock de cualquier insumo cae por debajo del 20% del stock de seguridad:
    * Publica alerta en topic `agentes.alertas`: `"Stock crítico de Mozzarella en StarPizza"`.

### 2.4 Agente de Facturación Automática (`BillingAgent`)
* **Misión:** Garantizar la emisión tributaria legal en tiempo real de cada comanda despachada.
* **Entrada (Percepción):** Evento `order:status_changed` cuando `newState == 'DISPATCHED'`.
* **Regla de Decisión:**
  * Extrae los items, subtotal, datos del cliente y cálculos de IVA.
  * Construye el documento XML bajo estándar DIAN.
  * Realiza la llamada SOAP a `http://localhost:8081/ws` (`EmitirFacturaElectronicaRequest`).
  * Almacena el CUFE obtenido en la tabla `electronic_invoices` y emite evento de confirmación.

---

## 3. Implementación del Agente Supervisor SLA (Ejemplo Python)

Ubicado en `multiagent-service/agents/sla_monitor_agent.py`:

```python
import time
import requests
import json
from datetime import datetime, timezone

class SLAMonitorAgent:
    def __init__(self, backend_url: str, check_interval_sec: int = 30):
        self.backend_url = backend_url
        self.check_interval_sec = check_interval_sec

    def percibir_pedidos_activos(self):
        try:
            resp = requests.get(f"{self.backend_url}/kitchen/orders", timeout=5)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            print(f"[SLAMonitorAgent] Error al consultar pedidos: {e}")
        return []

    def evaluar_y_actuar(self, pedidos):
        ahora = datetime.now(timezone.utc)
        for pedido in pedidos:
            if pedido["status"] in ["PENDING", "IN_PREPARATION"]:
                creado_en = datetime.fromisoformat(pedido["createdAt"].replace("Z", "+00:00"))
                minutos_espera = (ahora - creado_en).total_seconds() / 60.0

                # Regla de escalamiento autónomo
                if minutos_espera >= 10 and pedido["priority"] == "NORMAL":
                    print(f"[SLAMonitorAgent] Escalando pedido {pedido['displayCode']} a HIGH (+{minutos_espera:.1f} min)")
                    self.escalar_prioridad(pedido["id"], "HIGH", pedido["version"])

                elif minutos_espera >= 15 and pedido["priority"] != "VIP":
                    print(f"[SLAMonitorAgent] ALERTA CRÍTICA: Escalando pedido {pedido['displayCode']} a VIP")
                    self.escalar_prioridad(pedido["id"], "VIP", pedido["version"])

    def escalar_prioridad(self, pedido_id: str, nueva_prioridad: str, version: int):
        try:
            url = f"{self.backend_url}/kitchen/orders/{pedido_id}/priority"
            payload = {"priority": nueva_prioridad, "version": version}
            requests.patch(url, json=payload, timeout=5)
        except Exception as e:
            print(f"[SLAMonitorAgent] Error al ejecutar acción: {e}")

    def iniciar(self):
        print("[SLAMonitorAgent] Agente autónomo de SLA iniciado.")
        while True:
            pedidos = self.percibir_pedidos_activos()
            self.evaluar_y_actuar(pedidos)
            time.sleep(self.check_interval_sec)
```

---

## 4. Trazabilidad de Decisiones Multi-Agente

Cada decisión tomada por un agente se registra de forma inmutable en:
1. La tabla `agent_tasks` de PostgreSQL para auditoría relacional.
2. El tópico `agentes.eventos` de Apache Kafka para correlación con los eventos de seguridad y negocio.
