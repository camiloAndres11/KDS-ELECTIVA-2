# KDS Multitenant & Arquitectura de Software — UPTC

Proyecto final para la asignatura **Electiva II: Arquitectura de Software** — **Universidad Pedagógica y Tecnológica de Colombia (UPTC)**.

---

## 🍕 Descripción General del Sistema

Sistema de gestión de pedidos en tiempo real para cocinas de pizzerías (**KDS - Kitchen Display System**) concebido bajo una arquitectura moderna orientada a eventos, microservicios federados y computación en la nube:

* **Multitenancy Estricto:** Operación simultánea para dos cadenas de pizzerías (*StarPizza* y *Delarose Pizza*) con aislamiento completo en bases de datos, despliegues de backend y dominios de autenticación.
* **Tiempo Real:** Transición instantánea de comandas de cocina (`PENDING` → `IN_PREPARATION` → `READY` → `DISPATCHED`) sincronizadas mediante WebSockets (`Socket.IO`).
* **Seguridad Federada:** Control de acceso basado en roles (RBAC) y single sign-on con **Keycloak 26** desplegado en **AWS ECS Fargate** y **CloudFront**.
* **Observabilidad y Auditoría:** Bus de mensajería con **Apache Kafka** para captura inmutable de eventos de seguridad, negocio y decisiones de agentes.
* **Arquitectura Multi-Agente (SMA - Opción 1):** Agentes inteligentes autónomos para balanceo de carga en cocina, supervisión de tiempos de preparación y auto-escalamiento de prioridad SLA (`NORMAL` → `HIGH` → `VIP`).
* **Servicio Web SOAP de Facturación DIAN (Opción 2):** Servicio *Contract-First* en **Spring Boot** para emisión de factura electrónica en formato DIAN (XML UBL 2.1 simulado), cálculo criptográfico de **CUFE** (SHA-384) y validación de comprobantes fiscales.

---

## 📚 Documentación de Arquitectura por Fases

Toda la documentación técnica se encuentra centralizada en la carpeta [`docs/`](docs/):

| Documento | Descripción |
|---|---|
| [**Plan Maestro y Entregables**](docs/ENTREGABLES_PROYECTO_FINAL.md) | **Matriz completa de actividades, backlog, hoja de ruta a Semana 16 y plantilla de correo de entrega.** |
| [**Fase 00: Análisis Inicial**](docs/fase_00_analisis_inicial.md) | Análisis de requerimientos del documento de entregables, estado As-Is vs To-Be y atributos de calidad. |
| [**Fase 01: Estructura del Proyecto**](docs/fase_01_estructura_proyecto.md) | Diagrama de contenedores C4, mapa de servicios, tecnologías y canales de comunicación. |
| [**Fase 03: Modelo de Dominio**](docs/fase_03_modelo_dominio.md) | Diseño DDD, máquina de estados, control de concurrencia optimista y esquema Prisma multitenant. |
| [**Fase 04: Arquitectura Multi-Agente**](docs/fase_04_arquitectura_multiagente.md) | Especificación de agentes autónomos (SLA, Stock, Despacho, Facturación) y bus de eventos. |
| [**Fase 05: Servicio SOAP DIAN**](docs/fase_05_servicio_soap_dian.md) | Contrato XSD DIAN, cálculo del CUFE (SHA-384), endpoints Spring WS y ejemplos XML. |
| [**Fase 09: Infraestructura AWS y DevOps**](docs/fase_09_aws_devops.md) | Topología Cloud (Lambda, ECS Fargate, CloudFront, Neon DB) y entornos locales Docker. |
| [**Fase 10: Observabilidad y Testing**](docs/fase_10_observabilidad_testing.md) | Tópicos Kafka, trazabilidad de auditoría y pirámide de pruebas automatizadas (100% passing). |
| [**Auditoría de Bugs y Fixes**](docs/AUDITORIA-BUGS.md) | Registro exhaustivo de hallazgos técnicos (B1 a B11, F1 a F8, SEC1) y soluciones aplicadas. |
| [**Guía de Despliegue Rápido**](docs/GUIA-DESPLIEGUE.md) | Paso a paso para compilar y ejecutar todo el sistema en una máquina limpia. |
| [**Manual de Usuario**](docs/MANUAL-DE-USUARIO.md) | Guía operativa para el personal de cocina, despacho, administración y POS. |

---

## 🚀 Arranque Rápido del Entorno Local

```powershell
# 1. Levantar PostgreSQL (:5433) y Keycloak (:8081)
docker compose up -d

# 2. Levantar el broker Apache Kafka (en security-service)
cd security-service
docker compose up -d
cd ..

# 3. Migrar las bases de datos de ambos inquilinos
cd backend
$env:DATABASE_URL='postgresql://kds:kds@localhost:5433/kds_starpizza';     npx prisma migrate deploy
$env:DATABASE_URL='postgresql://kds:kds@localhost:5433/kds_delarosepizza'; npx prisma migrate deploy

# 4. Iniciar servidores de backend (StarPizza en :3001, Delarose en :3002)
node --env-file=.env.starpizza dist/server.js
node --env-file=.env.delarosepizza dist/server.js

# 5. Iniciar frontends Angular (:4300 StarPizza, :4400 Delarose)
cd ../frontend
npx ng serve -c starpizza-local   --port 4300
npx ng serve -c delarosepizza-local --port 4400

# 6. Ejecutar prueba de humo automática E2E
node ../scripts/smoke-tenants.mjs   # 24 PASS · 0 FAIL
```

---

## 📬 Protocolo de Entrega en Semana 16

Conforme a las indicaciones del documento oficial:
* **Modalidad:** Entrega en Semana 16 previa solicitud concertada por correo.
* **Asunto obligatorio:** `PROYECTO FINAL ARQUITECTURA`
* **Plantilla de correo:** Disponible en [docs/ENTREGABLES_PROYECTO_FINAL.md](docs/ENTREGABLES_PROYECTO_FINAL.md#5-plantilla-de-correo-oficial-para-la-entrega-semana-16).
