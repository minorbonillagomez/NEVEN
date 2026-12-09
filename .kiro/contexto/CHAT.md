# NEVEN -- Bitacora de Sesion de Trabajo con Kiro

> **Proposito:** indice vivo del proyecto. Estado actual, pendientes abiertos, decisiones de
> diseno vigentes y las entradas de las sesiones mas recientes. **No es el historial completo:**
> todo lo anterior esta en `CHAT_LARGO.md`, en este mismo directorio (ver seccion 4).
> **Ultima actualizacion:** 2026-11-21 ~22:15 (cierre de la auditoria exhaustiva de NEVEN y
> reduccion de esta bitacora).

---

## 0. Regla de la bitacora (obligatoria)

`CHAT.md` es la **memoria persistente** del proyecto. NEVEN tiene muchas capas (C++, Python, R,
Julia, JavaScript); sin bitacora cada sesion empieza de cero.

**Cuando escribir:** al completar un hito (fix, feature, decision de arquitectura), antes de
cerrar sesion, y al abrir sesion hay que **leerla antes de empezar**.

**Que documentar:** el problema y su **causa raiz**, no el sintoma; el arreglo con detalle
suficiente para reproducirlo; los ficheros tocados y sus rutas en produccion; las decisiones de
diseno y su motivo; los **intentos fallidos** y por que fallaron; y los pendientes concretos.

**Reglas de forma, aprendidas a golpes (ver [15] y [16] en `CHAT_LARGO.md`):**

- **Copia de seguridad antes de tocar este fichero, siempre.** Es lo unico que salvo la sesion
  [15], que dejo `CHAT.md` en 2 bytes al intentar trocear bytes con `$b[0..$n]` (en PowerShell el
  *slicing* de un `byte[]` devuelve `Object[]`, y el script siguio sin `$ErrorActionPreference`).
- Anadir en modo `Append`, **sin reescribir el fichero**, y UTF-8 **sin BOM**.
- Mantener el **salto de linea final**: no tenerlo rompio un append y volvera a romperlo.
- Rotacion acotada (hook `save-chat-on-stop.json`): `CHAT.md` > 1.500 lineas baja a ~800 moviendo
  lo antiguo a `CHAT_LARGO.md`; `CHAT_LARGO.md` > 1 MB mueve lo antiguo a `CHAT_ARCHIVO_<AAAA>.md`.
  **Nunca borrar, solo mover**, cortando por entradas completas (`###`).
- Solo la sesion principal escribe aqui (Regla 0 del hook). **Matiz pendiente:** un paso de
  workflow cuyo mandato explicito sea la bitacora si debe escribir; la Regla 0 apunta a las
  escrituras incidentales del hook.

---

## 1. Estado actual del proyecto

| Dato | Valor |
|---|---|
| Rama / HEAD | `master` / `8ec60ae`, sincronizado con `origin/master` |
| Remoto | `https://github.com/minorbonillagomez/NEVEN.git` |
| Prefijo real del codigo | **`src\`**. El arbol `NEVEN\NEVEN\...` **no existe**: desaparecio en `951cfcb` |
| Auditoria exhaustiva | **Cerrada** (3 pasadas de revision). 116 hallazgos + 18 de inventario |
| Veredicto del revisor | `CHANGES_REQUESTED` con 0 HIGH / 2 MEDIUM / 1 NIT. **No se reescribio** |
| Plan de trabajo | 55 items: PENDIENTES 21 / POR MEJORAR 20 / NUEVAS IDEAS 14 |
| Ultimos commits | `8ec60ae` rotacion de bitacora · `2255c57` hooks · `9eba8b1` fix de descarga de audiolibros |

**Hooks:** `load-ontology-context.json` operativo · `save-chat-on-stop.json` corregido (5 reglas,
rotacion acotada) · `validate-before-run.json` + `.ps1` **ROTO** (`IDEA-02`): cita rutas
`NEVEN\NEVEN\` inexistentes, de modo que **aprueba sin validar**. La red de seguridad previa a
operaciones de riesgo no existe hoy.

**Sin commitear (`git status`):** `$reportPath/` (artefacto de una variable de PowerShell no
expandida, `LAY-17`), `.agents/tasks/` (los entregables de la auditoria, ~900 KB),
`NEVEN.code-workspace` y cuatro `.bak-*` de este directorio.

**Bases de conteo de la libreria R** (las tres son legitimas; hay que decir siempre cual se usa):
**93** definiciones en 63 ficheros `.R` (bruta) · **67** en los 37 no-`.Studio.R` · **42** en los
30 no-Studio y no-internos (funciones de usuario). El cargador **no distingue** `.Studio.R`, asi
que "67 llamables desde celda" es falso.

---

## 2. Pendientes vivos

### ALTA

| # | Tarea |
|---|---|
| 1 | **Verificar funcionalmente la descarga de audiolibros en el TaskPane.** El arreglo de `9eba8b1` esta desplegado byte a byte y es correcto en su mecanismo, pero **nunca se ha ejecutado**. Detalle en la seccion 3 |
| 2 | **`A-01` / `SEC-01` + `SEC-03`:** la API local del 5555 ejecuta R/Julia/Python y escribe ficheros **sin autenticacion**, con `Access-Control-Allow-Origin: *`. Los dos unicos criticos con consecuencia directa |
| 3 | **`B-01` / `MEJ4-01`: mover `src\.github\` a la raiz.** GitHub no lee esa ruta: el CI **no existe**. Media jornada y habilita toda la verificacion automatica |
| 4 | **Arreglar `validate-before-run.ps1` (`IDEA-02`).** Hoy da luz verde a todo |
| 5 | **`A-02` / `PROD-01`: colision del puerto 5556.** Tres servicios lo reclaman y el de audiolibros pierde |
| 6 | **Completar los dos puntos que el revisor dejo abiertos:** (a) la lista de rutas de `A-13` cubre 10 de las 12 funciones que el item se obliga a cerrar; faltan `DB_Unicos` y `DB_Union` de `src\libreria\R\R4XCL-UT-Pivote.R`; (b) la tabla de estado del arbol de `informe §13` / `plan §9` esta incompleta y ya desfasada por los commits posteriores |

### MEDIA

| # | Tarea |
|---|---|
| 7 | **Reformular `INV-LR-04`** (`src\docs\ontologia\neven-core\neven-ontology-p2.yaml:660-667`, redaccion en `plan §5.1`) **antes** de ejecutar `A-13` y `C-09`. Primero el YAML, despues el codigo |
| 8 | **Decidir si los 26 `.Studio.R` se siguen desplegando a `C:\NEVEN\functions`.** Estan desplegados, se registran y aparecen en el asistente de funciones de Excel con el texto de respaldo. Decision de producto delegada a `B-08`; comprobable en un minuto con Excel abierto |
| 9 | **`COD-46`: el DOI de `Panko2016` resuelve a otro articulo de otro autor.** Es una tesis: riesgo de publicacion |
| 10 | **Matizar la Regla 0 del hook** para excluir a los pasos de workflow con mandato explicito sobre `CHAT.md` |
| 11 | **Anadir `.gitattributes`.** Sin el, git reescribe finales de linea (`LF will be replaced by CRLF`) e infla diffs sin cambio real de contenido |
| 12 | **Borrar los `.bak-*` de `.kiro\contexto\`** (~2,4 MB) una vez comprobada esta reduccion |
| 13 | Eliminar `G:\JIC` (5,42 GB) tras dias de sistema estable; **disco externo USB** para backup de `M:` y `E:` (el iPhone **no sirve**) |

### BAJA

| # | Tarea |
|---|---|
| 14 | **Mojibake de `CHAT.md` y `CHAT_LARGO.md`** (`LAY-13`): doble codificacion UTF-8. Es una pasada de reencodificado con copia previa, no algo que hacer a la vez que se escribe |
| 15 | dupeGuru excluyendo `C:\Windows`; limpieza Dism; cache de Windows Update |

---

## 3. El pendiente de audiolibros, con su causa raiz

No era un fallo: eran **tres causas independientes** que mantenian inerte un arreglo correcto.

1. **`PROD-01`** -- algo escucha en el 5556; el servidor responde "Server already running" sin
   comprobar que sea el servidor correcto, y el error de bind real se pierde en `DEVNULL`
   (`src\startup\neven_http_server.py:2332-2341`, `:2350-2357`).
2. **`SEC-17`** (hipotesis, comprobable en un minuto) -- `src\TaskPane\audiobook.js:118` llama a
   `http://localhost:5555` mientras produccion sirve **https** (hay `certPath`/`keyPath` en
   `C:\NEVEN\neven-config.json`). El navegador bloquea por contenido mixto.
3. **`PROD-03`** -- el pipeline escribe `.m4a`; el listado, el QR y el cliente buscan `.m4b`.

**Regresion que introdujo `9eba8b1`:** si el nombre exacto no existe, el endpoint lista el
directorio y sirve `matches[0]` como `audio/mp4` aunque sea un `.md`, en orden arbitrario de
`os.listdir` (`src\Audiobook\api\routes.py:109-113`).

**Path traversal: DESCARTADO con evidencia.** `normpath` mas comprobacion de prefijo rechazan con
403, incluso con `..` doblemente codificados.

**Como verificar:** los seis pasos de `informe §7.3`. **El paso 4 es el que vale**: pedir
`/api/download/Miguel` (caso negativo) delata si el paso 3 paso por el *fallback*. Sin ese paso la
verificacion no significa nada.

---

## 4. Decisiones de diseno vigentes

**Sobre el repositorio y la bitacora**

1. **`CHAT*` se mantiene trackeado en git.** El usuario descarto el `git rm --cached` y el ignore
   selectivo para evitar riesgos: dejar de trackear rompe la sincronizacion entre maquinas y **no**
   reduce el peso del repositorio (los 93 commits siguen en los objetos de git).
2. **Un ignore de este directorio tendria que ser por fichero (`CHAT*`), nunca por carpeta,**
   porque `Notebooklm.md` y `README.md` viven aqui y si son del repositorio.
3. **`git rm` en lugar de `Remove-Item`** para borrar ficheros trackeados, para que el borrado
   quede declarado en el indice (leccion de `Notebooklm.md`, que desaparecio del arbol sin que
   nadie lo reclamara; se restauro).
4. **Se descarto heredar hooks ajenos.** `update-knowledge-base.kiro.hook` apuntaba a un proyecto
   distinto y ordenaba *commit and push* automatico. Recuperable con
   `git checkout c27eac3 -- .kiro/hooks/update-knowledge-base.kiro.hook`.

**Sobre el metodo de trabajo**

5. **La ontologia manda.** Las 62 invariantes de `src\docs\ontologia\neven-core\*.yaml` son
   restricciones de arquitectura: ningun item del plan viola una. Si una invariante debe cambiar,
   **primero se reformula el YAML y despues se toca el codigo**.
6. **Un test que verifica la intencion declarada no verifica el resultado entregado.** `SEC-11`:
   el XLL se distribuye sin Control Flow Guard y el test que protege `INV-BLD-02` **pasa**, porque
   lee el `CMakeLists.txt` y no el binario. Las invariantes mecanizadas deben medir el **artefacto**.
7. **Publicar siempre el patron y la poblacion junto al numero.** Las tres clases de error de la
   auditoria fueron: un patron unico sobre un lenguaje con dos sintaxis; restar conteos en lugar de
   comparar conjuntos; y usar dos poblaciones distintas como si fueran la misma (93 / 67 / 42).
8. **Cualquier regex sobre texto de este repositorio tiene que contemplar las dos formas, con y
   sin acento.** La documentacion mezcla ambas; ya ha causado tres mediciones falsas.
9. **Copiar ficheros con `[System.IO.File]::Copy()`, nunca `Copy-Item`** (corrompe UTF-8). Los `.R`
   se despliegan con `UTF8Encoding($false)` por `INV-SR-05`.
10. **Reutilizar antes de escribir.** `buildSlotElement` es el unico renderer de resultados y
    `_parse_slots_from_variable` el unico parser de ControlR; no se reimplementan.

---

## 5. Donde esta el historial completo

| Fichero | Contenido |
|---|---|
| **`CHAT_LARGO.md`** | **Archivo historico completo**, por orden cronologico. Incluye las entradas **[1] a [17]** de la auditoria (las [9]-[17] se archivaron el 2026-11-21 ~22:15; la cabecera del archivado explica el rango y la continuidad) |
| `CHAT_ARCHIVO_2026.md` | Historico de 2026 anterior, separado por la rotacion del 2026-11-21 ~09:37 |
| `CHAT.md.bak-20261121-2211` | **Copia de seguridad del `CHAT.md` completo previo a esta reduccion** (47.671 B, 825 lineas, hash verificado) |
| `CHAT.md.bak-pre15`, `CHAT.md.bak-rot20261121-093709`, `CHAT_LARGO.md.bak-rot20261121-093709` | Copias de rotaciones anteriores del mismo dia. Borrables (pendiente 12) |

---

## 6. Entradas de sesion


> Entrada [18], continuacion: su inicio y las addendas ORQ-A..ORQ-T se movieron a CHAT_LARGO.md al rotar (2026-11-27).

**Addenda ORQ-U a [18] (~01:39) — tests en VERDE por primera vez; destapado un segundo defecto oculto.**

**(1) CUARTO workflow perdido y cambio de criterio.** `wf_3cccc4afaacdfbb7` quedo **pausado por
reinicio y no se pudo reanudar ni abortar**, igual que los tres anteriores. **Se abandono la
delegacion para esta tarea y se hizo en linea**, por una razon concreta: la tarea era pequena y
tenia un verificador objetivo (el propio CI). Seguir relanzando no aportaba nada al usuario.

**(2) LA CAUSA REAL NO ERA NINGUNA DE LAS DOS VIAS DEL BRIEF.** El brief ofrecia instalar Pandoc en
el CI o saltar el test con `GTEST_SKIP`; **ambas asumian que el test estaba mal**. Al leer
`src\Common\ContentPipeline.cc` aparecio el verdadero defecto: `ConvertWithPandoc` **buscaba Pandoc
ANTES de comprobar si el fichero existe**, de modo que sin Pandoc devolvia "Pandoc not found" incluso
para rutas inexistentes y **jamas alcanzaba** el mensaje "file not found" que el test espera.
**Impacto en produccion, no solo en CI:** un usuario que escribe mal un nombre de fichero recibia
"instala Quarto", que no resuelve su problema. El runner solo hizo **visible** un defecto de
diagnostico que ya afectaba a los usuarios.
**Arreglo: intercambiar el orden** -- validar la entrada de quien llama antes que las dependencias
propias. Resuelve las tres cosas a la vez: mensaje correcto, test independiente del entorno, y sin
instalar nada ni perder cobertura. Ademas es mas rapido (`GetFileAttributesA` es una llamada frente
al rastreo del PATH de `FindPandoc`). **Comprobado antes de editar** que ningun test espera
"Pandoc not found" y que la unica referencia a "file not found" en tests es la L251 que fallaba.
Commit **`c68c1fb`** `fix(viewer): comprobar la existencia del fichero antes de buscar Pandoc`.

**(3) RESULTADO: `Unit Tests (Release)` en VERDE, 369/369**, por primera vez (run `44998008233`,
6m41s). Pero el run siguio rojo, porque al pasar los tests **se desbloqueo el job que nunca habia
corrido**.

**(4) SEGUNDO DEFECTO OCULTO, el que anticipaba el brief.** `Full Build (Release)` **nunca habia
llegado a configurar CMake**: derivaba `R_HOME` de `(Get-Command R).Source`, que en el runner
devuelve **cadena vacia**, y `Split-Path` moria con *"Cannot bind argument to parameter 'Path'"*.
Llevaba ahi desde siempre, invisible porque el job quedaba en `skipped` cuando fallaban los tests.
**Arreglo:** `R RHOME` (forma canonica de R), mas un `throw` con mensaje explicito y un
`Write-Host` del valor, para que un fallo futuro sea diagnosticable en vez de morir en `Split-Path`.
Commit **`2309ee8`** `fix(ci): obtener R_HOME de 'R RHOME' en vez de Get-Command`.
Ambos commits **pusheados**; `origin/master` = `2309ee8`. **Run resultante sin verificar al cerrar.**

**PATRON QUE SE REPITE EN TODA LA AUDITORIA, y conviene tenerlo como heuristica:** *una comprobacion
que nunca se ejecuta no protege nada*. Hoy van cuatro casos: el CI inexistente en `master`; el hook
`validate-before-run` que aprueba sin validar; el test de `INV-BLD-02` que lee el `CMakeLists` y no
el binario; y este job de build en `skipped` durante meses.

**HALLAZGO NO ARREGLADO (fuera de alcance):** `src\Core\src\basic_functions.cc` tiene **10 mensajes de
error con un caracter corrupto** -- `"Error: file not found ´┐¢ "` (U+FFFD donde deberia ir un guion
largo). Es **texto que el usuario ve en celdas de Excel**.

**CUARTO TROPIEZO DE VERIFICACION PROPIO.** Busque `Get-Command R` para confirmar que habia
desaparecido del workflow y lo encontre **en mi propio comentario**, que lo cita para explicar por que
fallaba: falso positivo autogenerado. Ademas `git add` con **barras invertidas** no caso la ruta y el
primer commit dijo "no changes added". **Refuerza la regla ya anotada:** medir la senal real, y al
comprobar una eliminacion, excluir los comentarios que mencionen el codigo retirado.

**Pendientes**
**ALTA** — Verificar el run de `2309ee8`: si `Full Build` pasa, el badge publico queda **verde por
primera vez**. Si no, leer el log (bajandolo a fichero, que es lo unico que no se corta).
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`.
**MEDIA** — Matizar `SEC-10` en `informe-auditoria.md` (la credencial resulto inerte por diseno).
**MEDIA** — Fase 0 del plan: `B-02` y `B-21`.
**BAJA** — Cuatro workflows zombi (`wf_8c077c87c5039408`, `wf_c5a6ec74d80d5b21`,
`wf_3cccc4afaacdfbb7`) pausados e inertes; no esperar informes de ellos.

**Addenda ORQ-V a [18] (~01:43).** Dato que faltaba para el pendiente ALTA de la ORQ-U: el run a
verificar es **`44999115410`** (commit `2309ee8`), que al cerrar seguia **en curso** (3m30s). Para
comparar: el run anterior `44998008233` (`c68c1fb`) tardo 9m24s y fallo solo en `Full Build`, con
`Unit Tests` ya en verde. Nada mas cambio: sin commits nuevos, nada por pushear, `origin/master` =
`2309ee8`.

**Addenda ORQ-W a [18] (~01:45) — dos decisiones del usuario que cierran pendientes.**
**(1) `docs/Paper/` SIGUE en `.gitignore`.** Decision confirmada, no revisada. **Consecuencia asumida
y a tener presente:** las seis correcciones de cifras del paper y el PDF recompilado de hoy **no estan
versionados**; viven solo en disco. Si se pierde el disco, se pierden. Queda cerrado el pendiente BAJA
de la ORQ-L.
**(2) NO se anade el *future work* sobre Crystal Ball al paper.** **Motivo del usuario, que es el dato
valioso: no se ha desistido de NEVEN-SIM, solo esta congelado.** Es decir, el congelado es una pausa,
no un abandono, y publicarlo como trabajo futuro seria comprometerse en la tesis con una direccion
aun no decidida -- mas dificil de deshacer que el propio congelado. Queda cerrado el pendiente MEDIA
abierto en la ORQ-G/ORQ-F. **Nada que revertir:** el paper nunca menciono NEVEN-SIM y las correcciones
de hoy solo tocaron recuentos de tests.
**Estado del run al cerrar:** `44999115410` **sigue en curso**; el job `Unit Tests` llevaba ~6 min
(el anterior tardo 6m41s), de modo que estaba a punto de pasar a `Full Build`. **Sin verificar.**

**Addenda ORQ-X a [18] (~01:46).** Avance del run `44999115410`: **`Unit Tests (Release)` paso en verde
otra vez** (6m50s), lo que **confirma que el arreglo de `c68c1fb` es estable y no fue casualidad** --
es el segundo run consecutivo con los 369 en verde. `Full Build (Release)` **acababa de arrancar** y
estaba en `Install R`, **sin llegar a `Configure CMake`**, de modo que **el arreglo de `R_HOME`
(`2309ee8`) sigue SIN verificar**. Job id `137138071907` para retomarlo con
`gh run view --job=137138071907`.
**Senal recurrente que nadie ha mirado, anotada como cabo suelto:** ambos runs emiten la anotacion
*"The process 'C:\Program Files\Git\bin\git.exe' failed with exit code 128"*. No rompe el build (es
anotacion, no fallo), pero se repite y conviene saber de donde sale -- probablemente un `git describe`
o similar para versionado. **Prioridad BAJA.**

**Addenda ORQ-Y a [18] (~02:05) — CAUSA RAIZ REAL del `Full Build`: `r` es alias de `Invoke-History`.**

**(1) El run `44999115410` FALLO** (2m13s), otra vez en `Configure CMake`. La ORQ-X lo dejo en curso.
`Unit Tests` volvio a pasar en verde (6m50s), asi que el arreglo de `c68c1fb` es solido.

**(2) CAUSA RAIZ, y explica LOS DOS fallos anteriores con un unico motivo:**
**en PowerShell `r` es un alias incorporado de `Invoke-History`.** Por eso:
- `(Get-Command R).Source` devolvia **cadena vacia** -- un alias no tiene ruta de ejecutable -- y
  `Split-Path` moria con *"Cannot bind argument to parameter 'Path'"* (fallo original del autor).
- `& R RHOME` fallo con *"Invoke-History: Cannot locate the history for command line RHOME"*
  (mi arreglo de `2309ee8`). **No se invocaba R: se invocaba el historial de comandos.**
**Arreglo:** llamar a **`R.exe`** por su nombre completo, que el alias no intercepta. Commit
**`5be3201`** `fix(ci): invocar R.exe, porque 'R' es alias de Invoke-History en PowerShell`,
pusheado (`origin/master` = `5be3201`). La explicacion queda **en el propio workflow** para que no
se repita.

**(3) INTENTO FALLIDO PROPIO, para no repetirlo:** mi arreglo `2309ee8` **cambio un sintoma por otro
del mismo origen**. Debi sospechar del alias en cuanto vi que `.Source` venia **vacia**, porque eso es
precisamente lo que ocurre al resolver un alias y no un ejecutable. **Heuristica:** ante un
`Get-Command` con `.Source` vacio en PowerShell, comprobar primero si el nombre es un alias
(`Get-Alias`), antes de cambiar el metodo de invocacion.

**(4) ESTADO DE LA FASE 0 -- respuesta al usuario: NO esta terminada, va 2 de 4.**
Verificado contra `plan-de-trabajo.md` §7:

| Item | Estado |
|---|---|
| `B-01` mover `.github\` y arreglar el workflow | **hecho** |
| `C-10` decidir el alcance de NEVEN-SIM | **hecho** |
| `B-02` runner para los 410 tests de Python | pendiente (1-2 j + 2-4 de triaje) |
| `B-21` estado real de las 27 especificaciones | pendiente (1-2 j) |

**Lo hecho hoy eran los dos items baratos; los dos que faltan son los caros.**
**Matiz incomodo sobre `B-01`:** su entregable esta cumplido y verificado, pero su proposito
declarado era *"sin esto nada queda protegido"*, y **eso aun no se cumple**: el `Full Build` no ha
compilado nunca. Hasta que ese job pase, `B-01` no ha logrado lo que justificaba ponerlo primero.

**Pendientes**
**ALTA** — Verificar el run de `5be3201`. Si el `Full Build` pasa, sera **la primera compilacion
completa de NEVEN en CI** y entonces si podra decirse que `B-01` cumplio su proposito.
**MEDIA** — `B-02` y `B-21` para cerrar la Fase 0.
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** — La anotacion recurrente `git.exe failed with exit code 128`.

**Addenda ORQ-Z a [18] (~08:00) — tercer obstaculo del `Full Build`: CMake elige el generador equivocado.**

**(1) El arreglo `5be3201` (`R.exe`) FUNCIONO.** El log muestra `R_HOME = C:\R`: por primera vez se
supero el paso de `R_HOME`. **Cierra el pendiente ALTA de la ORQ-Y.**
**(2) Pero el run `45001040177` fallo igualmente** (3m0s), de nuevo en `Configure CMake` y por un
motivo **nuevo y mas profundo**:
`-- Building for: Unix Makefiles` / `Generator "Unix Makefiles" does not support platform
specification, but platform x64 was specified` / `CMake Error: CMAKE_CXX_COMPILER not set`.
**CAUSA:** el paso `Install R` instala **Rtools**, que trae `make` y un toolchain MinGW y deja su
`bin` en el PATH; CMake entonces **prefiere `Unix Makefiles` sobre Visual Studio**, con lo que
`-A x64` deja de ser valido y no encuentra `cl.exe`.
**Prueba de que esa es la causa:** el job `Unit Tests` usa **el mismo `-A x64` y pasa**, porque **no
instala R** y por tanto Rtools no contamina su PATH.
**(3) ARREGLO PROPUESTO, NO APLICADO (el usuario pauso):** declarar el generador explicitamente en el
`cmake` del `Full Build`, `-G "Visual Studio 17 2022"`, en lugar de dejar que CMake adivine.
Es un cambio de una linea en `.github/workflows/build-and-test.yml`.

**(4) HALLAZGO QUE EXPLICA UN CABO SUELTO:** la anotacion recurrente
`The process 'C:\Program Files\Git\bin\git.exe' failed with exit code 128`, que aparecia en todos los
runs y estaba anotada como BAJA en la ORQ-X, tiene causa identificada:
`fatal: No url found for submodule path 'external/anyplot' in .gitmodules`. **Hay un submodulo
declarado sin URL.** No rompe el build, pero ensucia cada run.

**LECCION DEL TRAMO:** el `Full Build` ha requerido **tres diagnosticos encadenados** --
`Split-Path` con cadena vacia, el alias `Invoke-History`, y ahora el generador-- y cada arreglo
**destapo el siguiente**. Es el comportamiento esperable de un job que **nunca habia corrido**: no es
un defecto, son todos los defectos acumulados saliendo en fila. Conviene contarlo asi al presupuestar.

**Estado al pausar:** `origin/master` = `5be3201`, sincronizado, arbol limpio salvo la bitacora.
`Unit Tests` en verde **tres runs consecutivos** (369/369). Badge publico **rojo** por el `Full Build`.
**Fase 0: 2 de 4** (`B-01`, `C-10` hechos; `B-02`, `B-21` pendientes).

**Pendientes**
**ALTA** — Aplicar `-G "Visual Studio 17 2022"` al `cmake` del `Full Build` y verificar el run.
**MEDIA** — `B-02` y `B-21` para cerrar la Fase 0.
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** — Arreglar o retirar el submodulo `external/anyplot` sin URL en `.gitmodules`.

**Addenda ORQ-AA a [18] (~08:34) — generador declarado; cuarto intento del `Full Build` en marcha.**
Aplicado el pendiente ALTA de la ORQ-Z. Commit **`4c77df6`** `fix(ci): declarar el generador Visual
Studio en el job Full Build`, pusheado (`origin/master` = `4c77df6`, 0 pendientes).
**Cambio:** `-G "Visual Studio 17 2022"` anadido al `cmake` del `Full Build` (ahora L87), con el
motivo escrito en el propio workflow. **`runs-on: windows-latest`** verificado en ambos jobs, que es
lo que hace correcto ese generador. **El `cmake` del job `Unit Tests` (L35) se dejo INTACTO a
proposito:** funciona porque no instala R, y no se toca codigo que ya pasa.
**Run lanzado: `45033488186`.**
**Expectativa, para no malinterpretar el resultado:** `Unit Tests` tardara ~7 min y ya se sabe que
pasa. Lo relevante es lo que viene despues: si `Configure CMake` supera el generador, el job entrara
**por primera vez en `Build All`**, es decir a compilar NEVEN completo. Ese paso **nunca se ha
ejecutado**, puede tardar bastante mas y **puede destapar un cuarto obstaculo**. Seria la continuacion
normal del patron ya anotado en la ORQ-Z, no una regresion.
**Sin verificar al cerrar.**

**Addenda ORQ-AB a [18] (~08:50) — cuarto fallo del `Full Build`; se deja de arreglar a ciegas.**

**(1) El run `45033488186` FALLO** (`Full Build` 2m56s), de nuevo en `Configure CMake`. Cierra el
"sin verificar" de la ORQ-AA. `Unit Tests` volvio a pasar (6m41s): **cuarto run consecutivo en verde**.
**(2) El arreglo del generador (`4c77df6`) avanzo pero no resolvio.** Error nuevo:
`CMake Error at CMakeLists.txt:2 (project): Generator "Visual Studio 17 2022" could not find any
instance of Visual Studio.` Es decir, el generador ya es el correcto, pero **CMake no encuentra VS en
un runner que lo tiene y donde el job `Unit Tests` compila con el**.

**(3) DECISION DE METODO: gastar un run en diagnostico en lugar de un quinto arreglo a ciegas.**
Commit **`53bbac9`** `chore(ci): diagnosticar que cmake se resuelve en el job Full Build`, pusheado
(`origin/master` = `53bbac9`). **No arregla nada**: imprime `(Get-Command cmake).Source`, la version, y
**todos** los `cmake` del PATH con `Get-Command cmake -All`.
**Motivo de la decision:** los tres arreglos anteriores fueron correctos y necesarios, pero cada uno
trataba el sintoma que destapaba el anterior; este cuarto sintoma **ya no encaja con una causa
evidente**, y seguir adivinando era el quinto intento a ciegas. Un run gratis (repo publico) a cambio
de certeza.

**(4) HIPOTESIS A CONFIRMAR O TUMBAR con ese log:** `Install R` instala **Rtools**, lo pone delante en
el PATH, y **Rtools trae su propio `cmake` de MinGW**, que es el que se ejecuta. Explicaria **las dos
rarezas de una vez**: que sin `-G` eligiera `Unix Makefiles` (tipico de un cmake MSYS/MinGW) y que
con `-G` no sepa consultar la instalacion de Visual Studio.
**Si se confirma, el arreglo real es invocar el `cmake` del runner por ruta completa**, no el primero
del PATH.

**Historial de los cuatro intentos de este job, para no repetir ninguno:**
| # | Sintoma | Arreglo | Resultado |
|---|---|---|---|
| 1 | `Split-Path` con cadena vacia | `R RHOME` (`2309ee8`) | fallo: alias |
| 2 | `Invoke-History` | `R.exe RHOME` (`5be3201`) | **ok**, supero `R_HOME` |
| 3 | Generador `Unix Makefiles` | `-G "Visual Studio 17 2022"` (`4c77df6`) | avanzo, no resolvio |
| 4 | No encuentra VS | **diagnostico** (`53bbac9`) | pendiente de leer |

**Estado al pausar:** `origin/master` = `53bbac9`, sincronizado, 0 pendientes. Badge publico **rojo**.
**Fase 0: 2 de 4.** El run de `53bbac9` **no se verifico**.

**Pendientes**
**ALTA** — Leer el diagnostico del run de `53bbac9` (`gh run view --log-failed --job=<id>` bajado a
fichero) y aplicar el arreglo que indique, probablemente la ruta completa del `cmake` del runner.
**MEDIA** — `B-02` y `B-21` para cerrar la Fase 0.
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** — Submodulo `external/anyplot` sin URL en `.gitmodules` (causa del aviso `git.exe` 128).

**Addenda ORQ-AC a [18] (~09:41) — CAUSA RAIZ CONFIRMADA: el `cmake` que corria era el de Rtools.**

**(1) Cierra el pendiente ALTA de la ORQ-AB.** El run de diagnostico **`45034864398`** (job
`137247671895`) dio la prueba exacta, que alli estaba solo como hipotesis:
`cmake resolved to: C:\rtools44\x86_64-w64-mingw32.static.posix\bin\cmake.exe`
`cmake version    : cmake version 3.30.4`
**El `cmake` ejecutado era el de Rtools**, un binario MinGW estatico que por diseno elige
`Unix Makefiles` y **no sabe consultar una instalacion de Visual Studio**. El paso `Install R`
instala Rtools y deja su `bin` **delante** del CMake del runner en el PATH.

**UNA SOLA CAUSA EXPLICA LOS CUATRO FALLOS** de `Configure CMake`, y explica tambien por que el job
`Unit Tests` nunca tuvo problema: **no instala R**, asi que usa el CMake correcto. Los sintomas
anteriores (`Unix Makefiles` por defecto, y luego "could not find any instance of Visual Studio")
eran dos caras del mismo binario equivocado.

**(2) ARREGLO APLICADO.** Commit **`bdc5827`** `fix(ci): usar el cmake del runner, no el de Rtools`,
pusheado (`origin/master` = `bdc5827`, 0 pendientes). Selecciona **el primer `cmake` del PATH que no
sea de Rtools** (`Get-Command cmake -All` filtrando por ruta) y lo **invoca por ruta completa**, con
`throw` si no encuentra ninguno. Fichero: `.github/workflows/build-and-test.yml`.

**(3) LA DECISION DE METODO QUEDO VALIDADA.** Gastar un run en diagnostico en lugar de intentar un
quinto arreglo fue acertado: **ninguna de las hipotesis previas apuntaba a un `cmake` distinto**, y
cualquier arreglo adicional sobre el generador o sobre `R_HOME` habria fallado igual. **Heuristica
para la proxima vez: cuando dos sintomas distintos no encajan con una causa comun, imprimir que
binario se esta ejecutando antes de seguir tocando sus argumentos.**

**(4) INTENTO FALLIDO DEL PROCESO, con su leccion.** `git add` **fallo en silencio dos veces**: el
`commit` respondia "no changes added to commit" mientras `git status` mostraba el fichero como `M`
y el diff tenia 34 lineas. Se resolvio **separando preparar y confirmar en pasos verificados**
(`git add -- <ruta>`, comprobar `git diff --cached --name-only`, y solo entonces `git commit`).
Es el **quinto** caso del mismo patron en la sesion: **no dar por hecho el efecto de un comando sin
comprobar la senal real.**

**Estado al cerrar:** `origin/master` = `bdc5827`, sincronizado. `Unit Tests` en verde **cinco runs
consecutivos** (369/369). **Fase 0: 2 de 4.** Run del arreglo **lanzado y SIN verificar**.

**Pendientes**
**ALTA** — Verificar el run de `bdc5827`. Si `Configure CMake` pasa, `Build All` compilara NEVEN
completo **por primera vez**; ese paso nunca se ha ejecutado y puede destapar otro obstaculo, lo que
seria continuacion del patron y no una regresion.
**MEDIA** — `B-02` y `B-21` para cerrar la Fase 0.
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** — Submodulo `external/anyplot` sin URL en `.gitmodules`.

**Addenda ORQ-AD a [18] (~11:20) — quinto fallo, pero el arreglo anterior SI funciono; causa nueva.**

**(1) Cierra el pendiente ALTA de la ORQ-AC.** El run **`45037820810`** (commit `bdc5827`, job
`137256848623`) **fallo**, de nuevo en `Configure CMake` (2m31s). Es el **quinto** fallo del job.
**(2) PERO el arreglo de `bdc5827` funciono**, y el log lo prueba:
`Using cmake: C:\Program Files\CMake\bin\cmake.exe` -- ya **no** es el de Rtools.
Conclusion: **el `cmake` de Rtools era una causa real, pero no la unica.** Al eliminarla quedo al
descubierto la siguiente. Esto **valida** el enfoque de ir cerrando causas verificadas una a una.

**(3) CAUSA NUEVA IDENTIFICADA: el orden de los pasos.** El job tenia
`Checkout` -> **`Setup MSVC`** -> **`Install R`** -> `Configure CMake`. El action `setup-r`
**reescribe el PATH** y, al correr **despues** de `setup-msbuild`, desplazaba el entorno de la cadena
de herramientas que este habia preparado. **Por eso este job no veia Visual Studio mientras el job
`Unit Tests`, que nunca instala R, lo encuentra sin ayuda.**

**(4) ARREGLO APLICADO.** Commit **`f3d84e4`** `fix(ci): instalar R antes de MSVC y localizar VS con
vswhere`, pusheado (`origin/master` = `f3d84e4`, 0 pendientes). Dos cambios en
`.github/workflows/build-and-test.yml`:
- **Orden invertido**: `Install R` pasa **antes** de `Setup MSVC`, para que el entorno de MSVC se
  aplique al final. Verificado con el YAML parseado: `Checkout, Install R, Setup MSVC, Configure
  CMake, Build All, Upload Artifacts`.
- **`vswhere`**: localiza la instalacion y, si la encuentra, pasa `-DCMAKE_GENERATOR_INSTANCE`.
  **Decision de diseno:** imprimir ademas lo que `vswhere` reporta, de modo que **un fallo posterior
  distinga "VS no esta" de "CMake no lo ve"**. Es la leccion de la ORQ-AC aplicada: dejar evidencia en
  el log en lugar de volver a conjeturar.

**(5) SE CORRIGIO UNA CELEBRACION PREMATURA DEL USUARIO.** Interpreto la addenda anterior como que el
build ya pasaba; lo confirmado era **la causa raiz**, no el verde. Conviene no dejar que un hallazgo
se lea como un resultado.

**BALANCE HONESTO: seis intentos, cinco fallidos**, pero cada uno elimino una **causa verificada**, no
una conjetura: alias `Invoke-History` de PowerShell, generador `Unix Makefiles`, `cmake` de Rtools, y
ahora el orden de los pasos. Es lo ya anotado en la ORQ-Z: **un job que nunca ha corrido no tiene un
defecto, tiene todos los defectos acumulados saliendo en fila.** No es senal de mal enfoque, es el
coste de haber tenido un CI ciego durante meses.

**Pendientes**
**ALTA** — Verificar el run de `f3d84e4`. Si `Configure CMake` pasa, `Build All` compilara NEVEN
completo **por primera vez**. Si falla, el log ya dira si `vswhere` detecta VS, lo que acota el
siguiente paso sin otro run de diagnostico.
**MEDIA** — `B-02` y `B-21` para cerrar la Fase 0 (sigue **2 de 4**).
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** — Submodulo `external/anyplot` sin URL en `.gitmodules`.

**Addenda ORQ-AE a [18] (~11:40) — CAUSA DEFINITIVA: el runner trae Visual Studio 18, no 2022.**

**(1) Cierra el pendiente ALTA de la ORQ-AD.** Run **`45047604642`** (commit `f3d84e4`, job
`137287081405`) **fallo**, sexto del job. **Pero el diagnostico dio el dato que ninguna hipotesis
alcanzaba**:
`vswhere reports VS at: C:\Program Files\Microsoft Visual Studio\18\Enterprise`
`Using cmake: C:\Program Files\CMake\bin\cmake.exe`
`CMake Error: could not find specified instance of Visual Studio`

**(2) EL RUNNER `windows-latest` YA TRAE VISUAL STUDIO 18, NO 2022.** Se pedia
`-G "Visual Studio 17 2022"`, **una version que no esta instalada**. El error final
(*"could not find **specified** instance"*) venia de la contradiccion entre el generador 17 y el
`CMAKE_GENERATOR_INSTANCE` apuntando a la ruta de VS 18.

**ESTO EXPLICA RETROACTIVAMENTE EL FALLO ORIGINAL:** sin `-G`, CMake no encontraba VS 17 y **recurria
a `Unix Makefiles`**. **Nunca fue un problema de deteccion ni de entorno: era la version equivocada
desde el primer intento.** Los arreglos del `cmake` de Rtools y del orden de los pasos eran correctos
y necesarios, pero ninguno podia resolverlo solo.

**(3) ARREGLO APLICADO.** Commit **`21d1975`** `fix(ci): detectar el generador de Visual Studio en vez
de fijar la version`, pusheado (`origin/master` = `21d1975`, 0 pendientes).
**Decision de diseno, y el motivo importa:** se descarto poner "18" a mano porque **repetiria el error
en la proxima actualizacion de la imagen**. Se consulta `cmake --help`, se extraen los generadores
`Visual Studio N YYYY` que ese CMake ofrece y **se toma el mas nuevo**, con `throw` si no hay ninguno.
Asi el job sobrevive al siguiente cambio de imagen sin tocar nada. Retirado ademas
`CMAKE_GENERATOR_INSTANCE`, que era el que generaba la contradiccion.

**(4) LECCION PRINCIPAL DE TODA ESTA SECUENCIA, y es la mas valiosa de la sesion:**
**una infraestructura compartida cambia bajo los pies sin avisar.** Seis intentos buscaron el fallo en
el codigo del proyecto -- alias de PowerShell, binario de `cmake`, orden de pasos, argumentos del
generador-- cuando la causa estaba en que **GitHub actualizo la imagen del runner**. **Heuristica:
ante un fallo de herramienta que no encaja con ninguna hipotesis del proyecto, preguntar al entorno
que version tiene instalada antes de seguir ajustando como se la invoca.**
Relacionado: el mismo log avisa de que `actions/checkout@v4` y `microsoft/setup-msbuild@v2` corren
forzados sobre Node 24 porque **Node 20 esta deprecado**. Es otra pieza del mismo fenomeno.

**(5) Falso positivo propio, ya conocido:** al verificar la retirada de `'Visual Studio 17 2022'` el
grep dio 1 coincidencia; **esta en un comentario** (L99) que explica por que estaba mal. Se comprobo
explicitamente que la linea empieza por `#`. Es la misma familia de error de la ORQ-U, esta vez
anticipada.

**Estado al cerrar:** `Unit Tests` en verde **seis runs consecutivos** (369/369). `Full Build`: run de
`21d1975` **lanzado y sin verificar**. **Fase 0: 2 de 4.**

**Pendientes**
**ALTA** — Verificar el run de `21d1975`. Si `Configure CMake` pasa, `Build All` compilara NEVEN
completo por primera vez; ese paso nunca se ha ejecutado.
**MEDIA** — `B-02` y `B-21` para cerrar la Fase 0.
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** — Submodulo `external/anyplot` sin URL; avisos de Node 20 deprecado en los dos actions.

**Addenda ORQ-AF a [18] (~11:57) — HITO: `Configure CMake` paso por primera vez. El frente se movio.**

**(1) Cierra el pendiente ALTA de la ORQ-AE.** Run **`45050292681`** (commit `21d1975`, job
`137295584237`): **`Configure CMake` PASO**, por primera vez en toda la historia del job. La
deteccion automatica del generador funciono y eligio **`Visual Studio 18 2026`**, confirmando el
diagnostico de la ORQ-AE. `Unit Tests` verde (6m40s): **septimo run consecutivo**.
**`Build All` fallo**, con `could not create CMAKE_GENERATOR "Visual Studio 18 2026"`.

**(2) CAUSA: un descuido propio, no un defecto nuevo del proyecto.** El paso `Build All` invocaba
`cmake` **a secas**, de modo que **volvia a resolver el de Rtools** (3.30.4), version que no conoce ese
generador ni puede abrir el arbol ya configurado. **Se habia arreglado el paso de configuracion y se
dejo el de compilacion con el mismo defecto.** El arreglo de la ORQ-AC estaba incompleto.

**(3) ARREGLO APLICADO.** Commit **`85e5970`** `fix(ci): usar el mismo cmake en Build All, no el de
Rtools`, pusheado (`origin/master` = `85e5970`, 0 pendientes). El `cmake` elegido se exporta a
`GITHUB_ENV` como `CMAKE_EXE` en `Configure CMake`, y `Build All` lo invoca desde ahi. Asi la
seleccion se hace **una sola vez** y no hay que duplicar la logica entre pasos.
Fichero: `.github/workflows/build-and-test.yml`.

**(4) ERROR PROPIO 1 — ROMPI EL YAML, y la validacion lo detuvo antes del push.** Escribi
`run: & "$env:CMAKE_EXE" ...` y en YAML **un escalar plano que empieza por `&` es un ancla**, no texto:
`ScannerError: while scanning an anchor, line 121`. Se corrigio pasandolo a **bloque escalar**
(`run: |`) con un comentario que explica el motivo en el propio fichero.
**Leccion: validar el YAML antes de cada push de workflow no es ceremonia.** Esta vez evito publicar
un workflow inservible.

**(5) ERROR PROPIO 2 — de metodo.** Lance la **validacion en paralelo** con las dos ediciones que debia
verificar, en el mismo bloque de llamadas, asi que **midio el fichero antes de modificarlo** y reporto
0 coincidencias de un cambio ya aplicado. **Regla: operaciones dependientes van en secuencia; solo las
independientes se paralelizan.** Es pariente de los otros falsos positivos de la sesion.

**Progreso del `Full Build`, cinco causas verificadas y eliminadas:** alias `Invoke-History` ->
generador `Unix Makefiles` -> `cmake` de Rtools en `Configure` -> orden de los pasos -> version de
Visual Studio -> `cmake` de Rtools en `Build All`. **La frontera avanzo de `Configure` a `Build All`**,
que es la primera vez que el job intenta compilar de verdad.

**Estado al cerrar:** run de `85e5970` **lanzado y SIN verificar**. **Fase 0: 2 de 4.**

**Pendientes**
**ALTA** — Verificar el run de `85e5970`. Si `Build All` arranca, sera la **primera compilacion
completa de NEVEN en CI**; puede tardar **mucho mas** que los 3-4 min de los intentos anteriores, asi
que una duracion larga es buena senal, no un cuelgue.
**MEDIA** — `B-02` y `B-21` para cerrar la Fase 0.
**MEDIA** — Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** — Submodulo `external/anyplot` sin URL; Node 20 deprecado en `checkout@v4` y
`setup-msbuild@v2`.

**Addenda ORQ-AG a [18] (2026-11-22, ~12:20-12:35) - La politica del producto cierra el ciclo del CI: los motores no se instalan, se conectan.**

**(1) Cierra el pendiente ALTA de la ORQ-AF, y lo cierra de una forma inesperada.** El run de `85e5970`
llego a `Build All` y fallo con **106 errores de compilacion**, todos de la misma familia:
`control_python.cc(36,10)` y `python_interface.cc(27,10)` con `error C1083: Cannot open include file:
'Python.h'`; `julia_compat.h(18)` con `error C2144`/`C4430`; `julia_interface.cc` con
`error C3861: 'jl_array_ptr_set': identifier not found`.
**Causa raiz: no era un defecto del CI ni del codigo.** El job intentaba compilar `ControlPython` y
`ControlJulia` contra SDKs que no estan instalados en el runner, porque el job heredaba el supuesto de
que "build completo" significa "con los tres motores". Ese supuesto es el que estaba mal.

**(2) EL USUARIO FIJO LA POLITICA DEL PRODUCTO, y eso reencuadra todo lo anterior.**
Textual: *"la idea central es que NEVEN ofrezca todas las conexiones para usar R, Julia o Python, pero
es el usuario el que decide cual o cuales instala. Lo que debemos nosotros asegurar es que el instalador
este preparado para la decision que tomara el usuario, cualquiera sea"*.
Consecuencias registradas como decision vigente:
- Instalar R, Julia o Python es **responsabilidad del usuario**, no una promesa de NEVEN.
- NEVEN ofrece **las conexiones a los tres**; el usuario puede querer uno, dos, los tres o ninguno.
- Lo que NEVEN garantiza es que **instalador y producto funcionen para cualquiera de esas decisiones**.

**(3) ARREGLO APLICADO.** Commit **`7b207f4`** `fix(ci): build only the targets NEVEN owns, without
language engines`, pusheado (`origin/master` = `7b207f4`).
Fichero: `.github/workflows/build-and-test.yml`.
- Job `Full Build` renombrado a **`owned-build`** / "Build NEVEN targets (Release)", con un comentario
  que deja escrita la politica en el propio fichero.
- **Eliminado el paso `Install R`** y con el **todo el andamiaje de siete sesiones**: deteccion de
  `R_HOME` via `R.exe RHOME`, seleccion del `cmake` no-Rtools, propagacion de `CMAKE_EXE` por
  `GITHUB_ENV` y sondeo del generador de Visual Studio. Ese andamiaje existia **solo** para compilar
  los puentes de motores; sin Rtools en el PATH ninguna de esas piezas hace falta.
- `Configure CMake` quedo en **una linea** con `-DSKIP_LANGUAGE_TARGETS=ON`, igual que `unit-tests`.
  `Build` es un `cmake --build` plano.
- Artefactos reducidos a `NEVEN64.dll` y `NEVENRibbon.dll`; se retiro `ControlR.exe` porque ya no se
  construye en ese job.

**(4) Decision de diseno descartada, y el motivo importa.** La opcion de **instalar Julia y Python en
el runner** (que era la via natural para arreglar los 106 errores) se descarto como **activamente
equivocada**: afirmaria que los motores vienen con NEVEN, que es lo contrario del contrato. Tampoco se
elimino el job: construir lo que NEVEN si posee tiene valor propio.

**(5) HALLAZGO NUEVO, pendiente de decidir.** `SKIP_LANGUAGE_TARGETS=ON` no solo omite `ControlR`,
`ControlJulia` y `ControlPython`; un **segundo bloque `if(NOT SKIP_LANGUAGE_TARGETS)`** omite tambien el
target **`Addin`**. Resultado: **el empaquetado del XLL no se ejercita en ningun job**. La bandera
mezcla dos asuntos distintos ("no compilar puentes" y "no empaquetar el add-in") y conviene separarlos.
Senalado al usuario, **no tocado**.

**(6) Acierto de metodo, por contraste con los falsos positivos de la sesion anterior.** Antes de
recortar los artefactos se verifico con un grep el `OUTPUT_NAME` real en `src/Core/CMakeLists.txt:36`
(`NEVEN64`) y `src/Ribbon/CMakeLists.txt:61` (`NEVENRibbon`), en vez de asumir los nombres. El YAML se
valido con `yaml.safe_load` **antes** del `git add`, y el staging se comprobo con
`git diff --cached --name-only`.

**(7) LECCION PRINCIPAL, y es incomoda.** Siete arreglos consecutivos persiguieron que CI compilara los
puentes de motores, cuando **la politica del producto hacia ese objetivo innecesario**. El trabajo
tecnico fue correcto en cada paso y el diagnostico de cada causa sigue siendo valido, pero la meta no
estaba validada. **Heuristica: antes de invertir varias sesiones en hacer funcionar una pieza de
infraestructura, confirmar que lo que esa pieza promete es lo que el producto quiere prometer.**

**(8) Workflow lanzado: `wf_25c82a5f4d7a77c0`** (`instalador-motores-opcionales`). Objetivo: averiguar
primero con evidencia (fichero y linea) que hace hoy NEVEN en las **8 combinaciones** de motores
presentes/ausentes, y despues cerrar las brechas para que el instalador quede preparado para cualquiera.
Puntos de partida en el brief: `src/Install/` (`Install-NEVEN.ps1`, `NEVEN-Setup.nsi`,
`neven-languages.json`, `packages-manifest.json`), `src/Core` (LanguageManager), `src/Ribbon`,
`src/TaskPane`, `src/startup`, mas la ontologia P1-P4 y el informe de auditoria.
**Tres decisiones abiertas, reservadas al usuario** (el brief prohibe elegir por el):
deteccion automatica de motores frente a seleccion explicita en el instalador; si las acciones de un
motor ausente se ocultan, se deshabilitan o quedan visibles con mensaje; y si la eleccion se persiste en
configuracion y se puede cambiar sin reinstalar.

**Estado al cerrar:** `7b207f4` pusheado; run de `owned-build` **lanzado y sin verificar**.
`unit-tests` en verde **ocho runs consecutivos** (369/369). **Fase 0: 2 de 4.**
Workflow `wf_25c82a5f4d7a77c0` **esperando que el usuario apruebe los pasos** del paso `create-workflow`.

**Pendientes**
**ALTA** - Aprobar o ajustar los pasos del workflow `wf_25c82a5f4d7a77c0` y responder sus tres
decisiones abiertas; sin eso el trabajo del instalador no arranca.
**ALTA** - Verificar el run de `owned-build` para `7b207f4`. Ahora deberia compilar solo targets propios.
**MEDIA** - Decidir si se desacopla `SKIP_LANGUAGE_TARGETS` para que CI si ejercite el empaquetado del
XLL (target `Addin`).
**MEDIA** - `B-02` (runner de pytest, 410 tests) y `B-21` (27 especificaciones) para cerrar la Fase 0.
**MEDIA** - Los 10 mensajes con U+FFFD de `basic_functions.cc`; matizar `SEC-10` en el informe.
**BAJA** - Submodulo `external/anyplot` sin URL; Node 20 deprecado en `checkout@v4` y `setup-msbuild@v2`;
borrar las 5 copias `.bak-*` de la bitacora (~2.5 MB) y el directorio `$reportPath/` (`LAY-17`).

**Delta ORQ-AG (~12:40):** plan del workflow wf_25c82a5f4d7a77c0 **aprobado** como `neven-motores-opcionales`: setup -> investigacion -> decisiones -> plan -> ciclo-implementacion (repeat, max 2 pasadas, para cuando `review.json` da APPROVED) -> merge.
El veredicto se escribe en `f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\motores-opcionales\review.json`.
Queda sin efecto la linea de la ORQ-AG que decia que esperaba aprobacion; el pendiente ALTA pasa a responder las tres decisiones abiertas en el paso `decisiones`.

**Delta ORQ-AG (~12:50):** el usuario pidio **pausa**. wf_25c82a5f4d7a77c0 quedo en estado **paused durante el paso `investigacion`** (sesion `sess_8d483ba9`); `create-workflow` y `setup` completados, el resto pendiente. La pausa cancela el turno en vuelo, asi que la investigacion puede haber perdido trabajo parcial.
Nada implementado y **checkout principal intacto**. Para continuar: `update_workflow` con `status: running`; para descartar, `aborted` y borrar el worktree `.worktrees\motores-opcionales` y la rama `motores-opcionales`.

**Delta ORQ-AG (~13:00):** el usuario pidio continuar. `wf_25c82a5f4d7a77c0` **reanudado y verificado en `running`**; el paso `investigacion` sigue en **su misma sesion** `sess_8d483ba9`, asi que conserva el contexto que tenia antes de la pausa. Proximo hito: el paso `decisiones` le consultara al usuario las tres decisiones abiertas.
**ERROR PROPIO, detectado al leer el final de esta bitacora y ya reparado:** la delta de las ~12:40 se escribio corrupta. En PowerShell, **dentro de comillas dobles el acento grave es caracter de escape**: `` `n `` se volvio salto de linea (`neven-motores-opcionales` quedo partido como `even-...`) y `` `r `` retorno de carro (`review.json` quedo como `eview.json`). Reparado con `String.Replace` sobre los dos fragmentos, verificando el recuento de lineas (1415 -> 1413, las 2 roturas eliminadas).
**Regla nueva: todo texto de bitacora que contenga acentos graves se escribe con comillas simples o here-string `@'...'@`, nunca con comillas dobles.** Es la misma familia de los falsos positivos de la sesion: la herramienta hizo lo que le pedi, no lo que quise decir.
**Delta ORQ-AG (~13:15) - cierra el pendiente ALTA del run de `7b207f4` y abre uno nuevo.** Run `45055456135`: `Unit Tests` verde (**noveno consecutivo**, 369/369) y los **106 errores de motores desaparecieron**, asi que el cambio de politica funciono. Pero `owned-build` **fallo en el paso `Build`** con una causa nueva y unica: `error C1083: Cannot open include file: 'RJ2XCLRibbon_i.h'` en `src\Ribbon\dllmain.cpp(22,10)`, `src\Ribbon\ribbon.cc(22,10)` y `src\Ribbon\ribbon_connect.cc(21,10)`.
**CAUSA RAIZ, y no es del CI sino de reproducibilidad del repositorio:** `RJ2XCLRibbon_i.h` lo genera MIDL desde `src\Ribbon\RJ2XCLRibbon.idl`, esta **ignorado** por `src/Ribbon/.gitignore:24` (`*_i.h`) por ser artefacto de build, y **el build nunca lo genera**. En la maquina del usuario existe como resto de una ejecucion manual previa de MIDL, por eso compila localmente; **en un clon limpio el Ribbon no se puede construir**. Es la primera vez que el Ribbon se compila en CI y por eso aflora ahora. Inconsistencia relacionada: el `.tlb`, tambien artefacto binario, **si** esta trackeado (`git ls-files src/Ribbon`).
**DECISION DEL USUARIO: "mantengamos un mismo arbol".** No se lanza workflow en paralelo para el Ribbon; espera a que `wf_25c82a5f4d7a77c0` termine, para no tener dos ramas sobre el mismo arbol ni un merge con conflictos evitables. **Pendiente ALTA para despues del workflow de motores:** decidir entre (a) que CMake invoque MIDL sobre el `.idl` como parte del build, correcto en principio pero toca el build, o (b) trackear el header generado como ya se hace con el `.tlb`, inmediato pero versiona un artefacto derivado. **No elegir sin el usuario.** Estado del workflow: `running` en `investigacion`, artefactos vacios y rama `motores-opcionales` sin commits sobre `7b207f4`, que es lo esperado.
**Delta ORQ-AG (~13:30) - la investigacion de motores opcionales termino y reencuadra el problema: NO es de mensajes, es de CORRECCION.** Informe de 566 lineas en `f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\motores-opcionales\investigacion.md` (7 preguntas con fichero y linea, 26 brechas en 7 subsistemas, 34 invariantes; ningun fichero del producto modificado). **CAUSA RAIZ, no documentada antes:** las claves de lenguaje estan **fijas** en la tabla estatica `funcTemplates` (`Core\src\basic_functions.cc`: `NevenX.R`=`RJ_Call_Generic(0)` L2147, `NevenX.J`=1 L2160, `NevenX.P`=2 L2173; igual `NEVEN.Chart.*` L2504/2510/2516 y `NEVEN.Pluto.Data`=`CallLanguage(1)` L842), pero `language_services_` es un `std::vector` que **solo contiene los motores configurados** y se indexa por posicion (`LanguageManager.cc` L54-59). **Con R ausente y Julia presente, la posicion 0 es Julia: `=NevenX.R(...)` se ejecuta en Julia** y el usuario ve un error de sintaxis de Julia sobre un nombre de proceso de R; con un solo motor, las claves 1 y 2 caen fuera de rango y la celda muestra el literal `"invalid language key"` (`LanguageManager.cc` L80).
**Veredicto de las 8 combinaciones: 1 soportada** (los tres motores), **3 parciales** (casos sin Python, solo R, y ninguno) y **4 NO soportadas** por despacho al motor equivocado: sin Julia -> `NevenX.J` va a Python; sin R -> `NevenX.R` va a Julia o a Python segun lo que quede en la posicion 0 (con Julia sola, los ~90 procedimientos de `libreria\R` quedan inalcanzables sin aviso). **Dato favorable:** el TaskPane ya se comporta bien porque **sondea pipes** en vez de confiar en el config (`_discover_pipe` / `/api/engines`, 503 `"<lang> engine not available"`); solo le falta aplicar ese estado para deshabilitar lo inejecutable.
**ESTADO: paso `decisiones` EN PAUSA esperando al usuario** (sesion `sess_1d321b7b-2281-4681-86d3-87e3e6801d10`; responder con `send_message` a ese sessionId). Estado real del codigo para cada decision: **(a)** hoy detecta y no pregunta (`Find-R` L136, `Find-Julia` L200, `Find-Python` L274) pero escribe solo `home`, **nunca `enabled`** (L2040-2051), y el NSIS ninguna de las dos; **(b)** el Ribbon no tiene `getEnabled`/`getVisible` en ningun boton y añadirlos obliga a `INV-RIBBON-01` en sus tres patas, mientras las formulas de Excel **no admiten eleccion**: no se pueden ocultar ni re-registrar tras `xlAutoOpen` (`INV-CORE-01`), asi que ahi solo cabe "visible con mensaje"; **(c)** la infraestructura existe y esta **desconectada**: `NEVEN.<Lang>.enabled` lo lee el XLL (`language_service.cc` L65-70), lo escribe el TaskPane (`neven_http_server.py` L4544-4600) y lo escribe el Ribbon (`ribbon_connect.h` L131-168, **sin boton que lo invoque**), con efecto al reiniciar Excel (`INV-CMN-01`).
**Delta ORQ-AG (~14:15) - DECISION DEL USUARIO sobre el punto (b); resuelve la tension de la vuelta anterior.** El usuario propuso primero *"dejar listo para que el usuario instale, eso forzara al usuario a instalarlos todos, sin que nosotros modifiquemos"*. Se le objeto con evidencia que **hoy el codigo no fuerza nada**: sin R, `=NevenX.R(...)` se ejecuta en Julia y devuelve un error de sintaxis **de Julia** sobre un nombre de proceso de R (`basic_functions.cc` L2147 contra `LanguageManager.cc` L54-59); con cero motores la instalacion termina sin error y el Ribbon afirma que los tres estan disponibles. **Un prerrequisito que no se comprueba no es prerrequisito, es una trampa:** el usuario no deduce "me falta R", deduce "NEVEN esta roto". El usuario lo acepto: *"esos mensajes si los acuerdo, es necesario que el usuario se entere que le faltan piezas para poder usar el 100% de la herramienta"*.
**QUEDA DECIDIDO:** los motores **siguen siendo opcionales** (el 100% de la herramienta requiere los tres, pero se puede usar una parte con lo que haya) y ante un motor ausente **se informa al usuario**; **nunca ocultar en silencio**, porque ocultar le impide enterarse de que le faltan piezas. En las formulas de Excel es ademas la unica via tecnica posible (`INV-CORE-01`: no se pueden ocultar ni re-registrar tras `xlAutoOpen`). **El despacho al motor equivocado NO es una opcion de diseno sino un defecto de correccion**, y se repara en cualquier escenario.
**SIGUEN ABIERTAS (a) y (c)** del paso en pausa `decisiones` (`sess_1d321b7b-2281-4681-86d3-87e3e6801d10`): deteccion automatica frente a seleccion explicita en el instalador, y si la eleccion se persiste en configuracion y se puede cambiar sin reinstalar. **Pendiente ALTA:** obtener esas dos respuestas y trasladar las tres al paso con `send_message`. El alcance del workflow **no cambia**, asi que no hace falta `replace_remaining`.
**Delta ORQ-AG (~14:30) - DECISIONES (a) y (c) DEL USUARIO; las tres quedan cerradas y trasladadas al paso `decisiones`.** **(a) Detectar e informar, con enlaces oficiales:** el instalador detecta los motores, le muestra al usuario que encontro y que falta, y **le da la oportunidad de instalar lo que falte entregandole los vinculos oficiales de descarga**. NEVEN **no descarga, no instala y no empaqueta** ningun motor: solo informa y enlaza (URLs oficiales fijas en HTTPS, sin ejecutar instaladores de terceros). El resultado de la deteccion debe quedar escrito como **`enabled`**, no solo como `home`, que es el defecto de `Install-NEVEN.ps1` L2040-2051 por el que hoy la deteccion no surte efecto. **(c) Si, la configuracion se guarda** y se puede cambiar **sin reinstalar NEVEN**, con efecto al reiniciar Excel (`INV-CMN-01`); se conecta la infraestructura ya existente y desconectada (`language_service.cc` L65-70 lee, `neven_http_server.py` L4544-4600 escribe, `ribbon_connect.h` L131-168 escribe sin boton).
**Trasladado al paso en pausa** (`sess_1d321b7b-2281-4681-86d3-87e3e6801d10`) con `send_message`, incluyendo las tres decisiones, el recordatorio de que **el despacho al motor equivocado es la prioridad mas alta del plan** por ser incorreccion silenciosa, y las restricciones vigentes del brief. **Punto menor delegado al plan con restriccion:** si el usuario instala un motor desde el enlace durante la instalacion, el plan decide si se vuelve a detectar en la misma ejecucion o si se habilita despues, pero **nunca puede exigir reinstalar NEVEN**, lo cual se deriva de (c).
**Pendiente ALTA:** verificar que el paso reanudo y produjo el plan. Despues del workflow sigue el pendiente del Ribbon: `RJ2XCLRibbon_i.h` generado por MIDL e ignorado por git, con las dos opciones (MIDL desde CMake, o trackear el header como el `.tlb`) aun sin elegir.
**Delta ORQ-AG (~14:40) - cierra a medias el pendiente ALTA anterior.** El paso `decisiones` **reanudo** tras recibir las tres respuestas y confirmo por notificacion que quedaron resueltas, dejando el texto confirmado en su salida para el paso de planificacion. Pero el estado verificado con `inspect_workflow` es: **`decisiones` sigue en `running` y `plan` sigue en `pending`**. El workflow esta en `running`, `create-workflow`/`setup`/`investigacion` completados, rama `motores-opcionales` sin commits sobre `7b207f4`.
**ERROR PROPIO, septima vez del mismo patron en estas sesiones:** le dije al usuario que "el workflow avanzo al paso `plan`" **basandome en la notificacion de exito del paso, sin medir el estado real**; el arbol de nodos mostraba lo contrario. La notificacion de un paso informa de lo que ese paso cree haber terminado, **no de que el run haya avanzado al siguiente nodo**. **Regla: afirmar progreso de un workflow solo despues de `inspect_workflow`, nunca desde la notificacion.**
**Pendiente ALTA:** verificar que `plan` arranca y produce el plan. **Pendiente MEDIA:** tras el workflow, elegir para el Ribbon entre MIDL desde CMake o trackear `RJ2XCLRibbon_i.h` como el `.tlb`.
**Delta ORQ-AG (~14:55) - cierra la primera mitad del pendiente ALTA anterior, esta vez midiendo antes de afirmar.** Estado verificado con `inspect_workflow`: `decisiones` **completado** (su salida guarda el texto `DECISIONES CONFIRMADAS` con las tres respuestas) y **`plan` en `running`** (sesion `sess_f9b9a1c0-ea41-4167-aebc-b6486fe65941`). Van **4 de 7 pasos**; faltan `ciclo-implementacion` (hasta 2 pasadas) y `merge`. **Nada implementado:** `git log 7b207f4..motores-opcionales` devuelve vacio y la rama apunta al mismo commit que `master`. Aviso: el campo "Pause reason" de `inspect_workflow` queda **obsoleto** tras reanudar (seguia diciendo que `decisiones` esperaba input mientras el run estaba en `running`); no usarlo como senal de estado, solo el arbol de nodos.
**Operativa para cerrar sesion sin perder nada:** el worktree, la rama y el informe persisten en disco y el run sigue por su cuenta, pero **NO borrar `.worktrees\motores-opcionales` ni la rama `motores-opcionales` mientras el run este vivo**. Respuesta a "estamos listos?": **no**. Falta el plan, el ciclo de implementacion y revision, el merge, la decision del Ribbon (badge rojo y Ribbon no construible desde un clon limpio hasta entonces) y cerrar la Fase 0, que va 2 de 4.
**Delta ORQ-AG (~21:25) - el run de motores opcionales MURIO en la planificacion; abortado y relanzado.** **Diagnostico medido, no supuesto:** a las 21:21 el paso `plan` seguia en `running` desde las ~14:40, con **6 h 40 min sin un solo fichero modificado** en el worktree, sin artefacto de plan y con `git status` limpio; el ultimo fichero escrito seguia siendo `investigacion.md` de las 14:00. **Causa probable: la maquina se suspendio** (es el mismo fenomeno que mato cuatro workflows en sesiones anteriores por reinicios del entorno). **LECCION: el estado `running` de un workflow NO prueba que este vivo; comprobar la hora de modificacion de los ficheros antes de dar un run por activo.**
**Accion, con el usuario confirmando ("abortemos y relanzamos"):** `wf_25c82a5f4d7a77c0` **abortado**. Verificado que **nada caro se perdio**: worktree `.worktrees\motores-opcionales` vivo, rama `motores-opcionales` en `7b207f4` sin commits, `investigacion.md` intacto (566 lineas, 39.846 bytes) y checkout principal con sus ficheros sin commitear. Las tres decisiones del usuario sobrevivieron **porque estaban escritas en esta bitacora**, no solo en la salida capturada del paso abortado, que si se perdio.
**Relanzado `wf_42b310a1add0b68b`** (`motores-opcionales-replan`). El brief **empieza por la planificacion**, ordena leer `investigacion.md` sin rehacerla, lleva las tres decisiones y la prioridad maxima del defecto de claves fijas, manda **reutilizar el worktree existente sin crear otro**, y añade una restriccion nueva aprendida del fallo: **commitear de forma incremental** para que una interrupcion cueste poco. **Pendiente ALTA:** aprobar los pasos que proponga `create-workflow`.
**Delta ORQ-AG (~21:28) - CORRECCION: el diagnostico "el run murio" de la delta de las ~21:25 ERA FALSO. Dejar constancia porque esa delta afirma lo contrario y no se modifica.** El paso `plan` del run abortado **si estaba vivo y termino su trabajo**: escribio `f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\motores-opcionales\plan.md` (**32.412 bytes, 21:22:52**) y `task.json` (621 bytes, 21:23:02, con `FEAT-001..FEAT-004`) **justo en el momento en que yo abortaba el run**. La maquina habia estado **suspendida**, no muerta: al despertar, el paso reanudo y completo. **No se perdio nada porque los artefactos persisten en disco**, pero el aborto fue innecesario.
**ERROR PROPIO, octava vez del mismo patron y la mas instructiva:** medi en un instante (21:21), vi "ningun fichero modificado en 6 h 40 min" y **concluí muerte a partir de ausencia de escrituras recientes**, que es la firma de una **suspension**, no de un proceso muerto. Y lo hice **90 segundos antes** de que el paso publicara su resultado. **Reglas que se derivan: (1) ausencia de actividad reciente no prueba muerte cuando la maquina pudo suspenderse; (2) antes de una accion irreversible como abortar, esperar y medir dos veces separadas en el tiempo; (3) el coste de esperar era cero y el del aborto era irreversible, asi que la asimetria exigia esperar.**
**Accion correctiva, ya aplicada:** `send_message` al paso `create-workflow` del run nuevo `wf_42b310a1add0b68b` (`sess_80f2566b-edba-47f7-8781-b66bfe045913`) avisando de que **la planificacion ya esta hecha** y que debe diseñar pasos para **implementar `plan.md`, no para replanificar**. El plan ya resolvio tambien el punto menor que el brief dejaba abierto (reconfiguracion sin reinstalar, via un modo `-ConfigureOnly` en `Install-NEVEN.ps1`). **Decisiones de diseno que el plan fija:** despacho **por nombre** con el `GetLanguageService(const std::string&)` existente (`LanguageManager.cc` L61-68) en vez de por indice, descartando rellenar huecos en el vector porque `GetServices()` alimenta el registro de prefijos (`excel_api_functions.cc` L129); motivo del fallo visible en la celda por `INV-CORE-01`; un unico detector en el instalador; el servidor HTTP como unico escritor de `enabled` y el Ribbon solo como informador.
**Delta ORQ-AG (~21:35):** plan del run `wf_42b310a1add0b68b` **aprobado** como `motores-opcionales`, con cuatro nodos: `prep` -> `plan` -> `build-loop` (repeat, max 2 pasadas, para cuando `review.json` da APPROVED, con `code` y `review` dentro). Estado verificado: **`create-workflow` y `prep` completados**, `plan` en `running` (`sess_c73b35af-95c6-44ff-9551-840d4776c887`), `build-loop` pendiente. `prep` confirmo worktree limpio en `7b207f4` sin commits propios y los tres artefactos (`investigacion.md`, `plan.md`, `task.json`) intactos.
**El plan aprobado conservo un paso `plan` pese al aviso**, asi que se le envio `send_message` a su sesion pidiendole **validar `plan.md` contra la investigacion y las tres decisiones, y ajustarlo solo donde haya hueco, contradiccion o invariante en riesgo, sin reescribirlo**; y que verifique con cuidado que repara el despacho por claves fijas y que ninguna de las 8 combinaciones queda con fallo silencioso. **Pendiente ALTA:** que `plan` confirme y arranque `build-loop`; medir con horas de modificacion de ficheros antes de dar por muerto cualquier paso lento, por la leccion de las 21:28.
**Delta ORQ-AG (~21:36):** comprobado **con evidencia, no con la etiqueta de estado**, que `plan` esta vivo: a las 21:35:26 el fichero `plan.md` habia **crecido de 32.412 a 42.434 bytes** (21:33:54) y existia un `context.json` nuevo de 8.239 bytes (21:34:41). O sea que el paso **hizo lo que se le pidio**: amplio el plan en unos 10 KB en vez de reescribirlo. El worktree sigue limpio y sin commits propios, lo correcto antes de `build-loop`; es en ese ciclo donde deben empezar a aparecer commits incrementales.
**Delta ORQ-AG (~22:10) - HITO: `wf_42b310a1add0b68b` COMPLETADO con veredicto APPROVED. Motores opcionales implementados en la rama `motores-opcionales`, 11 commits, SIN merge y SIN push.** Commits de `e64cce0` a `8e34a27` sobre `7b207f4`, arbol limpio: `e64cce0` despacho de motores estaticos **por nombre y no por indice** (la causa raiz) + `e9a8602` suite de las 8 combinaciones; `ad972d4`/`5186516`/`77f359c` instaladores, con el modo **`-ConfigureOnly`** y deteccion en NSIS; `8802c3c`/`4ce3e9b` servidor y TaskPane informando motivo por motor sin ocultar nada; `afff0bb` header del IDL; `09f1349` boton Motores en el Ribbon; `427bddc` nuevo `src/docs/MOTORES_OPCIONALES.md` con la tabla de las 8 combinaciones y actualizacion de la ontologia **P2** (endpoints `/api/engines/config`, unico escritor en caliente) y **P4** (`INV-BLD-04`, `motores_default`); `8e34a27` cierra los 12 hallazgos de la primera revision. **Verificacion reportada por los pasos: ctest 425/425, EngineMatrix 53/53, pytest 47, NEVENRibbon compila, `node --check`, parseo del .ps1 y de los dos YAML.** Las dos comprobaciones exigidas pasan: **cero claves de lenguaje numericas fijas** en `basic_functions.cc` y **ninguna de las 8 combinaciones deja fallo mudo** en la celda.
**ERROR PROPIO corregido por el trabajo del run, y conviene registrarlo porque la delta de las ~13:15 afirma otra cosa:** dije que `RJ2XCLRibbon_i.h` "el build nunca lo genera". **Falso.** `src/Ribbon/CMakeLists.txt` **si invocaba MIDL**, pero generaba el header con el nombre **`NEVENRibbon_i.h`** mientras `ribbon.cc` y `ribbon_connect.cc` incluyen **`RJ2XCLRibbon_i.h`**: era un **desajuste de nombre**, y el fichero suelto en el arbol del usuario enmascaraba el fallo. Arreglado en `afff0bb` con 6 lineas. **Consecuencia: la decision pendiente del Ribbon (MIDL desde CMake frente a trackear el header) queda SIN OBJETO**, ninguna de las dos opciones que le plantee al usuario era la correcta.
**Pendientes.** **ALTA** - decidir el merge de `motores-opcionales` a `master` y el push; al hacerlo, `owned-build` deberia **ponerse verde** por primera vez gracias a `afff0bb`. **ALTA** - tras el merge, borrar el worktree `.worktrees\motores-opcionales` y la rama. **MEDIA** - los **8 hallazgos no bloqueantes** de `review.md`, el principal: la precedencia de `preferences.auto_start_engines` sobre `enabled` sin que el instalador la refresque. **MEDIA** - `makensis` sigue abortando en la linea 62 por `Dist/` sin poblar, igual que en la base; el bloque NSIS nuevo se compilo aparte con exit 0. **MEDIA** - `B-02` y `B-21` para cerrar la Fase 0.
**Delta ORQ-AG (2026-11-23 ~14:30) - HITO: motores opcionales VERIFICADO POR MI, MERGEADO Y PUSHEADO. `origin/master` = `8e34a27`.** **Verificacion propia, no del reporte del paso:** configure + build de `NEVEN_Core`/`rj2xcl_tests`/`mock_engine_backend` en Release y `ctest` en el worktree. Primera corrida **424/425**, con un unico fallo: `RepoHygieneTests.DeadCode_PycacheDirectory_DoesNotExist`, causado por los **cuatro `__pycache__`** que dejaron las corridas de pytest de los pasos (ignorados por git, por eso el arbol estaba limpio). Borrados, segunda corrida **425/425, 0 fallos, exit 0, 12,15 s**. **No era regresion**, pero deja un roce real: **ese test nuevo falla si se corre pytest y despues ctest en el mismo arbol**, y conviene anotarlo porque volvera a pasar.
**Merge `--ff-only` de `motores-opcionales` a `master`:** `7b207f4..8e34a27`, **33 ficheros, +2404/-195**, con `src/Common/engine_availability.{h,cc}`, `src/docs/MOTORES_OPCIONALES.md`, `src/tests/engine_matrix_tests.cc` y `src/tests/test_engine_availability.py` como ficheros nuevos. Antes del merge se comprobo que **ninguno de los 13 ficheros sin commitear del checkout principal intersecta con los 33 de la rama**, asi que el ff era seguro. Pusheado: `7b207f4..8e34a27 master -> master`, 0 commits por delante. **Limpieza:** rama `motores-opcionales` borrada, worktree **desregistrado** (`git worktree list` solo muestra el principal) y `.agents\tmp` borrado; el **directorio vacio** `.worktrees\motores-opcionales` **no se pudo borrar** porque un proceso lo tiene tomado (0 entradas dentro, inocuo, se borra al reiniciar la sesion).
**Pendientes.** **ALTA** - verificar el run de CI **`45259094722`** (commit `8e34a27`), lanzado y `in_progress`; es la primera vez que `owned-build` puede ponerse verde, gracias al arreglo del nombre del header en `afff0bb`. **MEDIA** - los **8 hallazgos no bloqueantes** de `review.md`, el principal la precedencia de `preferences.auto_start_engines` sobre `enabled` sin que el instalador la refresque. **MEDIA** - `makensis` sigue abortando en la linea 62 por `Dist/` sin poblar, igual que en la base. **MEDIA** - `B-02` y `B-21` para cerrar la Fase 0. **BAJA** - borrar el directorio vacio del worktree y las 5 copias `.bak-*` de la bitacora.
**Delta ORQ-AG (~14:50):** el run de CI **`45259094722`** (commit `8e34a27`) sigue **`in_progress`**; `Unit Tests` arranco a las 20:24:50 UTC y `owned-build` no ha empezado porque depende de el. Sin veredicto todavia, asi que el pendiente ALTA de verificarlo queda abierto.
**Lanzado `wf_8bbd82fedeb8cd93`** (`motores-hallazgos-revision`) para cerrar los **8 hallazgos no bloqueantes** de `review.md`. Se eligio como siguiente paso porque son defectos en codigo **ya mergeado a master**, no deuda futura, y el principal es de comportamiento: la precedencia de `preferences.auto_start_engines` sobre `enabled` puede **anular la decision del usuario** sobre que motores habilitar sin que el instalador la refresque, es decir la promesa recien implementada fallando por otra via. Se le sumo el defecto que el orquestador verifico por su cuenta: el falso positivo de `RepoHygieneTests.DeadCode_PycacheDirectory_DoesNotExist` cuando se corre pytest y despues ctest en el mismo arbol, con la exigencia de que la verificacion ejecute esa secuencia. El brief **prohibe push y merge**: los decide el orquestador con el usuario, como en el run anterior. Worktree nuevo sobre `8e34a27`.
**Dato de entorno util para la proxima sesion:** en esta maquina **`cmake` y `ctest` NO estan en el PATH**; viven en `C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin` (cmake 3.31.6-msvc6). Ademas, **los comandos largos de varias lineas se truncan o se cancelan** en esta terminal: la via fiable es escribir un `.ps1` temporal y ejecutarlo con `powershell -NoProfile -File`, que es como se consiguio la corrida limpia de los 425 tests.
**Delta ORQ-AG (~15:00):** avance del run `45259094722`: **`Unit Tests` completado en verde** (decimo run consecutivo) y **`owned-build` ya `in_progress`**, que es la primera vez que ese job llega a ejecutarse tras el arreglo del nombre del header del IDL en `afff0bb`. Pendiente ALTA sigue abierto hasta conocer su conclusion: si termina en `success`, el badge publico pasa a verde y se cierra el asunto del Ribbon; si falla, el log dira si quedan dependencias de MIDL o de empaquetado del `Addin` sin resolver.
**Delta ORQ-AG (~15:10):** el usuario aprobo los pasos y `wf_8bbd82fedeb8cd93` arranco como **`cierre-hallazgos-motores-opcionales`**: `setup` -> `bucle-cierre` (repeat, max 2 pasadas, con `implementa` de `wf-coder` y `revisa` de `semantic_reviewer`, para cuando `f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\cierre-hallazgos-motores\review.json` de verdict=APPROVED). `setup` completado: worktree **`.worktrees\cierre-hallazgos-motores`**, rama `cierre-hallazgos-motores`, base `8e34a27`. **No borrar ese worktree ni su rama mientras el run este vivo.**
**CI:** `owned-build` del run `45259094722` sigue `in_progress` tras varios minutos. Es lo esperado, porque construye **todos los targets propios** y no solo nucleo mas tests como `Unit Tests`; una duracion larga ahi es buena senal y no un cuelgue. **Recordatorio de la leccion de ayer: no dar el job por colgado sin medir dos veces separadas en el tiempo.** Pendiente ALTA: su conclusion.
**Delta ORQ-AG (~15:30) - HITO DOBLE: el CI entero paso por primera vez y el cierre de hallazgos quedo APPROVED.** **(1) Cierra el pendiente ALTA del run `45259094722`** (commit `8e34a27`): **`conclusion: success`**, con `Unit Tests` verde y **`owned-build` verde por primera vez en la historia del proyecto**, gracias al arreglo del nombre del header del IDL en `afff0bb`. **El badge publico pasa a verde y el asunto del Ribbon queda cerrado.** **(2)** `wf_8bbd82fedeb8cd93` completado con veredicto **APPROVED** (`.agents\tasks\cierre-hallazgos-motores\review.json`): los **8 hallazgos cerrados**, 7 en codigo y 1 por via documental con justificacion que el revisor acepto. **5 commits en la rama `cierre-hallazgos-motores`** sobre `8e34a27`, arbol limpio, **sin push ni merge**: `1c00254` (`enabled` manda sobre `auto_start_engines` y `home` deja de perderse), `6225305` (distinguir servidor caido de motor ausente y anotar el desactivado), `aeef95f` (documentar que familias llevan el motivo), `6e16cdd` (el test de higiene pregunta a git y no al disco), `dac6156` (blindar el script desplegado y dar cobertura al `.nsi`).
**Verificacion propia, no del reporte: 426/426, 0 fallos, 10,73 s**, con `CONFIGURE_EXIT=0`, `BUILD_EXIT=0`, 0 errores de compilacion y **los 5 `__pycache__` presentes en el arbol a proposito**: el arreglo del test de higiene funciona. Se uso la via fiable de escribir un `.ps1` y ejecutarlo con `powershell -NoProfile -File`, porque los comandos largos en linea se truncan en esta terminal.
**HALLAZGO NUEVO DE SEGURIDAD, el mas importante de los 10 que deja la revision:** el resto de `$INSTDIR` **sigue heredando `Authenticated Users:(M)`** sobre ficheros que NEVEN ejecuta, es decir que **cualquier usuario autenticado de la maquina puede reemplazar un script que NEVEN va a ejecutar**: vector de escalada de privilegios, de la misma familia que el puerto 5555 de la auditoria. Relacionados: el `icacls` nuevo **no comprueba su codigo de salida** y falla en silencio; `config_manager.Preferences` es un **tercer escritor** de `auto_start_engines` con default `["python"]` que ni la tabla ni P2 reconocen; el doc dice 425/426 tests; y `Check-NSISSyntax.ps1` **no lo invoca ningun build ni el CI**, asi que su cobertura no se ejecuta nunca. **Pendientes. ALTA** - decidir con el usuario el merge de `cierre-hallazgos-motores` (recomendacion dada: mergear ya, porque los 10 hallazgos son no bloqueantes) y despues **atacar las ACL como trabajo propio de seguridad**, no de arrastre. **MEDIA** - `B-02` y `B-21` para cerrar la Fase 0. **BAJA** - borrar el directorio vacio `.worktrees\motores-opcionales` y las 5 copias `.bak-*`.
**Delta ORQ-AG (~15:45) - cierra el pendiente ALTA del merge: `cierre-hallazgos-motores` MERGEADO Y PUSHEADO. `origin/master` = `dac6156`.** Merge `--ff-only` de `8e34a27` a `dac6156`, **12 ficheros, +631/-67**, con dos nuevos: `src/Install/Check-NSISSyntax.ps1` y `src/tests/test_configure_only.py`; tocados ademas `Install-NEVEN.ps1`, `NEVEN-Setup.nsi`, `start_studio.py`, `taskpane.js`, `MOTORES_OPCIONALES.md`, `repo_hygiene_tests.cc`, `test_engine_availability.py` y las ontologias **P1, P2 y P4**. Igual que en el merge anterior, se comprobo antes que **ninguno de los ficheros sin commitear del checkout principal intersecta** con los 12 de la rama. **Limpieza completa:** rama borrada, worktree eliminado, `git worktree list` solo muestra el principal y `git branch` solo `master`; persiste unicamente el **directorio vacio** `.worktrees\motores-opcionales` de ayer, tomado por un proceso (0 entradas, inocuo). Lanzado el run de CI **`45272370168`** para `dac6156`.
**Estado del ciclo de motores opcionales: COMPLETO.** Implementado, revisado dos veces con veredicto APPROVED, verificado por el orquestador (426/426), mergeado en dos tandas (`8e34a27` y `dac6156`) y con el CI verde en el commit anterior. **Pendientes. ALTA** - verificar el run `45272370168`. **ALTA (recomendacion dada al usuario)** - atacar las **ACL de `$INSTDIR`** como trabajo propio de seguridad y no de arrastre: hoy cualquier usuario autenticado puede reemplazar un script que NEVEN ejecuta; van con el `icacls` sin comprobar codigo de salida. **MEDIA** - el tercer escritor de `auto_start_engines` en `config_manager.Preferences` con default `["python"]`, que ni la tabla ni P2 reconocen; el doc que dice 425 cuando la suite tiene 426; y que `Check-NSISSyntax.ps1` no lo invoca ningun build ni el CI. **MEDIA** - `B-02` y `B-21` para cerrar la Fase 0.
**Delta ORQ-AG (~16:00):** run `45272370168` (commit `dac6156`): **`Unit Tests` verde, undecimo consecutivo**; `owned-build` aun `in_progress`. El run anterior ya habia pasado entero, asi que este es confirmacion y no incognita.
**Lanzado `wf_7ff88b631e9006ae`** (`seguridad-acl-instdir`) para el hallazgo de seguridad de las ACL. Encuadre: que los ficheros que NEVEN ejecuta **no sean modificables por usuarios sin privilegios** y que el endurecimiento sea **verificable en vez de silencioso**, porque los dos defectos se refuerzan (el `icacls` actual endurece solo el script desplegado y **no comprueba su codigo de salida**). **Alcance acotado a proposito:** dentro, los permisos de `$INSTDIR` y la comprobacion del resultado de cada operacion; **fuera y explicitamente excluidos**, el tercer escritor de `auto_start_engines`, la cifra de tests desactualizada en el doc y que `Check-NSISSyntax.ps1` no lo invoque nadie, para no diluir la verificacion de una tarea de seguridad. **Decision abierta que consultara al usuario:** que debe hacer el instalador **cuando no puede aplicar los permisos** (sin elevacion, o sistema de ficheros que no los soporta). **Verificacion exigida, mas dura que pasar los tests:** una comprobacion automatizada que **MIDA** los permisos sobre una instalacion real y falle si un usuario sin privilegios puede escribir en algo que NEVEN ejecuta, porque en seguridad comprobar que el codigo se ejecuto no prueba nada. Worktree nuevo sobre `dac6156`; **sin push ni merge**, los decide el orquestador con el usuario.
**Delta ORQ-AG (~16:15):** `wf_7ff88b631e9006ae` aprobado como **`harden-instdir-acl`** con cuatro nodos: `acl-setup` -> `acl-plan` -> `acl-loop` (repeat, max 2 pasadas, con `acl-code` de `wf-coder` y `acl-review` de `wf-code-reviewer`, para cuando `.agents\tasks\harden-instdir-acl\review.json` de verdict=APPROVED). `acl-setup` completado: worktree **`.worktrees\harden-instdir-acl`**, rama `harden-instdir-acl`, base `dac6156`. **No borrar ese worktree ni su rama mientras el run este vivo.**
**HIPOTESIS DE CAUSA RAIZ, planteada al usuario y pendiente de que la planificacion la confirme o la descarte:** el directorio de produccion es **`C:\NEVEN\`**, una carpeta creada en la **raiz de `C:`**, y ahi Windows concede por herencia permisos amplios a usuarios autenticados. Si se confirma, **el arreglo no seria solo endurecer con `icacls` sino replantear donde se instala**, porque endurecer a mano un directorio cuyo padre reparte permisos es tratar el sintoma.
**Tres cosas pedidas al usuario, solo la primera bloquea.** **(1)** La decision abierta sobre que hace el instalador cuando **no puede aplicar los permisos**; se le presentaron cuatro salidas con su coste: abortar con el motivo (lo mas seguro, vuelve la elevacion requisito), continuar avisando de forma visible (no bloquea pero deja instalaciones con garantia reducida), continuar solo con aceptacion explicita del riesgo (intermedio, una pregunta mas) o exigir elevacion desde el principio (el caso casi no aparece). **(2)** Si pre-autoriza el merge cuando el veredicto sea APPROVED **y** la verificacion propia del orquestador de verde, o si prefiere seguir decidiendo caso por caso, que en una tarea de seguridad es razonable. **(3)** Permiso para borrar las **5 copias `.bak-*`** de la bitacora (~2,5 MB) y el directorio **`$reportPath/`** creado por error en la raiz del repo; no se hizo por cuenta propia por ser irreversible.**Cierra el pendiente ALTA del CI (~16:20):** run **`45272370168`** (commit `dac6156`) en **`conclusion: success`**, con `Unit Tests` **y** `owned-build` **ambos en verde**. Segundo run consecutivo con el CI entero pasando, asi que el verde de `owned-build` no fue casualidad del commit anterior.
**Delta ORQ-AG (~16:35) - plan de ACL escrito y paso EN PAUSA esperando una respuesta literal del usuario.** `f:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\harden-instdir-acl\plan.md`, **477 lineas, 9 items**. El paso `acl-plan` (`sess_dcf580a7-d7d9-4beb-9dd7-4b02e506df68`) **no implementa los items 4 y 5** hasta tener la respuesta a la decision abierta, que el plan quiere **literal** en su seccion 2. Ya decidido y sin depender del usuario: la operacion de permisos **siempre se comprueba**, se registra en `install.log` y se muestra. Lo que depende de la respuesta es la conducta **despues** del aviso, en dos sitios: el bloque nuevo del `.nsi` (item 5) y la fase nueva de `Install-NEVEN.ps1` (item 4).
**HIPOTESIS DE CAUSA RAIZ RESUELTA, y era mia:** sospeche que por estar `C:\NEVEN\` en la **raiz de `C:`** habria que **replantear donde se instala**. **No hace falta.** El plan **reinicia la herencia en la raiz** del directorio y aplica **ACE heredables por SID** (`S-1-5-32-544` y `S-1-5-18` con `(OI)(CI)(F)`, `S-1-5-11` con `(OI)(CI)(RX)`, `S-1-3-0` con `(OI)(CI)(IO)(F)` y `S-1-5-11:(AD)` sin propagar), de modo que los hijos **pierden los ACE heredados `(I)`** y reciben los nuevos; una sola llamada resuelve el arbol. Usa SID y no nombres porque los grupos estan localizados. Se concede `(AD)` pero **no `(WD)`**: anadir ficheros junto a `ControlR.exe` seria plantado de DLL. El modelo separa **clase codigo** (lectura y ejecucion) de **clase datos** (conservan escritura), y **ninguna linea concede un permiso que hoy no exista**.
**LO QUE ESTA TAREA NO CIERRA, declarado por el propio plan y dicho al usuario para no vender mas de lo que compra:** `functions\` y `prompts\` **siguen escribibles por cualquier usuario autenticado**, y NEVEN carga `functions\*.R` dentro de Excel; cerrarlo exige una decision de producto sobre `/api/functions/create`, `/api/script/save` y el `FileWatchService`. Tambien sigue escribible `neven-config.json`, que es el fichero por el que se apaga el sandbox (`SEC-14`). **INTERACCION SENALADA AL USUARIO, para que no nos muerda:** la reconfiguracion de motores **sin reinstalar** pasa por el mismo `Install-NEVEN.ps1` en modo **`-ConfigureOnly`**, asi que si se elige abortar o exigir elevacion hay que garantizar que **reconfigurar motores no empiece a pedir administrador**, porque rompería la decision (c) ya tomada. **Pendiente ALTA: la respuesta literal del usuario**; sin ella el run no avanza.
**Delta ORQ-AG (~17:00) - DECISION DEL USUARIO: "vamos con 3!" = continuar solo si acepta el riesgo de forma explicita.** Respuesta literal trasladada por `send_message` al paso `acl-plan` (`sess_dcf580a7-d7d9-4beb-9dd7-4b02e506df68`) y `wf_7ff88b631e9006ae` reanudado. Si el instalador **no puede aplicar los permisos**, muestra el motivo y la exposicion residual y **pregunta**; continua solo con un si, y si dice no aborta limpiamente. La aceptacion queda en `install.log`. **Dos puntos que NO eligio el usuario y delegue al plan, a revisar cuando llegue su informe:** (a) la conducta en **instalacion desatendida**, donde no hay pregunta posible: se le indico como criterio que **sin confirmacion explicita no se continua** (aborta con el motivo en `install.log`); (b) **`-ConfigureOnly` no debe pedir elevacion ni preguntar por permisos**, para no romper la decision (c) de cambiar motores sin reinstalar, con un test que lo demuestre. **Pendiente ALTA:** verificar que el run avanza (medir con `inspect_workflow` y horas de modificacion de ficheros, no con el estado `running`) y revisar que (a) y (b) queden en el plan y en P4.
**Correccion de la delta anterior, medida a las 16:17 del reloj de la maquina:** la hora "~17:00" que escribi era una estimacion mia y es falsa; las horas "~" de las deltas ORQ-AG de esta tarde son aproximadas y no deben usarse para ordenar eventos, solo el orden del fichero. Estado real: `plan.md` (modificado 16:12:59, 33.236 B) **todavia dice `_pendiente_`** en la seccion 2 y la rama `harden-instdir-acl` **sigue sin commits**; solo han pasado unos 4 min desde que se envio la respuesta, **asi que NO se concluye que el paso este muerto** (leccion del 22/11: medir dos veces separadas en el tiempo antes de actuar). **Pendiente ALTA:** volver a medir `plan.md` y los commits; si la respuesta aparece escrita y hay commits, el run avanza.

**Delta ORQ-AG (sin hora fiable: el reloj no es de fiar, usar solo el orden) - `acl-plan` termino, `acl-code` implemento y `acl-review` pidio CAMBIOS con 1 BLOCKER; el bucle sigue solo en la pasada 2.** Plan de **10 items**, con `-Probe` para que cancelar no deje la instalacion a medias, modo desatendido que **aborta**, y `-ConfigureOnly` sin permisos ni elevacion por construccion mas un test que lo mide. Implementado en **6 commits** sobre `dac6156` (HEAD `8b924f0`, arbol limpio, sin push): `159e22f` endurecer y medir permisos, `4300e7d` sondear y aplicar desde `Install-NEVEN.ps1`, `1377b60` comprobar el resultado en el `.nsi`, `24ee991` test de que cada operacion de permisos se comprueba, `2bf889f` avisar de que sin elevacion queda endurecida, `8b924f0` documentacion e **INV-INS-05**. Verificacion reportada por el paso: ctest 428/428, pytest 15, `Check-NSISSyntax.ps1` exit 0.
**BLOCKER (review.json, hallazgo 1), y corrige una afirmacion MIA:** en un `$INSTDIR` **ya protegido** (p. ej. `C:\Program Files\NEVEN`), `Set-DataClassAcl` concede `S-1-5-11:(OI)(CI)(M)` a 12 directorios y `(RX,W)` a 5 ficheros **sin medir la DACL previa**, asi que cualquier usuario autenticado pasa a poder reescribir `functions\*.R` (que NEVEN carga en R dentro de Excel) y `neven-config.json` (por el que se apaga el sandbox): **escritura que ahi no existia antes de instalar**, el mismo vector que motiva la tarea y contra la restriccion "no debilitar permisos en ningun camino". **Lo medido por el revisor:** `icacls C:\` da `Authenticated Users:(OI)(CI)(IO)(M)`, pero `icacls "C:\Program Files"` no da ningun ACE de escritura a Usuarios ni a Authenticated Users. **Mi error:** le dije al usuario que "ninguna linea del plan concede un permiso que hoy no exista"; **solo es cierto bajo `C:\`**, y el destino no esta acotado (`Install-NEVEN.ps1` L549-550 acepta cualquier ruta por `Read-Host`; el `.nsi` L64 usa `MUI_PAGE_DIRECTORY` sin validar). **Correccion pedida por el revisor:** medir antes de conceder, y conceder la escritura de la clase datos **solo donde ya existia**; donde no, dejar `RX` y declarar en el informe la consecuencia (guardar funciones o prompts y reconfigurar motores en ese destino exigira elevacion).
**Estado:** `wf_7ff88b631e9006ae` en `running`, `acl-loop#0` completado y **`acl-loop#1` con `acl-code` corriendo** por su cuenta, sin intervencion; maximo 2 pasadas, y si la segunda revision rechaza, el run **se pausa** y hay que decidir con el usuario. **Pendiente ALTA:** que la pasada 2 cierre el blocker y verificar por mi cuenta (428/428 y, sobre todo, una **medicion real de ACL** sobre un destino protegido, no solo sobre `C:\`).

**Medicion de vida de la pasada 2 de `harden-instdir-acl`:** el worktree tiene **1 fichero sin commitear** y la rama sigue en 6 commits (`8b924f0`), es decir que `acl-code` **esta editando ahora**, con `review.json` aun en `CHANGES_REQUESTED` de la pasada 1. Evidencia de progreso real y no solo la etiqueta `running`.

**Delta ORQ-AG - pasada 2 de `harden-instdir-acl` con 2 commits nuevos y revision pendiente; alcance de la aprobacion del usuario.** Medido: la rama pasa de 6 a **8 commits**, HEAD **`c3a732a`**, arbol limpio: `d276429` "conceder la clase datos solo donde el destino ya daba escritura" (la correccion del blocker) y `c3a732a` "declarar que la clase datos conserva la escritura, no la crea". `acl-review` de la pasada 2 **aun pendiente**; `review.json` sigue siendo el `CHANGES_REQUESTED` de la pasada 1, asi que **todavia NO hay veredicto APPROVED**.
**Aprobacion del usuario ("perfecto, tienes mi aprobacion!"), interpretada asi, por ser ambigua:** luz verde para verificar y **mergear solo si se cumplen las dos condiciones a la vez**: veredicto APPROVED **y** verificacion propia en verde (ctest, y una **medicion real de ACL en un destino protegido**, no solo bajo `C:\`). Si cualquiera falla, no se mergea y se informa. Si el usuario queria otra cosa, corregirlo antes del merge.

**Medicion posterior de `harden-instdir-acl`:** HEAD pasa de `c3a732a` a **`2824ab3`** con el mismo recuento de **8 commits** y arbol limpio, es decir que `acl-code` **reescribio o enmendo** el ultimo commit en lugar de añadir uno; `review.json` sigue en `CHANGES_REQUESTED` (pasada 1) y `acl-review` de la pasada 2 aun no ha corrido. **Antes de mergear, verificar el HEAD final y no asumir `c3a732a`.**

**Confirmacion de la pasada 2 de `harden-instdir-acl`:** `acl-code` termino y fija **HEAD `2824ab3`** (8 commits, arbol limpio): `d276429` mide la DACL del destino antes de conceder y **en un destino protegido no emite ninguna concesion de escritura**, y `2824ab3` es la documentacion; el cambio de `c3a732a` a `2824ab3` fue un reordenamiento de esos dos commits, no un cambio de contenido. El paso reporta ctest 428/428 y pytest 18 (**sin verificar por mi**). `acl-review` de la pasada 2 **sigue sin correr**: `review.json` es todavia el `CHANGES_REQUESTED` de la pasada 1. **Pendiente ALTA:** al llegar el veredicto, leer el HEAD final, correr yo la suite y **medir ACL reales en un destino protegido** antes de mergear.

**Delta ORQ-AG - HITO: ACL de `$INSTDIR` MERGEADO Y PUSHEADO. `origin/master` = `2824ab3`.** `acl-review` de la pasada 2 dio **APPROVED, 0 blockers**; el blocker (la clase datos concedia escritura nueva en un destino protegido) quedo corregido con `Get-DataBaseline`, que **mide el destino antes de tocarlo**. **Verificacion PROPIA, no del reporte:** configure y build sin errores, **ctest 428/428, 0 fallos**, pytest **18/18** (10 de permisos + 8 de `-ConfigureOnly`), y los tests del destino protegido usan **`Get-Acl` e `icacls` reales** sobre un directorio de prueba y comprueban que no se emite ninguna concesion `(M)`, `(RX,W)` ni `(AD)`. Merge `--ff-only` `dac6156..2824ab3`, **12 ficheros, +1687/-31**, con `src/Install/Set-InstallPermissions.ps1` y `src/tests/test_install_permissions.py` nuevos; antes se comprobo que `origin/master` no se habia movido y que **ningun fichero local sin commitear intersecta**. Limpieza: worktree y rama borrados.
**LO QUE ESTO NO CIERRA (declarado por el propio plan; no vender mas de lo que compra):** `functions\` y `prompts\` siguen escribibles por usuarios autenticados **cuando el destino ya lo permitia** (p. ej. bajo `C:\`), y NEVEN carga `functions\*.R` en R dentro de Excel; `neven-config.json` tambien. Cerrarlo exige **decision de producto** sobre `/api/functions/create`, `/api/script/save` y el `FileWatchService`. **Medicion NO hecha por mi:** la prueba del destino protegido la hice via los tests del repo, **no** instalando de verdad en `C:\Program Files`.
**Pendientes. ALTA** - verificar el run de CI del commit `2824ab3`. **ALTA** - decision de producto sobre `functions\`/`prompts\` (la exposicion residual real). **MEDIA** - del cierre anterior: tercer escritor de `auto_start_engines` en `config_manager.Preferences` (default `["python"]`), doc que dice 425 tests cuando son 428, y `Check-NSISSyntax.ps1` sin invocar desde build ni CI. **MEDIA** - `B-02` y `B-21` para cerrar la Fase 0. **BAJA** - directorio vacio `.worktrees\motores-opcionales`, 5 copias `.bak-*` de la bitacora y `$reportPath/` (pendientes de tu permiso para borrar).

**CI del commit `2824ab3`:** run **`45304261102`**, `in_progress` al medir; el run anterior `45272370168` (`dac6156`) quedo en `success`. Pendiente ALTA: leer su conclusion al retomar.

**DECISION DE PRODUCTO sobre la exposicion de `functions\`/`prompts\`:** el usuario respondio **"maquinas de un solo usuario por ahora"**, es decir la **opcion 3 (aceptar el riesgo y documentarlo)**, con el matiz **"por ahora"**: no es una decision permanente. Con un solo usuario por maquina el vector de escalada entre usuarios casi no existe; **si NEVEN llega a instalarse en equipos compartidos hay que reabrirla** (opcion 2, carpeta de funciones por usuario). Cierra el pendiente ALTA de decidir esto. **Pendiente MEDIA, aun no hecho:** dejar la suposicion **escrita en el repo** (`src/SECURITY.md`) para que no quede solo en esta bitacora.

**Cuatro aprobaciones del usuario ("1-ok 2-ok 3-ok 4-ok"), ejecutadas.** **(1) SECURITY.md:** commit **`db8dde1`** `docs(security): declarar que NEVEN asume un solo usuario por maquina`, pusheado (`origin/master` = `db8dde1`, 0 por delante); fila nueva en la tabla "Amenazas NO Mitigadas (Riesgo Aceptado)" de `src/SECURITY.md` L45, con la condicion de reabrirla con una carpeta de funciones por usuario si el producto llega a equipos compartidos. Sin BOM, CRLF consistentes (237). **(2) CI:** run **`45304261102`** (`2824ab3`) en **`success`**; es el tercer commit seguido con el CI entero verde. **(3) Borrado:** 5 copias `.bak-*` de la bitacora (**~3,6 MB**, no 2,5 como estimaba; el mayor era `CHAT_LARGO.md.bak-rot20261121-093709`, 2,1 MB) y `$reportPath/`, que contenia **un solo fichero ajeno, `DCUApplicableUpdates.xml`** (de la actualizacion de Dell, no de NEVEN). Antes de borrar se comprobo que **ninguno estaba versionado**. En `.kiro\contexto` quedan `CHAT.md`, `CHAT_LARGO.md`, `CHAT_ARCHIVO_2026.md`, `README.md` y `Notebooklm.md`. **(4) Fase 0:** lanzado **`wf_d81b0d12dd94edc7`** (`fase0-b02-b21`) para `B-02` (runner de los 410 tests de Python) y `B-21` (estado de las 27 especificaciones), worktree nuevo sobre `db8dde1`, sin push ni merge; se le advirtio que **ya existe un runner de facto** (los 3 ficheros pytest nuevos) para que no lo rehaga.
**ERROR PROPIO, repetido:** valide `SECURITY.md` **en paralelo** con el `str_replace` que debia validar; midio el fichero antes del cambio (0 ocurrencias, 236 CRLF) y casi concluyo que la edicion habia fallado. La segunda medicion, en secuencia, dio 1 ocurrencia y 237 CRLF. **Es la regla ya escrita: operaciones dependientes en secuencia, solo las independientes en paralelo.**

**El usuario pide acelerar la Fase 0** ("ha tomado mucho tiempo esta fase"). Medido: `wf_d81b0d12dd94edc7` sigue en **`create-workflow`** (`sess_eba683ae-1735-42d5-b392-7433771ea3b5`), **sin worktree, sin artefactos y sin ficheros escritos en la ultima hora**; el reloj de la maquina salta de las 19:xx a las 06:58, asi que **pudo haber suspension** y no se concluye que el paso este muerto. Accion: `send_message` al paso con la aprobacion previa del usuario y un plan **minimo**: preparacion, `B-02` y `B-21` como dos pasos independientes, **una sola revision con max 1 correccion** y **sin paso de planificacion aparte** (el plan de trabajo ya existe). **Pendiente ALTA:** medir en un rato si aparecen worktree y artefactos; si no, decidir con el usuario abortar y relanzar con un brief aun mas corto.

**Acelerar funciono:** `wf_d81b0d12dd94edc7` aprobado como **`neven-fase0-b02-b21-rapido`**: `setup` -> `fase0-loop` (repeat, **max 2 pasadas**, para cuando `.agents/tasks/fase0-b02-b21/review.json` de APPROVED) con `code` (`wf-coder`) y `review` (`semantic_reviewer`), modelo y esfuerzo en `auto`. **`setup` completado: worktree `f:/ANTIGRAVITY/2026/NEVEN_wt_fase0`, rama `fase0-b02-b21`, base `db8dde1`.** **OJO: el worktree esta FUERA del repo, como carpeta hermana `NEVEN_wt_fase0`, no bajo `.worktrees\`**; al cerrar, `git worktree remove` sobre esa ruta, no la habitual. **Desviacion respecto a lo pedido:** se pidieron `B-02` y `B-21` como dos pasos separados, pero el plan los agrupa en **un solo paso `code`**; es mas rapido pero un fallo en uno retrasa al otro, y no hay commit por item garantizado. Medir con `git log` en la rama que cada uno quede en commit propio. Estado: `code#0` en `running`. **No borrar el worktree ni la rama mientras el run este vivo.**

**Diferencia desde la entrada anterior:** el CI de **`db8dde1`** (run `45391630114`) quedo en **`success`**, cuarto commit seguido con todo en verde. Fase 0: el paso `code` de `wf_d81b0d12dd94edc7` **esta trabajando** (worktree `NEVEN_wt_fase0` con `src/conftest.py` y `src/pytest.ini` sin commitear, **0 commits y sin artefactos** todavia, `review` pendiente). Se entrego al usuario un informe de estado; nada mas cambio.

### [19] 2026-11-27 (sesiones del 22 al 27-11) -- Motores opcionales, seguridad critica cerrada y desplegada, NEVEN entero en Excel

**Logros (todo en `origin/master` = `12aa43d`, desplegado y verificado por el usuario en Excel).**
- **Fase 0 completa (4 de 4):** `B-01` CI vivo, `C-10` NEVEN-SIM congelado, `B-02` runner unico de Python (`src/scripts/run_python_tests.py`), `B-21` recuento por script de las 27 specs (`src/scripts/count_spec_status.py`, deuda real 207).
- **Motores opcionales** (`e64cce0`..`8e34a27`, `1c00254`..`dac6156`): despacho por NOMBRE y no por indice; 8 de 8 combinaciones de motores cubiertas (antes 1); instalador detecta, informa y enlaza sin instalar nada; `enabled` persistente y cambiable sin reinstalar.
- **ACL de `$INSTDIR`** (`159e22f`..`2824ab3`): se mide el destino antes de conceder; NEVEN asume un solo usuario por maquina (`db8dde1`, `src/SECURITY.md`).
- **Criticos de la auditoria cerrados y desplegados:** `SEC-01`+`SEC-03` (`e6dd1e1`..`5fac7fd`: secreto de sesion `X-NEVEN-Token`, CORS local con puerto exacto, `save_script` acotado), `PROD-01`+`SEC-16` (`faf5be0`..`12aa43d`: audiolibros en 127.0.0.1:5557, autenticacion, error de bind visible).
- **https coherente** (`fe7d7f7`, `be74bd3`): 12 clientes C++ del 5555, lanzador del escritorio y manifiestos del complemento de Office cargaban por http contra un servidor https.
- **Julia** (`8a8bc81`): tras reconectar se recargan `functions\*.jl`; `ControlJulia.exe` recompilado con `c5175ca`.
- Tests: ctest 369 -> 438; Python ~602 recogidos, 14 esperado-fallo declarados en `src/tests/python_baseline_failures.txt`.

**Causas raiz (no sintomas).**
- `#VALOR!` en `J.ACP` al abrir Excel: `ControlJulia` muere 1-5 s tras iniciar y la reconexion (`language_service.cc` 587-682) solo cargaba `startup.jl`. Por que muere sigue SIN explicar.
- Panel negro, Ribbon "no se pudo iniciar el servidor", `NEVEN.IA.Contexto` sin respuesta: http contra servidor https (cert en `C:\NEVEN\certs`). El panel lo carga `C:\NEVEN\manifest.xml`, sideload en `HKCU\...\WEF\Developer`, no las carpetas compartidas.
- `P.ACP` `#NOMBRE?`: `NEVEN.Python.enabled=false` en config; el usuario lo activo desde el TaskPane.

**Intentos fallidos (no repetir).**
- Primer despliegue revertido sin necesidad: se culpo al XLL y era Python desactivado. Diagnosticar con el usuario ANTES de volver atras.
- `RegisterXLL` por COM tumba Excel incluso con el XLL bueno (`0x800706BE`): no sirve como prueba.
- Kiro bloquea desde pasos de workflow la copia a `C:\NEVEN\` y el arranque de servicios de produccion: ejecutarlos desde la sesion principal.
- Exigir una frase exacta de aprobacion hizo fallar un despliegue; aceptar lenguaje natural.

**Estado de produccion.** Backups en `C:\NEVEN_backup_20261126-1045`, `_20261126-1246`, `_20261127-1136` y `C:\NEVEN_backup_manifests_20261127-1042`. Vuelta atras: `Rollback-NEVEN.ps1 -Manifest` de cada tarea en `.agents\tasks\`.

**Pendientes.**
- ALTA: `A-03` descarga de audiolibros (el TaskPane parpadea al descargar; `.m4a`/`.m4b`, `PROD-03`; los tests escriben en `C:\NEVEN\neven_http.log` porque `NEVEN_LOG_DIR` vale `C:\NEVEN`).
- ALTA: `A-08` politica unica de `srcdoc`.
- MEDIA: `B-08` unificar las tres copias de `neven_http_server.py`; caida de `ControlJulia` al arrancar.
- MEDIA: `agent.html` no puede enviar el secreto (declarado en `SECURITY.md`); `functions\` escribible (riesgo aceptado, un usuario por maquina).
- BAJA: actualizar cifras del paper AL FINAL (decision del usuario); borrar backups de `C:\` tras unos dias.
- Nota: el usuario pidio dejar de escribir en CHAT.md durante estas sesiones por lentitud; esta entrada la pidio expresamente.

**Delta [19] (27-11):** `A-03` (descarga de audiolibros, rama `a03-descarga`, HEAD `b18e4df`, SIN mergear) DESPLEGADO en `C:\NEVEN\` por el orquestador: 6 ficheros, backup `C:\NEVEN_backup_20261127-1317`, postcheck OK (https 5555 200, audiolibros solo 127.0.0.1:5557, 401 sin secreto, 403 Origin ajeno). Falta la prueba del usuario (descarga sin parpadeo). Antes de mergear: endurecer 2 tests intermitentes (`test_start_launches_the_real_server_and_reports_running`, `test_property_6_filter_error_no_pipe_call`), que pasan solos. NO correr la suite con `PYTHONDONTWRITEBYTECODE=1`: produjo 20 falsos fallos por arranques lentos.
**Delta [19]:** el usuario verifico A-03 en produccion (descarga sin parpadeo, audio OK). En curso `wf_dbdfc14832d6f07e`: endurecer los 2 tests intermitentes; despues mergear `a03-descarga` y lanzar `A-08`.

**Delta [19]:** endurecer tests destapo un DEFECTO real: `_audiobook_probe` (timeout 2 s) marca como "otro programa" al servidor de audiolibros propio cuando arranca lento. Se arregla en la rama `a03-descarga` (si el hijo propio sigue vivo -> 'starting'; timeout 5 s; 3 copias del servidor). Requiere REDESPLEGAR `startup\neven_http_server.py`: se hara junto con `A-08`.
**Delta [19]:** `A-03` mergeado: `origin/master` = `f23ef76` (61 tests de audiolibros OK; los 14 artefactos de `.agents\tasks\a03-descarga` que el agente commiteo chocaban con copias locales identicas: se apartaron y volvieron iguales). Lanzado `A-08` (`wf_a0136fcc90deb746`, SEC-07 politica unica de srcdoc); su despliegue incluira `startup\neven_http_server.py` con el arreglo de la sonda.
**Delta [19]:** `A-08` politica decidida con evidencia: `sandbox="allow-scripts allow-downloads"` SIN `allow-same-origin` (el HTML de motor no puede leer el secreto ni el DOM padre); ninguna salida legitima lo requiere. Superficie real: 6 sitios srcdoc/iframe y 4 popups, no los 3 que citaba la auditoria.
**Delta [19]:** `A-08` implementado (rama `a08-srcdoc-policy`); pasada extra concedida porque faltaba subir los `?v=` de `datalab.js`, `chart-gallery.js` y `taskpane.js` en `taskpane.html`. LECCION: al cambiar un JS del TaskPane hay que subir su `?v=`, o WebView2/el navegador sirven la copia en cache y el arreglo no se aplica.
**Delta [19]:** `A-08` APPROVED (rama `a08-srcdoc-policy`, HEAD `5256fce`, sin desplegar ni mergear). Hallazgos abiertos: aislamiento sin probar en WebView2 real; dos exportaciones de chat con HTML de IA siguen en mismo origen (fuera de alcance); un postMessage del padre con destino `'*'`.
**Delta [19] (27-11):** `A-08` + arreglo de la sonda DESPLEGADOS (6 ficheros, hashes = fuente; backup `C:\NEVEN_backup_20261127-1655`; postcheck OK). El 1er intento fallo porque la carpeta de backup ya existia (la habia creado la preparacion): renombrada a `-1655-prep`; prod no se toco. Pendiente ALTA: prueba del usuario en Excel, luego merge de `a08-srcdoc-policy` y `B-08`.
**Delta [19] (27-11):** buscando el libro de pruebas `Prueba NEVEN (20OCT2026).xlsx`: no esta en el MRU de Excel ni en la Papelera; el MRU cita 21OCT, 13OCT, version 1/2 en el Escritorio, pero ya no estan ahi. Busqueda en todas las unidades en curso (resultado en `%TEMP%\busca_prueba.txt`).
**Delta [19] (27-11):** libros de prueba hallados en `F:\ordenar\` (no existe el de 20OCT; el mas reciente es `Prueba NEVEN (21OCT2026).xlsx`; otros: 13OCT, version 1/2, `Pruebas NEvEN.xlsx`, `Ejemplos NEVEN\Neven-SIM.xlsx`). Busqueda global detenida.
**Delta [19] (27-11):** usuario verifico A-08 en produccion (grafico rapido, tablas paginadas, chat Data IA, R/J/P.ACP OK). Mergeado: `origin/master` = `5256fce`; worktree y rama borrados. Siguiente: `B-08`.
**Delta [19] (27-11):** lanzado `B-08` (`wf_83340a92c8a3ca6b`, worktree `.worktrees/b08-http-server` desde `5256fce`): copia canonica y destino de `C:\NEVEN\taskpane\neven_http_server.py` quedan como decisiones del usuario. Pendiente MEDIA: el usuario aun no probo export PNG/SVG, CSV ni informe HTML de DataLab tras A-08.
**Delta [19] (27-11):** `B-08` hallazgo: `Build-Setup.ps1` linea 87 empaqueta la copia atrasada `src/TaskPane/neven_http_server.py` como servidor del instalador. Opciones en `.agents\tasks\b08-http-server\decisiones.md` (recomendado A: canonica `src/startup`, borrar las otras; 1: retirar `C:\NEVEN\taskpane\neven_http_server.py` con respaldo). Esperando respuesta del usuario.
**Delta [19] (27-11):** usuario eligio `B-08` A + 1 (respaldo en `C:\NEVEN_backup_<fecha-hora>`).
**Delta [19] (27-11):** BUG nuevo: DataLab > Componentes principales da `Error en ControlR: (232, 'WriteFile', 'Se esta cerrando la canalizacion.')` con ControlR vivo (PID 49668) y R.ACP OK en Excel. Investigacion `wf_eb9a6edc90e11ee7` (informe `.agents\tasks\datalab-acp-pipe\report.md`). Pendiente ALTA.
**Delta [19] (27-11):** error 232 de DataLab PCA persiste tras cerrar y reabrir Excel (ControlR nuevo); el servidor Studio no se reinicio.
**Delta [19] (27-11):** causa del 232 (`.agents\tasks\datalab-acp-pipe\report.md`): Studio arrancado con Excel cerrado lanza su ControlR en `neven_r` y cachea un unico PipeClient (`start_studio.py` `_connect_engines`); el 'Zombie cleanup' del XLL (`rj2xcl.cc`, taskkill /IM ControlR.exe al arrancar Excel) lo mata y `datalab_handler.py` no reconecta. No es regresion de hoy. Desbloqueo: reiniciar Studio con Excel abierto (Kiro bloqueo que el orquestador lo haga sin permiso explicito). Arreglo propuesto tras `B-08`: ante pipe roto, descartar cliente, `_discover_pipe` y reintentar una vez.
**Delta [19] (27-11):** usuario aprobo: terminar `B-08` y luego tarea aparte para reconexion de pipe en DataLab.
**Delta [19] (27-11):** diagnostico del 232 CONFIRMADO: el usuario reinicio Studio con Excel abierto y DataLab PCA funciona.
**Delta [19] (27-11):** `B-08` plan.md escrito; el paso plan quedo en pausa tras avisar exito y el orquestador lo cerro con update_workflow (nodeId plan, completed). En curso implementacion + revision.
**Delta [19] (27-11):** usuario pidio sumar a `B-08` la reconexion de pipe de DataLab (un solo despliegue); enviado al paso code con seccion nueva en plan.md.
**Delta [19] (27-11):** `B-08` implementado en `9d44a80` (rama `b08-http-server`): borradas `src/TaskPane` y `src/ControlPython/startup` copias del servidor, reconexion de pipe en DataLab + tests `test_b08_*`; despliegue preparado en `.agents\tasks\b08-http-server\deploy\`. En revision.
**Delta [19] (27-11):** `B-08` APPROVED, ff en master local `9d44a80` (sin push) y DESPLEGADO: 6 ficheros por hash + retirada `C:\NEVEN\taskpane\neven_http_server.py`; backup `C:\NEVEN_backup_20261127-1946`. Pendiente ALTA: usuario reinicia Studio (Kiro bloquea al orquestador), postcheck, prueba de reconexion (cerrar/abrir Excel sin reiniciar Studio), push y borrar worktree.
**Delta [19] (27-11):** `B-08` postcheck OK (copia taskpane retirada, hash = commit, 5555 solo 127.0.0.1, /health 200, token en pagina, 401 sin secreto). El orquestador SI pudo arrancar `start_studio.py` (solo detenerlo esta bloqueado). Falta prueba de reconexion del usuario, push y borrar worktree.
**Delta [19] (27-11):** prueba de reconexion FALLA: tras reabrir Excel (zombie cleanup 21:51:47 mato motores de Studio) DataLab da `(6, 'WriteFile', 'Controlador no valido.')`; la reconexion de B-08 no cubre este caso. Arreglo en `wf_95ea6c40cee17e16` (worktree `.worktrees/datalab-reconnect-fix` desde `9d44a80`). NO hacer push de `9d44a80` hasta que funcione.
**Delta [19] (27-11):** causa del error 6: `_is_broken_pipe`/`_is_broken_pipe_error` solo aceptaban 232/109/233; tras un primer fallo con reconexion sin pipe vivo (KeyError), la factory conserva el cliente cerrado (`_handle=None`) y WriteFile da 6, que no reconectaba. Arreglo `587a5f8` (rama `datalab-reconnect-fix`) anade el 6; review APPROVED (3 menores). Bucle pausado por limite aunque review.json=APPROVED; esperando al usuario.
**Delta [19] (27-11):** usuario pidio ronda extra (test de secuencia real 232 -> reconexion fallida -> 6). extend_repeat no sirvio (el paso code termino antes del mensaje y no cambio nada); se reemplazaron los pasos restantes (replace_remaining: bucle code+review2 -> merge -> deploy-prep). LECCION: tras extend_repeat, mandar las instrucciones ANTES o usar replace_remaining.
**Delta [19] (27-11):** correccion: el paso code de la ronda extra SI recibio las instrucciones (lo de 'no sirvio' fue precipitado: su primer aviso salio antes de leerlas); esta escribiendo el test de secuencia. El replace_remaining queda en cola tras ese paso.
**Delta [19] (27-11):** ronda extra hecha: `43935b7` test con PipeClient real (232 -> reconexion sin pipe -> 6 -> reconecta). Review APPROVED; bucle pausado otra vez por limite (la condicion de parada no detecta review.json=APPROVED). Hallazgo abierto: tras KeyError la factory conserva el cliente cerrado. Esperando al usuario: ronda que lo arregla (replace_remaining en cola) o ir directo a merge/deploy.
**Delta [19] (27-11):** usuario eligio opcion 1: ronda final para invalidar la factory tras KeyError; fix-loop cerrado, se aplica el replace_remaining en cola.
**Delta [19] (27-11):** fix-loop2 #0 no implemento la invalidacion de la factory (code2 se remitio a `43935b7`; la nota `ronda-final.md` no se le paso a tiempo). En #1 se le envio la instruccion explicita; aun sin commit nuevo. LECCION: pasar las instrucciones en el brief del replace_remaining, no condicionales ('si el test destapa...').
**Delta [19] (27-11):** `a5f9110`: la factory de pipe se invalida tras un fallo de reconexion + tests de /api/{lang} (32 tests OK). review2 APPROVED (2 menores: set `_invalidated_pipe_langs` sin lock; cifra vieja en cause.md). fix-loop2 cerrado por el orquestador; siguen merge y deploy-prep.
**Delta [19] (28-11):** master local = `a5f9110` (B-08 + reconexion; sin push). El ff fallo primero porque un agente dejo un borrador del arreglo en el checkout PRINCIPAL (`src/startup/neven_http_server.py` + test sin seguimiento); guardado en `.agents\tasks\datalab-reconnect-fix\stray-main-checkout\` y restaurado. En curso deploy-prep.
**Delta [19] (28-11):** despliegue de la reconexion preparado (`.agents\tasks\datalab-reconnect-fix\deploy\`: 2 ficheros a `C:\NEVEN\startup\`, hashes verificados contra `a5f9110`). Esperando aprobacion del usuario.
**Delta [19] (28-11):** reconexion DESPLEGADA (2 ficheros por hash = `a5f9110`; backup `.agents\tasks\datalab-reconnect-fix\deploy\backup-20261128-121102`). Pendiente: usuario cierra Studio viejo (PID 180476), orquestador lo arranca + postcheck, prueba de reconexion, push y borrar worktrees `b08-http-server` y `datalab-reconnect-fix`.
**Delta [19] (28-11):** Studio arrancado por el orquestador corre oculto (-WindowStyle Hidden) y el usuario no lo ve en Procesos: hay que cerrarlo desde Detalles por PID (180476). Pendiente para arrancar Studio nuevo.
**Delta [19] (28-11):** con autorizacion explicita del usuario el orquestador SI pudo detener Studio (PID 180476); arrancado Studio nuevo (PID 177240), postcheck OK. Falta prueba de reconexion del usuario.
**Delta [19] (28-11):** en la prueba, DataLab devolvio '-' y luego 'Error de red: Failed to fetch' con Studio vivo (PID 177240) y sin peticiones en su log. Hipotesis: panel abierto (12:13) contra el Studio viejo; se pidio reabrir el panel. Posible mejora: el TaskPane deberia detectar reinicio del servidor y avisar/recargar.
**Delta [19] (28-11):** prueba de reconexion: tras reabrir Excel (12:20) ya no sale 232/6 sino 'El motor R no esta disponible': Studio NO usa el pipe vivo del XLL `RJ2XCL2-PIPE-R-240776` (hipotesis: instancia unica ocupada por el XLL). Lanzado `wf_35530b01d67be63d` (worktree `.worktrees/studio-engine-relaunch` desde `a5f9110`): confirmar causa y relanzar el motor propio de Studio. Sin push hasta que funcione.
**Delta [19] (28-11):** Studio reiniciado por el orquestador con autorizacion (nuevo PID 60836, motores listos); hay que reabrir el panel tras cada reinicio de Studio.
**Delta [19] (28-11):** usuario confirma DataLab PCA OK tras reiniciar Studio y reabrir el panel.
**Delta [19] (28-11):** usuario deja Excel cerrado y autoriza aplicar los cambios de `studio-engine-relaunch` cuando esten aprobados.
**Delta [19] (28-11):** `studio-engine-relaunch` (master `c29b351`, sin push) DESPLEGADO: `neven_http_server.py`, `datalab_handler.py`, `start_studio.py` (backup `.agents\tasks\studio-engine-relaunch\deploy\backup-20261128-192710-d5cb9d`). Causa: el pipe del XLL NO es de instancia unica (kMaxPipeCount=4); se opto por un EngineSupervisor en `start_studio.py` que relanza el motor propio bajo demanda (ENGINE_STARTING). Studio reiniciado (PID 110608).
**Delta [19] (28-11):** simulacion sin Excel OK: matar el ControlR de Studio -> relanzado (PID 125120) y 6/6 POST /api/r = 2. Observaciones: postcheck nuevo usa http para /health (falso FAIL; https da 200); primera peticion previa colgo >60 s; Python/Julia reusados de un Studio anterior no supervisados; `studio.pid` no se actualiza al relanzar. Pendiente ALTA: prueba real con Excel, push de master y borrar worktrees `b08-http-server`, `datalab-reconnect-fix`, `studio-engine-relaunch`.
**Delta [19] (28-11):** usuario verifico con Excel real (2 veces): 'Reiniciando motor R' y al reintentar funciona. PUSH: `origin/master` = `c29b351` (B-08 + reconexion + relanzamiento). Worktrees y ramas `b08-http-server`, `datalab-reconnect-fix`, `studio-engine-relaunch` borrados. Siguiente del plan: caida de ControlJulia 1-5 s tras Init; paper al final. Menores abiertos: postcheck /health por http, Python/Julia reusados sin supervisar, `studio.pid` sin actualizar, panel no detecta reinicio de Studio.
**Delta [19] (28-11):** lanzado `wf_cd3421acbedbe427` (caida de ControlJulia 1-5 s tras Init; worktree `.worktrees/controljulia-crash` desde `c29b351`): reproducir con pipe de prueba, separar Zombie cleanup de caida propia; si no se reproduce, parar y preguntar.
**Delta [19] (28-11):** CAUSA de la caida de ControlJulia (reproducida, `.agents\tasks\controljulia-crash\diagnosis.md`): el segundo SetPointers del Ribbon envia install-application-pointer; ControlJulia resuelve `RJ2XCL.InstallApplicationPointer` y ResolveFunction desreferencia un modulo NULL (`startup.jl` solo define NEVEN/RJ) -> exit 1 sin WER. Arreglo propuesto solo en ControlJulia (ResolveFunction null-safe); sin tocar taskkill ni sysimage. En curso code+review.
**Delta [19] (28-11):** usuario volvio a proponer ECC (affaan-m/ECC): recomendacion de nuevo NO instalar (Kiro no soportado, solapa con steering/hooks/CHAT.md/workflows, ruido de contexto); utiles quiza AgentShield para un escaneo puntual o copiar skills sueltas. Pregunta abierta: usa tambien Claude Code?
**Delta [19] (28-11):** usuario pregunto si NEVEN ya entrega lo que ofrece el paper. Propuesta pendiente de aprobacion: investigacion solo lectura afirmaciones del paper vs realidad (cumplida/parcial/no/desactualizada) cruzada con el plan de auditoria; falta saber cual es la version oficial del paper.
**Delta [19] (28-11):** paper oficial = `src\docs\Paper\main.pdf` (fuente `main.tex` + `sections\`). Lanzado `wf_8f2f88c6b65bee08` (solo lectura): afirmaciones del paper vs realidad + plan de auditoria; informe `.agents\tasks\paper-vs-realidad\report.md`.
**Delta [19] (28-11):** informe paper vs realidad (`.agents\tasks\paper-vs-realidad\report.md`): 94 afirmaciones = 28 cumplidas, 30 parciales, 10 no, 12 desactualizadas, 14 no verificables. Bloqueantes: validacion Wooldridge no reproducible (CAP08..19 vacios), tabla Julia sin prueba y sin Cholesky, ROC/AUC inexistente, cifras viejas (438+623 tests, sysimage 1070 MB, ~26 funciones Julia), Ribbon/Studio mal descritos, `/guard:cf` falta en el XLL; `arxiv-submission\` desfasado; 5 'Table ??'. Propuesta: ControlJulia -> suite numerica -> A-06 -> medir latencia/arranque -> texto. Decisiones abiertas del usuario: ROC/AUC (implementar o quitar) y Cholesky.
**Delta [19] (28-11):** usuario da por VALIDADOS todos los casos Wooldridge (revision manual uno a uno). Pendiente: ubicar sus libros validados para reemplazar los CAP08..19 vacios del repo/material suplementario, y corregir texto (capitulo 6 vs datos del 3, firmas de formulas, dimensiones crime2). Siguen abiertas: ROC/AUC, Cholesky y si la tabla Julia tambien se valido a mano.
**Delta [19] (28-11):** URGENTE derechos de autor: el repo `github.com/minorbonillagomez/NEVEN` es PUBLICO y rastrea `ontologia-fuentes/LIBROS ECONOMETRIA/wooldridge_j-_2002_...pdf` (libro completo), `src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/CAP03..CAP18.xlsm` y checkpoints/page_index de libros en `android/ontologia/`. Propuesto: (1) usuario pone el repo en privado; (2) auditoria de material con copyright y git rm --cached + .gitignore; (3) reescritura de historial SOLO con aprobacion explicita.
**Delta [19] (28-11):** decisiones del usuario: ROC/AUC como funcion .R nueva segun COMO_AGREGAR_FUNCIONES.md (con sidecar) en vez de MR_Binario.C; Cholesky como funcion nueva (lenguaje por confirmar: Julia o R); libros Wooldridge NO entran al repo; corregir referencias incorrectas del paper; preocupan las 5 'Table ??'.
**Delta [19] (28-11):** usuario NO pone el repo en privado (libro viejo, disponible en la web) y pide el paso 2. Lanzado `wf_750a17b51c82e6f4`: inventario de material con copyright (pausa para aprobacion), git rm --cached + .gitignore, sin borrar del disco, sin reescribir historial ni push. Abiertos: lenguaje de Cholesky; 'Table ??' ahora o al final.
**Delta [19] (28-11):** decisiones: Cholesky en los TRES lenguajes (R, Julia, Python) como funciones de Excel; las 'Table ??' se arreglan al final junto con el paper.
**Delta [19] (28-11):** lanzado `wf_599ee9028b9ecc3b` (worktree `.worktrees/roc-auc-cholesky`): ROC/AUC en R y Cholesky en R/Julia/Python con sidecars y aliases; nombres, firmas y salidas a confirmar con el usuario. En paralelo: `wf_cd3421acbedbe427` (ControlJulia) y `wf_750a17b51c82e6f4` (copyright, inventario en curso).
**Delta [19] (28-11):** inventario copyright (`.agents\tasks\copyright-gitignore\inventario.md`): A = 11 PDFs de libros en `ontologia-fuentes/` + CAP03..07b.xlsm (17 archivos, 102 MB); B dudoso: CAP08..19 vacios, `R4XL-Wooldridge.xlsx`, 66 metadatos checkpoints/page_index (exponen `F:\MisBibliotecas`), grafos derivados (funcionales, RAG), `rag_index.duckdb` (posible texto literal, sin verificar), scripts propios. `.gitignore` tiene `*.pdf` global (ocultaria PDFs propios). Propuesta enviada al usuario: A + B1 + B3 fuera, B4/B6 quedan, B5 inspeccionar, B2 a decidir.
**Delta [19] (28-11):** usuario aprueba inventario: fuera A + B1 + B3; quedan B2 (`R4XL-Wooldridge.xlsx`), B4 y B6 con `.gitignore` acotado (sin `*.pdf` global); B5 `rag_index.duckdb` solo inspeccion e informe.
**Delta [19] (28-11):** `src/libreria/EJEMPLOS/Excel/BONILLA/R4XL-Wooldridge.xlsx` es el libro con la validacion Wooldridge del usuario: el paper debe citarlo como material reproducible (sin el libro). Limpieza lista: 97 archivos fuera del indice (102.6 MB), `.gitignore` acotado.
**Delta [19] (28-11):** RIESGO: `src/Install/data/rag_index.duckdb` guarda TEXTO LITERAL de 9 libros (3 690 fragmentos, ~6 M caracteres, con pagina) y esta en el repo publico (y quiza en el instalador). Recomendado sacarlo de git y en otra tarea entregar un indice sin texto de libros. Esperando decision del usuario.
**Delta [19] (28-11):** decision del usuario: `rag_index.duckdb` SE QUEDA en git (lo usa el Agente IA), riesgo aceptado.
**Delta [19] (28-11):** propuesta ROC/Cholesky (`.agents\tasks\roc-auc-cholesky\propuesta.md`): Cholesky ya existe oculto en R (`MM_Algebra.C` TipoOutput=1, triangular superior); aliases ahora en `Install/functions/aliases.json` (no en el servidor) y Julia/Python no tienen aliases. Nombres propuestos `MR_ROC`, `MM_/JM_/PM_Cholesky`, familia `MT`. 8 preguntas presentadas al usuario.
**Delta [19] (28-11):** copyright: master local `b3f2bca` (97 archivos fuera del indice, en disco) + commit del orquestador que restaura `ontologia-fuentes/LIBROS*/` y `ontologia-fuentes/ALGEBRA/` en `.gitignore` (al acotar las reglas quedaban expuestos 991 archivos, incluidos `markdown/` y `markdown_latex/` con texto de libros y ZIPs MIT). Sin push. `rag_index.duckdb` sigue rastreado por decision del usuario. Propuesta ROC/Cholesky APROBADA tal cual.
**Delta [19] (28-11):** PUSH `origin/master` = `b5db558` (limpieza copyright). Los 97 archivos siguen en el historial de git/GitHub (reescritura solo si el usuario lo pide). ROC/Cholesky: plan.md escrito, en implementacion.
**Delta [19] (28-11):** `report.md` de paper-vs-realidad actualizado con §6 (B1 pasa a solo texto con `R4XL-Wooldridge.xlsx`; B2/B3/I6 en curso; reconexion mejorada; copyright). Re-evaluacion completa pendiente tras desplegar ControlJulia y ROC/Cholesky.
**Delta [19] (28-11):** ControlJulia: arreglo `84b0eb5` en master local (sin push; ResolveFunction devuelve nothing si el modulo no existe), ctest 442/442, review APPROVED, repro real vivo 25 s. Paquete `.agents\tasks\controljulia-crash\deploy\` (solo `C:\NEVEN\ControlJulia.exe`; origen en el worktree `controljulia-crash`: no borrarlo antes de desplegar). Esperando decision: desplegar ya o junto con ROC/Cholesky.
**Delta [19] (29-11):** ControlJulia DESPLEGADO (`C:\NEVEN\ControlJulia.exe` sha 3AA2F23F...; backup `.agents\tasks\controljulia-crash\deploy\backup-20261129-085645-222`). Falta prueba del usuario (abrir Excel, J.ACP tras ~10 s) y Postcheck-NEVEN.ps1; luego push de `84b0eb5` y borrar worktree `controljulia-crash`.
**Delta [19] (29-11):** usuario verifico R/J/P.ACP con el ControlJulia nuevo; ControlJulia vivo minutos tras abrir Excel (antes moria en 1-5 s). PUSH `origin/master` = `84b0eb5`. Worktree/rama `controljulia-crash` borrados. Postcheck del paquete usa `/api/health` (404, falso fallo; el endpoint es `/health`).
**Delta [19] (29-11):** ROC/Cholesky: el paso propose quedo pausado tras escribir plan.md (mismo patron que B-08); el orquestador lo cerro y empezo la implementacion. LECCION: tras 'plan.md escrito', revisar inspect_workflow y destrabar si sigue en pausa.
**Delta [19] (29-11):** ROC/Cholesky listo: master local `ffb23f7` (sin push), R 40/40, Julia 12/12, pytest 20/20, review APPROVED (menores: curva ROC cuadratica, filtro de largo distinto ignorado, regresion Python completa a repetir con Excel cerrado). Paquete `.agents\tasks\roc-auc-cholesky\deploy\`: 10 archivos en `C:\NEVEN\functions` (destinos actuales = repo base). Esperando cierre de Excel.
**Delta [19] (29-11):** ROC/Cholesky DESPLEGADO (10 archivos en `C:\NEVEN\functions` por hash, .R sin BOM; backup `C:\NEVEN_backup_roc-auc-cholesky_20261129_121407_432889`). Regresion Python completa con Excel cerrado: solo los 4 `test_start_studio_4_4` conocidos. Falta prueba del usuario en Excel y push de `ffb23f7`.
**Delta [19] (29-11):** BUG nuevo (previo a este cambio): `GET /api/functions` (list-functions a los 3 motores) cuelga Studio por completo (deja de aceptar conexiones, incluso /health); reinicio lo resuelve. Pendiente ALTA: investigar y averiguar si el TaskPane (p. ej. pestana Ayuda) llama a ese endpoint.
**Delta [19] (29-11):** BUG en prueba real: `=NevenX.R("Cholesky",,A1:C4,1)` -> 'MM_Cholesky: SetDatosX es requerido'. Causa probable: `MT_Cholesky_R.json` pone la matriz en a1; la convencion (AD_ACP.C) es a0, y con a0 vacio el dispatcher/XLL desplaza argumentos. Arreglo en `wf_b21f53a26ce0f8c3` (worktree `.worktrees/cholesky-a0` desde `ffb23f7`): llamada pasa a `=NevenX.R("Cholesky",A1:C4,,1)`. Sin push de `ffb23f7` hasta cerrar esto.
**Delta [19] (29-11):** usuario verifico en Excel: AUC = 0.75 (MR_ROC OK). Pendiente probar JM_Cholesky y PM_Cholesky; arreglo de MM_Cholesky en curso.
**Delta [19] (29-11):** Cholesky R: causa real = ControlR (`rinterface_common.cc` RCallSEXP) DESCARTA argumentos omitidos y compacta los demas; `,,A1:C4,1` llega como a0=rango, a1=1. Arreglo `b1b043b` (master local, sin push): sidecar en a0 + excepcion en `R4XCL-0-NevenX.R` (a1 escalar = TipoOutput si el sidecar no declara a1). Review APPROVED. Paquete `.agents\tasks\cholesky-a0\deploy\` (4 archivos, hashes verificados). Limitacion general sin corregir: un hueco antes de Filtro (pos 6) desplaza los argumentos.
**Delta [19] (29-11):** JM_Cholesky OK en Excel. PM_Cholesky da columna de 3 #VALOR!: `python_interface.cc` PyObjectToVariable convierte toda lista en arr Nx1 (sin soporte de listas anidadas/matrices). Arreglo en `wf_f17d5510ba4dcc99` (recompila ControlPython.exe). Plan: desplegar junto con el arreglo de MM_Cholesky (`.agents\tasks\cholesky-a0\deploy\`) en un solo cierre de Excel; push de `ffb23f7`..`b1b043b` despues.
**Delta [19] (29-11):** ControlPython 2D listo: `e88e551` (master local, sin push; listas de listas -> arr rows x cols column-major), ctest 454/454, review APPROVED sin hallazgos. Paquete `.agents\tasks\controlpython-2d\deploy\` (ControlPython.exe en `files\`, hashes verificados). Despliegue conjunto pendiente con `cholesky-a0`: requiere Excel cerrado y que ningun ControlPython.exe corra (tambien el de Studio).
**Delta [19] (29-11):** preocupacion del usuario (VALIDA): demasiadas formas de llamada visibles (`R.Proc(...)`, `NEVEN.R`, `NEVEN.R.Call`, `NevenX.R(proc,a0..a11)`, `NEVEN.Chart.*`) confunden y dificultan que la comunidad agregue funciones. Evidencia de hoy: posiciones de NevenX + compresion de argumentos vacios (Cholesky), reglas distintas por motor (header, aliases solo R, missing), salida 2D de Python. Propuesta: forma oficial `Motor.Procedimiento` con contrato comun R/J/P, sidecar opcional, demas formas avanzadas/compatibles; antes, investigacion de solo lectura (pendiente de aprobacion). Afecta al paper.
**Delta [19] (29-11):** DECISION del usuario: contrato UNICO de funciones (gobernanza del crecimiento); lanzada investigacion solo lectura `wf_46c3ea5b9f088090` (informe `.agents\tasks\contrato-unico\report.md`). Usuario aprueba desplegar cholesky-a0 + controlpython-2d (migrar despues si hace falta); a la espera de que cierre Excel (PID 19188 abierto).
**Delta [19] (29-11):** DESPLEGADOS cholesky-a0 (4 archivos, backup `C:\NEVEN_backup_cholesky-a0_20261129_191323_4d9238`) y ControlPython.exe 2D (backup `.agents\tasks\controlpython-2d\deploy\backup-20261129-191323-d41a07`). Via Studio R/Julia/Python devuelven la misma orientacion de matriz (Python ya coincide).
**Delta [19] (29-11):** BUGS nuevos: (1) Studio recien arrancado: la primera peticion a R cuelga y, como el servidor atiende de a una, el puerto 5555 termina rechazando conexiones (mismo sintoma que /api/functions); esperar ~75 s tras arrancar lo evito. (2) `/api/<lang>` muestra las matrices TRANSPUESTAS en los tres motores (`rows` sale column-major); probablemente afecta a Run Script. Pendientes ALTA para el contrato/robustez.
**Delta [19] (29-11):** informe contrato unico (`.agents\tasks\contrato-unico\report.md`): recomienda `Motor.Procedimiento` oficial (129 formulas directas en 41 libros, 0 NevenX; el paper ya lo presenta). Hallazgos: `CentrarDatos` no existe (real `Escala`); R/J/P.ACP son tres funciones distintas y NO versionadas (`Dist/` ignorado); `R.ACP` vs alias `ACP`->`AD_ACP.C`; 53 formulas de ejemplo con huecos (compactacion inferida, falta ensayo); 8 sidecars y 28/62 aliases fantasma; `PM_Cholesky` sin `register_function` (no existe `=P.PM_Cholesky`); doc `=NEVEN.p("f",...)` inexistente. Decisiones D1-D6 pendientes del usuario; plan por fases 0-5.
**Delta [19] (29-11):** DECISIONES contrato unico (`.agents\tasks\contrato-unico\decisiones.md`): D1 `Escala`; D2 X primero; D3 7 posiciones fijas, extras solo desde la 8; D4 siempre con encabezado, la funcion descarta la fila internamente si necesita matriz pura; D5 `#NEVEN! Motor.Proc: mensaje`; D6 nombres cortos, largos como alias. ROC/Cholesky CONGELADOS (desplegados, commits `ffb23f7`/`b1b043b`/`e88e551` sin push). Lanzada Fase 0 `wf_63f524c3b97272ed`: versionar funciones solo en prod/Dist, lint en modo informe + linea base, libro `ensayo-huecos.xlsx` para el usuario.
**Delta [19] (29-11):** PUSH `origin/master` = `e88e551` (ROC/Cholesky + arreglo de posicion + ControlPython 2D, congelados). Worktrees/ramas `roc-auc-cholesky`, `cholesky-a0`, `controlpython-2d` borrados. Fase 0 en curso en `.worktrees/contrato-fase0`.
**Delta [19] (29-11):** Fase 0 (sin commit aun): ~20 archivos de prod copiados a `src/libreria`; linea base `.agents\tasks\contrato-unico\linea-base.md`: 108 funciones Excel, 0 con la firma de 7 posiciones, 36 con TipoOutput default 0, 8 sidecars y 28/62 aliases fantasma, 11 colisiones de nombre; CF-07 marca 62/75 .R no ASCII/BOM/llaves (por verificar si son solo tildes). `ensayo-huecos.xlsx` listo. En revision.
**Delta [19] (29-11):** Fase 0 APPROVED y en master local `8f48b56` (sin push): 28 funciones versionadas, `src/scripts/neven_lint.py` modo informe + test, linea base, `ensayo-huecos.xlsx`, `fase0.md` (propuesta Fase 1 en 8 puntos). CF-07 aclarado: 0 BOM y 0 llaves desbalanceadas; los 62 .R solo tienen tildes (INV-NX-01 aplica a NevenX.R). Pendiente ALTA: ensayo de huecos del usuario y decisiones de Fase 1 (fantasmas, colision ACP, ubicacion unica, 6 funciones repo != prod).
**Delta [19] (29-11):** ensayo de huecos (preliminar, sin valores guardados): controles OK; el usuario percibe que el hueco se interpreta como CERO (hipotesis D no prevista); R.KNN siempre devuelve lo mismo. Pendiente: que guarde el libro (Ctrl+S) o envie captura para clasificar caso por caso.
**Delta [19] (30-11):** ensayo de huecos MEDIDO (libro guardado): R COMPACTA (`R.KNN(X,Y,,1)` da la ayuda con K=1); Julia con hueco = 'julia exception'; Python con hueco = #VALUE!; `R.MR_Lineal` con huecos = 'parse error'. No es 'cero'. GRAVE: el control sin huecos `R.KNN(X,Y,5,1)` usa K=1 (el 5 no llega). Investigacion `wf_cee1c242559db513` (informe `.agents\tasks\contrato-unico\argumentos-directos.md`).
**Delta [19] (30-11):** CORRECCION (`.agents\tasks\contrato-unico\argumentos-directos.md`): R.KNN NO pierde K (la celda C12 guardada tenia K=1; la matriz CSE no se reedita con Enter; datos separables dan 100% con cualquier K). CAUSA REAL de los huecos: `neven-languages.json` perdio `"named_arguments": true` que BERT tenia para R; sin nombres `RCallSEXP` compacta. Rompe 53 formulas de ejemplo (45 MR_Lineal...). 'parse error' = cualquier error de R (`rinterface_common.cc:892`, mensaje perdido). Julia/Python pasan nothing/None (fallan, mensaje perdido). Propuesta: activar `named_arguments` en R antes de Fase 1 (requiere aprobacion: cambia huecos de corrimiento a defecto).
**Delta [19] (30-11):** usuario aprueba `named_arguments` para R + error real de R con formato D5 (`#NEVEN! R.<f>: <mensaje>`). Lanzado `wf_dcc11e723f279e38` (worktree `.worktrees/r-named-args` desde `8f48b56`; recompila ControlR.exe; revisa interaccion con NevenX/Cholesky).
**Delta [19] (30-11):** `d6d2d91` (master local, sin push; review APPROVED): `named_arguments` en R + error `#NEVEN! R.<f>: <msg>` en RCall; DESPLEGADO ControlR.exe + neven-languages.json (backup `.agents\tasks\r-named-args\deploy\backup-20261130-185858-6927f53a`), postcheck OK. NevenX.R no afectado. REGRESION de Fase 0: ctest `RLibraryTests.NoEvalParseInRLibraryFiles` falla desde `8f48b56` porque se versionaron 3 .Studio.R de prod con eval(parse) (RG_Davidson_MacKinnon, RG_Newey_West, RG_RESET); resolver en Fase 1. Falta prueba del usuario con ensayo v2.
**Delta [19] (01-12):** usuario verifico `ensayo-huecos-v2.xlsx` variando parametros: TODO satisfactorio (huecos = defecto; con y sin huecos dan lo mismo). PUSH `origin/master` = `d6d2d91` (incluye Fase 0 `8f48b56`). Worktree `r-named-args` borrado. Siguiente: Fase 1 (empezar por los 3 .Studio.R con eval(parse) que rompen ctest).
**Delta [19] (01-12):** decisiones Fase 1 (anexadas a `decisiones.md`): F1-1 fantasmas caso por caso; F1-2 nombre oficial `R.ACP()` (implementacion detras: comparar ML-Avanzado vs AD_ACP.C); F1-3 ubicacion unica `src/libreria`; F1-4 comparar las 6 funciones repo!=prod antes de decidir. Lanzada Fase 1 `wf_60653f75f5722039` (paso A: arreglar eval(parse) de 3 .Studio.R; pausa con `fase1-decisiones.md`).
**Delta [19] (01-12):** decisiones: `R.ACP()` = `AD_ACP.C` (la ACP de ML-Avanzado deja el nombre corto); D7: prefijos de familia (AD_=Analisis de datos, MR_, ST_, MM_...) pasan a metadato de CATEGORIA como en Excel. Enviado al paso B de Fase 1 (seccion B4: mapeo prefijo->categoria y nombres cortos). Paso A `e201995`: eval(parse solo estaba en comentarios; NoEvalParse pasa.
**Delta [19] (01-12):** D7 confirmado: AD=Analisis de datos, MR=Regresion, ST=Series de tiempo; MM se divide por campo (Algebra lineal, Optimizacion, Calculo, ...), clasificando por contenido real. Enviado al paso B.
**Delta [19] (01-12):** Fase 1 PAUSA 1 (`.agents\tasks\contrato-unico\fase1-decisiones.md`): B1 8 sidecars con .Studio.R funcionando (recomendado crear envoltorios Excel), borrar 15 de 28 aliases; B2 ACP ML vs AD_ACP.C mismos valores propios/cargas, distintas firma/salidas, AD salida 11 rota, aviso: cambiar R.ACP altera libros actuales; B3 conservar repo en 5/6 (Binaria y Aleatorios corrigen bugs de prod), en functions.jl conservar prod para KNN/Regresion; B4 109 nombres cortos en 14 categorias, colision J.KNN. Esperando decisiones del usuario.
**Delta [19] (01-12):** decisiones Pausa 1 (en `decisiones.md`): B1.a crear 8 envoltorios Excel; B1.b borrar aliases solo con uso cero verificado (incluye `F:\ordenar`); B2 eliminar ACP de ML, sin R.ACPResumen, salidas faltantes como nuevos TipoOutput de R.ACP (=AD_ACP.C), corregir salida 11; B3 de acuerdo; B4 aceptado, J.KNN = JML_KNN. Enviado al paso C.
**Delta [19] (01-12):** Fase 1 APPROVED (rama `contrato-fase1`, 6 commits e201995..13f902c): 8 envoltorios Excel, R.ACP=AD_ACP.C (+TipoOutput 14 = informe visual de la ACP de ML, eliminada), 13 aliases borrados con uso cero verificado en 153 libros (repo, C:\NEVEN, F:\ordenar) y 10 redirigidos, ubicacion unica src/libreria, CONTRATO_FUNCIONES.md, lint --enforce, plantillas, ontologia P2; ctest 466/466. Ningun libro usa =R.ACP. Merge ff aprobado (sin push); despliegue de 31 archivos preparado en `.agents\tasks\contrato-fase1\deploy`. BUG GRAVE nuevo: `R4XCL_INT_FILTRAR` desalinea Filtro una fila (aplica la mascara incluyendo el encabezado): resultados de toda funcion R con Filtro son incorrectos; requiere decision del usuario.
**Delta [19] (01-12):** usuario aprueba arreglar Filtro antes de desplegar. Lanzado `wf_821b1daa959eb07f` (worktree `.worktrees/filtro-fix` desde `13f902c`): causa, inventario de libros con Filtro no nulo, arreglo + test vs lm(), y paquete de despliegue UNIFICADO (Fase 1 + Filtro) que reemplaza al de `contrato-fase1`.
**Delta [19] (02-12):** Filtro CORREGIDO (`e3447f2` master local, sin push; review APPROVED): `R4XCL_INT_FILTRAR` (Interno-1.R:577-583) aplicaba la mascara sin encabezado a `cbind` con encabezado. Afectaba toda la ruta numerica (MR_*, AD_ACP.C, KMedias, Arbol, econometria...). Impacto: 45 formulas con Filtro no nulo cambian (Wooldridge CAP04/CAP07, GermanCredit MR_Binario.C, 'Prueba NEVEN*', OLS-IA). DESPLEGADO paquete unificado Fase 1 + Filtro (27 archivos; backup `C:\NEVEN_backup_fase1_filtro_20261202-0733`). Pendiente: prueba del usuario, re-verificar CAP04/CAP07 contra el libro y el caso GermanCredit del paper, push.
**Delta [19] (02-12):** postcheck del paquete unificado OK (27/27 archivos iguales al manifest; 0 .R con BOM en `C:\NEVEN\functions`).
**Delta [19] (02-12):** usuario valida Wooldridge CAP04/CAP07 y funciones nuevas OK tras el despliegue. Defectos: (1) `=R.ACP()` da #NOMBRE! (ACP definida en R4XCL-AD-ACP.R y parsea bien en Rscript; causa sin determinar); (2) TipoOutput=12 de MR_Lineal muestra rownames 1..8 en rango de 1 columna (SEXPToVariable antepone rownames); (3) el ControlR relanzado de Studio no tiene `NEVEN` (startup.r no cargado). Investigacion `wf_42a986354b367596` (informe `.agents\tasks\contrato-unico\defectos-post-despliegue.md`). Push de `13f902c`/`e3447f2` pendiente.
**Delta [19] (02-12):** causas (`defectos-post-despliegue.md`): (1) R.ACP/R.AD_ACP.C #NOMBRE! porque la ayuda del argumento TipoOutput (`R4XCL-AD-ACP.R:314`) tiene 361 caracteres y Excel limita a 255 (neven.log 'ERR register function 1000'); arreglo + regla de lint en `wf_39929a065b0ab0e3`. (2) rownames "1".."n" de data.frame salen como columna extra (`rinterface_common.cc:650-656`): decision del usuario pendiente (cambia la forma de las salidas). (3) ControlR de Studio nunca carga startup.r/functions: diseno, no regresion.
**Delta [19] (02-12):** R.ACP registro: `3082b98` (master local, sin push; review APPROVED): ayuda TipoOutput 361 -> 222 caracteres; regla CF-13 (ayudas <= 255, sin lista blanca) + 3 tests; doc y plantilla. Paquete `.agents\tasks\racp-registro\deploy` (1 archivo: R4XCL-AD-ACP.R). Esperando que el usuario cierre Excel.
**Delta [19] (02-12):** usuario aclara: NEVEN usa matrices DINAMICAS de Excel 365 (sin {} ni Ctrl+Mayus+Enter); el 1..8 se veia por usar {} de 1 columna. Con desbordamiento dinamico se ven rownames + R4XCL_Residuos = 0.2358, -0.2981, -0.4072, 0.4970, 0.4085, -0.6079, 0.3831, -0.2112: Filtro corregido CONFIRMADO en Excel real. Pendiente: decidir si se suprime la columna de rownames 1..n (D-salida del contrato) y documentar en CONTRATO_FUNCIONES.md que NEVEN asume matrices dinamicas.
**Delta [19] (02-12):** usuario aprueba quitar la columna de rownames 1..n (solo resultado con encabezado). Lanzado `wf_23a3ba02887447d7` (worktree `.worktrees/sin-rownames` desde `3082b98`): inventario de impacto, cambio en ControlR SEXPToVariable + GTest, doc de matrices dinamicas, paquete UNIFICADO con R4XCL-AD-ACP.R de racp-registro.
**Delta [19] (02-12):** DESPLEGADO racp-registro (R4XCL-AD-ACP.R sha 3735A5B9...; backup `C:\NEVEN_backup_racp_registro_20261202-1103`) aprovechando Excel cerrado; el paquete de sin-rownames llevara solo ControlR.exe (nota en `.agents\tasks\sin-rownames\NOTA-orquestador.md`). Falta prueba de =R.ACP en Excel.
**Delta [19] (02-12):** `=R.ACP()` FUNCIONA en Excel (lista 0..14). Hallazgos: (a) J.ACP/P.ACP tienen otra firma (Q_componentes) y solo 0..5 salidas: incumplen el contrato (mismo nombre = misma firma y salidas en R/J/P); (b) TipoOutput 12 (Biplot) y 3 (graf. correlaciones) usan `BERT.graphics.device` (startup.r:35), que solo guarda un PNG en Documents\NEVEN\graphics sin mostrarlo; mismo patron en NonParRolCor, TextMining, Graficacion, Mapa; TipoOutput 99 si embebe. (c) sin-rownames: 6 formulas afectadas (ensayos, R4XL-ArbolDecision, R4XL-KMedias, R4XL-SVM), 0 referencias a columnas desplazadas; DUDAS: KMedias usa rownames como numero de cluster; regla ancha (enteros crecientes) vs estricta (1..n).
**Delta [19] (02-12):** decisiones D8-D11 (en `decisiones.md`): D8 matrices dinamicas; D9 regla ancha de rownames + KMedias con columna `R4XCL_Cluster` (enviado a sin-rownames); D10 paridad ACP R/J/P -> `wf_22b0b2a91a63ed82` (`.worktrees/acp-paridad`, pausa de diseno); D11 graficos al VISOR (manifiesto + office.js, se actualizan al recalcular), eliminar BERT.graphics.device -> `wf_be898a0d0376eac2` (`.worktrees/graficos-visor`, pausa de diseno).
**Delta [19] (02-12):** sin-rownames en master local `5289866` (review APPROVED, ctest 473/473). El paquete omitia `R4XCL-AD-KMediass.R` (columna R4XCL_Cluster): el orquestador lo anadio al manifest y el dry-run paso; espera cierre de Excel. Aviso: un paso borro Deploy/Rollback de `racp-registro\deploy` (backup `C:\NEVEN_backup_racp_registro_20261202-1103` intacto).
**Delta [19] (02-12):** disenos en pausa: graficos-visor (pestana Visor del TaskPane con office.js, Plotly en `C:\NEVEN\bridge\visor`, Q1-Q7) y acp-paridad (R.ACP tiene 5 posiciones, no 7; TipoOutput 13 roto, 0 exige datos; 1% = divisor n; solo ML.xlsx usa J/P.ACP; Q1-Q6). Recomendado aprobar todo y hacer graficos antes que paridad (ambos tocan R4XCL-AD-ACP.R). Esperando al usuario.
**Delta [19] (02-12):** disenos aprobados (en `decisiones.md`): acp-paridad tal cual; graficos-visor con enmiendas: Q1 embeber NEVEN.View en una pestana Visor del TaskPane (todo tipo de contenido, no solo Plotly); Q2 migrar ya las 7 funciones HTML de NEVEN.v; Q3 TipoOutput 99 solo cambia de destino al visor; Q4 eliminar BERT. Ambos workflows siguen en paralelo; graficos toca solo ramas 3/12/99 de R4XCL-AD-ACP.R y paridad no las toca.
**Delta [19] (02-12):** acp-paridad en master local `e2d4de1` (review APPROVED; J.ACP/P.ACP con 7 posiciones y salidas 0..14, paridad 1e-8 con R, sin reconstruir sysimage). Paquete `.agents\tasks\acp-paridad\deploy` (8 archivos, incluye R4XCL-AD-ACP.R nuevo). Se quito R4XCL-AD-ACP.R del paquete sin-rownames para que no pise la version nueva. Orden de despliegue: sin-rownames -> acp-paridad, con Excel cerrado. graficos-visor en implementacion (Etapa 1 sin C++, Etapa 2 con C++).
**Delta [19] (02-12):** DESPLEGADOS sin-rownames (ControlR.exe + KMediass.R; backup `C:\NEVEN_backup_sin_rownames_20261202-121740`) y acp-paridad (8 archivos; backup `C:\NEVEN_backups\acp-paridad`), hashes verificados, __pycache__ limpiado. Falta prueba del usuario (R/J/P.ACP iguales, ML.xlsx, MR_Lineal 12 sin rownames, KMedias R4XCL_Cluster) y push de `13f902c..e2d4de1`.
**Delta [19] (02-12):** prueba del usuario: MR_Lineal 12 sin rownames OK; ML.xlsx OK; graficos pendientes del visor. TipoOutput=0 distinto en P/J/R.ACP: los fuentes desplegados tienen el MISMO catalogo 0..14; la diferencia viene de la ruta de compatibilidad (forma antigua: numero en la posicion 2, p. ej. `=J.ACP(IRIS.x, n, tipo)`) que conserva el menu viejo 0..5 por diseno (Q2). Propuesto migrar ML.xlsx a la forma nueva y retirar la ruta antigua. KMedias a validar en `C:\NEVEN\examples\Excel\BONILLA\R4XL-KMedias.xlsx`.
**Delta [19] (02-12):** `F:\ordenar\Ejemplos NEVEN\ML.xlsx` hoja PCA A4/B4/C4 usan la forma antigua con `IRIS.x`=IRIS!A2:D151 (sin encabezado); en R la compatibilidad toma B2 como Escala y B1 como Filtro (semantica distinta a J/P). Propuesto al usuario reescribir a `=X.ACP(IRIS!$A$1:$D$151,,$B$3,,,$B$1)` y luego retirar la ruta antigua en R/J/P; Q_componentes queda como posible extra en pos 8.
**Delta [19] (02-12):** usuario valida KMedias (R4XCL_Cluster) y aprueba retirar la forma antigua de ACP. PUSH `origin/master` = `e2d4de1` (10 commits: Fase 1, Filtro, R.ACP 255, sin-rownames, acp-paridad); worktrees terminados borrados (queda graficos-visor). Lanzado `wf_ea3fbbad7d1d5f50` (acp-sin-legado): inventario, retirar legado J/P (R solo si R4XL-ACP.xlsx no depende de la forma de 5 posiciones), error claro D5. El usuario debe reescribir ML.xlsx A4/B4/C4.
**Delta [19] (02-12):** acp-sin-legado APPROVED (`8d50a28`, bucle cerrado por el orquestador; menor: CONTRATO_FUNCIONES.md:155 cita _acp_legado): legado retirado en J/P, R CONSERVADO. Inventario (`.agents\tasks\acp-sin-legado\uso.md`): la forma de 5 posiciones de R se usa en R4XL-ACP.xlsx A5 (4 copias), CAP03.xlsm 3.2e!S6 (4 copias), PCA Dent v2.xlsx D27, R4XL-ACP (version 1).xlsx, Prueba NEVEN*.xlsx. REGRESION ya en produccion desde acp-paridad: `CAP03 S6 =R.AD_ACP.C(L1:O527,,,Q2)` (pos 2 vacia, la deteccion no la ve) hoy toma Q2 como Categorica y TipoOutput=0. Requiere migrar esas formulas.
**Delta [19] (02-12):** graficos-visor APPROVED (`890e19a`, Etapa 1): helpers .neven_visor/_neven_visor/neven_visor, R.ACP 3/12/99 y 15 funciones R al visor, pestana Visor (visor.js, office.js + sondeo), /api/visor/*, CF-14, BERT retirado; pendiente Etapa 2 (C++) y migrar funciones HTML de Python/Julia; helper Julia SIN probar. LECCION: los agentes dicen 'Rscript/julia no instalados': dar rutas absolutas (`C:\Program Files\R\R-4.6.1\bin\Rscript.exe`, `C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin\julia.exe`).
**Delta [19] (02-12):** master local `d607aba` (acp-sin-legado `8d50a28` + graficos-visor). Paquetes listos y disjuntos: acp-sin-legado (2 archivos J/P) y graficos-visor (20 archivos; startup.r fusionado con produccion: prod tenia cambios no versionados). BLOQUEO: `J4XCL-Visor.jl` usa `JSON3`, que no existe en el entorno de ControlJulia ni en la sysimage (probado con `-J C:\NEVEN\neven_julia.dll`). Arreglo en `wf_82ca43aa2c394fc9` (serializador sin dependencias, lint CF-15 de paquetes Julia, AutoLoader robusto, paquete regenerado). No desplegar graficos-visor hasta que termine.
**Delta [19] (02-12):** `e8e9acb` (master local): J4XCL-Visor.jl sin JSON3 (serializador propio), CF-15 (paquetes Julia permitidos), AutoLoader ya hacia try/catch por archivo; paquete graficos-visor regenerado. Listos para desplegar: graficos-visor + acp-sin-legado. Usuario: =J.ACP nueva forma funciona en R4XL-ACP, pero el asistente de Excel no muestra nombres de parametros en J (R y P si) y la descripcion sale con la firma en bloque `julia. Lanzado `wf_f7f26527fceb5757` (ListFunctions de Julia toma m.ms[1]; + diagnosticar DataLab Julia 'roto por dos errores').
**Delta [19] (02-12):** usuario decide UN solo despliegue al final del dia: graficos-visor + acp-sin-legado + julia-argnames juntos, tras terminar `wf_f7f26527fceb5757`.
**Delta [19] (02-12):** julia-argnames APPROVED, master local `e7710b2` (sin push): ListFunctions de Julia usa el metodo con mas argumentos y limpia la descripcion; DataLab Julia arreglado (4 causas en `.agents\tasks\julia-argnames\datalab-julia.md`: JSON3, splat Dict{String}, escapes en triple comilla, Dict sin conversion a Variable -> ahora JSON por _nv_json_write). Menores: sin ayuda por argumento en Julia; DataLab Julia sin prueba en vivo; startup.jl conserva ListFunctions original. Despliegue unico listo (orden: acp-sin-legado -> graficos-visor -> julia-argnames; J4XCL-Visor.jl identico en ambos). Esperando cierre de Excel.
**Delta [19] (02-12):** usuario confirma R/J/P.ACP con el mismo menu 0..14 (ML.xlsx migrado a la forma nueva). Visor = pestana 'Visor' del TaskPane (taskpane.html:370, visor.js); aun NO desplegado (Excel abierto, PID 1020452). Pendiente BAJA: conectar J.ACP/P.ACP salidas 3 y 12 al helper del visor (hoy devuelven 'requiere el visor... aun no disponible'; `J4XCL-AD-ACP.jl:122`, `ad_acp.py:158`).
**Delta [19] (02-12):** DESPLIEGUE UNICO hecho (hashes OK): acp-sin-legado (backup `C:\NEVEN\backup\acp-sin-legado-20261202-192928`), graficos-visor y julia-argnames (backups en sus carpetas deploy). Studio reiniciado (health 200, pestana Visor y visor.js servidos). Falta prueba del usuario en Excel (visor R.ACP 3/12, J.ACP con nombres de parametros, DataLab Julia). Pendiente push de `d607aba..e7710b2` y borrar worktrees.
**Delta [19] (02-12):** usuario confirma que el despliegue unico FUNCIONA (visor, nombres de parametros en J, resto). PUSH `origin/master` = `e7710b2` (acp-sin-legado, graficos-visor, visor-julia-json, julia-argnames); worktrees y ramas borrados. PENDIENTES: (ALTA) migrar formulas con forma antigua de R.ACP (CAP03 3.2e!S6 x4 copias, R4XL-ACP A5 x4, PCA Dent v2 D27) y luego retirar la forma antigua en R; (MEDIA) conectar J/P.ACP 3 y 12 al visor; Etapa 2 del visor (C++: NEVEN.View al visor, argumento Nombre); migrar funciones HTML de Python/Julia; DataLab Julia sin prueba en vivo; suite numerica de regresion; adaptar ROC/Cholesky al contrato; paper (cifras, 'Table ??', ROC/Cholesky, citar R4XL-Wooldridge.xlsx, aviso rag_index.duckdb, categorias y nombres cortos). Commit de bitacora y artefactos .agents/tasks (sin backups ni .bak).
**Delta [19] (02-12):** commit `3dba1ea` (bitacora CHAT*.md + 713 artefactos de .agents/tasks, sin backups ni .bak, sin secretos) y PUSH: `origin/master` = `3dba1ea`. Sin subir a proposito: CHAT.md de la raiz, NEVEN.code-workspace, New-Manifest.ps1, barrido.R (origen no confirmado).
**Delta [19] (02-12):** usuario ve el Visor funcionando (Biplot ACP) y pide que la ventana 'Paleta de Colores' (`color-palettes.js`) tambien tematice los graficos del Visor. Lanzado `wf_a84acf1cc4bac603` (worktree `.worktrees/visor-paleta`): aplicador de paleta en visor.js (colorway, convencion de color tematizable/fijo/secuencial en los helpers R/J/P), redibujo al cambiar la paleta sin recalcular, PNG/SVG con paleta, ?v= subido.
**Delta [19] (03-12):** visor-paleta APPROVED (`265cb64` master local, sin push): paleta de Studio aplicada a los graficos Plotly del Visor (plotly-palette.js nuevo, redibujo al cambiar), tests pytest 52/node/R OK, sin prueba en Excel/WebView2. Paquete `.agents\tasks\visor-paleta\deploy` (JS + R/J/P del visor; reinicio de Studio, Excel y recarga del panel). Esperando cierre de Excel.
**Delta [19] (03-12):** usuario ve siempre 3 graficos en el Visor ('cache'). No es cache: las tarjetas son los 3 archivos de `C:\NEVEN\bridge\visor` (R.ACP.12.6f40a2c6, R.ACP.12.6fad8425, R.ACP.3.6f40a2c6, del 02-12 por pruebas con 2 conjuntos de datos distintos); la clave es Motor.Proc.TipoOutput.huella-de-columnas y solo se reemplaza al recalcular lo mismo; la limpieza es por antiguedad (7 dias / max 12 claves). Propuesto: boton 'Limpiar' y 'quitar' por tarjeta, limpiar al abrir Excel/sesion, titulos distinguibles (rango o fecha).
**Delta [19] (03-12):** causas de lo que el usuario ve en el Visor: (1) el 'x' de visor.js solo oculta en MEMORIA (`state.dismissed`), el archivo `bridge\visor\<clave>.json` sigue y la tarjeta reaparece al recargar el panel; (2) la paleta no aplica porque el paquete visor-paleta NUNCA se desplego (Excel abierto): produccion no tiene `plotly-palette.js` y `visor.js` es el anterior (sha 6836C11B). Lanzado `wf_e28455ebf8bcc235` (`.worktrees/visor-quitar`): POST /api/visor/quitar con token, 'x' persistente, 'Limpiar todo', y paquete UNIFICADO (paleta + quitar) que reemplaza al de visor-paleta.
**Delta [19] (03-12):** visor-quitar APPROVED (`3dfe62f`, rama; bucle cerrado por el orquestador por el mismo defecto de la condicion de parada): POST /api/visor/quitar (token, clave validada, 404, borra json y files/ auxiliar), x persistente con toast si falla, 'Limpiar todo', ?v= subido; pytest 83, JS 4 suites, lint OK. Siguen paso package (paquete unificado paleta + quitar) y merge.
**Delta [19] (03-12):** master local `3dfe62f` (visor-paleta + visor-quitar, sin push). Paquete UNIFICADO `.agents\tasks\visor-quitar\deploy` (8 archivos: plotly-palette.js nuevo, datalab.js, visor.js, taskpane.html, R4XCL-0-Visor.R, J4XCL-Visor.jl, neven_visor.py, neven_http_server.py); destinos de produccion = manifest (0 difieren); dry-run OK. Esperando cierre de Excel (PID 1148384 abierto). Tras desplegar: reiniciar Studio y recargar panel; las 3 tarjetas viejas de `bridge\visor` se quitan con la 'x' o 'Limpiar todo'.
**Delta [19] (03-12):** DESPLEGADO paquete unificado visor-paleta + visor-quitar (8 archivos, hashes OK; backup `C:\NEVEN_backup_20261203-091319-065`). Studio reiniciado: health 200, plotly-palette.js servido, boton Limpiar presente; POST /api/visor/quitar: 401 sin token, 400 con ruta maliciosa (neven-config.json intacto), 404 si no existe. Las 3 tarjetas viejas siguen en `bridge\visor` hasta que el usuario las quite. Falta prueba del usuario y push de `3dba1ea..3dfe62f`.
**Delta [19] (03-12):** usuario valida TODAS las pruebas del visor (x persistente, Limpiar todo, paleta en biplot y mapa de calor, PNG con paleta, D3/QuickPlot). PUSH de `3dba1ea..3dfe62f` (visor-paleta `265cb64` + visor-quitar `3dfe62f`) y commit de bitacora. Pendientes: ver deltas anteriores (migrar formulas R.ACP forma antigua; J/P.ACP 3/12 al visor; Etapa 2 visor C++; paper).
**Delta [19] (03-12):** usuario migro las formulas de ACP en `C:\NEVEN\examples\Excel` (R4XL-ACP.xlsx: R/J/P.ACP forma nueva en A5/G5/M5; CAP03 3.2e!S6 `=R.ACP(L1:O527,,,,,Q2)`). Copiadas a las rutas del repo (commit `21f6463` solo R4XL-ACP.xlsx; CAP03 queda local por estar ignorada, derechos de autor). `F:\ordenar` NO se toco: PCA Dent v2 D27, R4XL-ACP (version 1), Prueba NEVEN* siguen con la forma antigua de R, por eso AUN NO se retira la forma antigua de R.ACP. Lanzados: `wf_26ab2b55a85de9b3` (J/P.ACP 3 y 12 al visor + migrar funciones graficas de Julia/Python, sin C++) y `wf_6251cdd39250d94f` (actualizacion del paper: copia de seguridad, borrador en `.agents\tasks\paper-update\draft`, pausa con `plan-cambios.md`). El paper esta en `src/docs/Paper` que git IGNORA.
**Delta [19] (03-12):** visor-jp APPROVED y en master local `7de83ed` (sin push): J.ACP/P.ACP 3 y 12 publican en el Visor el mismo Plotly que R.ACP; informes ML de Julia/Python y P.AnalizarTexto(,1) migrados; NO migradas (libros F:\ordenar con NEVEN.v): Dashboard, DataStudio, Timeline, Red, Geodata, GeoLive, render_plot y ML de NEVEN-SIM; test ajeno falla: test_datalab_handler. Paquete `.agents\tasks\visor-jp\deploy` listo (dry-run OK). Paper: plan de 79 cambios en `.agents\tasks\paper-update\plan-cambios.md` + 12 decisiones del autor; copia de seguridad `C:\NEVEN_backup_paper_20261203-101026`; MiKTeX disponible. Hallazgo: R4XL-Wooldridge.xlsx es solo un cargador de datos k401k, NO contiene la validacion.
**Delta [19] (03-12):** visor-jp verificado (7 destinos de produccion = manifest; Excel abierto, PID 1154064). Paper en pausa esperando al autor: 12 decisiones (`plan-cambios.md` seccion 4) y APROBADO/RECHAZADO/ENMENDADO por ID C-001..C-081; clave: (1) /guard:cf implementar A-06 o retirar; (2) DONDE esta la validacion Wooldridge (R4XL-Wooldridge.xlsx es solo cargador k401k); (3) AUC del credito 0.7385 (MR_Binario.C) vs 0.75 (prueba de 4 datos de MR_ROC); (4) Studio tiene 10 pestanas; (5) Extraer_outputs no existe; (6) JM_Algebra redondea a 6 decimales; (7) equipo y version de mediciones; (8) limitaciones y declaracion de rag_index.duckdb; (9) bibliografia (Panko2016, Quarto2023).
**Delta [19] (03-12):** DESPLEGADO visor-jp (7 archivos J/P: J4XCL-AD-ACP.jl, J4XCL-ML-Avanzado.jl, J4XCL-Visor.jl, ad_acp.py, ml_classification.py, neven_visor.py, text_analysis.py; backup `C:\NEVEN_backup_20261203-142406`); Studio reiniciado. Falta prueba del usuario (J.ACP/P.ACP 3 y 12 en el Visor) y push de `21f6463..7de83ed`.

**Delta [19] (03-12):** verificado: master local 7de83ed sigue 2 commits por delante de origin/master 4cff4e0; workflow del paper wf_6251cdd39250d94f sigue pausado en plan. Sin cambios; esperando prueba del Visor y decisiones del paper (A-06, Wooldridge, AUC, datos de medicion).
**Delta [19] (03-12):** consulta del usuario: explicado que 'visor-jp' = tarea que lleva J.ACP/P.ACP 3 y 12 (y informes ML de Julia/Python) al Visor (ya desplegada, falta su prueba) y que A-06 = /guard:cf (CFG) en NEVEN64.xll (auditoria SEC-11; el paper afirma CFG en todos los binarios, falso para el XLL; opciones: implementar o retirar la afirmacion). Recomendado implementar; sin decision aun. Sin cambios de codigo.
**Delta [19] (03-12):** usuario aprueba implementar A-06. Lanzado wf_29ccad14f76fdb9e (a06-guard-cf-xll): /guard:cf en add_link_options de NEVEN64.xll, rama/worktree propio (.worktrees/a06-guard-cf), verifica DllCharacteristics 0x0160 -> 0x4160, exports/dependents, ctest vs linea base, paquete de despliegue en .agents\tasks\a06-guard-cf\deploy e informe. No toca C:\NEVEN; despliegue tras 'Cerrado Excel'. Pendiente: aprobar los pasos del workflow creator.
**Delta [19] (03-12):** plan de wf_29ccad14f76fdb9e aceptado (setup, bucle code/review max 2). Worktree .worktrees/a06-guard-cf rama 06-guard-cf sobre 7de83ed creado; paso code en curso. Usuario avisa Excel cerrado; no hay nada que desplegar aun (visor-jp ya desplegado, A-06 sin paquete).
**Delta [19] (07-12):** A-06 APPROVED (rama 06-guard-cf, commit 74d5f08, sin merge ni push): /guard:cf en add_link_options de src/CMakeLists.txt + test BuiltBinaryVerification que lee DllCharacteristics del PE; XLL 0x0160 -> 0x4160, CET intacto, 2111 exports y 11 dependents identicos, ctest 474/474 (build en F:\a06build). DESPLEGADO C:\NEVEN\NEVEN64.xll (sha 1b664de6..., backup C:\NEVEN_backup_20261207-085601, postcheck OK; rollback: .agents\tasks\a06-guard-cf\deploy\Deploy-NEVEN.ps1 -Rollback -Aprobado). Riesgo: carga con CFG dentro de Excel sin probar; el XLL nuevo sale de HEAD y trae tambien fuentes posteriores al 26-11. Falta prueba del usuario (abrir Excel, complemento carga, R/J.ACP, Studio/Visor), merge y push (21f6463, 7de83ed, 74d5f08).
**Delta [19] (07-12):** prueba del usuario tras A-06: R.ACP OK; P.ACP '#NEVEN! ... SetDatosX debe incluir el encabezado (D4)'; J.ACP #NOMBRE. Log: desde 04-12 10:30 (XLL anterior) ControlJulia sale con exit 1 en el primer arranque, el relanzamiento conecta pero se registran 0 funciones J.* (03-12: 70), asi que no es por CFG. Lanzado wf_06f6812f6dfb0750 (fix-jp-acp-julia-registro). A-06 se mantiene desplegado.
**Delta [19] (07-12):** P.ACP resuelto por el usuario (su formula no traia encabezados; sin cambio de codigo). J.ACP sigue #NOMBRE (0 funciones J.* registradas). wf_06f6812f6dfb0750 en paso diagnose (worktree .worktrees/jp-acp-07-12, base 7de83ed); avisado de concentrarse solo en Julia.
**Delta [19] (07-12):** jp-acp-07-12 APPROVED (rama jp-acp-07-12: 1d1d98 ConnectLanguages reintenta 2x/500 ms si el hijo murio al arrancar + e39c075 cherry-pick de A-06). Causa de J.* sin registrar: ControlJulia muere (exit 1) en el primer arranque y MapLanguageFunctions omite motores no conectados; el relanzamiento llega despues de RegisterFunctions. Causa del exit 1 INCONCLUSA (no reproducida; sospecha: carrera de arranque o JULIA_BINDIR del usuario apunta a Programs\Julia-1.12.6 de abril, distinto del juliaup). Paquete .agents\tasks\jp-acp-07-12\deploy (XLL sha 039458d6..., 0x4160), solo dry-run. Esperando cierre de Excel (PID 2149232).
**Delta [19] (07-12):** DESPLEGADO jp-acp-07-12: C:\NEVEN\NEVEN64.xll sha 039458d6... (reintento de ConnectLanguages + CFG), backup C:\NEVEN_backup_20261207-210531, postcheck OK. Falta: abrir Excel, probar J.ACP y revisar en neven.log 'Registered function N: J.'; luego merge/push de 21f6463, 7de83ed, 74d5f08/e39c075, 1d1d98.
**Delta [19] (08-12):** usuario confirma J.ACP OK. Log 08-12 15:45: Julia conecto al primer intento (el reintento no se ejercito) y se registraron 35 J.*. master fast-forward a e39c075 y PUSH (4cff4e0..e39c075: R4XL-ACP ejemplo, visor-jp, ConnectLanguages reintento, A-06 /guard:cf). Worktrees/ramas visor-jp, a06-guard-cf, jp-acp-07-12 borrados (74d5f08 sustituido por el cherry-pick e39c075). Pendiente: causa del exit 1 de ControlJulia (log del hijo por intento, JULIA_BINDIR del usuario), paper (decisiones), retirar forma antigua de R.ACP tras migrar F:\ordenar.
**Delta [19] (08-12):** consulta: explicada al usuario la forma antigua de R.ACP (X, Escala, Filtro, TipoOutput sin Y ni Categorica; R la detecta por un numero en pos 2; ambigua si pos 2 vacia). Propuesto: migrar PCA Dent v2 D27 (agregar 2 comas) y luego retirar la compatibilidad en R con error #NEVEN!. Sin decision ni cambios de codigo.
**Delta [19] (08-12):** usuario DECIDE: solo la forma del contrato para todas. Lanzado wf_70824492f0d6f20a (acp-r-sin-legado): retirar la compatibilidad antigua de R.ACP/R.AD_ACP.C, error #NEVEN! claro si pos 2 es escalar, docs/tests, paquete de despliegue. Formulas del usuario en F:\ordenar (PCA Dent v2 D27, R4XL-ACP (version 1), Prueba NEVEN*) dejaran de funcionar hasta migrarlas.
**Delta [19] (08-12):** acp-r-sin-legado APPROVED, master local 1c9ba94 (sin push): forma antigua de R.ACP/R.AD_ACP.C retirada, error '#NEVEN! R.ACP: SetDatosY debe ser un rango...' si pos 2 es escalar; TipoOutput 0..14 iguales (30 casos); tests R 68/125/107 PASS. Paquete .agents\tasks\acp-r-sin-legado\deploy (1 archivo R4XCL-AD-ACP.R). Esperando cierre de Excel (PID 83608). Reescrituras en informe.md (PCA Dent v2 D27, R4XL-ACP (version 1) A5/E21/E24, Prueba NEVEN* F5 -> borrar).
**Delta [19] (08-12):** DESPLEGADO acp-r-sin-legado (C:\NEVEN\functions\R4XCL-AD-ACP.R, sin BOM, backup C:\NEVEN_backup_20261208-162546, postcheck OK). Falta prueba del usuario y push de 1c9ba94.
**Delta [19] (08-12):** usuario confirma el error #NEVEN! de la forma antigua de R.ACP. PUSH e39c075..1c9ba94. Libros a migrar: F:\ordenar\PCA Dent v2.xlsx (D27), R4XL-ACP (version 1).xlsx (A5, E21, E24), Prueba NEVEN*.xlsx x5 (F5, borrar).
**Delta [19] (08-12):** usuario migro F:\ordenar\PCA Dent v2.xlsx D27 a la forma del contrato. Quedan con la forma antigua: R4XL-ACP (version 1).xlsx (A5, E21, E24) y Prueba NEVEN*.xlsx x5 (F5).
**Delta [19] (08-12):** usuario limpio R4XL-ACP (version 1).xlsx y Prueba NEVEN*.xlsx (pruebas no relevantes). CERRADO: ninguna formula conocida usa la forma antigua de R.ACP; contrato unico en R/J/P. Pendientes: decisiones del paper (wf_6251cdd39250d94f pausado en plan), causa del exit 1 de ControlJulia.
**Delta [19] (08-12):** paper, decisiones del autor: Wooldridge NO se amplia (paper = herramienta y arquitectura), solo mencion de anexo en el repo; validacion completa queda para OTRO paper tipo manual. AUC: no citar valor (a lo sumo que MR_ROC existe). Mediciones con equipo de mediciones.md y limitaciones evidentes: APROBADO. A-06 ya implementado. Enviado al paso plan de wf_6251cdd39250d94f (sigue en pausa). OJO: el repo NO contiene la validacion Wooldridge (CAP*.xlsm fuera de git por derechos; R4XL-Wooldridge.xlsx es solo cargador k401k): falta decidir la forma del anexo. Pendientes D1, D3, D4, D5, D8, D11, D12.
**Delta [19] (08-12):** paso plan del paper: numeracion D1..D12 confirmada (D8 = pruebas); D6 = una frase sin cifras (MR_ROC: curva, AUC, umbral de Youden). Sigue en pausa: forma del anexo Wooldridge (recomendada opcion 2: anunciar trabajo posterior) y D1, D3, D4, D5, D8, D11, D12.
**Delta [19] (08-12):** paper: D1 aprobado (regla C), D3 'ocho modulos mas configuracion y ayuda', D4/D11/D12 a la siguiente iteracion, D5 cambiar JM_Algebra a doble precision y revisar su nombre segun el contrato, D8 pide estimacion. Autor: CAP*.xlsm sin problema de derechos (el problema es el PDF), van a git. HALLAZGO: CAP03..CAP07b contienen xl/media/image1.png = portada de capitulo escaneada del libro (p. ej. 'CHAPTER 3 Multiple Regression Analysis: Estimation'); CAP08..19 vacios (8 KB); WOOLDRIDGE.zip (5,4 MB) contenido sin revisar. NO commiteado aun: pendiente decision del autor. Lanzado wf_0bae961c34b848d6 (investigate: estimar reparacion pytest/testthat y JM_Algebra + nombres).
**Delta [19] (08-12):** autor decide conservar la portada de capitulo en los CAP*.xlsm (referencia al libro exacto). Commit 32ef1a9 + PUSH: .gitignore raiz permite src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/CAP*.xlsm (18 libros, CAP08..19 vacios); WOOLDRIDGE.zip y ~$*.xlsm siguen ignorados. Copia de Install/Dist sigue ignorada (Dist/).
**Delta [19] (08-12):** autor: CAP08..CAP19 son plantillas por completar (los ira llenando); OK que esten en git. Paper cita solo CAP03..CAP07b hasta que se completen.