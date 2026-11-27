# Pruebas — soap-billing-service (Electiva II, opción 2: SOAP / DIAN simulada)

Fecha de las pruebas: **vie 2026-11-27, ~07:35–07:44 UTC** (02:35–02:44 hora Colombia).
Entorno: esta VM (Ubuntu 24.04, OpenJDK 21.0.13, Maven 3.9.11 en `~/workspace/tools/apache-maven-3.9.11`).
El servicio **queda corriendo** en esta VM en el puerto 8081 (PID 16104 al momento de escribir esto).

## 1. Build

```bash
MAVEN_OPTS="-Xmx512m -Djava.net.preferIPv6Addresses=true -Duser.home=/home/hatch" \
  ~/workspace/tools/apache-maven-3.9.11/bin/mvn -o clean install
```

Resultado: **BUILD SUCCESS** (10.503 s).

- `Tests run: 3, Failures: 0, Errors: 0, Skipped: 0` — `CufeCalculatorTest`
  (CUFE de 96 caracteres hex, determinista, cambia si cambia la factura).
- Artefacto: `target/soap-billing-service-1.0.0.jar` (22.6 MB, Spring Boot repackaged).
- Arranque: `Started SoapBillingServiceApplication in 5.548 seconds`, Tomcat en puerto 8081.

## 2. WSDL

URL: **http://localhost:8081/ws/facturas.wsdl** — HTTP 200.
Copia guardada en `wsdl-facturas.xml` (146 líneas) en esta misma carpeta.

Fragmento (inicio):

```xml
<?xml version="1.0" encoding="UTF-8" standalone="no"?><wsdl:definitions xmlns:wsdl="http://schemas.xmlsoap.org/wsdl/" xmlns:sch="http://dian.gov.co/facturacion/v1" xmlns:soap="http://schemas.xmlsoap.org/wsdl/soap/" xmlns:tns="http://dian.gov.co/facturacion/v1" targetNamespace="http://dian.gov.co/facturacion/v1">
  <wsdl:types>
    <xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" elementFormDefault="qualified" targetNamespace="http://dian.gov.co/facturacion/v1">
    <!-- Entidad Emisor -->
    <xs:complexType name="EmisorType"> ... </xs:complexType>
    <!-- Entidad Adquiriente -->
    <xs:complexType name="AdquirienteType"> ... </xs:complexType>
    <!-- Linea de detalle de producto -->
    <xs:complexType name="LineaFacturaType"> ... </xs:complexType>
    <!-- Peticion: Emitir Factura -->
    <xs:element name="EmitirFacturaElectronicaRequest"> ... </xs:element>
    ...
```

El WSDL expone las dos operaciones del contrato (`EmitirFacturaElectronica`,
`ValidarFacturaElectronica`) y el `FacturasPort` con `targetNamespace`
`http://dian.gov.co/facturacion/v1`.

## 3. Emitir factura (ejemplo exacto de fase_05, sección 5)

Petición:

```bash
curl -X POST -H "Content-Type: text/xml; charset=utf-8" \
  --data @/tmp/emitir.xml http://localhost:8081/ws
```

Cuerpo enviado (`/tmp/emitir.xml`, copiado tal cual de
`docs/fase_05_servicio_soap_dian.md`, sección 5):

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

Respuesta completa (HTTP 200):

```xml
<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/"><SOAP-ENV:Header/><SOAP-ENV:Body><ns2:EmitirFacturaElectronicaResponse xmlns:ns2="http://dian.gov.co/facturacion/v1"><ns2:codigoRespuesta>00</ns2:codigoRespuesta><ns2:estado>AUTORIZADA</ns2:estado><ns2:cufe>9fecc9cdffb19b095fb4701af05c5d6a42681e3cc9def25663343bb8b6443a89a223d02b3e04b88725f93c6ab2fbf3b2</ns2:cufe><ns2:numeroFactura>SETP-990001</ns2:numeroFactura><ns2:fechaValidacion>2026-11-27T07:42:56.477Z</ns2:fechaValidacion><ns2:mensaje>Factura procesada y validada exitosamente ante DIAN.</ns2:mensaje><ns2:firmaDigitalSimulada>RSA-SHA256-DIGEST-1a21bf515de</ns2:firmaDigitalSimulada></ns2:EmitirFacturaElectronicaResponse></SOAP-ENV:Body></SOAP-ENV:Envelope>
```

- `estado` = **AUTORIZADA**, `codigoRespuesta` = `00`.
- CUFE = `9fecc9cdffb19b095fb4701af05c5d6a42681e3cc9def25663343bb8b6443a89a223d02b3e04b88725f93c6ab2fbf3b2` (**96 caracteres** hexadecimales).

Verificación independiente del CUFE (fórmula de fase_05, §3:
`SHA-384(NumFac + FecFac + ValFac + "01" + ValIva + ValTot + NitEmisor + DocAdq + ClaveTecnica)`):

```bash
printf '%s' 'SETP-9900012026-11-23T18:00:0090000.000117100.00114300.00900123456-11049654321fc8eac422eba16e22ffd8c6f94b3f40a6e38162c' | sha384sum
# 9fecc9cdffb19b095fb4701af05c5d6a42681e3cc9def25663343bb8b6443a89a223d02b3e04b88725f93c6ab2fbf3b2  -
```

El CUFE del servicio es **idéntico** al calculado a mano con `sha384sum`. ✔

## 4. Validar factura

### 4.1 Con el CUFE real emitido arriba

Petición: `ValidarFacturaElectronicaRequest` con el CUFE
`9fecc9cdffb19b095fb4701af05c5d6a42681e3cc9def25663343bb8b6443a89a223d02b3e04b88725f93c6ab2fbf3b2`.

Respuesta completa (HTTP 200):

```xml
<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/"><SOAP-ENV:Header/><SOAP-ENV:Body><ns2:ValidarFacturaElectronicaResponse xmlns:ns2="http://dian.gov.co/facturacion/v1"><ns2:esValida>true</ns2:esValida><ns2:estadoDian>AUTORIZADA</ns2:estadoDian><ns2:fechaAutorizacion>2026-11-27T07:42:56.477Z</ns2:fechaAutorizacion></ns2:ValidarFacturaElectronicaResponse></SOAP-ENV:Body></SOAP-ENV:Envelope>
```

`esValida=true`, `estadoDian=AUTORIZADA`, y la fecha de autorización coincide
con la fecha de validación de la emisión. ✔

### 4.2 Con un CUFE inventado (96 ceros)

Respuesta completa (HTTP 200):

```xml
<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/"><SOAP-ENV:Header/><SOAP-ENV:Body><ns2:ValidarFacturaElectronicaResponse xmlns:ns2="http://dian.gov.co/facturacion/v1"><ns2:esValida>false</ns2:esValida><ns2:estadoDian>NO_ENCONTRADA</ns2:estadoDian><ns2:fechaAutorizacion>2026-11-27T07:43:00.991Z</ns2:fechaAutorizacion></ns2:ValidarFacturaElectronicaResponse></SOAP-ENV:Body></SOAP-ENV:Envelope>
```

`esValida=false`, `estadoDian=NO_ENCONTRADA`. ✔

## 5. Qué NO se probó / limitaciones conocidas

- **No se probó en el portátil de Juan** (la tarea pedía trabajar solo en esta VM).
  El puerto 8081 choca con el servicio `pedidos-service` del portátil si ambos
  corren a la vez; en esta VM no hay conflicto.
- **Las facturas se guardan solo en memoria** (`FacturaStore`, `ConcurrentHashMap`).
  Al reiniciar el servicio se pierde el registro y `ValidarFactura` deja de
  reconocer los CUFE emitidos antes del reinicio. Es lo que dice el diseño
  (fase_05 lo marca como "Registro de Facturas" sin especificar motor); si
  Abril pide persistencia, falta una base de datos.
- **No hay integración con el KDS** (el `BillingAgent` del plan, E7, no existe):
  el servicio es autónomo; nadie lo llama al despachar un pedido todavía.
- **El CUFE es simulado** (SHA-384 con la fórmula del diseño), no es un CUFE
  real de la DIAN ni hay conexión con la DIAN, tal como pide la opción 2
  ("simulado de la manera más real posible").
- **No se verificó con SoapUI/Postman**, solo con curl (mismo envelope del
  ejemplo de fase_05, §5).

## 6. Lo que NO funcionó en el camino (y cómo se resolvió)

El build `mvn clean install` en línea falló 5 veces con el mismo error
(`Unsupported or unrecognized SSL message` al descargar de Maven Central).
Causa raíz, verificada con pruebas de socket:

1. El proxy de salida de la VM (`hatch-egress-proxy:3128`) solo acepta
   conexiones por **IPv6**; por IPv4 responde con un mensaje de política y
   Maven/Java resuelven el host a IPv4 por defecto. Se arregla con
   `-Djava.net.preferIPv6Addresses=true`.
2. **Java usa `user.home=/root` aunque `HOME=/home/hatch`**: Maven leía
   `/root/.m2/settings.xml` (vacío, sin proxy) y usaba `/root/.m2/repository`
   (vacío), mientras los archivos se escribían en `/home/hatch/.m2/`. Por eso
   Maven "ignoraba" el proxy. Se arregla con `-Duser.home=/home/hatch`.
3. Aun con el proxy aplicado, una descarga se quedó colgada en el handshake
   TLS (el token del proxy rota), así que el build se hizo **offline**:
   `fetch-deps.py` descargó ~600 MB de dependencias con curl (que sí
   atraviesa el proxy) a `/home/hatch/.m2/repository`, y `build-loop.sh`
   reintentó el build tapando los artefactos que faltaban uno por uno
   (padres de BOMs, `jaxb-xjc`/`jaxb-jxc`, surefire, JUnit 5/6).
   Los scripts quedan en esta carpeta por si hay que reconstruir el repo local.

Para reconstruir desde cero en otra máquina con internet normal basta con:

```bash
mvn clean install   # con Java 21 y Maven 3.9+; el pom no necesita nada raro
java -jar target/soap-billing-service-1.0.0.jar   # puerto 8081
```

## 7. Cómo parar / arrancar el servicio (esta VM)

```bash
# Parar:
pkill -f "soap-billing-service-1.0.0.jar"
# Arrancar de nuevo:
cd ~/workspace/electiva-drive/soap-billing-service
nohup java -Xmx384m -Xms128m -jar target/soap-billing-service-1.0.0.jar > app.log 2>&1 &
# Verificar:
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8081/ws/facturas.wsdl
```
