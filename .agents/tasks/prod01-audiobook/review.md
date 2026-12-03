# Puerto propio, bind a loopback y arranque verificable del servidor de audiolibros (PROD-01 / A-02 + SEC-16)

El servidor de audiolibros pasa del 5556 (compartido con el fallbackPort de Studio y el AgentService) al 5557, configurable con `Audiobook.port`. Escucha solo en 127.0.0.1 salvo `Audiobook.lan=true`. Un fallo de bind sale con código 3 y queda en `audiobook-server.log`. `POST /api/audiobook/start` sondea `/api/health` y comprueba la identidad, en lugar de dar por vivo cualquier cosa que acepte la conexión. El plan ampliaba el alcance a SEC-16 con decisión del usuario: se sustituye `CORS *` por el esquema `X-NEVEN-Token` + Host/Origin locales de SEC-01.

Watch for: (1) la pestaña, servida por https en 5555, llama a `http://localhost:5557`; el bloqueo por contenido mixto no se puede descartar leyendo código y solo lo confirma la prueba en producción (possible). (2) Con `lan=true` las rutas exentas, incluido `GET /api/download/<f>`, quedan accesibles desde la red sin secreto; está documentado en `SECURITY.md` y es seguimiento de A-03 (confirmed, declarado). (3) No hay prueba automatizada de `audiobook.js`, solo `node --check` (confirmed).

**Verdict**: APPROVED

## High-level view

El puerto 5557 sale de una búsqueda en todo `src`: nadie más lo usa, y el valor por defecto vive en el código, de modo que producción no necesita editar `neven-config.json`. La plantilla de instalación recibe la clave. El servidor valida rango y puertos reservados, y sale con código 2 si la configuración es inválida.

El arranque pasa de un `connect_ex` a ciegas con `DEVNULL` a una sonda de identidad con cuatro desenlaces visibles (`already_running`, `studio_port_mismatch`, `port_in_use`, `starting`) y un endpoint de estado que la interfaz muestra con su motivo.

La autenticación reutiliza el mecanismo de SEC-01 con lista de exenciones, de modo que una ruta nueva queda protegida por defecto. El servidor de audiolibros lee el secreto de un fichero y lo relee por mtime, así que sobrevive a la rotación del secreto de Studio.

Alcance: no hay cambios de A-03 (descarga, `.m4b`, `commonpath`, QR), salvo el cambio inevitable de la llamada de `startServer` a ruta relativa, declarado en el plan.

<details>
<summary>Issues (5)</summary>

1. **Contenido mixto sin verificar (possible)** — comprobar en el paso 12 del despliegue que la pestaña https alcanza `http://localhost:5557`. Si falla, servir https con `certPath/keyPath`.
2. **Sin prueba automatizada del cliente (confirmed)** — `audiobook.js` (`abFetch`, `startServer`, `showQR`, banner LAN) solo pasó `node --check`. La comprobación manual del usuario es la única cobertura; pedirla explícitamente.
3. **Registro truncado en cada arranque (confirmed)** — `open(..., "wb")` en `_handle_audiobook_start` borra el log del intento anterior. Abrir en modo `ab` con una línea separadora, o rotar. No bloqueante.
4. **Estado `failed` no persiste (likely)** — `_audiobook_proc` es una variable del proceso de Studio; tras reiniciar Studio el estado vuelve a `not_running` y el motivo solo queda en el log. Aceptable, conviene mencionarlo en el informe.
5. **Fallo no relacionado en la suite (confirmed, registrado)** — el commit de verificación anota un fallo en `test_start_studio_4_4` en la primera pasada que no se repitió. No se atribuye a este cambio; mantener la nota en el informe final.

</details>

<details>
<summary>Details</summary>

## Las tres copias del servidor principal

La tarea pide el mismo parche en las tres copias si cambia `_handle_audiobook_start`. En `be74bd3` solo `src/startup/neven_http_server.py` contiene `audiobook/start` (`git grep` sobre las copias de `TaskPane` y `ControlPython\startup` no devuelve nada), de modo que el parche único cumple la exigencia. Las otras dos copias no necesitan el endpoint (B-08 las sincroniza).

## Bind exclusivo y códigos de salida

`_ExclusiveThreadedServer` fija `allow_reuse_address = False`, de modo que en Windows un segundo servidor no comparte el puerto en silencio. `main()` captura `OSError` y también el `SystemExit(1)` con el que werkzeug resuelve "dirección en uso", y lo convierte en código 3 con mensaje en stderr que nombra el puerto y la clave. `resolve_port` rechaza booleanos, valores fuera de 1024-65535 y los reservados `{5555, 5556}` más `TaskPane.port/fallbackPort` de la config, con código 2. La ausencia de opción `--host` evita reabrir 0.0.0.0 por línea de comandos; `--debug` desaparece, sin otros llamadores en el repo.

## Sonda de identidad en el arranque de Studio

```
POST /api/audiobook/start
   |-- GET 127.0.0.1:<port>/api/health  (2 s)
   |      service == neven-audiobook ? --> already_running | 409 studio_port_mismatch
   |      respuesta ajena / sin HTTP   --> 409 port_in_use (no lanza nada)
   |      conexión rechazada           --> Popen, log a audiobook-server.log, state=starting
```

Un puerto que acepta la conexión pero no responde HTTP cuenta como ocupado por otro programa (`_audiobook_port_listening`), y un test lo cubre. `_audiobook_state` calcula el estado en vivo con la misma sonda; el `failed` incluye código de salida y las últimas líneas del log. El hijo recibe `NEVEN_STUDIO_PORT` y `NEVEN_TOKEN_FILE`, y el log va al mismo directorio que `neven_http.log`.

## Autenticación del servidor de audiolibros (SEC-16)

Los cuatro pasos (Host, Origin, preflight, secreto) y la exención explícita siguen a SEC-01. El hijo falla cerrado si no hay secreto (401 `token_unavailable`). Un test recorre `app.url_map` para que cualquier ruta futura sin exención devuelva 401. Con `lan=true` el control de Host se relaja solo para rutas exentas, de modo que las descargas llegan por la IP de LAN y `/api/*` sigue exigiendo secreto y Host local; en ese modo un cliente de LAN nunca puede usar `/api/*`, solo descargar. Los rechazos se registran sin cuerpo ni cabeceras, y un test comprueba que la clave centinela de DeepL no aparece en el log.

Riesgo residual declarado y aceptado en el plan: `GET /api/download/<f>` queda exento, sin secreto, y su manejo de rutas es el de A-03. En el modo por defecto lo acota el bind a loopback más el control de Host.

## Cliente audiobook.js

`abFetch` añade el secreto desde el meta `neven-token` y muestra el motivo ante 401/403 o ante meta ausente; no hay fallo silencioso. `startServer` pasa a ruta relativa y sondea el estado durante 20 s, mostrando `detail` si el estado es `failed` o `port_in_use`. El QR se pide con `abFetch` como blob porque `<img src>` no puede llevar cabecera, y el 409 `lan_disabled` se muestra en el modal. No hay prueba automatizada de nada de esto.

## Pruebas y verificación registrada

`test_audiobook_server_prod01.py` (37 pruebas, `subprocess.Popen` del servidor real y carga por `importlib` del servidor de `startup`) cubre: dos servidores reales a la vez en puertos distintos, escucha solo en 127.0.0.1 por `netstat`, modo LAN y su aviso, puerto ocupado (código 3), impostor HTTP y socket mudo (409), arranque real a `running`, fallo con código de salida, 401 sin secreto en cada endpoint sensible y por construcción, Origin/Host ajenos, rotación de secreto y paridad con SEC-01. Resultados del commit `12aa43d`: `ctest` 438/438, `run_python_tests` 602 recogidos, 588 pasados, 14 esperado-fallo, 0 nuevos, y `node --check` correcto. No se re-ejecutaron.

Sin credenciales en el diff: la búsqueda de `key|secret|password|token` solo encuentra nombres de variables y textos. Ficheros `.py` sin BOM.

## Ontología y documentación

P2 INV-SB-01..05 intactos. INV-SB-06 se amplía con `NEVEN_TOKEN_FILE`, `NEVEN_STUDIO_PORT` y el endpoint de estado, y P3 gana `audiobook_server` con INV-AB-01..04 en el mismo cambio. `YAML` se valida en el commit. INV-AS-03 (5556 para el AgentService) se respeta. `SECURITY.md` documenta SEC-16 como cerrado por defecto y reducido con `lan=true`, con condición de cierre.

</details>

<details>
<summary>File map</summary>

- `src/Audiobook/neven_audiobook_server.py`: puerto 5557, `resolve_port`/`resolve_lan`, bind exclusivo, códigos 2 y 3, health ampliado, `/api/qr` 409 sin LAN.
- `src/Audiobook/neven_local_auth.py`: nuevo, token, Host y Origin con lista de exención.
- `src/Audiobook/start_audiobook_server.bat`: sin puerto fijo.
- `src/startup/neven_http_server.py`: sonda de identidad, `GET /api/audiobook/status`, log en vez de DEVNULL, `audiobookDir` configurable.
- `src/TaskPane/audiobook.js`: puerto dinámico, `abFetch` con secreto, motivos de fallo, QR como blob.
- `src/Install/neven-config.template.json`: `Audiobook.port` 5557.
- `src/tests/test_audiobook_server_prod01.py`: 37 pruebas con servidores reales.
- `src/SECURITY.md`, `neven-ontology-p2.yaml`, `neven-ontology-p3.yaml`: documentación e invariantes.

Diff completo: `git -C F:\ANTIGRAVITY\2026\NEVEN\.worktrees\prod01-audiobook diff be74bd3...HEAD`

</details>
