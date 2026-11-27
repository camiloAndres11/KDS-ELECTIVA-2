// Front de emision de facturas DIAN (simulada) para Electiva II.
// Servidor tiny en Node sin dependencias: sirve la pagina y hace de
// puente hacia el servicio SOAP (http://localhost:8081/ws), asi el
// navegador nunca habla directo con el SOAP y no hay problema de CORS.
// Uso: node server.js  (escucha en http://localhost:8082)
const http = require('http');
const fs = require('fs');
const path = require('path');

const SOAP_URL = 'http://localhost:8081/ws';
const PORT = 8082;

function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&apos;');
}

function soapPost(xml) {
  return new Promise((resolve, reject) => {
    const req = http.request(
      SOAP_URL,
      { method: 'POST', headers: { 'Content-Type': 'text/xml; charset=utf-8', 'Content-Length': Buffer.byteLength(xml) } },
      (res) => { let d = ''; res.on('data', (c) => (d += c)); res.on('end', () => resolve(d)); }
    );
    req.on('error', reject);
    req.write(xml);
    req.end();
  });
}

function tag(xml, name) {
  const m = xml.match(new RegExp('<(?:[A-Za-z0-9]+:)?' + name + '>([^<]*)</(?:[A-Za-z0-9]+:)?' + name + '>'));
  return m ? m[1] : '';
}

function emitirEnvelope(f) {
  const lineas = (f.lineas || []).map((l) => `
            <v1:lineas>
               <v1:codigoProducto>${esc(l.codigoProducto)}</v1:codigoProducto>
               <v1:descripcion>${esc(l.descripcion)}</v1:descripcion>
               <v1:cantidad>${esc(l.cantidad)}</v1:cantidad>
               <v1:precioUnitario>${esc(l.precioUnitario)}</v1:precioUnitario>
               <v1:subtotal>${esc(l.subtotal)}</v1:subtotal>
            </v1:lineas>`).join('');
  return `<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:v1="http://dian.gov.co/facturacion/v1">
   <soapenv:Header/>
   <soapenv:Body>
      <v1:EmitirFacturaElectronicaRequest>
         <v1:numeroFactura>${esc(f.numeroFactura)}</v1:numeroFactura>
         <v1:fechaEmision>${esc(f.fechaEmision)}</v1:fechaEmision>
         <v1:emisor>
            <v1:nit>${esc(f.emisor.nit)}</v1:nit>
            <v1:razonSocial>${esc(f.emisor.razonSocial)}</v1:razonSocial>
            <v1:codigoMunicipio>${esc(f.emisor.codigoMunicipio)}</v1:codigoMunicipio>
            <v1:regimen>${esc(f.emisor.regimen)}</v1:regimen>
         </v1:emisor>
         <v1:adquiriente>
            <v1:numeroIdentificacion>${esc(f.adquiriente.numeroIdentificacion)}</v1:numeroIdentificacion>
            <v1:tipoIdentificacion>${esc(f.adquiriente.tipoIdentificacion)}</v1:tipoIdentificacion>
            <v1:nombreCompleto>${esc(f.adquiriente.nombreCompleto)}</v1:nombreCompleto>
            <v1:email>${esc(f.adquiriente.email)}</v1:email>
         </v1:adquiriente>${lineas}
         <v1:subtotal>${esc(f.subtotal)}</v1:subtotal>
         <v1:iva>${esc(f.iva)}</v1:iva>
         <v1:impoconsumo>${esc(f.impoconsumo)}</v1:impoconsumo>
         <v1:total>${esc(f.total)}</v1:total>
         <v1:claveTecnica>${esc(f.claveTecnica)}</v1:claveTecnica>
      </v1:EmitirFacturaElectronicaRequest>
   </soapenv:Body>
</soapenv:Envelope>`;
}

function validarEnvelope(cufe) {
  return `<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:v1="http://dian.gov.co/facturacion/v1">
   <soapenv:Header/>
   <soapenv:Body>
      <v1:ValidarFacturaElectronicaRequest>
         <v1:cufe>${esc(cufe)}</v1:cufe>
      </v1:ValidarFacturaElectronicaRequest>
   </soapenv:Body>
</soapenv:Envelope>`;
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let d = '';
    req.on('data', (c) => (d += c));
    req.on('end', () => resolve(d));
    req.on('error', reject);
  });
}

function sendJson(res, obj, status) {
  const body = JSON.stringify(obj);
  res.writeHead(status || 200, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(body);
}

const server = http.createServer(async (req, res) => {
  try {
    if (req.method === 'GET' && (req.url === '/' || req.url === '/index.html')) {
      const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf-8');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
      return;
    }
    if (req.method === 'POST' && req.url === '/api/emitir') {
      const f = JSON.parse(await readBody(req));
      const xml = await soapPost(emitirEnvelope(f));
      if (xml.includes('Fault')) return sendJson(res, { error: 'El servicio SOAP devolvio un error', detalle: xml.slice(0, 500) }, 502);
      return sendJson(res, {
        codigoRespuesta: tag(xml, 'codigoRespuesta'),
        estado: tag(xml, 'estado'),
        cufe: tag(xml, 'cufe'),
        numeroFactura: tag(xml, 'numeroFactura'),
        fechaValidacion: tag(xml, 'fechaValidacion'),
        mensaje: tag(xml, 'mensaje'),
        firmaDigitalSimulada: tag(xml, 'firmaDigitalSimulada'),
      });
    }
    if (req.method === 'POST' && req.url === '/api/validar') {
      const body = JSON.parse(await readBody(req));
      const xml = await soapPost(validarEnvelope(body.cufe || ''));
      if (xml.includes('Fault')) return sendJson(res, { error: 'El servicio SOAP devolvio un error', detalle: xml.slice(0, 500) }, 502);
      return sendJson(res, {
        esValida: tag(xml, 'esValida') === 'true',
        estadoDian: tag(xml, 'estadoDian'),
        fechaAutorizacion: tag(xml, 'fechaAutorizacion'),
      });
    }
    res.writeHead(404, { 'Content-Type': 'text/plain' });
    res.end('No encontrado');
  } catch (e) {
    sendJson(res, { error: 'No se pudo hablar con el servicio SOAP. ¿Esta corriendo en el puerto 8081?', detalle: String(e && e.message || e) }, 502);
  }
});

server.listen(PORT, '0.0.0.0', () => {
  console.log('Front de facturacion en http://localhost:' + PORT + '  (puente SOAP -> ' + SOAP_URL + ')');
});
