# Fase 09 — Infraestructura en la Nube AWS, Despliegue y DevOps

Este documento detalla la topología de despliegue en la nube (**Amazon Web Services**), el aprovisionamiento de infraestructura mediante código (IaC), los entornos de ejecución y las directrices de automatización DevOps.

---

## 1. Topología de Infraestructura en AWS

```mermaid
graph LR
    subgraph Edge ["Capa de Borde & Red"]
        CF["AWS CloudFront<br/>(HTTPS / SSL d34c6bytkv46ib)"]
        APIGW["Amazon API Gateway HTTP API<br/>(Stage: starpizza / delarose / dev)"]
    end

    subgraph Compute ["Capa de Cómputo"]
        ALB["Application Load Balancer<br/>(kds-keycloak-alb)"]
        Fargate["Amazon ECS Fargate<br/>(Keycloak 26.1.4 Multitenant)"]
        LambdaStar["AWS Lambda<br/>(kds-backend-api-starpizza)"]
        LambdaDela["AWS Lambda<br/>(kds-backend-api-delarosepizza)"]
    end

    subgraph Data ["Capa de Datos Serverless"]
        NeonStar[("Neon PostgreSQL<br/>kds_starpizza")]
        NeonDela[("Neon PostgreSQL<br/>kds_delarosepizza")]
        SSM["AWS SSM Parameter Store<br/>(Secretos y DB URLs)"]
    end

    CF --> ALB --> Fargate
    APIGW --> LambdaStar & LambdaDela
    LambdaStar --> NeonStar
    LambdaDela --> NeonDela
    Fargate -.->|Lee secretos| SSM
```

---

## 2. Componentes Desplegados y URLs Oficiales

| Pieza | Servicio AWS / Plataforma | Identificador / URL en Producción | Función |
|---|---|---|---|
| **Keycloak IAM** | ECS Fargate + ALB + CloudFront | `https://d34c6bytkv46ib.cloudfront.net` | Proveedor central de identidades OIDC/OAuth2 para todos los tenants. |
| **Backend StarPizza** | AWS Lambda + API Gateway | `https://fy4meajzqd.execute-api.us-east-1.amazonaws.com` | API REST para la empresa StarPizza (`TENANT_ID=starpizza`). |
| **Backend Delarose** | AWS Lambda + API Gateway | `https://uovgkcgp5j.execute-api.us-east-1.amazonaws.com` | API REST para la empresa Delarose (`TENANT_ID=delarosepizza`). |
| **Backend Dev** | AWS Lambda + API Gateway | `https://vtl24350ra.execute-api.us-east-1.amazonaws.com` | Instancia de pruebas sin autenticación obligatoria. |
| **Bases de Datos** | Neon Serverless PostgreSQL | Conexión pooling vía SSL | Bases de datos independientes `kds_starpizza` y `kds_delarosepizza`. |
| **Frontends** | Angular 21 (Hosting Estático) | Compilados con `ng build -c starpizza` / `delarosepizza` | Despliegue en S3 + CloudFront o servidores locales dedicados. |

---

## 3. Infraestructura como Código (IaC)

1. **Serverless Framework (`backend/serverless.yml`):**
   * Automatiza el empaquetado de la aplicación Express mediante `@codegenie/serverless-express`.
   * Configura roles IAM mínimos con permisos para CloudWatch Logs.
   * Manejo de variables de entorno por stage (`starpizza`, `delarosepizza`, `dev`).

2. **Plantilla CloudFormation / Script (`scripts/deploy-keycloak-aws.mjs`):**
   * Automatiza la creación de la VPC, Subnets públicas, Security Groups, Cluster ECS, Task Definition y Servicio Fargate.
   * Inyecta configuración `KC_PROXY_HEADERS=xforwarded` y `KC_BOOTSTRAP_ADMIN_PASSWORD` de forma segura.

---

## 4. Entorno de Desarrollo Local Reproducible

Para garantizar que cualquier evaluador pueda ejecutar la solución completa sin costo de nube, el archivo `docker-compose.yml` en la raíz aprovisiona:

```bash
# 1. Levantar PostgreSQL y Keycloak con realms preconfigurados
docker compose up -d

# 2. Levantar el bus de eventos Kafka (en security-service)
cd security-service
docker compose up -d
cd ..

# 3. Aplicar migraciones de base de datos a ambos inquilinos
cd backend
$env:DATABASE_URL='postgresql://kds:kds@localhost:5433/kds_starpizza';     npx prisma migrate deploy
$env:DATABASE_URL='postgresql://kds:kds@localhost:5433/kds_delarosepizza'; npx prisma migrate deploy

# 4. Iniciar servidores locales
node --env-file=.env.starpizza dist/server.js       # Puerto :3001
node --env-file=.env.delarosepizza dist/server.js   # Puerto :3002
```
