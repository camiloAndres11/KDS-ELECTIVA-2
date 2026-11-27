# Verificación Kafka + Keycloak — KDS Electiva II

**Fecha:** 2026-11-27 (verificado en esta VM, sin Docker; portátil solo lectura)
**Alcance:** `security-service/` (Python/Flask) y su relación con el backend Node.
**Regla:** esto es trabajo extra — el proyecto final (opción 2, SOAP/DIAN) NO exige
Kafka ni Keycloak. Esto solo completa la arquitectura del primer corte.

## 1. Pruebas unitarias — 71/71 PASAN ✅

Venv creado en `security-service/.venv/` (ignorado por git, `security-service/.gitignore:2`).
Instalado con `pip install -r requirements-dev.txt` sin errores
(Flask 3.1.3, kafka-python 3.0.13, PyJWT 2.15.1, cryptography 50.0.2, pytest 9.2.0).

Comando: `.venv/bin/python -m pytest tests/ -v` → **71 passed en 0.85 s, 0 fallos.**

| Archivo | Pasadas |
|---|---:|
| `tests/test_config.py` | 17 |
| `tests/test_eventos.py` | 6 |
| `tests/test_kafka_producer.py` | 10 |
| `tests/test_keycloak_middleware.py` | 24 |
| `tests/test_keycloak_service.py` | 14 |
| **Total** | **71** |

Nota: el conteo anterior (63) estaba desactualizado; hoy son 71.
218 warnings, todos cosméticos: `DeprecationWarning` de kafka-python
(`importlib.resources.read_text`, librería vieja, no afecta nada).

## 2. Arranque de la app Flask sin Kafka ni Keycloak — ARRANCA ✅ (con un matiz)

Comando: `.venv/bin/python app.py` (puerto 5000 por defecto, sin `.env`,
Keycloak esperado en `localhost:8080`, realm `kds`, Kafka en `localhost:9092`).
La app levantó y sirvió. Detenida al final con `kill <PID>` (verificado:
sin respuesta en `:5000` y sin proceso `app.py`).

| Prueba | Resultado |
|---|---|
| `GET /` | 200, describe el servicio y sus endpoints |
| `GET /health` | 200 `{"estado":"ok"}` |
| `GET /api/v1/perfil` sin token | 401 `token_requerido` |
| `GET /api/v1/pedidos` sin token | 401 `token_requerido` |
| `GET /api/v1/perfil` con token inventado | 401 `token_mal_formado` |

**Degradación de Kafka — verificada, con matiz:** el productor reintenta la
conexión y registra `No se pudo conectar a Kafka: KafkaTimeoutError ...
(reintento en 30s)` sin tumbar la app. Pero la **primera petición protegida
tardó 5005.1 ms**: el primer `publicar_evento` espera el bootstrap de Kafka
(~5 s) antes de fallar. Las siguientes peticiones fueron rápidas (0.4–0.5 ms)
porque el productor ya quedó en modo reintento. O sea: no se cae, pero con
Kafka caído la primera petición paga ~5 s. Si eso molesta en la expo, se
arregla haciendo el primer envío en segundo plano o bajando el timeout.

**Keycloak caído con token presente — solo verificado en código, NO en vivo:**
`keycloak_middleware.py` devuelve 503 `KeycloakNoDisponibleError` cuando no
puede descargar las JWKS (no castiga al cliente por un token que puede ser
bueno). No se pudo probar en vivo porque no hay Keycloak en esta VM.

**NO verificado (falta Keycloak vivo):** el flujo con token real — pedir token
a Keycloak (`POST /realms/kds/protocol/openid-connect/token`, usuario
`cocina`/`cocina123` según `app.py`), usarlo en `/api/v1/perfil` (200 con
roles) y en `/api/v1/pedidos` (200 con rol de cocina, 403 con rol que no
corresponde). Las pruebas unitarias lo cubren con JWKS simuladas, pero el
flujo real nunca se ha corrido.

## 3. Portátil (una sola lectura) — Keycloak CORRE ✅, realm SIN verificar

`laptop_ssh.sh 'docker.exe ps'` respondió a la primera. Contenedores (8 días arriba):
`product-microservice` (8082), `compras-microservice` (8083), `discovery-service`
(8761), `mysql`, `mongo`, `pedidos-service` (8081), `kds-postgres` (5433) y
**`keycloak | Up 8 days | 0.0.0.0:8080->8080/tcp`**.

**Sin verificar:** si ese Keycloak tiene importado el realm `kds` con el
cliente `kds-api` y los usuarios (los JSON están en
`security-service/keycloak/kds-realm.json` y `kds-starpizza-realm.json`).
Ese Keycloak se levantó con la cadena Spring, no con el `docker-compose.yml`
del repo (que expone Keycloak en el **8081**). Hay que comprobarlo con un
`curl` al token endpoint del portátil antes de la expo.

## 4. La brecha de integración (lo importante)

`security-service/` es una isla que funciona sola:

- **El backend Node NUNCA lo llama.** `grep` en `backend/src/` no encuentra
  ninguna referencia a `security-service` ni al puerto 5000. No hay cliente
  Kafka en `backend/package.json`; el tiempo real es Socket.IO
  (`backend/src/realtime/socket.ts`).
- **El backend Node YA tiene su propia integración con Keycloak, aparte:**
  `backend/src/middlewares/auth.middleware.ts` (`oidcVerifier` por JWKS,
  `verifierFromEnv()`, `authenticate`, `requireRole`, roles
  `KITCHEN_OPERATOR`/`DISPATCHER`/`POS_SYSTEM`/`ADMIN`), aplicado en
  `backend/src/app.ts:26` (`app.use('/api/v1', authenticate(opts.auth))`) y
  en el handshake de Socket.IO. El frontend usa `keycloak-js`
  (`frontend/src/app/core/auth/keycloak.service.ts` + `guards.ts`).
  Ojo: **sin `AUTH_ISSUER` en el entorno, la API Node queda ABIERTA**
  (`authenticate` usa el principal `OPEN`, `anonymous` con todos los roles).
  Hay que verificar que el `.env` del backend tenga `AUTH_ISSUER` apuntando
  al Keycloak del portátil.
- **La API Flask duplica la del Node con datos falsos:** `GET /api/v1/pedidos`
  en `app.py` devuelve dos pedidos inventados (`#P-1001`, `#P-1002`); el
  comentario en el código lo admite ("Aquí viviría la consulta real al
  backend"). Solo `POST /api/v1/pedidos` publica un evento real a Kafka
  (topic `pedidos.eventos`).
- **Kafka solo tiene productor, no hay consumidor real:** `ver_eventos.py`
  y `kafka-ui` leen los topics (`seguridad.accesos`, `pedidos.eventos`),
  pero ningún servicio del KDS consume eventos para hacer algo (p. ej.,
  actualizar la cocina). Los topics `agentes.*` y `facturas.eventos` que
  menciona el plan maestro NO existen en `eventos.py` (solo hay 2 topics).

### Para conectarlos (concreto)

1. **Mínimo viable (observabilidad):** que el backend Node publique eventos
   a Kafka. Añadir `kafkajs` a `backend/package.json`, crear
   `backend/src/realtime/kafka-publisher.ts` (publicar en `pedidos.eventos`
   con el mismo formato JSON de `security-service/eventos.py`) y llamarlo
   desde `backend/src/services/order.service.ts` en cada cambio de estado
   (creado, despachado). Ver el resultado con `ver_eventos.py` o kafka-ui.
2. **Unificar la autenticación (recomendado):** no hace falta tocar código —
   ambos backends ya validan tokens por JWKS contra el mismo emisor. Solo
   alinear configuración: `KEYCLOAK_URL` + `KEYCLOAK_REALM=kds` +
   `KEYCLOAK_CLIENT_ID=kds-api` (Flask, `.env`) y `AUTH_ISSUER` +
   `AUTH_AUDIENCE` + `AUTH_CLIENT_ID` (Node, `backend/src/config/env.ts`),
   todos apuntando al **mismo** Keycloak (hoy: portátil `:8080`; el
   `docker-compose.yml` del repo usa `:8081` — elegir uno).
3. **Decidir qué es `security-service`:** o se queda como servicio aparte de
   seguridad/observabilidad (sus rutas `/api/v1/pedidos` son solo demo y
   deben decirlo en la expo), o se retiran sus rutas demo y queda solo el
   middleware + publicador de eventos. No presentar sus pedidos falsos como
   si fueran los reales.

## 5. Qué falta para que Kafka/Keycloak cuenten como "completos" en la expo

1. **Flujo real con Keycloak vivo:** realm `kds` importado + usuario de
   prueba, token real → 200 en `/api/v1/perfil` y `/api/v1/pedidos`,
   403 con rol incorrecto. (En el portátil; verificar también que su
   Keycloak tenga el realm.)
2. **Round-trip real de Kafka:** `docker compose up` del stack
   `security-service/` (zookeeper + kafka + kafka-ui) en el portátil —
   **no se puede probar en esta VM (no hay Docker)** —, publicar un evento
   y verlo en `ver_eventos.py` y en kafka-ui.
3. **Conectar el backend Node a Kafka** (punto 1 de arriba) o documentar
   por escrito que `security-service` es standalone y el backend usa
   Socket.IO. Sin esto, "Kafka está integrado" no es verdad.
4. **Cerrar la puerta abierta del backend Node:** verificar que `AUTH_ISSUER`
   esté definido en su `.env`; si no, cualquiera entra como `anonymous`.
5. **Alinear puertos:** Keycloak en `:8080` (portátil) vs `:8081`
   (docker-compose del repo) vs lo que espera cada `.env`.
6. **(Opcional)** Corregir el retraso de ~5 s de la primera petición con
   Kafka caído, o al menos mencionarlo como comportamiento conocido.

## Resumen en una línea

El código de Kafka + Keycloak existe, sus 71 pruebas pasan y la app Flask
arranca y protege sus rutas sin Kafka ni Keycloak vivos; pero nada de eso
está conectado al backend real del KDS, el flujo con token real nunca se ha
probado, y el backend Node queda abierto si `AUTH_ISSUER` no está definido.
