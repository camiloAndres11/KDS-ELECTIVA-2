# Fase 05 — Servicio Web SOAP de Facturación Electrónica DIAN

**Requisito Oficial:** *Opción 2: Implementación de SOAP dentro del contexto de la facturación electrónica con emisión de factura en formato DIAN o simulado de la manera más real posible.*

---

## 1. Fundamentos de Facturación Electrónica DIAN

En Colombia, la Dirección de Impuestos y Aduanas Nacionales (**DIAN**) establece que la factura electrónica de venta debe expedirse bajo el estándar **XML UBL 2.1** (*Universal Business Language*), validada previamente por un servicio web de integración que verifica:
1. **Identificación de partes:** Datos del emisor (Pizzería / NIT) y adquiriente (Cliente / Cédula).
2. **Líneas de detalle:** Descripción de productos, cantidad, precio unitario, descuentos y subtotal.
3. **Esquema impositivo:** Discriminación de IVA (19%) o Impuesto Nacional al Consumo (8% aplicable a restaurantes y pizzerías).
4. **CUFE (Código Único de Facturación Electrónica):** Hash criptográfico que garantiza la autenticidad e integridad inalterable del comprobante fiscal.
5. **Protocolo SOAP:** Mensajería XML estricta definida por contrato WSDL/XSD.

```mermaid
sequenceDiagram
    autonumber
    actor Cliente as Sistema KDS / Agente Facturación
    participant WS as Spring WS SOAP (:8081)
    participant Calc as CufeCalculator (SHA-384)
    participant DB as Registro de Facturas

    Cliente->>WS: POST /ws (EmitirFacturaElectronicaRequest)
    Note over Cliente,WS: Envelope XML con Emisor, Cliente, Items e Impuestos
    WS->>WS: Validar contra FacturaElectronica.xsd
    WS->>Calc: Calcular CUFE (Hash SHA-384)
    Calc-->>WS: Retorna CUFE (String 96 car.)
    WS->>DB: Guardar Comprobante Fiscal Autorizado
    WS-->>Cliente: EmitirFacturaElectronicaResponse
    Note over WS,Cliente: Status: ACEPTADA, CUFE, FechaValidacion, QRCode
```

---

## 2. Contrato de Datos: `FacturaElectronica.xsd`

Ubicado en `soap-billing-service/src/main/resources/FacturaElectronica.xsd`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
           xmlns:tns="http://dian.gov.co/facturacion/v1"
           targetNamespace="http://dian.gov.co/facturacion/v1"
           elementFormDefault="qualified">

    <!-- Entidad Emisor -->
    <xs:complexType name="EmisorType">
        <xs:sequence>
            <xs:element name="nit" type="xs:string"/>
            <xs:element name="razonSocial" type="xs:string"/>
            <xs:element name="codigoMunicipio" type="xs:string"/>
            <xs:element name="regimen" type="xs:string"/>
        </xs:sequence>
    </xs:complexType>

    <!-- Entidad Adquiriente -->
    <xs:complexType name="AdquirienteType">
        <xs:sequence>
            <xs:element name="numeroIdentificacion" type="xs:string"/>
            <xs:element name="tipoIdentificacion" type="xs:string"/>
            <xs:element name="nombreCompleto" type="xs:string"/>
            <xs:element name="email" type="xs:string"/>
        </xs:sequence>
    </xs:complexType>

    <!-- Línea de detalle de producto -->
    <xs:complexType name="LineaFacturaType">
        <xs:sequence>
            <xs:element name="codigoProducto" type="xs:string"/>
            <xs:element name="descripcion" type="xs:string"/>
            <xs:element name="cantidad" type="xs:int"/>
            <xs:element name="precioUnitario" type="xs:decimal"/>
            <xs:element name="subtotal" type="xs:decimal"/>
        </xs:sequence>
    </xs:complexType>

    <!-- Petición: Emitir Factura -->
    <xs:element name="EmitirFacturaElectronicaRequest">
        <xs:complexType>
            <xs:sequence>
                <xs:element name="numeroFactura" type="xs:string"/>
                <xs:element name="fechaEmision" type="xs:dateTime"/>
                <xs:element name="emisor" type="tns:EmisorType"/>
                <xs:element name="adquiriente" type="tns:AdquirienteType"/>
                <xs:element name="lineas" type="tns:LineaFacturaType" maxOccurs="unbounded"/>
                <xs:element name="subtotal" type="xs:decimal"/>
                <xs:element name="iva" type="xs:decimal"/>
                <xs:element name="impoconsumo" type="xs:decimal"/>
                <xs:element name="total" type="xs:decimal"/>
                <xs:element name="claveTecnica" type="xs:string"/>
            </xs:sequence>
        </xs:complexType>
    </xs:element>

    <!-- Respuesta: Emitir Factura -->
    <xs:element name="EmitirFacturaElectronicaResponse">
        <xs:complexType>
            <xs:sequence>
                <xs:element name="codigoRespuesta" type="xs:string"/>
                <xs:element name="estado" type="xs:string"/>
                <xs:element name="cufe" type="xs:string"/>
                <xs:element name="numeroFactura" type="xs:string"/>
                <xs:element name="fechaValidacion" type="xs:dateTime"/>
                <xs:element name="mensaje" type="xs:string"/>
                <xs:element name="firmaDigitalSimulada" type="xs:string"/>
            </xs:sequence>
        </xs:complexType>
    </xs:element>

    <!-- Petición: Validar Factura existente -->
    <xs:element name="ValidarFacturaElectronicaRequest">
        <xs:complexType>
            <xs:sequence>
                <xs:element name="cufe" type="xs:string"/>
            </xs:sequence>
        </xs:complexType>
    </xs:element>

    <!-- Respuesta: Validar Factura -->
    <xs:element name="ValidarFacturaElectronicaResponse">
        <xs:complexType>
            <xs:sequence>
                <xs:element name="esValida" type="xs:boolean"/>
                <xs:element name="estadoDian" type="xs:string"/>
                <xs:element name="fechaAutorizacion" type="xs:dateTime"/>
            </xs:sequence>
        </xs:complexType>
    </xs:element>

</xs:schema>
```

---

## 3. Algoritmo de Cálculo del CUFE (Java)

El **CUFE** es generado mediante la función hash criptográfica **SHA-384** concatenando los campos clave de la factura con la clave técnica proporcionada por la DIAN:

$$\text{CUFE} = \text{SHA-384}(\text{NumFac} + \text{FecFac} + \text{ValFac} + \text{CodImp1} + \text{ValImp1} + \text{ValTot} + \text{NitEmisor} + \text{DocAdq} + \text{ClaveTecnica})$$

```java
package com.arquitectura.soap.service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

public class CufeCalculator {

    public static String generarCufe(
            String numFac, String fecFac, String valFac, 
            String valIva, String valTot, String nitEmisor, 
            String docAdq, String claveTecnica) {
        
        String cadenaBase = String.format("%s%s%s01%s%s%s%s%s",
                numFac, fecFac, valFac, valIva, valTot, nitEmisor, docAdq, claveTecnica);

        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-384");
            byte[] hash = digest.digest(cadenaBase.getBytes(StandardCharsets.UTF_8));
            StringBuilder hexString = new StringBuilder();
            for (byte b : hash) {
                String hex = Integer.toHexString(0xff & b);
                if (hex.length() == 1) hexString.append('0');
                hexString.append(hex);
            }
            return hexString.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException("Error calculando algoritmo SHA-384", e);
        }
    }
}
```

---

## 4. Endpoint SOAP con Spring Web Services

```java
package com.arquitectura.soap.endpoint;

import com.arquitectura.soap.service.CufeCalculator;
import co.gov.dian.facturacion.v1.*;
import org.springframework.ws.server.endpoint.annotation.Endpoint;
import org.springframework.ws.server.endpoint.annotation.PayloadRoot;
import org.springframework.ws.server.endpoint.annotation.RequestPayload;
import org.springframework.ws.server.endpoint.annotation.ResponsePayload;

import javax.xml.datatype.DatatypeFactory;
import java.util.Date;
import java.util.GregorianCalendar;

@Endpoint
public class FacturaEndpoint {

    private static final String NAMESPACE_URI = "http://dian.gov.co/facturacion/v1";

    @PayloadRoot(namespace = NAMESPACE_URI, localPart = "EmitirFacturaElectronicaRequest")
    @ResponsePayload
    public EmitirFacturaElectronicaResponse emitirFactura(@RequestPayload EmitirFacturaElectronicaRequest request) throws Exception {
        EmitirFacturaElectronicaResponse response = new EmitirFacturaElectronicaResponse();

        // 1. Calcular CUFE
        String cufe = CufeCalculator.generarCufe(
                request.getNumeroFactura(),
                request.getFechaEmision().toString(),
                request.getSubtotal().toString(),
                request.getIva().toString(),
                request.getTotal().toString(),
                request.getEmisor().getNit(),
                request.getAdquiriente().getNumeroIdentificacion(),
                request.getClaveTecnica()
        );

        // 2. Poblar respuesta oficial DIAN
        response.setCodigoRespuesta("00");
        response.setEstado("AUTORIZADA");
        response.setNumeroFactura(request.getNumeroFactura());
        response.setCufe(cufe);
        response.setMensaje("Factura procesada y validada exitosamente ante DIAN.");
        response.setFirmaDigitalSimulada("RSA-SHA256-DIGEST-" + Long.toHexString(System.currentTimeMillis()));

        GregorianCalendar cal = new GregorianCalendar();
        cal.setTime(new Date());
        response.setFechaValidacion(DatatypeFactory.newInstance().newXMLGregorianCalendar(cal));

        return response;
    }
}
```

---

## 5. Ejemplo de Petición SOAP (SoapUI / Postman)

**URL:** `POST http://localhost:8081/ws`  
**Header:** `Content-Type: text/xml; charset=utf-8`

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
