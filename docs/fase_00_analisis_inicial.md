# Fase 00 — Análisis Inicial y Requerimientos del Proyecto Final

**Asignatura:** Electiva II — Arquitectura de Software  
**Institución:** Universidad Pedagógica y Tecnológica de Colombia (UPTC)  
**Semestre / Período:** Corte Final — Entrega en Semana 16  
**Documento Fuente:** *Electiva II Arquitectura de Software: Entregables*  

---

## 1. Contexto y Objetivos del Entregable Final

A partir de las directrices emitidas para el cierre de la asignatura, se establecen las metas que deben consolidarse en el proyecto de arquitectura:

```
┌───────────────────────────────────────────────────────────────────────────────────┐
│                    ELECTIVA II ARQUITECTURA DE SOFTWARE                           │
│                                                                                   │
│  ┌─────────────────────────────────────┐   ┌───────────────────────────────────┐  │
│  │   OPCIÓN 1: PROYECTO FINAL (KDS)    │   │   OPCIÓN 2: IMPLEMENTACIÓN SOAP   │  │
│  │ ─────────────────────────────────── │   │ ───────────────────────────────── │  │
│  │ • Finalización componentes Corte 1 │   │ • Servicio Web SOAP Contract-First│  │
│  │ • Gestión de datos avanzada         │   │ • Facturación electrónica DIAN    │  │
│  │ • Arquitectura Multi-Agente (SMA)   │   │ • Formato XML / UBL 2.1 simulado  │  │
│  │   para automatización de tareas     │   │ • CUFE, cálculo de IVA y firma    │  │
│  └──────────────────┬──────────────────┘   └─────────────────┬─────────────────┘  │
│                     │                                        │                    │
│                     └───────────────────┬────────────────────┘                    │
│                                         ▼                                         │
│                      ESTRATEGIA UNIFICADA DE MÁXIMO IMPACTO                       │
│           (KDS Multitenant + Agentes Autónomos + Facturación SOAP DIAN)           │
│                                                                                   │
│  📅 ENTREGA: Cualquier día de Semana 16 previa solicitud por correo               │
│  ✉️ ASUNTO: PROYECTO FINAL ARQUITECTURA (Hora concertada por correo)             │
└───────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Desglose de Requerimientos Oficiales

### 2.1 Opción 1: Entregable Proyecto Final (KDS + Gestión de Datos + Multi-Agente)
* **Finalización de cada uno de los elementos propuestos:**
  * Cierre definitivo de los flujos de cocina en el sistema KDS (*Kitchen Display System*): transiciones de estado de comandas (`PENDING` → `IN_PREPARATION` → `READY` → `DISPATCHED` / `CANCELLED`).
  * Implementación de acciones pendientes identificadas en la auditoría técnica (cancelación de pedidos, ajuste dinámico de prioridades desde la interfaz de usuario, control de duplicados de códigos de comanda).
  * Mantenimiento de la arquitectura multitenant (*StarPizza* y *Delarose Pizza*) con aislamiento estricto en frontend, backend, autenticación y persistencia.
* **Gestión de Datos:**
  * Persistencia relacional normalizada y multitenant (PostgreSQL en Docker local y Neon Serverless en AWS).
  * Manejo de transacciones ACID para cambios de estado y registros de auditoría (`audit_logs`) con captura real del operador responsable (`userId`).
  * Integridad referencial, índices optimizados para tableros en tiempo real y migración de esquemas declarativa mediante Prisma ORM.
* **Arquitectura Multi-Agente (SMA / MAS) para automatización de tareas:**
  * Implementación libre de un sistema multiagente autónomo orientado a optimizar los procesos de cocina y pedidos.
  * Automatización clave requerida:
    1. **Agente Asignador de Cocina (Kitchen Dispatcher Agent):** Balanceo inteligente de comandas hacia estaciones de trabajo y cocineros disponibles según carga.
    2. **Agente Supervisor de Tiempos y SLA (SLA Monitor Agent):** Monitoreo continuo de tiempos de cocción/espera, detección de cuellos de botella y escalamiento automático de prioridades (`NORMAL` → `HIGH` → `VIP`).
    3. **Agente de Gestión de Stock e Insumos (Inventory Agent):** Descuento automático de inventario por pizza/ingrediente y emisión de alertas de reabastecimiento.
    4. **Agente Notificador / Despacho (Notification Agent):** Emisión de avisos en tiempo real a clientes y sistemas POS al completarse una orden.
    5. **Agente de Facturación Automática (Billing Agent):** Disparador de la emisión de factura electrónica al despachar un pedido.

### 2.2 Opción 2: Implementación de Servicio SOAP (Facturación Electrónica DIAN)
* **Contexto de Facturación Electrónica:**
  * Creación o evolución de un servicio web SOAP basado en el estándar de facturación electrónica de Colombia (DIAN / UBL 2.1 simulado).
* **Especificaciones Técnicas SOAP:**
  * Enfoque *Contract-First* a través de un esquema XSD estricto (`FacturaElectronica.xsd`) y generación de WSDL dinámico.
  * Modelo de datos de factura: emisor, adquiriente/cliente, líneas de detalle con productos, subtotales, cálculo de impuestos (IVA 19%, Impoconsumo 8%) y totales.
  * Generación y validación del **CUFE** (Código Único de Facturación Electrónica) mediante función criptográfica (SHA-384 / SHA-256) concatenando valores del documento.
  * Operaciones del servicio en WSDL:
    * `EmitirFacturaElectronica`: recepción de comanda, validación de reglas DIAN, cálculo de CUFE y emisión de respuesta con XML autorizado.
    * `ValidarFacturaElectronica`: verificación de integridad y firmas/hashes.
    * `ConsultarEstadoFactura`: consulta de estado de aceptación fiscal de una factura por CUFE o número.

### 2.3 Estrategia de Solución Adoptada por el Equipo
Para garantizar la máxima calificación académica y demostrar excelencia en arquitectura de software:
* **No elegimos entre una u otra:** Se integran **ambas opciones en una solución cohesiva**.
* El KDS del primer corte se consolida (Opción 1), incorpora la **Arquitectura Multi-Agente** para automatizar el flujo operativo, y al despachar un pedido, el **Agente de Facturación** consume automáticamente el **Servicio Web SOAP de Facturación DIAN** (Opción 2), retornando el comprobante fiscal y CUFE a la base de datos y al cliente.

---

## 3. Análisis Estado Actual (As-Is) vs. Estado Objetivo (To-Be)

| Componente / Dimensión | Estado Actual (As-Is) | Estado Objetivo (To-Be) |
|---|---|---|
| **Arquitectura Global** | Frontend Angular + Backend Node/Express + Security Service Python (Flask/Kafka). | Arquitectura Orientada a Eventos y Microservicios federada con Servicio Multi-Agente y Servicio SOAP DIAN. |
| **KDS (Cocina)** | Tablero kanban básico. Despacho manual por botón. Faltan acciones de cancelar y repriorizar en UI (F8). | Tablero interactivo completo con soporte de roles, cancelación, repriorización y visualización en tiempo real vía Socket.IO y eventos de agentes. |
| **Gestión de Datos** | PostgreSQL (Neon/Docker) con esquema `Order`, `OrderItem`, `AuditLog`. Bugs B2 (unicidad displayCode) y B5 (`userId` nulo). | Persistencia robusta, aislamiento multitenant estricto por base de datos, resolución de bugs de unicidad por fecha/tenant, auditoría completa y modelos de facturación/agentes. |
| **Automatización** | Operación manual por el cocinero/despachador. Sin inteligencia distribuida. | **Arquitectura Multi-Agente (SMA)** autónoma: asignación inteligente de pedidos, supervisión de tiempos SLA, alertas de retraso y auto-escalamiento. |
| **Facturación / SOAP** | Servicio SOAP básico en Java/Spring Boot (`C:\Users\USER\Documents\SOAP\soap`) limitado a CRUD de estudiantes (`Student`). | **Servicio SOAP DIAN** de Facturación Electrónica en Spring Boot con contrato XSD formal, cálculo de CUFE, emisión y validación de comprobantes fiscales. |
| **Despliegue y Nube** | Lambdas AWS por tenant (`dev`, `starpizza`, `delarosepizza`) + ECS Fargate para Keycloak. | Despliegue validado local (Docker Compose integral) y en AWS, con documentación reproducible y scripts de prueba automatizados. |

---

## 4. Matriz de Atributos de Calidad (QAs)

```mermaid
mindmap
  root((Calidad del Sistema))
    Interoperabilidad
      SOAP / XML para DIAN
      REST / JSON para Frontend y POS
      Kafka para bus de eventos
      Socket.IO para tiempo real
    Escalabilidad
      Serverless AWS Lambda
      Contenedores ECS Fargate
      Bases de datos serverless Neon
      Workers desacoplados para Agentes
    Seguridad
      Keycloak 26 OIDC / JWT
      Aislamiento Multitenant estricto
      RBAC por roles (cocinero, despachador, admin, pos)
    Disponibilidad
      Tolerancia a fallos en Kafka y Keycloak
      Reconexión automática en WebSockets
      Respuestas estándar RFC 7807
    Auditabilidad
      Log transaccional en PostgreSQL
      Event streaming inmutable en Kafka
      Trazabilidad de órdenes y CUFE
```

---

## 5. Requisitos de Entrega (Semana 16)

1. **Fecha de entrega:** Cualquier día de Semana 16 del calendario académico.
2. **Procedimiento formal:**
   * Enviar solicitud formal previa vía correo electrónico al docente.
   * **Asunto obligatorio:** `PROYECTO FINAL ARQUITECTURA`.
   * **Cuerpo del correo:** Integrantes del equipo, enlaces al repositorio GitHub, resumen de componentes desplegados y solicitud de concertación de hora para la sustentación.
3. **Criterios de sustentación:**
   * Demostración en vivo del KDS funcionando en multitenant con datos reales.
   * Ejecución y explicación de la Arquitectura Multi-Agente automatizando tareas en cocina.
   * Petición y respuesta SOAP en vivo (vía SoapUI, Postman o cliente integrado) con emisión de factura formato DIAN y validación de CUFE.
   * Evidencias de arquitectura: diagramas C4, modelo de dominio, gestión de datos y pruebas automatizadas.
