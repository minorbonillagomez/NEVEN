# Cuándo aparece la función en Excel y cómo probarla

## Respuesta corta

**Hay que reiniciar Excel.** El orden correcto es: cerrar Excel, copiar los dos archivos a `C:\NEVEN\functions`, abrir Excel. Guardar el archivo con Excel abierto no es un camino fiable y puede dañar el registro de otras funciones.

## Evidencia en el código de NEVEN

Comprobado en el repositorio de NEVEN (rama `master`, commit `1e6d606`) y en el registro de ejecución del 15-12-2026:

1. **Excel solo acepta registrar funciones durante `xlAutoOpen`.** `RJ2XCL_Engine::Init` carga los archivos de `functions` y luego llama `MapFunctions(); RegisterFunctions();` (`src/Core/src/rj2xcl.cc:478-503`; el comentario de la línea 499-501 dice "the only safe context"). La invariante `INV-CORE-01` (`src/docs/ontologia/neven-core/neven-ontology-p1.yaml`) lo dice así: llamar a esas dos funciones fuera de `xlAutoOpen` hace que "todas las funciones se pierden y aparecen como #NOMBRE?".
2. **Al arrancar, NEVEN lee la carpeta `functions` por motor**: `FindFirstFileA` sobre `functions\*.*`, salta las subcarpetas, y carga cada archivo cuya extensión corresponde a un motor (`rj2xcl.cc:483-495`, `LanguageService::ValidFile` en `language_service.cc:528-552`). Por eso el archivo va en la carpeta principal y los `.json` (sidecars) no se cargan como código.
3. **Existe una vigilancia de la carpeta (hot-reload)**: tras abrir, `FileWatchService::WatchDirectory(functions_directory, true)` (`rj2xcl.cc:505-510`). Cuando cambia un archivo, `FileWatchService::OnFilesChanged` (`FileWatchService.cc:54-65`) recarga el código en el motor y llama `RJ2XCL_Engine::UpdateFunctions()`, que ejecuta `UnregisterFunctions(); MapFunctions(); RegisterFunctions();` (`rj2xcl.cc:83-95`): justo lo que `INV-CORE-01` prohíbe.
4. **Medición**: en `C:\NEVEN\neven.log`, línea 1803164 (28-09-2026 19:30:58), `Hot-reload triggered: Source files updated.` seguida de `Updating NEVEN functions...` y de líneas `ERR register basic function 0: 32 (export: RJ_Console ...)`. Es el último `Hot-reload triggered` del registro. Es un indicio de que el registro falla fuera de `xlAutoOpen`, no una prueba de que toda copia con Excel abierto lo dañe.

Lo que **no** se comprobó: guardar una función nueva con Excel abierto en un ensayo controlado (no se hace sin cerrar Excel). Por eso el SKILL no depende de ese camino y recomienda reiniciar.

## Pasos para el usuario

1. Guardar el trabajo y **cerrar Excel por completo** (comprobar en el Administrador de tareas que no queda `EXCEL.EXE`; el SKILL nunca cierra Excel ni NEVEN por su cuenta).
2. Copiar los dos archivos a `C:\NEVEN\functions` (sin reemplazar ninguno existente):
   ```powershell
   $dest = 'C:\NEVEN\functions'
   foreach ($n in 'usr_Proc.R', 'UC_Proc_R.json') {
     [System.IO.File]::Copy("$env:USERPROFILE\NEVEN-funciones\Proc\$n", "$dest\$n", $false)   # $false: no sobrescribe
   }
   ```
   `[System.IO.File]::Copy` conserva el UTF-8; `Copy-Item` puede corromperlo. Si `Copy` falla porque el archivo ya existe, el SKILL se detiene.
3. Abrir Excel y esperar a que el complemento NEVEN termine de cargar y conectar los motores (`=NEVEN.Status()` informa su estado).
4. Escribir en una celda `=R.Proc(,,,,,0)` (o `=J.Proc(...)`, `=P.Proc(...)`). `TipoOutput = 0` devuelve la tabla de salidas sin leer datos. Si Excel muestra `#¿NOMBRE?` (en inglés `#NAME?`), la función no se registró: ver la sección siguiente.
5. Escribir `=R.Proc(` y pulsar el botón **fx** (Insertar función) para ver la descripción y la ayuda de cada argumento. La simulación del verificador reproduce esos textos; no se comprobó cómo muestra Excel las tildes en el cuadro de argumentos (el contrato lo declara como no comprobado, sección 8).
6. Probar con un caso cuyo resultado se conozca (el mismo de la prueba de referencia).

## Si no aparece (`#¿NOMBRE?`)

| Causa probable | Cómo comprobarlo |
|---|---|
| Se copió con Excel abierto | Cerrar Excel y abrirlo de nuevo |
| El archivo no se cargó: error de sintaxis, `using` de un paquete ausente, archivo con BOM | Ejecutar `scripts/verificar_funcion.py` sobre una copia del archivo: informa `CARGA` con el motivo |
| Nombre repetido (Excel no distingue mayúsculas) | `verificar_funcion.py` informa `NOMBRE` |
| Texto de ayuda de más de 255 caracteres | CF-13 en el verificador |
| El motor no conectó (R, Julia o Python) | `=NEVEN.Status()` y `C:\NEVEN\neven.log` (solo lectura) |

El SKILL no edita archivos de NEVEN para corregir nada de esto. Si no se resuelve, retira los dos archivos que él mismo agregó, **solo si el usuario lo pide**, con Excel cerrado (los archivos propios de la función: `usr_<Proc>.<ext>` y `UC_<Proc>_<Motor>.json`).

## Cómo se ve en el cuadro fx

Descripción: la frase de `Detalle` (R), la primera frase del docstring (Julia) o el segundo argumento de `register_function` (Python). Cada argumento: su nombre y su ayuda. El último argumento lleva dos espacios al final de su ayuda: lo agrega el registro de NEVEN, no la función (sección 13 del contrato).
