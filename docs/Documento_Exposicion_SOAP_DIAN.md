# Electiva II — Proyecto Final (Opción 2)

## Documento de exposición: Servicio SOAP de Facturación Electrónica DIAN (simulada)

- **Estudiante:** Juan Steban León Cárdenas — código UPTC 202127502
- **Materia:** Electiva II — Arquitectura de Software
- **Profesor:** Jorge Armando Pérez Abril (jorgearmando.perez@uptc.edu.co)
- **Proyecto:** Pizzería KDS (StarPizza) — facturación electrónica de las ventas
- **Opción elegida:** Opción 2 — Implementación de SOAP
- **Elaborado:** 27 de noviembre de 2026
- **Estado del servicio:** construido y probado en esta estación (VM) el 27 de noviembre de 2026, 02:35–02:44 (hora Colombia). Evidencia completa en `soap-billing-service/PRUEBAS.md`.

> Principio de este documento, igual que en el del primer corte: todo lo que dice "verificado" fue comprobado de verdad. Lo que no se pudo comprobar se marca como pendiente o como no verificado. Somos ingenieros: el documento dice lo que hay, no lo que quisiéramos que hubiera.

---

## 1. Qué es el proyecto

### 1.1 Lo que pide el profesor

El documento oficial de entregables del profesor (correo "Entregable final", 12 de noviembre de 2026, 09:07, adjunto *Electiva II Arquitectura de Software.pdf*) ofrece dos opciones y hay que elegir **una** de las dos:

> **Opción 1: Entregable Proyecto Final.** "El proyecto que se trabajo en primer corte debe contar con la finalización de cada uno de los elementos propuestos incluyendo la gestión de datos e implementación de Arquitectura Multi Agente para automatización de tareas, esta arquitectura la pueden implementar de manera libre ya que no se ha tratado en clase y se destinará la sesión del miércoles 18 de noviembre para realizar una guía."

> **Opción 2: Implementación de SOAP.** "Teniendo en cuenta que para llegar a esta asignatura ya han aprobado programación y demás materias del área, la implementación de SOAP la deben realizar dentro del contexto de la facturación electrónica con emisión de factura en formato DIAN o simulado de la manera más real posible."

> **Nota:** "Este proyecto lo pueden entregar cualquier día de semana 16 previa solicitud por correo, asunto PROYECTO FINAL ARQUITECTURA, la hora será concertada también por correo."

Este proyecto es la **opción 2**: un servicio web SOAP que emite facturas electrónicas con formato DIAN (simulado) para las ventas de la pizzería.

### 1.2 Por qué se eligió la opción 2

En la sesión de guía del miércoles 18 de noviembre, el profesor estuvo de acuerdo con el equipo en que la arquitectura multiagente no tiene sentido para la pizzería del primer corte: el sistema es solo gestión de comandas (pedidos de cocina), y ponerle agentes de inteligencia artificial a algo que no lo necesita es redundante. Sus palabras en clase fueron que el multiagente se implementa según la necesidad, y que un sistema que es solo gestión de ventas no lo necesita. Las dos alternativas que dio fueron mejorar el proyecto del primer 50% **o** presentar una SOAP que emita una factura tipo con el formato de la DIAN, y remató: lo importante es que se implemente la arquitectura SOAP y su formato de la DIAN. También dejó claro que no es la DIAN real: es simulado.

Por eso este documento **no** presenta ningún multiagente: no se construyó, porque el profesor mismo lo descartó para este proyecto. Lo que se construyó es el servicio SOAP.

### 1.3 En una frase, ¿qué hace el servicio?

Cuando se despacha un pedido de pizza, el sistema emite la factura electrónica de esa venta: quién vende (la pizzería, con su NIT), quién compra (el cliente), qué se vendió (las pizzas, con cantidad y precio), los impuestos (IVA e impoconsumo), el total y un código único llamado CUFE, que es como el sello de la factura. Todo eso viaja en XML por SOAP, con un contrato formal (XSD/WSDL) que dice exactamente qué campos lleva cada mensaje. Y es simulado: no se conecta con la DIAN de verdad, se hace ver lo más real posible, como pide la opción 2.

---

## 2. Arquitectura

### 2.1 El servicio

| Componente | Tecnología | Puerto | Papel |
|---|---|---|---|
| soap-billing-service | Spring Boot 4.0.0, Java 21 | 8081 | Servicio web SOAP de facturación |
| FacturaElectronica.xsd | XSD (contrato) | — | Define la estructura exacta de cada mensaje |
| FacturasPort / WSDL | Spring Web Services | `http://localhost:8081/ws/facturas.wsdl` | Contrato publicado: las operaciones y sus mensajes |
| CufeCalculator | Java, SHA-384 | — | Calcula el CUFE de cada factura |
| FacturaStore | Java, en memoria | — | Registro de las facturas emitidas (ver §5) |

Estructura del código (repositorio local `soap-billing-service/`):

```
pom.xml                                  Spring Boot 4.0.0, Java 21
src/main/resources/
  FacturaElectronica.xsd                 contrato DIAN (de fase_05, §2)
  application.properties                 server.port=8081
src/main/java/com/arquitectura/soap/
  SoapBillingServiceApplication.java
  config/WebServiceConfig.java           MessageDispatcherServlet /ws/*, WSDL "facturas"
  endpoint/FacturaEndpoint.java          @PayloadRoot Emitir + Validar
  service/CufeCalculator.java            CUFE = SHA-384 (fórmula fase_05, §3)
  service/FacturaStore.java              registro en memoria de facturas emitidas
src/test/java/.../CufeCalculatorTest.java 3 tests (96 caracteres, determinista,
                                         sensible al cambio)
```

La estructura sigue la guía de clase del 30 de octubre (servicio SOAP en Spring Boot con el ejemplo del CRUD de estudiantes): mismas dependencias (`spring-boot-starter-web-services`, `wsdl4j`, `jaxb-runtime`), mismo patrón de configuración y de endpoint. Lo que cambió es el dominio: en vez de estudiantes, facturas electrónicas DIAN, con el contrato diseñado en `docs/fase_05_servicio_soap_dian.md`.

### 2.2 El contrato: qué lleva una factura

El contrato está en `FacturaElectronica.xsd`, espacio de nombres `http://dian.gov.co/facturacion/v1`. Una petición de emisión lleva:

- **numeroFactura** y **fechaEmision**: el consecutivo y la fecha de la factura.
- **emisor**: la pizzería — `nit`, `razonSocial`, `codigoMunicipio`, `regimen`.
- **adquiriente**: el cliente — `numeroIdentificacion`, `tipoIdentificacion`, `nombreCompleto`, `email`.
- **lineas** (una o varias): cada pizza vendida — `codigoProducto`, `descripcion`, `cantidad`, `precioUnitario`, `subtotal`.
- **subtotal**, **iva**, **impoconsumo**, **total** y **claveTecnica**.

La respuesta de emisión trae `codigoRespuesta`, `estado`, el **cufe**, el `numeroFactura`, la `fechaValidacion`, un `mensaje` y una `firmaDigitalSimulada`.

### 2.3 Las dos operaciones

1. **EmitirFacturaElectronica**: recibe la factura, valida su estructura contra el XSD, calcula el CUFE, guarda la factura en el registro y responde `AUTORIZADA` con el CUFE.
2. **ValidarFacturaElectronica**: recibe un CUFE y responde si esa factura fue emitida por este servicio (`esValida` true/false, `estadoDian` AUTORIZADA o NO_ENCONTRADA, y la fecha de autorización).

Diagrama del flujo de emisión:

```
Cliente (KDS / Postman / curl)
      │  POST http://localhost:8081/ws
      │  Envelope XML: EmitirFacturaElectronicaRequest
      ▼
┌─────────────────────────────┐
│  Servicio SOAP (:8081)      │
│  1. Valida contra el XSD    │
│  2. Calcula el CUFE         │──► CufeCalculator (SHA-384)
│  3. Guarda la factura       │──► FacturaStore (memoria)
│  4. Responde AUTORIZADA     │
└─────────────────────────────┘
      │  EmitirFacturaElectronicaResponse
      │  estado, CUFE, fechaValidacion
      ▼
Cliente
```

### 2.4 El CUFE

El CUFE (Código Único de Facturación Electrónica) es un hash criptográfico SHA-384 de 96 caracteres hexadecimales. Se calcula concatenando los campos clave de la factura con la clave técnica, según la fórmula del diseño (fase_05, §3):

```
CUFE = SHA-384(NumFac + FecFac + ValFac + "01" + ValIva + ValTot + NitEmisor + DocAdq + ClaveTecnica)
```

Si cambia un solo dato de la factura, el CUFE cambia. Y es determinista: la misma factura con la misma clave técnica siempre da el mismo CUFE. Por eso sirve como sello: cualquiera puede recalcularlo y comprobar que la factura no fue alterada.

---

## 3. El flujo con un ejemplo concreto

El ejemplo es el de fase_05, §5, tal cual: un cliente compra **2 pizzas familiares de pepperoni** en StarPizza.

**Paso 1 — La venta.** El cliente Juan Perez (CC 1049654321) pide 2 unidades de Pizza Familiar Pepperoni Especial (código PIZ-FAM-01), a 45 000 cada una.

**Paso 2 — La petición SOAP.** Se envía este envelope a `POST http://localhost:8081/ws`:

```xml
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:v1="http://dian.gov.co/facturacion/v1">
   <soapenv:Header/>
   <soapenv:Body>
      <v1:EmitirFacturaElectronicaRequest>
         <v1:numeroFactura>SETP-990001</v1:numeroFactura>
         <v1:fechaEmision>2026-11-23T18:00:00</v1:fechaEmision>
         <v1:emisor>
            <v1:nit>900123456-1</v1:nit>
            <v1:razonSocial>STARPIZZA COLOMBIA S.A.S.</v1:razonSocial>
            <v1:codigoMunicipio>11001</v1:codigoMunicipio>
            <v1:regimen>COMUN</v1:regimen>
         </v1:emisor>
         <v1:adquiriente>
            <v1:numeroIdentificacion>1049654321</v1:numeroIdentificacion>
            <v1:tipoIdentificacion>CC</v1:tipoIdentificacion>
            <v1:nombreCompleto>Juan Perez</v1:nombreCompleto>
            <v1:email>juan.perez@uptc.edu.co</v1:email>
         </v1:adquiriente>
         <v1:lineas>
            <v1:codigoProducto>PIZ-FAM-01</v1:codigoProducto>
            <v1:descripcion>Pizza Familiar Pepperoni Especial</v1:descripcion>
            <v1:cantidad>2</v1:cantidad>
            <v1:precioUnitario>45000.00</v1:precioUnitario>
            <v1:subtotal>90000.00</v1:subtotal>
         </v1:lineas>
         <v1:subtotal>90000.00</v1:subtotal>
         <v1:iva>17100.00</v1:iva>
         <v1:impoconsumo>7200.00</v1:impoconsumo>
         <v1:total>114300.00</v1:total>
         <v1:claveTecnica>fc8eac422eba16e22ffd8c6f94b3f40a6e38162c</v1:claveTecnica>
      </v1:EmitirFacturaElectronicaRequest>
   </soapenv:Body>
</soapenv:Envelope>
```

Las cuentas de la factura: subtotal 90 000 (2 × 45 000), IVA 17 100 (19% del subtotal), impoconsumo 7 200 (8%, el impuesto de restaurantes y pizzerías), total **114 300**.

**Paso 3 — La respuesta.** El servicio responde HTTP 200 con estado **AUTORIZADA** y el CUFE real calculado:

- `codigoRespuesta`: `00`
- `estado`: `AUTORIZADA`
- `cufe`: `9fecc9cdffb19b095fb4701af05c5d6a42681e3cc9def25663343bb8b6443a89a223d02b3e04b88725f93c6ab2fbf3b2` (96 caracteres)
- `numeroFactura`: `SETP-990001`
- `fechaValidacion`: `2026-11-27T07:42:56.477Z`
- `mensaje`: "Factura procesada y validada exitosamente ante DIAN."
- `firmaDigitalSimulada`: `RSA-SHA256-DIGEST-1a21bf515de`

**Paso 4 — La validación.** Si después se pregunta por ese CUFE (`ValidarFacturaElectronicaRequest`), el servicio responde `esValida=true`, `estadoDian=AUTORIZADA`, con la misma fecha de autorización. Y si se pregunta por un CUFE inventado (por ejemplo, 96 ceros), responde `esValida=false`, `estadoDian=NO_ENCONTRADA`. Es decir: el servicio distingue de verdad una factura que emitió de una que no existe.

---

## 4. Evidencia de que funciona

Todo lo de esta sección se verificó el **27 de noviembre de 2026, 02:35–02:44 (hora Colombia)**, en esta estación (Ubuntu 24.04, OpenJDK 21.0.13, Maven 3.9.11). La evidencia completa, con las salidas exactas, está en `soap-billing-service/PRUEBAS.md`.

| Prueba | Cómo se comprobó | Resultado |
|---|---|---|
| Build | `mvn clean install` (offline, repo local ya poblado) | **BUILD SUCCESS** en 10.5 s; jar de 22.6 MB |
| Tests unitarios | `CufeCalculatorTest` (3 tests) | **3/3, 0 fallos**: CUFE de 96 caracteres, determinista, cambia si cambia la factura |
| Arranque | `java -jar target/soap-billing-service-1.0.0.jar` | Arranca en 5.5 s, Tomcat en puerto 8081 |
| WSDL | `curl http://localhost:8081/ws/facturas.wsdl` | **HTTP 200**; 146 líneas; expone las dos operaciones y el `FacturasPort` |
| Emitir factura | `curl POST http://localhost:8081/ws` con el envelope de §3 | **AUTORIZADA**, `codigoRespuesta 00`, CUFE de 96 caracteres |
| CUFE correcto | `sha384sum` a mano con la fórmula de fase_05, §3 | **Idéntico** al CUFE del servicio, carácter por carácter |
| Validar (CUFE real) | `ValidarFacturaElectronicaRequest` con el CUFE emitido | `esValida=true`, `estadoDian=AUTORIZADA` |
| Validar (CUFE falso) | El mismo request con 96 ceros | `esValida=false`, `estadoDian=NO_ENCONTRADA` |

El servicio **queda corriendo** en esta estación en el puerto 8081 para la demostración en vivo.

---

## 5. Limitaciones honestas

Un ingeniero dice también lo que falta. Esto es lo que falta, sin maquillar:

1. **Las facturas se guardan solo en memoria.** El registro (`FacturaStore`) es un mapa en memoria: si el servicio se reinicia, las facturas emitidas se pierden y `ValidarFactura` deja de reconocer los CUFE anteriores. El diseño no especificaba el motor de persistencia; si el profesor pide persistencia real, falta una base de datos.
2. **No hay integración con el KDS todavía.** El servicio es autónomo: nadie lo llama al despachar un pedido. El agente de facturación que haría esa conexión (`BillingAgent`, E7 del plan del equipo) no existe. Hoy la factura se emite mandando el envelope a mano (curl o Postman).
3. **El CUFE es simulado.** Se calcula con SHA-384 según la fórmula del diseño, pero no hay conexión con la DIAN ni es un CUFE real de la DIAN. Es exactamente lo que pide la opción 2 ("simulado de la manera más real posible").
4. **No se probó en el portátil de Juan.** Todo se construyó y probó en esta estación, como se pidió. En el portátil, el puerto 8081 choca con `pedidos-service`, que ya lo usa: si ambos corren a la vez, uno de los dos no arranca. Para la demostración en el portátil habría que cambiar el puerto del servicio SOAP o parar `pedidos-service`.
5. **No se verificó con SoapUI ni Postman.** Las pruebas se hicieron con curl, con el mismo envelope del ejemplo de fase_05, §5. El envelope es el mismo que se usaría en Postman o SoapUI, pero esa verificación con la herramienta gráfica queda pendiente.
6. **El multiagente no existe.** Se repite porque es el punto que más se presta a confusión: la opción 1 no se hizo. El profesor la descartó para la pizzería en la guía del 18 de noviembre, y este proyecto es la opción 2.

---

## 6. Qué sigue

1. **Llevar el servicio al portátil** y resolver el choque del puerto 8081 con `pedidos-service` (cambiar el puerto del SOAP o parar pedidos durante la demo).
2. **Integrar con el KDS**: que al despachar una comanda se llame al servicio SOAP y se guarde el CUFE con el pedido (el `BillingAgent` del plan).
3. **Persistencia**: guardar las facturas en base de datos para que no se pierdan al reiniciar.
4. **Kafka y Keycloak**: existen en el proyecto (`security-service`: productor y visor de eventos Kafka, validación de tokens Keycloak, 63 tests), pero están sin conectar al backend del KDS y nunca se han verificado corriendo. Completarlos es el siguiente paso del primer corte, no de la opción 2.
5. **Solicitar la sustentación**: por correo al profesor, con asunto `PROYECTO FINAL ARQUITECTURA`, cualquier día de la semana 16, como indica el documento oficial. La fecha y la hora se conciertan por ese correo.

---

## 7. Guion de demostración (en vivo, ~5 minutos)

1. `curl http://localhost:8081/ws/facturas.wsdl` — mostrar el contrato publicado (HTTP 200).
2. `curl -X POST http://localhost:8081/ws` con el envelope de la factura SETP-990001 — mostrar la respuesta `AUTORIZADA` y el CUFE de 96 caracteres.
3. Recalcular el CUFE a mano (`sha384sum` con la fórmula) — mostrar que coincide con el del servicio.
4. `ValidarFacturaElectronicaRequest` con el CUFE real — `esValida=true`.
5. El mismo request con un CUFE inventado — `esValida=false`, `NO_ENCONTRADA`.
6. Mostrar el código: el XSD, el `CufeCalculator` y el `FacturaEndpoint`.

## 8. Preguntas probables del profesor y respuestas cortas

- **"¿Por qué SOAP y no REST?"** — Porque la opción 2 lo pide así: la facturación electrónica DIAN se integra por SOAP, con contrato formal WSDL/XSD. REST no tiene contrato estricto; SOAP sí, y eso es lo que se quería demostrar.
- **"¿El CUFE es real?"** — No: es simulado, con SHA-384 y la fórmula del diseño. No hay conexión con la DIAN. Es lo que pide la opción 2.
- **"¿Dónde se guardan las facturas?"** — Hoy solo en memoria; al reiniciar se pierden. Es una limitación reconocida (§5, punto 1) y el siguiente paso es una base de datos.
- **"¿Cómo se conecta con la pizzería?"** — Todavía no: el servicio es autónomo. La conexión al despachar un pedido es el trabajo que sigue (§6, punto 2).
- **"¿Y el multiagente?"** — No se hizo. Usted mismo dijo en la guía del 18 de noviembre que no tiene sentido para la pizzería, y elegimos la opción 2.
- **"¿Qué cambió del ejemplo de clase?"** — La estructura es la de la guía del 30 de octubre (Spring WS, XSD, `MessageDispatcherServlet`), pero el dominio cambió: de estudiantes a facturas DIAN, con el CUFE y la validación.
- **"¿Por qué el puerto 8081?"** — Es el puerto del ejemplo de la guía de clase. En el portátil choca con `pedidos-service`; para la demo allá se cambia o se para pedidos.

---

## Anexos

### A.1 Rutas

- Servicio (esta estación): `~/workspace/electiva-drive/soap-billing-service/` (`pom.xml`, `src/`, `PRUEBAS.md`, `README.md`, `wsdl-facturas.xml`, `target/soap-billing-service-1.0.0.jar`).
- Diseño del contrato: `~/workspace/electiva-drive/KDS-parte-final/docs/fase_05_servicio_soap_dian.md`.
- Documento oficial del profesor: `~/workspace/electiva-drive/Entregable_final_Abril.pdf`.
- Documento de conocimiento del primer corte: `~/workspace/electiva-drive/Documento_Conocimiento_Pizzeria_Jorge_Abril.md`.
- Repositorio del equipo: `https://github.com/camiloAndres11/KDS-ELECTIVA-2.git` (rama `parte-final`).

### A.2 Cómo levantar el servicio

```bash
# Requiere Java 21 y Maven 3.9+
mvn clean install
java -jar target/soap-billing-service-1.0.0.jar   # puerto 8081

# Verificar:
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8081/ws/facturas.wsdl
# -> 200
```

En una máquina con internet normal basta con `mvn clean install`. En esta estación el build en línea no funcionaba por el proxy de salida, así que el build verificado se hizo offline con el repositorio local ya poblado (detalle en `PRUEBAS.md`, §6; los scripts quedan en la carpeta del servicio por si hay que reconstruirlo).

### A.3 Fuentes

- Correo del profesor "Entregable final", 12 de noviembre de 2026, 09:07, con el PDF oficial de entregables (opción 1 y opción 2; entrega semana 16 por correo con asunto `PROYECTO FINAL ARQUITECTURA`).
- Guía de clase "SOAP GUIDE", 30 de octubre de 2026 (servicio SOAP en Spring Boot, ejemplo CRUD de estudiantes).
- Sesión de guía del miércoles 18 de noviembre de 2026, 10:00 (transcripción `261118_Transcripcion.md`): el multiagente no tiene sentido para la pizzería; alternativas: mejorar el primer 50% o presentar la SOAP con factura formato DIAN.
- Diseño del servicio: `docs/fase_05_servicio_soap_dian.md` (XSD, CUFE SHA-384, endpoints, ejemplo).
- Pruebas verificadas: `soap-billing-service/PRUEBAS.md` (27 de noviembre de 2026).

---

*Fin del documento.*
