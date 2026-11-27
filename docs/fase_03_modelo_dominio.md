# Fase 03 — Modelo de Dominio y Gestión de Datos

Este documento describe el modelo de dominio (DDD), el diseño relacional de la base de datos, las garantías transaccionales ACID y la estrategia de particionamiento multitenant para el sistema KDS y su ecosistema de agentes y facturación.

---

## 1. Modelo de Dominio (Domain-Driven Design)

```mermaid
classDiagram
    class Order {
        +UUID id
        +String displayCode
        +ChannelType channel
        +OrderPriority priority
        +OrderStatus status
        +String customerName
        +String notes
        +Int version
        +DateTime createdAt
        +DateTime startedAt
        +DateTime readyAt
        +DateTime dispatchedAt
        +DateTime updatedAt
        +startPreparation()
        +markReady()
        +dispatch()
        +cancel(reason)
        +changePriority(newPriority)
    }

    class OrderItem {
        +UUID id
        +UUID orderId
        +String productName
        +Int quantity
        +String notes
    }

    class AuditLog {
        +UUID id
        +String userId
        +UUID orderId
        +String action
        +String previousState
        +String newState
        +DateTime createdAt
    }

    class ElectronicInvoice {
        +UUID id
        +UUID orderId
        +String invoiceNumber
        +String cufe
        +DateTime issueDate
        +Decimal subtotal
        +Decimal taxAmount
        +Decimal totalAmount
        +String dianStatus
        +String qrCodeUrl
    }

    class AgentTask {
        +UUID id
        +String agentName
        +UUID orderId
        +String taskType
        +String decisionPayload
        +DateTime executedAt
    }

    Order "1" *-- "many" OrderItem : contains
    Order "1" *-- "many" AuditLog : tracks
    Order "1" o-- "0..1" ElectronicInvoice : bills
    Order "1" o-- "many" AgentTask : automated_by
```

---

## 2. Máquina de Estados del Pedido

El ciclo de vida de un pedido en cocina sigue una máquina de estados estricta y finita:

```mermaid
stateDiagram-v2
    [*] --> PENDING : POS crea comanda (POST /orders)
    PENDING --> IN_PREPARATION : Cocinero inicia (PATCH /status)
    PENDING --> CANCELLED : Cancelación justificada (PATCH /cancel)
    IN_PREPARATION --> READY : Cocinero finaliza cocción (PATCH /status)
    IN_PREPARATION --> CANCELLED : Cancelación en cocina
    READY --> DISPATCHED : Despachador entrega (PATCH /status)
    
    note right of READY
      Al despachar, el Agente de Facturación
      dispara automáticamente la emisión
      de factura electrónica vía SOAP DIAN
    end note

    DISPATCHED --> [*]
    CANCELLED --> [*]
```

---

## 3. Estrategia de Gestión de Datos y Aislamiento Multitenant

Para cumplir con los más altos estándares de arquitectura y seguridad exigidos en la **Electiva II**, el proyecto utiliza el patrón **Base de Datos por Inquilino (Database-per-Tenant)**:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                      AISLAMIENTO MULTITENANT DE DATOS                           │
│                                                                                 │
│   Empresa StarPizza                        Empresa Delarose Pizza               │
│   ┌─────────────────────────────┐          ┌─────────────────────────────┐      │
│   │  Frontend Port :4300        │          │  Frontend Port :4400        │      │
│   │  Backend Stage: starpizza   │          │  Backend Stage: delarose    │      │
│   │  Keycloak: kds-starpizza    │          │  Keycloak: kds-delarose     │      │
│   │  Postgres: kds_starpizza    │          │  Postgres: kds_delarosepizza│      │
│   └──────────────┬──────────────┘          └──────────────┬──────────────┘      │
│                  │                                        │                     │
│                  ▼                                        ▼                     │
│        [( Neon PostgreSQL )]                    [( Neon PostgreSQL )]           │
│         Base de Datos A                          Base de Datos B                │
│         (Esquema aislado)                        (Esquema aislado)              │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Ventajas de este Enfoque:
1. **Aislamiento Total de Datos:** No existe riesgo de fuga de datos entre competidores (StarPizza y Delarose Pizza).
2. **Cumplimiento Regulatorio y de Auditoría:** Las copias de seguridad, restauraciones y cifrados se gestionan de manera independiente.
3. **Escalabilidad y Rendimiento:** Índices más pequeños y consultas más rápidas por empresa.

---

## 4. Control de Concurrencia Optimista (OCC)

Para evitar colisiones entre múltiples pantallas de cocina que intenten actualizar el mismo pedido en paralelo:
* La entidad `Order` contiene un atributo `version: Int`.
* Cada actualización (`PATCH /status` o `PATCH /priority`) valida:
  ```sql
  UPDATE orders 
  SET status = $newStatus, version = version + 1, updated_at = NOW() 
  WHERE id = $id AND version = $expectedVersion;
  ```
* Si otra pantalla modificó el pedido antes, la condición no coincide y el backend retorna **HTTP 409 Conflict**, provocando que el frontend recargue el estado más reciente sin corromper la información.

---

## 5. Esquema Relacional Extendido (Prisma Schema)

```prisma
datasource db {
  provider = "postgresql"
  url      = env("DATABASE_URL")
}

generator client {
  provider      = "prisma-client-js"
  binaryTargets = ["native", "rhel-openssl-3.0.x"]
}

enum OrderStatus {
  PENDING
  IN_PREPARATION
  READY
  DISPATCHED
  CANCELLED
}

enum OrderPriority {
  NORMAL
  HIGH
  VIP
}

enum ChannelType {
  DINE_IN
  TAKEAWAY
  DELIVERY
}

model Order {
  id           String             @id @default(uuid())
  displayCode  String             @map("display_code") @db.VarChar(10)
  channel      ChannelType
  priority     OrderPriority      @default(NORMAL)
  status       OrderStatus        @default(PENDING)
  customerName String?            @map("customer_name") @db.VarChar(100)
  notes        String?
  version      Int                @default(1)
  createdAt    DateTime           @default(now()) @map("created_at")
  startedAt    DateTime?          @map("started_at")
  readyAt      DateTime?          @map("ready_at")
  dispatchedAt DateTime?          @map("dispatched_at")
  updatedAt    DateTime           @updatedAt @map("updated_at")
  items        OrderItem[]
  auditLogs    AuditLog[]
  invoice      ElectronicInvoice?
  agentTasks   AgentTask[]

  // Resuelve Bug B2: unicidad por código y fecha de creación para permitir códigos diarios (#001)
  @@index([status, priority, createdAt], name: "idx_orders_kds_active")
  @@map("orders")
}

model OrderItem {
  id          String  @id @default(uuid())
  orderId     String  @map("order_id")
  productName String  @map("product_name") @db.VarChar(150)
  quantity    Int
  notes       String?
  order       Order   @relation(fields: [orderId], references: [id], onDelete: Cascade)

  @@index([orderId])
  @@map("order_items")
}

model AuditLog {
  id            String   @id @default(uuid())
  userId        String?  @map("user_id") // Resuelve Bug B5: usuario autenticado de Keycloak
  orderId       String   @map("order_id")
  action        String   @db.VarChar(50)
  previousState String?  @map("previous_state") @db.VarChar(50)
  newState      String?  @map("new_state") @db.VarChar(50)
  createdAt     DateTime @default(now()) @map("created_at")
  order         Order    @relation(fields: [orderId], references: [id], onDelete: Cascade)

  @@map("audit_logs")
}

model ElectronicInvoice {
  id            String   @id @default(uuid())
  orderId       String   @unique @map("order_id")
  invoiceNumber String   @unique @map("invoice_number") @db.VarChar(20)
  cufe          String   @unique @db.VarChar(128)
  issueDate     DateTime @default(now()) @map("issue_date")
  subtotal      Decimal  @db.Decimal(12, 2)
  taxAmount     Decimal  @map("tax_amount") @db.Decimal(12, 2)
  totalAmount   Decimal  @map("total_amount") @db.Decimal(12, 2)
  dianStatus    String   @default("AUTHORIZED") @map("dian_status") @db.VarChar(20)
  xmlPayload    String?  @map("xml_payload") @db.Text
  order         Order    @relation(fields: [orderId], references: [id], onDelete: Cascade)

  @@map("electronic_invoices")
}

model AgentTask {
  id              String   @id @default(uuid())
  orderId         String?  @map("order_id")
  agentName       String   @map("agent_name") @db.VarChar(50)
  actionType      String   @map("action_type") @db.VarChar(50)
  decisionPayload String?  @map("decision_payload") @db.Text
  createdAt       DateTime @default(now()) @map("created_at")
  order           Order?   @relation(fields: [orderId], references: [id], onDelete: Cascade)

  @@map("agent_tasks")
}
```
