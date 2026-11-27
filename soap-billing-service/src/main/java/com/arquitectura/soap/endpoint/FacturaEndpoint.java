package com.arquitectura.soap.endpoint;

import java.time.Instant;
import java.util.Date;
import java.util.GregorianCalendar;

import javax.xml.datatype.DatatypeConfigurationException;
import javax.xml.datatype.DatatypeFactory;
import javax.xml.datatype.XMLGregorianCalendar;

import org.springframework.ws.server.endpoint.annotation.Endpoint;
import org.springframework.ws.server.endpoint.annotation.PayloadRoot;
import org.springframework.ws.server.endpoint.annotation.RequestPayload;
import org.springframework.ws.server.endpoint.annotation.ResponsePayload;

import co.gov.dian.facturacion.v1.EmitirFacturaElectronicaRequest;
import co.gov.dian.facturacion.v1.EmitirFacturaElectronicaResponse;
import co.gov.dian.facturacion.v1.ValidarFacturaElectronicaRequest;
import co.gov.dian.facturacion.v1.ValidarFacturaElectronicaResponse;
import com.arquitectura.soap.config.WebServiceConfig;
import com.arquitectura.soap.service.CufeCalculator;
import com.arquitectura.soap.service.FacturaStore;

/**
 * Endpoint SOAP de facturacion electronica DIAN (simulada).
 * Operaciones del contrato FacturaElectronica.xsd:
 * - EmitirFacturaElectronica: calcula el CUFE (SHA-384), responde AUTORIZADA
 *   y registra la factura en memoria.
 * - ValidarFacturaElectronica: comprueba si el CUFE fue emitido por este
 *   servicio.
 */
@Endpoint
public class FacturaEndpoint {

    private static final String NAMESPACE_URI = WebServiceConfig.NAMESPACE_URI;

    private final FacturaStore facturaStore;

    public FacturaEndpoint(FacturaStore facturaStore) {
        this.facturaStore = facturaStore;
    }

    @PayloadRoot(namespace = NAMESPACE_URI, localPart = "EmitirFacturaElectronicaRequest")
    @ResponsePayload
    public EmitirFacturaElectronicaResponse emitirFactura(
            @RequestPayload EmitirFacturaElectronicaRequest request) throws Exception {

        // 1. Calcular CUFE (formula de fase_05, seccion 3)
        String cufe = CufeCalculator.generarCufe(
                request.getNumeroFactura(),
                request.getFechaEmision().toString(),
                request.getSubtotal().toString(),
                request.getIva().toString(),
                request.getTotal().toString(),
                request.getEmisor().getNit(),
                request.getAdquiriente().getNumeroIdentificacion(),
                request.getClaveTecnica());

        Instant ahora = Instant.now();

        // 2. Registrar la factura emitida (simula el guardado en BD)
        facturaStore.guardar(new FacturaStore.FacturaEmitida(
                request.getNumeroFactura(), cufe, ahora));

        // 3. Poblar respuesta
        EmitirFacturaElectronicaResponse response = new EmitirFacturaElectronicaResponse();
        response.setCodigoRespuesta("00");
        response.setEstado("AUTORIZADA");
        response.setNumeroFactura(request.getNumeroFactura());
        response.setCufe(cufe);
        response.setFechaValidacion(toXmlGregorianCalendar(ahora));
        response.setMensaje("Factura procesada y validada exitosamente ante DIAN.");
        response.setFirmaDigitalSimulada("RSA-SHA256-DIGEST-" + Long.toHexString(System.currentTimeMillis()));
        return response;
    }

    @PayloadRoot(namespace = NAMESPACE_URI, localPart = "ValidarFacturaElectronicaRequest")
    @ResponsePayload
    public ValidarFacturaElectronicaResponse validarFactura(
            @RequestPayload ValidarFacturaElectronicaRequest request) throws Exception {

        ValidarFacturaElectronicaResponse response = new ValidarFacturaElectronicaResponse();

        var factura = facturaStore.buscarPorCufe(request.getCufe());
        if (factura.isPresent()) {
            response.setEsValida(true);
            response.setEstadoDian("AUTORIZADA");
            response.setFechaAutorizacion(toXmlGregorianCalendar(factura.get().fechaValidacion()));
        } else {
            response.setEsValida(false);
            response.setEstadoDian("NO_ENCONTRADA");
            response.setFechaAutorizacion(toXmlGregorianCalendar(Instant.now()));
        }
        return response;
    }

    private static XMLGregorianCalendar toXmlGregorianCalendar(Instant instant)
            throws DatatypeConfigurationException {
        GregorianCalendar cal = new GregorianCalendar();
        cal.setTime(Date.from(instant));
        return DatatypeFactory.newInstance().newXMLGregorianCalendar(cal);
    }
}
