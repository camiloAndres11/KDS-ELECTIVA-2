# Fase 10 — Observabilidad, Auditoría y Estrategia de Pruebas

Este documento describe la arquitectura de observabilidad, el bus de telemetría de eventos inmutables y la pirámide de pruebas automatizadas del proyecto.

---

## 1. Arquitectura de Observabilidad y Telemetría con Kafka

El sistema implementa el patrón **Event-Driven Architecture (EDA)** utilizando Apache Kafka como bus central de eventos inmutables:

```mermaid
graph TD
    subgraph Emisores ["Productores de Eventos"]
        SecSvc["Security Service (Flask)"]
        BackKDS["Backend KDS (Express)"]
        MultiAgent["Sistema Multi-Agente"]
        SoapWS["Servicio SOAP DIAN"]
    end

    subgraph KafkaBus ["Broker Apache Kafka (:9092)"]
        T1["Topic: seguridad.accesos"]
        T2["Topic: pedidos.eventos"]
        T3["Topic: agentes.eventos"]
        T4["Topic: facturas.eventos"]
    end

    subgraph Consumidores ["Consumidores & Observabilidad"]
        Viewer["Monitor Web de Eventos (ver_eventos.py)"]
        AuditDB[("PostgreSQL Audit Log")]
        Dashboard["Dashboard de Operaciones"]
    end

    SecSvc -->|Token inválido, acceso denegado| T1
    BackKDS -->|Comanda creada, cocinada, lista| T2
    MultiAgent -->|Escalamiento VIP, alerta stock| T3
    SoapWS -->|Factura autorizada, CUFE generado| T4

    T1 & T2 & T3 & T4 --> Viewer
    T2 --> AuditDB
    T3 --> Dashboard
```

---

## 2. Esquemas de Mensajes en Kafka

### 2.1 Evento de Acceso de Seguridad (`seguridad.accesos`)
```json
{
  "tipo": "acceso_autorizado",
  "usuario": "cocinero",
  "realm": "kds-starpizza",
  "endpoint": "/kitchen/orders",
  "metodo": "GET",
  "ip": "192.168.1.15",
  "timestamp": "2026-11-23T18:15:30.123Z"
}
```

### 2.2 Evento de Decisión del Agente (`agentes.eventos`)
```json
{
  "agente": "SLAMonitorAgent",
  "accion": "ESCALAR_PRIORIDAD",
  "pedido_id": "8f4a1b02-7c93-4a12-b258-90c741dd1e01",
  "codigo_pedido": "#P-104",
  "prioridad_anterior": "NORMAL",
  "nueva_prioridad": "VIP",
  "motivo": "Tiempo en PENDING supero 12 minutos (SLA excedido)",
  "timestamp": "2026-11-23T18:22:10.450Z"
}
```

---

## 3. Pirámide de Pruebas Automatizadas

El proyecto garantiza la estabilidad técnica mediante una suite integral de pruebas automatizadas:

```
                  ┌──────────────────────┐
                  │      E2E Tests       │  (24 Checks automáticos multitenant)
                  │ scripts/smoke-tenants│
                  ├──────────────────────┤
                  │  Integration Tests   │  (Prisma DB, Keycloak JWT, Kafka)
                  │ Vitest + Pytest + WS │
                  ├──────────────────────┤
                  │      Unit Tests      │  (Casos de uso, servicios, CUFE)
                  │  Vitest (26) + Pytest│
                  └──────────────────────┘
```

### 3.1 Resumen de Cobertura Actual

| Suite de Pruebas | Framework / Herramienta | Pruebas | Resultado |
|---|---|---|---|
| **Backend Core** | Vitest + Supertest | 26 tests | 26/26 APROBADAS (100%) |
| **Backend Tipos** | TypeScript Compiler (`tsc --noEmit`) | Estricto | 0 errores de compilación |
| **Frontend UI** | Angular CLI / Karma / Jasmine | 8 tests | 8/8 APROBADAS (100%) |
| **Security Service** | Pytest (Python 3.11) | 12 tests | 12/12 APROBADAS (100%) |
| **E2E Smoke Multitenant** | Node.js Test Runner (`smoke-tenants.mjs`)| 24 checks | 24/24 APROBADAS (100%) |
| **SOAP Billing Contract** | Spring Boot Test + WebServiceMessageReceiver | 6 tests | Validación de XSD y CUFE OK |

---

## 4. Auditoría de Seguridad y Solución de Hallazgos

A partir del informe `AUDITORIA-BUGS.md`, se resolvieron sistemáticamente los hallazgos críticos:
1. **B1:** Eliminado el TTL restrictivo de pedidos `READY`, garantizando que las órdenes no desaparezcan antes de su despacho.
2. **B2:** Captura controlada de colisiones de código `displayCode` retornando **HTTP 409 Conflict** en vez de HTTP 500.
3. **B3:** Mapeo de errores JSON sintácticos y tamaño excedido a HTTP 400 y HTTP 413 conforme a RFC 7807.
4. **B4:** Saneamiento de orígenes CORS con `.trim()` previniendo bloqueos entre navegador y backend.
5. **B5:** Inyección del operador autenticado `userId` en la tabla `audit_logs`.
6. **SEC1:** Despliegues de producción bloqueados si no cuentan con `AUTH_ISSUER` configurado.
7. **S2 & S3:** Tolerancia a caídas de Keycloak (HTTP 503 en lugar de 401) y desacoplamiento asíncrono no bloqueante de eventos Kafka.
