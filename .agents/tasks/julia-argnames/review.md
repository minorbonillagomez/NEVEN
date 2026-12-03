# Asistente de funciones Julia con nombres de parametros y ruta Julia de DataLab

Los nombres de parametros de `J.<f>` se toman ahora del metodo con mas argumentos y la descripcion sale limpia. Se arreglo tambien la ruta Julia de DataLab, con pruebas. El despliegue es coherente con los paquetes vecinos.

Watch for: (1) no hay ayuda por argumento en Julia; el XLL rotula cada casilla "Argument" y el contrato lo documenta, lo que el brief permite (confirmado). (2) La ruta Julia de DataLab no se probo contra un ControlJulia vivo (confirmado, lo declara el autor). (3) `startup.jl` conserva su `ListFunctions` original, y solo lo tapa `functions.jl` al cargarse (confirmado).

**Verdict**: APPROVED

## High-level view

`ListFunctions` elige el metodo de mayor aridad y limpia el docstring (quita el bloque con la firma, colapsa espacios, tope de 253 caracteres, descarta "No documentation found"). Ya no lista funciones que empiezan por `_`. La causa de J.ACP sin nombres era la del brief: con argumentos por defecto, `methods(f).ms[1]` podia ser el metodo de 0 argumentos.

En DataLab se reprodujeron los dos errores citados (JSON3 ausente; splat de `Dict{String}`). El autor encontro dos mas detras: el escape que no se aplicaba a los datos y `Dict` que ControlJulia no convierte a Variable. Los datos y parametros viajan ahora como literales de Julia con escapes, los kwargs como `Symbol`, y el resultado vuelve como un JSON en un String que el handler parsea. Todo esta en `datalab-julia.md` con archivo:linea.

El despliegue tiene tres archivos. El manifiesto guarda sha256 de origen y de destino actual. Los hashes de los artefactos coinciden con los del worktree HEAD. `J4XCL-Visor.jl` se trata como compartido con `graficos-visor` y no se borra en el rollback. `acp-sin-legado` no comparte archivos.

<details>
<summary>Issues (3)</summary>

1. **Sin ayuda por argumento (confirmed, no bloqueante)** — Las casillas llevan nombre pero ayuda generica "Argument". Si se quiere la ayuda, ampliar `ListFunctions` y `ListScriptFunctions` en `julia_interface.cc`; hoy solo esta documentado en CONTRATO 3a.
2. **DataLab Julia sin prueba en vivo (likely)** — Primera prueba real: Data Lab, idioma Julia, `AD_Descriptiva`. Un parametro numerico enviado como texto fallaria con `MethodError` (declarado por el autor).
3. **`startup.jl` conserva el defecto original (confirmed)** — Si `functions.jl` no se cargara, volveria el comportamiento antiguo. Considerar alinearlo en otro cambio.

</details>

<details>
<summary>Details</summary>

### Seleccion de metodo y descripcion en ListFunctions

`_neven_argnames` prefiere mayor `nargs` y, a igualdad, el metodo no variadico. `_neven_doc_limpia` quita los bloques con triple acento grave antes de colapsar espacios, de modo que la firma no se cuela. El test de `test_listfunctions_jl.jl` (15/15 segun el commit) cubre ACP (7 nombres en orden), KNN, Optimizar (sin docstring, descripcion vacia), funcion sin argumentos, funcion sin doc, docstring largo (termina en `...`, <= 253) y el invariante global sobre toda la lista. Cubre lo que pidio el brief. La longitud se cuenta en caracteres, no en bytes; el XLL trunca a 253 igualmente.

### Ruta Julia de DataLab

`_julia_literal` escapa `\`, `"`, `$` y caracteres de control, que cierra la inyeccion por cadena que tenia la version con `"""..."""`. La respuesta es un String JSON que `_handle_julia_function` parsea; si no es String conserva el camino de R. Hay cuatro pruebas nuevas, una de ellas ejecuta el codigo generado en Julia con columnas que llevan `"` y `$`. Las dos pruebas que fallan en `test_datalab_handler.py` ya fallaban en la base e8e9acb segun el commit y el autor las documenta; no las verifique, y no las introduce este diff.

### Despliegue

`Deploy-NEVEN.ps1` exige `-Aprobado`, se niega con Excel abierto, crea backup de nombre unico (fecha, segundos, sufijo aleatorio) y verifica su hash, copia con `IO.File::Copy`, limpia `__pycache__`, y hace postcheck. `Rollback-NEVEN.ps1` restaura con verificacion. Las salidas guardadas (dry-run, postcheck original, sandbox con segundo despliegue rechazado y rollback) respaldan el comportamiento. El destino actual esperado de `functions.jl` y `datalab_handler.py` coincide con la base; ningun paquete graficos-visor o acp-sin-legado toca estos dos archivos, y el README avisa del solape de `J4XCL-Visor.jl`.

</details>

<details>
<summary>File map</summary>

Diff completo: `git diff master...HEAD` en `.worktrees\julia-argnames`.

- `src/libreria/JULIA/functions.jl`: seleccion de metodo, descripcion limpia, filtro de `_`.
- `src/ControlPython/startup/datalab_handler.py`: literales Julia, kwargs Symbol, resultado JSON.
- `src/docs/CONTRATO_FUNCIONES.md`: nota 3a sobre nombres, descripcion y ayuda por argumento.
- `src/tests/test_listfunctions_jl.jl`: prueba nueva de ListFunctions.
- `src/tests/test_datalab_handler.py`: cuatro pruebas de la ruta Julia.

</details>
