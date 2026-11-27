package com.arquitectura.soap.service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/**
 * Calculo del CUFE (Codigo Unico de Facturacion Electronica).
 * Formula del diseno (fase_05, seccion 3):
 * CUFE = SHA-384(NumFac + FecFac + ValFac + CodImp1 + ValImp1 + ValTot
 *        + NitEmisor + DocAdq + ClaveTecnica)
 * donde CodImp1 = "01" (codigo del IVA) y ValImp1 = valor del IVA.
 * El resultado es un hash hexadecimal de 96 caracteres.
 */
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
                if (hex.length() == 1) {
                    hexString.append('0');
                }
                hexString.append(hex);
            }
            return hexString.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException("Error calculando algoritmo SHA-384", e);
        }
    }
}
