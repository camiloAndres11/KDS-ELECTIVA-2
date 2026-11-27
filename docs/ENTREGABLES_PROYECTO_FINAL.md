# Plan Maestro y Entregables del Proyecto Final — Electiva II

**Asignatura:** Electiva II — Arquitectura de Software  
**Institución:** Universidad Pedagógica y Tecnológica de Colombia (UPTC)  
**Semestre / Período:** Corte Final — Entrega en Semana 16  
**Referencia Oficial:** Documento *Electiva II Arquitectura de Software: Entregables*  

---

## 1. Resumen Ejecutivo del Alcance del Proyecto

El documento oficial de la asignatura estipula dos opciones de entrega:
1. **Opción 1: Entregable Proyecto Final:**
   * Finalización completa de cada elemento propuesto en el primer corte.
   * Gestión de datos avanzada.
   * Implementación de una **Arquitectura Multi-Agente (SMA)** para automatización de tareas.
2. **Opción 2: Implementación de SOAP:**
   * Implementación de un servicio web SOAP en el contexto de **Facturación Electrónica DIAN** (o simulado de la manera más real posible).
3. **Modalidad de Entrega:**
   * Semana 16 previa solicitud por correo con asunto **`PROYECTO FINAL ARQUITECTURA`**.

### Decisión de Excelencia del Equipo:
Para alcanzar la máxima nota y demostrar dominio integral de arquitecturas modernas, el equipo **conecta e implementa ambas opciones en un único ecosistema coherente**:
* El sistema **KDS Multitenant** (Corte 1) se finaliza al 100%.
* Se dota al KDS de una **Arquitectura Multi-Agente** que supervisa la cocina, balancea pedidos, escala tiempos SLA y audita insumos de forma autónoma.
* Al despachar una comanda, el **Agente de Facturación** invoca automáticamente el **Servicio Web SOAP de Facturación Electrónica DIAN**, calculando el CUFE, emitiendo el comprobante fiscal y almacenándolo en la base de datos.

---

## 2. Matriz de Entregables y Backlog de Actividades

| ID | Área / Componente | Tarea Específica | Entregable Concreto | Estado |
|---|---|---|---|:---:|
| **E1** | **KDS Core** | Resolver hallazgo F8: agregar interfaz de usuario para cancelar pedidos y cambiar prioridad manualmente. | Botones interactivos en `tarjeta-pedido.component.html` y métodos en `kds-store.service.ts`. | 🟡 Pendiente |
| **E2** | **KDS Core** | Resolver hallazgo B2: parametrizar unicidad de `displayCode` por tenant y por fecha (permitir `#001` diario). | Migración Prisma / validación en `order.service.ts`. | 🟡 Pendiente |
| **E3** | **Gestión de Datos** | Aislamiento multitenant estricto de datos con Neon Serverless PostgreSQL y Docker local. | Schemas de BD separados `kds_starpizza` y `kds_delarosepizza` con migraciones automáticas. | 🟢 Concluido |
| **E4** | **Gestión de Datos** | Auditoría transaccional de usuarios (`AuditLog`) con captura de `userId` del JWT de Keycloak (Fix B5). | Campo `userId` persistido en cada acción de cambio de estado. | 🟢 Concluido |
| **E5** | **Multi-Agente (SMA)** | Diseñar e implementar el Agente Supervisor de SLA (`SLAMonitorAgent`) para detección de cuellos de botella y auto-escalamiento a VIP. | Servicio autónomo en `multiagent-service/` integrado con API KDS. | 🟡 Por Integrar |
| **E6** | **Multi-Agente (SMA)** | Diseñar e implementar el Agente de Insumos (`InventoryAgent`) para deducción de ingredientes y alertas de desabastecimiento. | Notificaciones en Kafka topic `agentes.alertas`. | 🟡 Por Integrar |
| **E7** | **Multi-Agente (SMA)** | Diseñar e implementar el Agente de Facturación (`BillingAgent`) que reaccione al evento `DISPATCHED`. | Cliente HTTP/SOAP que conecta la comanda despachada con el servicio SOAP. | 🟡 Por Integrar |
| **E8** | **Servicio SOAP** | Definir el contrato formal XSD de Facturación DIAN (`FacturaElectronica.xsd`) con emisor, cliente, items, IVA y CUFE. | Archivo XSD en `soap-billing-service/src/main/resources/`. | 🟢 Documentado / Por Migrar |
| **E9** | **Servicio SOAP** | Migrar el servicio Spring Boot de `C:\Users\USER\Documents\SOAP\soap` (actual CRUD Student) a Facturación DIAN. | Endpoints `@PayloadRoot` para `EmitirFactura` y `ValidarFactura` con generación de WSDL. | 🟡 Por Migrar |
| **E10**| **Servicio SOAP** | Implementar algoritmo criptográfico de cálculo de CUFE (SHA-384) conforme al anexo técnico DIAN. | Clase `CufeCalculator.java` con pruebas unitarias. | 🟡 Por Migrar |
| **E11**| **Observabilidad** | Consolidar tópicos de Kafka (`seguridad.accesos`, `pedidos.eventos`, `agentes.eventos`, `facturas.eventos`). | Monitor web de eventos operativo con `ver_eventos.py`. | 🟢 Concluido |
| **E12**| **Documentación** | Fases completas de arquitectura (`fase_00` a `fase_10`), diagramas C4 y manuales de despliegue. | 10 documentos en formato Markdown listos para entrega. | 🟢 Concluido |
| **E13**| **Entrega Formal** | Redacción y envío del correo electrónico de concertación para sustentación en Semana 16. | Envío formal con asunto `PROYECTO FINAL ARQUITECTURA`. | 📅 Semana 16 |

---

## 3. Hoja de Ruta Semana a Semana hacia Semana 16

```mermaid
gantt
    title Cronograma de Ejecución y Entrega - Proyecto Final
    dateFormat  YYYY-MM-DD
    section Fase 1: KDS & Bugs
    Cierre de B2, F8 y auditoría Corte 1       :done,    des1, 2026-11-20, 2026-11-24
    section Fase 2: SOAP DIAN
    Migración Spring Boot de Student a DIAN   :active,  des2, 2026-11-24, 2026-11-27
    Pruebas WSDL, XSD y CUFE con SoapUI       :         des3, 2026-11-27, 2026-11-29
    section Fase 3: Multi-Agente
    Implementación Agentes SLA, Stock y Factura:        des4, 2026-11-29, 2026-12-03
    Integración Kafka & Socket.IO con KDS     :         des5, 2026-12-03, 2026-12-06
    section Fase 4: Entrega Semana 16
    Pruebas E2E de humo completas             :         des6, 2026-12-06, 2026-12-08
    Envío correo solicitud sustentación       :crit,    des7, 2026-12-08, 2026-12-09
    Sustentación Proyecto Final Arquitectura  :crit,    des8, 2026-12-10, 2026-12-12
```

---

## 4. Guía de Ejecución Rápida de los Componentes

Para verificar y sustentar cada componente del proyecto:

```bash
# ==============================================================================
# 1. ENTORNO LOCAL BASE (Postgres multitenant :5433 y Keycloak :8081)
# ==============================================================================
docker compose up -d

# ==============================================================================
# 2. SERVICIO DE SEGURIDAD Y BUS KAFKA (:9092)
# ==============================================================================
cd security-service
docker compose up -d
python -m pytest tests/
cd ..

# ==============================================================================
# 3. BACKEND CORE KDS (Node.js / Express :3001 y :3002)
# ==============================================================================
cd backend
npm test                           # 26 tests aprobados
node --env-file=.env.starpizza dist/server.js
cd ..

# ==============================================================================
# 4. FRONTEND MULTITENANT ANGULAR (:4300 StarPizza / :4400 Delarose)
# ==============================================================================
cd frontend
npx ng serve -c starpizza-local   --port 4300
cd ..

# ==============================================================================
# 5. SERVICIO SOAP FACTURACIÓN DIAN (:8081 o :8085)
# ==============================================================================
cd soap-billing-service            # o ../SOAP/soap
mvn clean spring-boot:run
# WSDL generado en: http://localhost:8081/ws/facturas.wsdl

# ==============================================================================
# 6. SUITE DE PRUEBA DE HUMO MULTITENANT E2E
# ==============================================================================
node scripts/smoke-tenants.mjs     # 24 PASS · 0 FAIL
```

---

## 5. Plantilla de Correo Oficial para la Entrega (Semana 16)

> [!IMPORTANT]
> El correo debe enviarse con el asunto exacto especificado en el documento de requerimientos para que el docente pueda agendar la sesión de sustentación.

**Para:** `docente.arquitectura@uptc.edu.co`  
**Asunto:** `PROYECTO FINAL ARQUITECTURA`  

```text
Estimado(a) Ingeniero(a),

Por medio de la presente, nos dirigimos a usted para presentar formalmente la entrega del Proyecto Final de la asignatura Electiva II: Arquitectura de Software, correspondiente al cierre de semestre (Semana 16).

Para este entregable final, nuestro equipo consolidó una solución arquitectural integral que abarca los requerimientos propuestos:

1. Finalización Integral del KDS Multitenant (Corte 1):
   - Sistema de cocina en tiempo real con aislamiento de bases de datos por empresa (StarPizza y Delarose Pizza).
   - Control de identidades y autenticación federada con Keycloak 26 en AWS ECS Fargate y CloudFront.
   - Resolución de hallazgos de auditoría (control de versiones optimista, transaccionalidad y auditoría).

2. Implementación de Arquitectura Multi-Agente (Opción 1):
   - Sistema multiagente autónomo orientado a tareas de cocina: balanceo de comandas, monitoreo de tiempos SLA con auto-escalamiento de prioridad a VIP, control de stock y agente disparador de facturación.

3. Implementación de Servicio SOAP de Facturación Electrónica DIAN (Opción 2):
   - Servicio web Contract-First con Spring WS y XSD formal conforme a normativa DIAN (UBL 2.1 simulado).
   - Cálculo criptográfico de CUFE con algoritmo SHA-384, operaciones WSDL para emisión, validación y consulta de comprobantes fiscales, consumido automáticamente al despachar pedidos desde el KDS.

4. Repositorio y Evidencias:
   - Repositorio GitHub: https://github.com/camiloAndres11/KDS-ELECTIVA-2
   - Documentación técnica por fases: carpeta docs/ (fase_00 a fase_10, manual de usuario y guía de despliegue).

Solicitamos comedidamente la concertación de la fecha y hora para la respectiva sesión de sustentación virtual o presencial durante la presente Semana 16.

Quedamos atentos a sus indicaciones.

Cordialmente,

Equipo de Trabajo:
- Camilo Andrés ...
- Juan ...
- Lina ...
- Luis Cárdenas ...
Estudiantes de Ingeniería de Sistemas y Computación
Universidad Pedagógica y Tecnológica de Colombia (UPTC)
```
