package com.arquitectura.soap.service;

import java.time.Instant;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.stereotype.Component;

/**
 * Registro en memoria de las facturas emitidas (simula la base de datos
 * del diagrama de fase_05). Sirve para que ValidarFactura pueda comprobar
 * si un CUFE corresponde a una factura autorizada por este servicio.
 */
@Component
public class FacturaStore {

    public record FacturaEmitida(String numeroFactura, String cufe, Instant fechaValidacion) {
    }

    private final Map<String, FacturaEmitida> porCufe = new ConcurrentHashMap<>();

    public void guardar(FacturaEmitida factura) {
        porCufe.put(factura.cufe(), factura);
    }

    public Optional<FacturaEmitida> buscarPorCufe(String cufe) {
        return Optional.ofNullable(porCufe.get(cufe));
    }
}
