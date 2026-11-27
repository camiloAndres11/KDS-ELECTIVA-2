# Fase 01 — Estructura y Arquitectura Global del Proyecto

Este documento define la estructura de componentes, contenedores, servicios y protocolos que conforman la solución integral de la **Electiva II: Arquitectura de Software**.

---

## 1. Diagrama de Arquitectura de Contenedores (C4 Nivel 2)

```mermaid
graph TD
    subgraph Clientes ["Clientes y Usuarios"]
        Cook["Cocinero / Despachador (Browser)"]
        POS["Cajero / Sistema POS (Terminal)"]
        SoapClient["Cliente DIAN / SoapUI / ERP"]
    end

    subgraph Frontends ["Capa de Presentación"]
        FrontStar["Frontend Angular<br/>(StarPizza - :4300)"]
        FrontDela["Frontend Angular<br/>(Delarose - :4400)"]
    end

    subgraph Security ["Seguridad & IAM"]
        Keycloak["Keycloak 26.1.4<br/>Realms: kds-starpizza / kds-delarosepizza"]
    end

    subgraph BackendCore ["Núcleo de Negocio & Realtime"]
        API["Backend Express / AWS Lambda<br/>(TypeScript + Prisma)"]
        SocketServer["Servidor Socket.IO<br/>(Eventos en tiempo real)"]
    end

    subgraph MultiAgentSystem ["Arquitectura Multi-Agente (SMA)"]
        AgentCore["SMA Orchestrator<br/>(Python / Node.js)"]
        AgentDispatcher["Agente Asignador"]
        AgentSLA["Agente Supervisor SLA"]
        AgentStock["Agente de Insumos"]
        AgentBilling["Agente Facturación"]
    end

    subgraph SoapBilling ["Servicio de Facturación SOAP"]
        SpringWS["Spring Boot 3 + Spring WS<br/>(Contrato DIAN XSD / WSDL :8081)"]
    end

    subgraph MessagingData ["Datos y Event Streaming"]
        Kafka["Apache Kafka<br/>Topics: accesos, pedidos, agentes"]
        PostgresStar[("PostgreSQL Neon<br/>kds_starpizza")]
        PostgresDela[("PostgreSQL Neon<br/>kds_delarosepizza")]
    end

    %% Conexiones
    Cook --> FrontStar & FrontDela
    POS --> FrontStar & FrontDela
    FrontStar & FrontDela -->|OIDC / JWT| Keycloak
    FrontStar & FrontDela -->|HTTP REST| API
    FrontStar & FrontDela -->|WebSockets| SocketServer

    API -->|Validar JWT| Keycloak
    API -->|Prisma ORM| PostgresStar & PostgresDela
    API -->|Emite eventos de estado| SocketServer
    API -->|Event Streaming| Kafka

    AgentCore -->|Consume eventos| Kafka
    AgentCore --- AgentDispatcher & AgentSLA & AgentStock & AgentBilling
    AgentSLA -->|Reprioriza pedidos| API
    AgentBilling -->|Solicita factura SOAP| SpringWS
    SoapClient -->|Petición SOAP XML| SpringWS

    SpringWS -->|Registra emisión| Kafka
```

---

## 2. Mapa de Servicios y Tecnologías

El sistema se estructura bajo un patrón federado de **microservicios especializados** con desacoplamiento mediante mensajería asíncrona:

| Servicio / Módulo | Directorio | Lenguaje / Stack | Rol en la Arquitectura |
|---|---|---|---|
| **Frontend Multitenant** | `frontend/` | Angular 21, TypeScript, Tailwind, RxJS, Signals | Tablero KDS táctil interactivo, interfaz de pedidos, login OIDC con Keycloak y conexión Socket.IO. Configurable por tenant (`starpizza`, `delarosepizza`). |
| **Backend API Core** | `backend/` | Node.js 20+, Express, TypeScript, Prisma ORM, Serverless | API REST de gestión de pedidos, persistencia relacional multitenant, orquestador de Socket.IO y empaquetado para AWS Lambda. |
| **Security Service** | `security-service/` | Python 3.11+, Flask, Kafka-Python, Pytest | Control de accesos con Keycloak, verificación de firmas JWT, intermediario de eventos de auditoría y productor Kafka. |
| **Multi-Agent Service (SMA)** | `multiagent-service/` | Python / Node.js, AsyncIO, Event-Driven | **Requisito Opción 1:** Conjunto de agentes de software inteligentes para balanceo de comandas, monitoreo de SLA/tiempos y alertas preventivas. |
| **SOAP Billing Service** | `soap-billing-service/` (o `../SOAP/soap/`) | Java 17/21, Spring Boot 3, Spring WS, JAXB, WSDL4J | **Requisito Opción 2:** Emisión y validación de facturación electrónica en formato DIAN simulado (XML UBL 2.1, CUFE y firmas). |
| **Infraestructura & DevOps** | `infra/`, `scripts/`, `docker-compose.yml` | Docker, Serverless Framework, CloudFormation, AWS (ECS, Lambda, S3, CloudFront) | Aprovisionamiento local reproducible con Docker Compose y despliegue automatizado en la nube AWS y Neon. |

---

## 3. Estructura de Directorios del Repositorio

```
Electiva 2/
├── backend/                              # Backend Node/Express (KDS Core)
│   ├── prisma/
│   │   ├── schema.prisma                 # Modelos Order, OrderItem, AuditLog, Invoice
│   │   └── migrations/                   # Histórico de migraciones SQL
│   ├── src/
│   │   ├── config/                       # Variables de entorno y configuración
│   │   ├── controllers/                  # Controladores REST (Kitchen, Orders)
│   │   ├── domain/                       # Entidades de dominio, reglas de negocio y errores
│   │   ├── lib/                          # Instancia compartida de Prisma y utilitarios
│   │   ├── middlewares/                  # Auth JWT Keycloak, RFC 7807 Error Handler, CORS
│   │   ├── realtime/                     # Socket.IO emitter y mapeo de eventos
│   │   ├── repositories/                 # Repositorios Prisma y en memoria para tests
│   │   ├── routes/                       # Enrutador de la API v1
│   │   ├── schemas/                      # Esquemas de validación Zod
│   │   ├── services/                     # Casos de uso de pedidos y comandas
│   │   ├── app.ts                        # Configuración de la aplicación Express
│   │   ├── lambda.ts                     # Handler serverless para AWS Lambda
│   │   └── server.ts                     # Servidor standalone HTTP + Socket.IO
│   ├── serverless.yml                    # Despliegue en AWS Lambda por stage
│   └── tests/                            # Pruebas unitarias y de integración con Vitest
│
├── frontend/                             # Frontend Angular 21 Multitenant
│   ├── src/
│   │   ├── app/
│   │   │   ├── auth/                     # Servicios de autenticación y guardias de ruta
│   │   │   ├── core/                     # Interceptores HTTP (Keycloak Token), Realtime
│   │   │   └── kds/                      # Componentes KDS (Tablero, Tarjetas, Filtros)
│   │   └── environments/                 # Configuración por empresa (StarPizza, Delarose)
│   ├── angular.json                      # Perfiles de compilación multitenant
│   └── package.json
│
├── security-service/                     # Seguridad con Keycloak y Bus Kafka
│   ├── keycloak/                         # Exportación de realms JSON (StarPizza, Delarose)
│   ├── app.py                            # API Flask de seguridad y registro de eventos
│   ├── config.py                         # Configuración de Keycloak y brokers Kafka
│   ├── kafka_producer.py                 # Productor asíncrono no bloqueante
│   ├── keycloak_middleware.py            # Validador de tokens y roles
│   └── docker-compose.yml                # Kafka + Zookeeper para el servicio de seguridad
│
├── multiagent-service/                   # [NUEVO] Arquitectura Multi-Agente para Automatización
│   ├── agents/
│   │   ├── dispatcher_agent.py           # Asignación de comandas y balanceo de carga
│   │   ├── sla_monitor_agent.py          # Monitoreo de tiempos de cocción y escalamiento VIP
│   │   ├── inventory_agent.py            # Deducción y alerta de insumos de cocina
│   │   └── billing_agent.py              # Disparador de factura electrónica al despachar
│   ├── bus/                              # Conexión y suscripción a eventos de Kafka
│   └── main.py                           # Orquestador del sistema multiagente
│
├── soap-billing-service/                 # [NUEVO / ADAPTADO] Servicio SOAP Facturación DIAN
│   ├── src/main/resources/
│   │   └── FacturaElectronica.xsd        # Contrato formal XSD DIAN (UBL 2.1 simulado)
│   ├── src/main/java/com/arquitectura/soap/
│   │   ├── config/WebServiceConfig.java  # Configuración Spring WS y publicación WSDL
│   │   ├── endpoint/FacturaEndpoint.java # Endpoints SOAP (Emitir, Validar, Consultar)
│   │   └── service/CufeCalculator.java   # Algoritmo de cálculo de CUFE (SHA-384)
│   └── pom.xml                           # Maven con plugins JAXB y Spring Boot Starter WS
│
├── docs/                                 # Documentación de Arquitectura por Fases
│   ├── fase_00_analisis_inicial.md       # Requisitos y alcance del proyecto final
│   ├── fase_01_estructura_proyecto.md    # Estructura física y lógica del sistema
│   ├── fase_03_modelo_dominio.md         # Modelo de datos, persistencia y multitenant
│   ├── fase_04_arquitectura_multiagente.md # Diseño de la arquitectura de agentes
│   ├── fase_05_servicio_soap_dian.md     # Especificación del servicio SOAP DIAN
│   ├── fase_09_aws_devops.md             # Despliegue en AWS y automatización CI/CD
│   ├── fase_10_observabilidad_testing.md # Pruebas, métricas, logging y auditoría
│   ├── AUDITORIA-BUGS.md                 # Informe de auditoría técnica y estado de fixes
│   ├── GUIA-DESPLIEGUE.md                # Paso a paso para desplegar en cualquier máquina
│   ├── MANUAL-DE-USUARIO.md              # Manual de usuario para las pizzerías
│   └── ENTREGABLES_PROYECTO_FINAL.md     # Plan maestro, backlog y protocolo de entrega
│
└── docker-compose.yml                    # Postgres (:5433) + Keycloak (:8081) para desarrollo local
```

---

## 4. Canales y Protocolos de Comunicación

1. **Frontend ↔ Backend:**
   * **Protocolo:** HTTP/REST con `JSON`.
   * **Seguridad:** Cabecera `Authorization: Bearer <JWT>` generada por Keycloak.
   * **Respuestas de error:** Estándar RFC 7807 (`application/problem+json`).
2. **Tableros KDS ↔ Servidor Realtime:**
   * **Protocolo:** WebSockets mediante librería `Socket.IO`.
   * **Eventos transmitidos:** `order:created`, `order:status_changed`, `order:priority_changed`, `agent:alert`.
3. **Servicios ↔ Bus de Mensajería Kafka:**
   * **Protocolo:** Kafka Binary Protocol (puerto 9092).
   * **Tópicos:**
     * `seguridad.accesos`: logs de autenticación y autorizaciones denegadas.
     * `pedidos.eventos`: ciclo de vida de comandas en cocina.
     * `agentes.eventos`: decisiones, asignaciones y alertas de la arquitectura multiagente.
4. **Agente de Facturación ↔ Servicio SOAP:**
   * **Protocolo:** SOAP 1.1 / 1.2 sobre HTTP POST (`text/xml`).
   * **Cuerpo:** Envelopes XML conformes al esquema `FacturaElectronica.xsd`.
   * **WSDL:** Disponible dinámicamente en `http://localhost:8081/ws/facturas.wsdl`.
