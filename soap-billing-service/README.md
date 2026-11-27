# soap-billing-service — Facturación Electrónica DIAN (simulada)

Servicio web SOAP en Spring Boot 4 + Java 21. Proyecto final de Electiva II,
**opción 2**: implementar SOAP en facturación electrónica, factura con formato
DIAN (simulada, no real). Contrato tomado de
`../KDS-parte-final/docs/fase_05_servicio_soap_dian.md`; estructura según la
guía de clase del 30-oct (`../Arquitectura_SOAP_texto.txt`).

## Qué hace

- `EmitirFacturaElectronica`: recibe una factura (emisor, adquiriente, líneas,
  subtotal, IVA, impoconsumo, total, clave técnica), calcula el CUFE con
  SHA-384 según la fórmula del diseño, responde `AUTORIZADA` y guarda la
  factura en memoria.
- `ValidarFacturaElectronica`: comprueba si un CUFE fue emitido por este
  servicio (`esValida=true/false`, `estadoDian=AUTORIZADA/NO_ENCONTRADA`).

## Contratos

- Namespace: `http://dian.gov.co/facturacion/v1`
- XSD: `src/main/resources/FacturaElectronica.xsd`
- WSDL (con el servicio arriba): http://localhost:8081/ws/facturas.wsdl

## Cómo correrlo

```bash
# Requiere Java 21 y Maven 3.9+
mvn clean install
java -jar target/soap-billing-service-1.0.0.jar   # puerto 8081
```

En esta VM el build en línea no funciona por el proxy de salida (ver
`PRUEBAS.md`, §6); el build verificado fue offline con el repo local ya
poblado en `/home/hatch/.m2/repository`:

```bash
MAVEN_OPTS="-Xmx512m -Djava.net.preferIPv6Addresses=true -Duser.home=/home/hatch" \
  ~/workspace/tools/apache-maven-3.9.11/bin/mvn -o clean install
```

## Probarlo (ejemplo de fase_05, §5)

```bash
# WSDL
curl http://localhost:8081/ws/facturas.wsdl

# Emitir factura (envelope en /tmp/emitir.xml; ver PRUEBAS.md §3)
curl -X POST -H "Content-Type: text/xml; charset=utf-8" \
  --data @/tmp/emitir.xml http://localhost:8081/ws
# -> estado AUTORIZADA, CUFE de 96 caracteres

# Validar con el CUFE devuelto
curl -X POST -H "Content-Type: text/xml; charset=utf-8" \
  --data @/tmp/validar.xml http://localhost:8081/ws
# -> esValida true, estadoDian AUTORIZADA
```

## Estructura

```
pom.xml                                  Spring Boot 4.0.0, Java 21
src/main/resources/
  FacturaElectronica.xsd                 contrato DIAN (de fase_05, §2)
  application.properties                 server.port=8081
src/main/java/com/arquitectura/soap/
  SoapBillingServiceApplication.java
  config/WebServiceConfig.java           MessageDispatcherServlet /ws/*, WSDL "facturas", Jaxb2Marshaller
  endpoint/FacturaEndpoint.java          @PayloadRoot Emitir + Validar
  service/CufeCalculator.java            CUFE = SHA-384 (fórmula fase_05, §3)
  service/FacturaStore.java              registro en memoria de facturas emitidas
src/test/java/.../CufeCalculatorTest.java 3 tests (96 chars, determinista, sensible al cambio)
fetch-deps.py / fetch-pom-chain.py / build-loop.sh
                                         herramientas del build offline en esta VM (ver PRUEBAS.md §6)
PRUEBAS.md                               evidencia completa del build y las pruebas
wsdl-facturas.xml                        copia del WSDL generado
```

## Limitaciones (ver PRUEBAS.md §5)

- Facturas solo en memoria (se pierden al reiniciar).
- Sin integración con el KDS (falta el agente que llame al despachar).
- CUFE simulado, sin conexión real con la DIAN.
