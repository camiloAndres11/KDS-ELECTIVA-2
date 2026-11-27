# Documento de Arquitectura de Software
## Servicio SOAP de Facturación Electrónica — StarPizza

- **Proyecto:** KDS Electiva II — Sistema de gestión de pizzería
- **Materia:** Electiva II, Arquitectura de Software
- **Profesor:** Jorge Armando Pérez Abril
- **Equipo:** Juan León, Camilo Niño, Lina Espitia, Luis Cárdenas
- **Fecha:** 27 de noviembre de 2026
- **Versión:** 1.0

---

## 1. Introducción

### 1.1 Propósito

Este documento describe la arquitectura del servicio de facturación electrónica del proyecto final de Electiva II. El servicio emite facturas electrónicas en formato DIAN (simulado) para las ventas de la pizzería StarPizza, usando arquitectura SOAP.

### 1.2 Alcance

El documento cubre el servicio SOAP de facturación, el front de emisión de facturas y su relación con el resto del sistema KDS. No cubre el módulo de cocina en tiempo real ni el sistema multiagente, que pertenecen a otras entregas del proyecto.

### 1.3 Contexto

El proyecto final tenía dos opciones: terminar el proyecto del primer corte con arquitectura multiagente, o implementar un servicio SOAP de facturación electrónica en formato DIAN. Se eligió la opción 2, porque el multiagente no tiene sentido para la pizzería: el primer corte son solo las comandas, y meterle agentes sería redundante. La entrega es una simulación: no hay conexión real con la DIAN, pero la factura usa su formato y el servicio implementa la arquitectura SOAP completa.

---

## 2. Requerimientos

### 2.1 Requerimientos funcionales

| ID | Requerimiento |
|----|---------------|
| RF-01 | El servicio debe emitir una factura electrónica con emisor, adquiriente, líneas de productos, subtotal, IVA, impoconsumo y total |
| RF-02 | Cada factura emitida debe tener un CUFE único de 96 caracteres, calculado con SHA-384 |
| RF-03 | El servicio debe validar un CUFE y responder si la factura existe y si está autorizada |
| RF-04 | El front debe permitir llenar una factura, emitirla y ver el estado y el CUFE |
| RF-05 | El front debe permitir validar un CUFE emitido y uno falso |

### 2.2 Requerimientos no funcionales

| ID | Requerimiento |
|----|---------------|
| RNF-01 | El servicio expone su contrato por WSDL, generado desde el XSD |
| RNF-02 | La comunicación es SOAP sobre HTTP, con mensajes XML |
| RNF-03 | El sistema funciona 100% en red local, sin internet y sin conexión con la DIAN real |
| RNF-04 | El tiempo de respuesta de una emisión en local debe ser menor a 1 segundo |
| RNF-05 | El CUFE debe ser determinista: los mismos datos de factura producen el mismo CUFE |

---

## 3. Vista general de la arquitectura

### 3.1 Componentes

```
                         +----------------------+
                         | Front KDS (Angular)  |
                         |  localhost:4200      |
                         |  Pedidos de cocina   |
                         +----------+-----------+
                                    | (no conectado al SOAP todavia)
                                    |
+------------------+     +----------------------+     +------------------+
| Front facturas   |     | Puente Node          |     | Servicio SOAP    |
| localhost:8082   |---->| localhost:8082/api   |---->| localhost:8081   |
| Formulario web   |     | (mismo proceso)      |     | Spring Boot 4    |
+------------------+     +----------------------+     +--------+---------+
                                                              |
                                                              v
                                                    +------------------+
                                                    | FacturaStore     |
                                                    | (memoria)        |
                                                    +------------------+
```

### 3.2 Descripción de componentes

| Componente | Tecnología | Puerto | Responsabilidad |
|------------|-----------|--------|-----------------|
| Front KDS | Angular 19 | 4200 | Pantalla de cocina y creación de pedidos |
| Front facturas | HTML + JS | 8082 | Formulario para llenar y emitir facturas, y validar CUFE |
| Puente Node | Node.js 24 (sin dependencias) | 8082 | Sirve el front y reenvía las peticiones al servicio SOAP |
| Servicio SOAP | Spring Boot 4, Java 21 | 8081 | Operaciones EmitirFactura y ValidarFactura |
| FacturaStore | Java (ConcurrentHashMap) | — | Guarda las facturas emitidas, indexadas por CUFE |

### 3.3 Por qué hay un puente Node

El navegador no puede hablar directo con el servicio SOAP: el servicio no envía cabeceras CORS y el navegador bloquearía la respuesta. El puente corre en el mismo origen que la página (puerto 8082) y reenvía la petición al SOAP por el lado del servidor, donde no hay restricción de CORS. El front solo habla con el puente, y el puente solo habla con el SOAP.

---

## 4. Contrato y modelo de datos

### 4.1 Contrato

El contrato es el archivo `FacturaElectronica.xsd`, espacio de nombres `http://dian.gov.co/facturacion/v1`. El WSDL se genera desde el XSD y está disponible en `http://localhost:8081/ws/facturas.wsdl`. Todo cliente que quiera emitir o validar facturas debe cumplir ese contrato.

### 4.2 Entidades

**Emisor (la pizzería)**

| Campo | Tipo | Descripción |
|-------|------|-------------|
| nit | string | NIT de la empresa |
| razonSocial | string | Razón social |
| codigoMunicipio | string | Código DANE del municipio |
| regimen | string | Régimen tributario |

**Adquiriente (el cliente)**

| Campo | Tipo | Descripción |
|-------|------|-------------|
| numeroIdentificacion | string | Documento del cliente |
| tipoIdentificacion | string | CC, NIT, CE, TI |
| nombreCompleto | string | Nombre del cliente |
| email | string | Correo del cliente |

**Línea de factura**

| Campo | Tipo | Descripción |
|-------|------|-------------|
| codigoProducto | string | Código del producto |
| descripcion | string | Descripción |
| cantidad | int | Cantidad |
| precioUnitario | decimal | Precio por unidad |
| subtotal | decimal | cantidad × precioUnitario |

**Factura**

| Campo | Tipo | Descripción |
|-------|------|-------------|
| numeroFactura | string | Número de la factura |
| fechaEmision | dateTime | Fecha de emisión |
| emisor | Emisor | Datos de la pizzería |
| adquiriente | Adquiriente | Datos del cliente |
| lineas | Línea[] | Productos facturados |
| subtotal | decimal | Suma de las líneas |
| iva | decimal | 19% del subtotal |
| impoconsumo | decimal | 8% del subtotal |
| total | decimal | subtotal + iva + impoconsumo |
| claveTecnica | string | Clave técnica de la empresa |

---

## 5. Operaciones del servicio

### 5.1 EmitirFactura

- **Operación:** `EmitirFacturaElectronica`
- **Entrada:** `EmitirFacturaElectronicaRequest` (la factura completa, sección 4.2)
- **Salida:** `EmitirFacturaElectronicaResponse`

| Campo de salida | Descripción |
|-----------------|-------------|
| codigoRespuesta | `00` cuando la factura se emite bien |
| estado | `AUTORIZADA` |
| cufe | CUFE de 96 caracteres |
| numeroFactura | El mismo número de la petición |
| fechaValidacion | Fecha y hora de la emisión |
| mensaje | Mensaje de confirmación |
| firmaDigitalSimulada | Firma simulada (RSA-SHA256-DIGEST) |

### 5.2 ValidarFactura

- **Operación:** `ValidarFacturaElectronica`
- **Entrada:** `ValidarFacturaElectronicaRequest` (solo el CUFE)
- **Salida:** `ValidarFacturaElectronicaResponse`

| Campo de salida | Descripción |
|-----------------|-------------|
| esValida | `true` si el CUFE existe, `false` si no |
| estadoDian | `AUTORIZADA` o `NO_ENCONTRADA` |
| fechaAutorizacion | Fecha de la emisión original |

---

## 6. CUFE

### 6.1 Algoritmo

El CUFE es un hash SHA-384 de 96 caracteres hexadecimales. Se calcula sobre una cadena base que concatena, en orden: número de factura, fecha de emisión, NIT del emisor, número de identificación del adquiriente, subtotal, IVA, impoconsumo, total y clave técnica. Si cambia un solo dato, cambia el CUFE.

### 6.2 Ejemplo verificado

Factura SETP-990001, 2 pizzas familiares pepperoni a $45.000, subtotal $90.000, IVA $17.100, impoconsumo $7.200, total $114.300, cliente Juan Pérez.

CUFE:

```
9fecc9cdffb19b095fb4701af05c5d6a42681e3cc9def25663343bb8b6443a89a223d02b3e04b88725f93c6ab2fbf3b2
```

Este CUFE se verificó calculando el SHA-384 de la cadena base por fuera del servicio y comparando: el resultado es idéntico.

---

## 7. Decisiones de diseño

| Decisión | Alternativa descartada | Razón |
|----------|------------------------|-------|
| SOAP en vez de REST | API REST con JSON | El entregable pide arquitectura SOAP y formato DIAN |
| Spring Boot 4 + Spring WS | JAX-WS puro | Spring WS genera el WSDL desde el XSD (contract-first) y es lo que usa el resto de la cadena de microservicios |
| Contrato primero (XSD) | Código primero | El formato DIAN es un contrato: primero se define el XSD y el WSDL sale de ahí |
| Almacén en memoria | Base de datos desde el inicio | Para la entrega se priorizó que el servicio funcionara; la persistencia en H2 está en implementación |
| Puente Node sin dependencias | Habilitar CORS en el servicio | No tocar el servicio SOAP: el puente es un proceso aparte, de 150 líneas, y el navegador nunca ve el SOAP directo |
| CUFE SHA-384 | UUID aleatorio | El CUFE real de la DIAN es un hash de los datos de la factura, no un aleatorio |

---

## 8. Flujo de emisión de una factura

1. El usuario llena el formulario en el front (localhost:8082): cliente, productos, cantidad y precio. Los totales se calculan solos en el navegador.
2. Al dar clic en Emitir factura, el front envía los datos como JSON al puente (`POST /api/emitir`).
3. El puente arma el sobre SOAP con la factura y lo envía al servicio (`POST http://localhost:8081/ws`).
4. El servicio valida la petición contra el XSD, calcula el CUFE y guarda la factura en el FacturaStore.
5. El servicio responde con estado AUTORIZADA y el CUFE.
6. El puente devuelve esa respuesta al front, que muestra el estado y el CUFE, con botones para copiarlo y validarlo.
7. Para validar, el front envía el CUFE al puente (`POST /api/validar`), el puente lo reenvía al servicio, y el servicio busca el CUFE en el almacén: si existe responde `esValida=true` y `AUTORIZADA`; si no, `esValida=false` y `NO_ENCONTRADA`.

---

## 9. Persistencia

Las facturas emitidas se guardan en memoria, en un `ConcurrentHashMap` indexado por CUFE (clase `FacturaStore`). El mapa es concurrente porque el servicio atiende varias peticiones a la vez. Al reiniciar el servicio, las facturas se pierden. La persistencia en base de datos H2 (archivo local) está en implementación y va a reemplazar el mapa sin cambiar el contrato ni las operaciones.

---

## 10. Seguridad

- El CUFE funciona como comprobante: solo quien tiene el CUFE puede validar la factura, y el CUFE solo se puede generar con los datos exactos de la factura y la clave técnica.
- El servicio no tiene autenticación: es un ejercicio académico que corre en red local, y el entregable no la pide. En producción haría falta autenticación por token y conexión real con la DIAN.
- La clave técnica viaja en la petición SOAP en texto plano, igual que en el formato simulado. En producción iría protegida.

---

## 11. Despliegue

### 11.1 Requisitos

- Java 21 o superior (el servicio corre con Java 25 en el portátil)
- Node.js 24 (para el puente y el front de facturas, y para el front KDS)
- Puertos libres: 8081 (SOAP), 8082 (front de facturas), 4200 (front KDS)

### 11.2 Arranque

Servicio SOAP (desde la carpeta `soap-billing-service`):

```
java -jar soap-billing-service-1.0.0.jar
```

Si el puerto 8081 está ocupado (lo usa `pedidos-service` cuando la cadena Docker está arriba):

```
java -jar soap-billing-service-1.0.0.jar --server.port=8085
```

Front de facturas (desde la carpeta `soap-billing-service/facturacion-front`):

```
node server.js
```

Front KDS (desde la carpeta `frontend` del repo):

```
npm start
```

### 11.3 Verificación

- WSDL: `http://localhost:8081/ws/facturas.wsdl` tiene que responder HTTP 200.
- Front de facturas: `http://localhost:8082` muestra el formulario.
- Front KDS: `http://localhost:4200` muestra la pantalla de pedidos.

---

## 12. Pruebas

### 12.1 Pruebas unitarias

El cálculo del CUFE tiene 3 pruebas automatizadas (`CufeCalculatorTest`) y las 3 pasan. Cubren: el CUFE del ejemplo, que dos facturas distintas dan CUFE distinto y que el CUFE tiene 96 caracteres hexadecimales.

```
mvn test
Tests run: 3, Failures: 0, Errors: 0
```

### 12.2 Pruebas manuales (verificadas en el portátil, 27-nov-2026)

| Prueba | Resultado |
|--------|-----------|
| Emitir factura SETP-990001 (2 pizzas, total $114.300) | `AUTORIZADA`, CUFE de 96 caracteres |
| Validar el CUFE emitido | `esValida=true`, `AUTORIZADA` |
| Validar un CUFE inventado | `esValida=false`, `NO_ENCONTRADA` |
| Emitir desde el front (localhost:8082) | `AUTORIZADA` con el mismo CUFE |
| WSDL | HTTP 200 |

La evidencia completa de las pruebas del servicio está en `soap-billing-service/PRUEBAS.md`.

---

## 13. Trabajo futuro

- **Persistencia H2:** reemplazar el almacén en memoria por base de datos H2 en archivo, para que las facturas sobrevivan a los reinicios.
- **Integración con el KDS:** un botón en el front de pedidos que emita la factura cuando se despacha un pedido, sin tener que llenar el formulario a mano.
- **Múltiples líneas por factura:** hoy el front solo maneja una línea de producto.
- **Seguridad:** autenticación del servicio y conexión con Kafka y Keycloak, que ya existen en el proyecto pero no están conectados al backend.

---

## 14. Referencias

- Guía SOAP del profesor (correo "SOAP GUIDE", 30-oct-2026, con `Arquitectura SOAP.docx`).
- Documento oficial del entregable final (`Entregable_final_Abril.pdf`, 12-nov-2026).
- Diseño del servicio de facturación, fase 05 del plan maestro (`docs/fase_05/`).
- Formato de factura electrónica DIAN (simulado según el entregable).
- Repositorio del proyecto: https://github.com/camiloAndres11/KDS-ELECTIVA-2 (rama `final`).
