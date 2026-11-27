package com.arquitectura.soap.config;

import org.springframework.boot.web.servlet.ServletRegistrationBean;
import org.springframework.context.ApplicationContext;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.io.ClassPathResource;
import org.springframework.oxm.jaxb.Jaxb2Marshaller;
import org.springframework.ws.config.annotation.EnableWs;
import org.springframework.ws.transport.http.MessageDispatcherServlet;
import org.springframework.ws.wsdl.wsdl11.DefaultWsdl11Definition;
import org.springframework.xml.xsd.SimpleXsdSchema;
import org.springframework.xml.xsd.XsdSchema;

/**
 * Configuracion del servicio SOAP, siguiendo la estructura de la guia de
 * clase del 30-oct (Arquitectura SOAP), adaptada al contrato DIAN:
 * WSDL bean "facturas" -&gt; http://localhost:8081/ws/facturas.wsdl
 */
@EnableWs
@Configuration
public class WebServiceConfig {

    public static final String NAMESPACE_URI = "http://dian.gov.co/facturacion/v1";

    @Bean
    public ServletRegistrationBean<MessageDispatcherServlet> messageDispatcherServlet(
            ApplicationContext context) {
        MessageDispatcherServlet servlet = new MessageDispatcherServlet();
        servlet.setApplicationContext(context);
        servlet.setTransformWsdlLocations(true);
        return new ServletRegistrationBean<>(servlet, "/ws/*");
    }

    @Bean(name = "facturas")
    public DefaultWsdl11Definition defaultWsdl11Definition(XsdSchema facturasSchema) {
        DefaultWsdl11Definition wsdl = new DefaultWsdl11Definition();
        wsdl.setPortTypeName("FacturasPort");
        wsdl.setLocationUri("/ws");
        wsdl.setTargetNamespace(NAMESPACE_URI);
        wsdl.setSchema(facturasSchema);
        return wsdl;
    }

    @Bean
    public XsdSchema facturasSchema() {
        return new SimpleXsdSchema(new ClassPathResource("FacturaElectronica.xsd"));
    }

    /**
     * Marshaller/unmarshaller JAXB para las clases generadas desde el XSD
     * (paquete co.gov.dian.facturacion.v1, derivado del namespace).
     */
    @Bean
    public Jaxb2Marshaller marshaller() {
        Jaxb2Marshaller marshaller = new Jaxb2Marshaller();
        marshaller.setContextPath("co.gov.dian.facturacion.v1");
        return marshaller;
    }
}
