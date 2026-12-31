# NEVEN Security Model

Este documento describe el modelo de seguridad de NEVEN, los riesgos conocidos y las mejores practicas para usuarios.

## Que hace NEVEN

NEVEN es un add-in de Excel que permite ejecutar codigo R, Julia y Python directamente desde celdas de Excel. Las funciones principales son:

- `=NEVEN.r("codigo R")` — Ejecuta codigo R
- `=NEVEN.j("codigo Julia")` — Ejecuta codigo Julia  
- `=NEVEN.p("codigo Python")` — Ejecuta codigo Python
- `=R.funcion()`, `=J.funcion()` — Funciones registradas

**Implicacion de seguridad:** Por diseno, NEVEN ejecuta codigo arbitrario en el sistema del usuario.

---

## Modelo de Amenazas

### Amenazas Mitigadas

| Amenaza | Mitigacion | Componente |
|:--------|:-----------|:-----------|
| Inyeccion de comandos OS | Blocklist de funciones peligrosas | SandboxVerifier |
| Path traversal | Validacion de rutas | InputSanitizer, ValidateConfig |
| Buffer overflow en IPC | Validacion de frames | MessageValidator |
| Race conditions | Mutex y RAII | SafePipeHandle |
| Ejecucion de codigo nativo | Bloqueo de ccall, system(), os.system() | SandboxVerifier |

### Amenazas Parcialmente Mitigadas

| Amenaza | Mitigacion | Limitacion |
|:--------|:-----------|:-----------|
| Codigo malicioso en Excel | SandboxVerifier bloquea 81 patrones literales (R 28, Julia 24, Python 29) mas comprobaciones con contexto | Blocklist no es exhaustiva |
| Bypass por ofuscacion | 5 mecanismos anti-bypass | Atacante sofisticado podria evadir |
| Scripts maliciosos de usuario | Hot-reload valida sintaxis | No valida semantica |

### Amenazas NO Mitigadas (Riesgo Aceptado)

| Amenaza | Razon | Recomendacion |
|:--------|:------|:--------------|
| Archivos Excel maliciosos | Inherente al proposito de NEVEN | Solo abrir archivos de fuentes confiables |
| Vulnerabilidades en R/Julia/Python | Dependencias externas | Mantener motores actualizados |
| Codigo malicioso dentro de funciones permitidas | Imposible distinguir intent | Revisar codigo antes de ejecutar |
| `agent.html` (AgentService, puerto 5556) no puede llamar a `POST /api/ai/run_suggestion` en el 5555 | El servidor 5555 exige el secreto de sesion y la pagina del 5556 es otro origen. Inyectarlo alli lo expondria al CORS abierto del 5556 (SEC-04). La pagina muestra un aviso visible en 401/403 | Ejecutar el analisis desde NEVEN Studio. Se reabre al cerrar SEC-04 |
| Servidor de audiolibros (127.0.0.1:5557, SEC-16): rutas exentas de secreto con `Audiobook.lan=true` | Por defecto escucha solo en 127.0.0.1 y todo `/api/*` exige `X-NEVEN-Token` con Host y Origin locales (el mismo esquema que el servidor 5555). Con `Audiobook.lan=true` escucha en 0.0.0.0, con aviso en el log y banner en la pestana, y las rutas exentas (`GET /api/health`, `GET /api/download/<f>`, `/download`, `/`) son accesibles desde la red local sin secreto. Ademas, el secreto lo lee de `%LOCALAPPDATA%\NEVEN\session.token`, legible por cualquier proceso del mismo usuario | Dejar `lan` en false. El token de descarga de un solo uso en el QR queda sin hacer: A-03 no lo incluye (A-03 corrige el endpoint `/api/download`: nombre exacto, sin fallback por prefijo, `commonpath`), y solo afecta a quien activa `lan`. Pendiente como item propio. El QR al movil no funciona con bind a 127.0.0.1: `/api/qr` responde 409 con su motivo |
| Otro usuario de la misma maquina escribe en `functions\` o `prompts\` | NEVEN asume una instalacion de un solo usuario por maquina. En un equipo compartido, un usuario autenticado podria dejar un `.R` en `functions\` que NEVEN carga dentro de R | No instalar en equipos compartidos. Si el producto llega a ellos, reabrir la decision con una carpeta de funciones por usuario |

---

## Componentes de Seguridad

### 1. SandboxVerifier

Bloquea funciones peligrosas en R, Julia y Python:

**R (~30 patrones bloqueados):**
- `system()`, `shell()`, `shell.exec()`
- `file.remove()`, `unlink()`, `file.rename()`
- `download.file()`, `url()`, `socketConnection()`
- `eval(parse())`, `do.call()`, `get()`, `.Call()`
- `Sys.setenv()`, `setwd()`, `options()`

**Julia (~25 patrones bloqueados):**
- `ccall`, `@ccall`, `cglobal`
- `unsafe_load`, `unsafe_store!`, `unsafe_wrap`
- `run()`, `pipeline()`, backticks
- `include()`, `eval()`, `Meta.parse()`
- `cd()`, `rm()`, `mv()`

**Python (~30 patrones bloqueados):**
- `os.system()`, `subprocess.*`, `os.popen()`
- `eval()`, `exec()`, `compile()`
- `open()`, `__import__()`, `importlib`
- `shutil.*`, `pathlib`
- `getattr` (bypass detection)

### 2. InputSanitizer

Valida rutas de archivos antes de pasarlas a `CreateProcess`:
- Allowlist de caracteres permitidos
- Bloquea `..`, `|`, `&`, `;`, backticks, `<`, `>`
- Previene inyeccion de comandos via nombres de archivo

### 3. MessageValidator

Valida mensajes Protobuf entre el XLL y los procesos hijo:
- Verifica tamanio de frames antes de deserializar
- Previene buffer overflow por mensajes malformados

### 4. SafePipeHandle

RAII wrapper para Named Pipes:
- CRITICAL_SECTION para operaciones atomicas
- Previene condiciones de carrera (TOCTOU)
- Limpia recursos automaticamente

### 5. MSVC Security Flags

El codigo C++ se compila con:
- `/GS` — Buffer security check
- `/guard:cf` — Control Flow Guard
- `/sdl` — Security Development Lifecycle checks
- `/DYNAMICBASE` — ASLR
- `/NXCOMPAT` — DEP
- `/CETCOMPAT` — Control-flow Enforcement Technology

### 6. Permisos del directorio de instalacion

Un directorio creado bajo `C:\` hereda de la raiz del disco el ACE
`NT AUTHORITY\Authenticated Users:(OI)(CI)(IO)(M)`. Sin endurecer, cualquier
usuario autenticado de la maquina puede sustituir un fichero que NEVEN ejecuta
por su cuenta (`startup\*.py`, `functions\*.R`, `TaskPane\*`, los ejecutables de
los motores) y esperar a que NEVEN lo ejecute. `Set-InstallPermissions.ps1`
declara dos clases de ruta y las aplica con SIDs conocidos, porque los nombres de
grupo estan localizados:

| Clase | Que cubre | Permisos de los usuarios autenticados |
|-------|-----------|----------------------------------------|
| Codigo | La raiz y, por herencia, lo que NEVEN ejecuta o carga | Leer y ejecutar. Crear subdirectorios en la raiz, no ficheros |
| Datos | `functions\`, `prompts\`, `logs\`, `temp\`, `graphics\`, `notebooks\`, `data\`, `workspace\`, `webview2-data\`, `crashes\`, `user-charts\`, `bridge\` | Modificar: ahi escriben el servidor HTTP y el FileWatchService sin elevar |
| Datos | `neven-config.json`, `neven-config.json.bak`, `install.log`, `packages-status-cache.json`, `neven.log` | Leer, ejecutar y escribir; sin borrar |

La clase datos conserva la escritura, pero no la crea. El destino lo elige el
usuario, y una carpeta protegida como `C:\Program Files\NEVEN` no concede
escritura a ningun usuario sin privilegios: conceder ahi la tabla abriria el mismo
vector que el script cierra. Por eso el script mide el destino antes de tocarlo,
por ruta y contando solo los grupos a los que pertenece cualquier usuario de la
maquina, y emite cada concesion solo si todos sus permisos ya estaban ahi. Donde
no estaban, la ruta queda en lectura y ejecucion, el informe lo dice y avisa de lo
que implica: guardar funciones o prompts y reconfigurar los motores en ese destino
exigira una consola elevada.

Los dos instaladores llaman al script en dos puntos: un sondeo antes de copiar el
primer fichero y la aplicacion cuando ya no queda nada por escribir. Cada
operacion comprueba su codigo de salida, y un endurecimiento que no se pudo
aplicar se dice con su motivo y queda en `install.log`: solo se continua con una
aceptacion explicita del usuario, y en modo desatendido se aborta.

Para medir la DACL de una instalacion cuando quiera:

```powershell
powershell -NoProfile -File C:\NEVEN\Set-InstallPermissions.ps1 -InstallDir C:\NEVEN -AuditOnly
# exit 0 sin hallazgos, 1 con hallazgos de ACL, 2 si alguna operacion fallo
```

Exposicion residual, que el propio script imprime a partir de lo que mide: en una
instalacion bajo `C:\`, `functions\` y `prompts\` son escribibles y NEVEN carga
`functions\*.R` en R dentro de Excel, y `neven-config.json` es escribible y es el
fichero por el que se puede apagar el sandbox; `certs\localhost.key` deja de ser
escribible pero sigue siendo legible; y desinstalar sin elevacion ya no borra los
ficheros endurecidos.

---

## Mejores Practicas para Usuarios

### DO (Hacer)

1. **Solo abrir archivos Excel de fuentes confiables**
   - Tratar archivos con formulas NEVEN como ejecutables
   - Verificar el origen antes de habilitar macros/add-ins

2. **Mantener los motores actualizados**
   - R, Julia y Python reciben parches de seguridad
   - Actualizar periodicamente

3. **Revisar codigo antes de ejecutar**
   - Especialmente codigo copiado de internet
   - Verificar que no contenga funciones peligrosas

4. **Usar funciones registradas cuando sea posible**
   - `=R.MR_Lineal()` es mas seguro que `=NEVEN.r("lm(...)")`
   - Las funciones registradas estan pre-validadas

### DON'T (No hacer)

1. **No abrir archivos Excel de correos sospechosos**
   - Phishing con archivos Excel es comun
   - Las formulas NEVEN se ejecutan al recalcular

2. **No ejecutar codigo sin entenderlo**
   - `=NEVEN.r("...")` ejecuta lo que sea que este entre comillas
   - El sandbox no es perfecto

3. **No deshabilitar el sandbox**
   - `sandboxEnabled: false` en config elimina toda proteccion
   - Solo para desarrollo/debugging

4. **No compartir archivos con credenciales hardcodeadas**
   - `=NEVEN.r("dbConnect(password='...')")`  
   - Usar variables de entorno o archivos de config externos

---

## Reportar Vulnerabilidades

Si encuentras una vulnerabilidad de seguridad en NEVEN:

1. **No publicar en issues publicos**
2. Contactar a: minor.bonilla@ucr.ac.cr
3. Incluir:
   - Descripcion del problema
   - Pasos para reproducir
   - Impacto potencial
   - Sugerencia de fix (opcional)

Tiempo de respuesta esperado: 48-72 horas.

---

## Sandbox en el servidor de Studio (A-10)

Hasta esta version la verificacion de sandbox de `SandboxVerifier.cc` solo protegia las funciones del XLL.
Por HTTP, `/api/r`, `/api/python`, `/api/julia` y Data Lab ejecutaban el codigo sin esa capa. Ahora:

- `startup/sandbox_guard.py` porta `SandboxVerifier.cc` e `InputSanitizer.cc` a Python. Cada solicitud a
  `/api/r|python|julia` pasa por `check_code(codigo, lenguaje)`; si se bloquea, el servidor responde HTTP 403
  (`sandbox_bloqueado`) y el motor no recibe nada. Si el modulo no se puede importar, esos endpoints responden 503
  (falla cerrado). No hay interruptor por HTTP para apagarlo.
- Desviacion deliberada frente al C++: por HTTP el lenguaje se conoce, asi que se aplica solo la lista de ese
  lenguaje y las heuristicas que lo citan (por ejemplo `eval(` se bloquea en Julia y Python, no en R).
  `check_code(codigo, None)` aplica todo, como el C++.
- Data Lab (`validar_entradas` en `datalab_handler.py`): `function_id` (`^[A-Za-z0-9_.-]{1,80}$`), roles, nombres de columna
  (sin caracteres de control, maximo 256), nombres y valores de parametros (los textos pasan por `check_code`) y
  `filter_clause` (una sola expresion de condicion: sin `;`, comentarios, subconsultas ni lectura de archivos). Las
  comillas y barras de los nombres de columna y de los textos se escapan al armar el script R y el SQL. El script R que
  arma el servidor no se pasa por la sandbox (usa `source`, `assign` y `get` propios).
- Limite: es una lista de bloqueo sobre texto, no un sandbox completo. Un atacante decidido puede evadirla.
- Excepciones aplicadas: ninguna. La medicion (`scripts/medir_sandbox.py`) muestra que el codigo de la galeria de
  graficos (scripts de anyplot que usan `library()`, `Sys.getenv`, `ENV`, `importlib`) y algunos ejemplos de
  `libreria/EJEMPLOS` se bloquearian; el detalle y las opciones estan en el informe de la tarea. Mientras el autor no
  apruebe una lista de excepciones acotada, no se relaja ninguna regla.

## Modo creacion de funciones (agente de Studio)

> **Estado: congelado.** El boton no aparece: `TaskPane.creadorFunciones` vale `false` por defecto en
> `neven-config.json`. Lo que se entrega en su lugar son los skills de agente de `src/skills`, que el usuario agrega al
> agente de IA que ya utiliza. Esta seccion describe el comportamiento del asistente cuando se enciende la clave.

El boton «Crear funcion NEVEN» de la pestana Data IA lleva al usuario por ocho pasos con el SKILL
`neven-crear-funcion`. El agente (el modelo) nunca decide ni instala: el estado lo lleva el servidor y cada paso lo
aprueba el usuario con un clic.

- Que sale del equipo: con un perfil de IA en la nube (Azure, OpenRouter, OpenAI o un endpoint no local) viajan al
  proveedor la descripcion de la funcion, el SKILL y sus referencias, el codigo preparado, las salidas del verificador y
  de la prueba y las celdas que el usuario comparta. El panel muestra un aviso explicito y no se envia nada hasta
  que el usuario pulsa «Acepto»; el servidor tambien lo exige (`acepta_nube`). Con un perfil local (LM Studio, Ollama,
  loopback) no hay aviso y nada sale del equipo.
- Contenido no confiable: las celdas, los fragmentos de libros (RAG), las salidas de programas y el codigo del usuario
  entran al prompt entre delimitadores `<<<DATOS_NO_CONFIABLES:...>>>` y el prompt avisa al modelo que son datos. El
  servidor nunca ejecuta instrucciones que vengan de ese contenido ni del texto del modelo.
- Escritura: en la carpeta de preparacion `%USERPROFILE%\NEVEN-funciones\<Proc>\` y, solo con la instalacion
  (siguiente seccion), en `C:\NEVEN\functions`.
- Prueba de referencia: solo despues de mostrar el codigo completo y con un clic explicito del usuario; subprocess
  sin shell, carpeta temporal, tiempo limite, entorno minimo (sin variables de claves).
- Cerrado ademas: `key` del bridge y `prompt_id` se validan (antes permitian `..`), y el HTML del asistente se
  pinta escapado (el fallback de KaTeX de `_markdownToHtml` insertaba el LaTeX sin escapar).
- Se retiro `/api/functions/create`, que escribia directo en `functions\` con el contrato antiguo.

## Instalacion de funciones por el agente

El ultimo paso del modo creacion copia dos archivos a `C:\NEVEN\functions`: el codigo (`usr_<Proc>.R|.jl|.py`) y su
sidecar (`UC_<Proc>_<Motor>.json`). Para una funcion propuesta por el agente es el UNICO camino por el que el servidor
de Studio escribe en esa carpeta (INV-SB-10). Hay otra via, que no es del agente: `/api/save_script`, la accion manual
del usuario en el editor Run Script (ver «Excepcion: guardar desde el editor»).

- Que hace: muestra al usuario la lista exacta de archivos con su SHA-256, el resultado del verificador y de la
  prueba y el aviso de reinicio de Excel. El usuario debe teclear el nombre de la funcion y pulsar «Instalar». Cada
  vista previa genera una confirmacion de un solo uso (5 minutos, ligada a los hashes).
- Que exige el servidor: Excel cerrado (al inicio y antes de cada copia; si no puede saberlo, asume que esta abierto),
  que no exista ningun `usr_<Proc>.*` ni `UC_<Proc>_*` en `functions` (sin importar mayusculas) y que los archivos
  sean los mismos que se verificaron. No hay parametro para sobrescribir.
- Respaldo: antes de copiar crea `C:\NEVEN\backup\creador-<AAAAMMDD-HHMMSS>-<Proc>\` con los dos archivos y
  `manifest.json` (SHA-256 de cada archivo, destinos y listado previo de `functions`).
- Copia: por bytes y con apertura exclusiva (no sobrescribe), el codigo antes que el sidecar; verifica el hash de cada
  destino y, si algo falla, borra lo que ya copio. Los `.R` se revisan como ASCII sin BOM.
- Lo que nunca hace: no cierra ni reinicia Excel ni NEVEN; no instala paquetes; no toca otros archivos de `functions`,
  `aliases.json`, `neven-config.json` ni los motores. La funcion aparece en Excel cuando el usuario cierra y vuelve a
  abrir Excel.
- Revertir: boton «Deshacer (rollback)» (otra confirmacion; Excel cerrado). Borra solo esos dos archivos si su hash sigue
  igual al del manifiesto; si el usuario los edito, se niega y no borra nada. A mano: cerrar Excel y borrar
  `usr_<Proc>.*` y `UC_<Proc>_*` de `C:\NEVEN\functions` (el respaldo queda en `C:\NEVEN\backup`).
- Limite: el verificador y la sandbox revisan texto; no prueban la funcion dentro de Excel. Por eso la funcion se prueba
  en Excel despues del reinicio (`=R.<Proc>(,,,,,0)` muestra la ayuda).
- Limite de la confirmacion por clic (SEC-04): el secreto de sesion se inyecta en el HTML que sirve el origen
  `127.0.0.1:5555`, y el nonce de instalacion se pide con ese mismo secreto. Cualquier HTML o JavaScript servido desde
  ese origen (viewers, graficos generados) podria leer el secreto y llamar a `install/preview` e `install`. Por eso el
  clic del usuario NO es una garantia criptografica de que el usuario lo hizo. Lo que impide que el agente instale por
  su cuenta es que el modelo no ejecuta JavaScript ni llama a ningun endpoint; no es una barrera frente a codigo
  HTML hostil servido desde ese origen. Mitigaciones que existen: nonce de un solo uso (5 min, ligado a los hashes,
  invalidado por un nuevo `stage`), nombre de la funcion tecleado por el usuario, Excel cerrado, ausencia total de
  sobrescritura, y texto del modelo, de celdas y del RAG mostrado siempre como `textContent` y delimitado como dato
  no confiable. La instalacion exige ademas los pasos previos aprobados en el servidor. Se cierra con SEC-04.
- Rollback: el `proc` del `manifest.json` debe ser un nombre valido y exactamente el del identificador de instalacion
  (sin vacios ni comodines); si no coincide el rollback se niega y no borra nada.
- Verificador y prueba: ambos ejecutan codigo del usuario con sus permisos (no es un sandbox). Se agotan a los 120 s
  (el simulador del verificador, a los 100 s) y al agotarse se mata todo el arbol de procesos (`taskkill /F /T`), no solo
  el proceso lanzado, para no dejar `Rscript` o `julia` huerfanos.
### Excepcion: guardar desde el editor (`/api/save_script`)
`POST /api/save_script` ya existia antes del creador de funciones. Es la accion manual del editor Run Script: escribe
`.r`, `.py` o `.jl` en `functions\`, `workspace\` o `graphics\`, protegido por secreto de sesion, Host/Origin locales y
resolucion de ruta (sin `..` ni enlaces). Ningun codigo del modelo lo llama. A diferencia de `install`, sobrescribe y no
comprueba si Excel esta abierto; esa semantica no cambio. Lo unico que se agrego: si el destino esta dentro de
`functions\` y el archivo ya existe, antes de sobrescribirlo se guarda una copia en
`C:\NEVEN\backup\guardar-<AAAAMMDD-HHMMSS>-<n>\` con `manifest.json` (SHA-256 del contenido anterior). Si no se puede
respaldar, no se guarda y responde 500. El rollback del creador rechaza esos respaldos (su identificador no es de
instalacion). Un archivo nuevo no genera respaldo porque no hay nada que perder.

---

## Auditoria y Tests

NEVEN tiene 536 tests automatizados de GTest en 66 suites (arranque de `ctest` del 28 de diciembre de
2026: 536 pasan, 0 fallan). Entre ellos:

| Categoria | Tests |
|:----------|------:|
| Sandbox (R + Julia + Python) | 158 |
| Property-based (rapidcheck) | 44 |
| InputSanitizer | 21 |
| IPC/Protobuf | 7 |
| Pipe Lifecycle | 8 |
| Higiene del repositorio | 20 |

Las filas no son una particion: 9 de las 44 pruebas property-based son de sandbox
(`SandboxBlocklistPBT` 4, `PythonSandboxPBT` 3, `SandboxPathPBT` 2) y estan contadas tambien en la
primera fila. El reparto que cuenta cada prueba una sola vez esta en
`docs/Mantenimiento/Aseguramiento_de_calidad.md`.

La auditoria de mayo 2026 identifico 36 hallazgos de seguridad. **Todos fueron remediados.**

---

## Historial de Seguridad

| Fecha | Evento |
|:------|:-------|
| Abril 2026 | Auditoria inicial: 36 hallazgos identificados |
| Mayo 2026 | Remediacion completa: 36/36 cerrados |
| Agosto 2026 | Revision de riesgos residuales |

---

*Documento actualizado: 19 de agosto de 2026*
*NEVEN v2.3 — Universidad de Costa Rica*
