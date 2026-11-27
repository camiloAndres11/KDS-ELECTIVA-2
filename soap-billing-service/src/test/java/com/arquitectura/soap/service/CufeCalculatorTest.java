package com.arquitectura.soap.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/**
 * Pruebas del CUFE con los valores del ejemplo de fase_05, seccion 5.
 * Cadena base: SETP-990001 + 2026-11-23T18:00:00 + 90000.00 + 01 + 17100.00
 * + 114300.00 + 900123456-1 + 1049654321 + fc8eac422eba16e22ffd8c6f94b3f40a6e38162c
 */
class CufeCalculatorTest {

    private static final String NUM_FAC = "SETP-990001";
    private static final String FEC_FAC = "2026-11-23T18:00:00";
    private static final String VAL_FAC = "90000.00";
    private static final String VAL_IVA = "17100.00";
    private static final String VAL_TOT = "114300.00";
    private static final String NIT = "900123456-1";
    private static final String DOC_ADQ = "1049654321";
    private static final String CLAVE = "fc8eac422eba16e22ffd8c6f94b3f40a6e38162c";

    @Test
    void cufeTiene96CaracteresHexadecimales() {
        String cufe = CufeCalculator.generarCufe(
                NUM_FAC, FEC_FAC, VAL_FAC, VAL_IVA, VAL_TOT, NIT, DOC_ADQ, CLAVE);
        assertEquals(96, cufe.length(), "SHA-384 en hex debe tener 96 caracteres");
        assertTrue(cufe.matches("[0-9a-f]{96}"), "El CUFE debe ser hexadecimal minusculo");
    }

    @Test
    void cufeEsDeterminista() {
        String primero = CufeCalculator.generarCufe(
                NUM_FAC, FEC_FAC, VAL_FAC, VAL_IVA, VAL_TOT, NIT, DOC_ADQ, CLAVE);
        String segundo = CufeCalculator.generarCufe(
                NUM_FAC, FEC_FAC, VAL_FAC, VAL_IVA, VAL_TOT, NIT, DOC_ADQ, CLAVE);
        assertEquals(primero, segundo, "Misma factura debe dar el mismo CUFE");
    }

    @Test
    void cufeCambiaSiCambiaLaFactura() {
        String original = CufeCalculator.generarCufe(
                NUM_FAC, FEC_FAC, VAL_FAC, VAL_IVA, VAL_TOT, NIT, DOC_ADQ, CLAVE);
        String otroTotal = CufeCalculator.generarCufe(
                NUM_FAC, FEC_FAC, VAL_FAC, VAL_IVA, "999999.00", NIT, DOC_ADQ, CLAVE);
        assertNotEquals(original, otroTotal, "Distinto total debe dar distinto CUFE");
    }
}
