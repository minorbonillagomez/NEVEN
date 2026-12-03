# DataLab con Julia: diagnóstico y arreglo

Código: `src/ControlPython/startup/datalab_handler.py`, método `_handle_julia_function` (líneas 632 a 764 en e8e9acb). Wrapper de ejemplo: `src/libreria/JULIA/J4XCL-AD-Descriptiva.Studio.jl` (`AD_Descriptiva_Studio(data::Dict; Decimales::Int=4, kwargs...)`).

## Errores reproducidos (Julia 1.12.6 con `neven_julia.dll`)

| # | Error | Causa (en e8e9acb) | Reproducción |
|---|---|---|---|
| 1 | `JSON3` no existe | `datalab_handler.py:704-705` envía `JSON3.read("""...""", Dict{String, Any})`. JSON3 no está en la sysimage ni en el entorno de ControlJulia (regla CF-15 del lint) | `using JSON3` → `ArgumentError: Package JSON3 not found in current path` |
| 2 | El splat de `Dict{String,Any}` no es válido | `datalab_handler.py:706`: `F_Studio(_neven_data; _neven_params...)`. Los keyword arguments exigen claves `Symbol` | `AD_Descriptiva_Studio(datos; Dict("Decimales"=>2)...)` → `TypeError: in typeassert, expected Symbol, got a value of type String` |
| 3 | La cadena de datos se rompe | `datalab_handler.py:698-700` calcula `data_json_esc` y `param_json_esc` pero la línea 704 usa el JSON sin escapar dentro de `"""..."""`. En Julia `\"` pasa a `"` y `$x` interpola: cualquier dato con comillas, barra invertida o `$` produce JSON inválido | `"""{"c": "a\"b \$x"}"""` imprime `{"c": "a"b $x"}` |
| 4 | El resultado nunca llega como slots | El wrapper devuelve `Vector{Dict}`. `JlValueToVariable` (`ControlJulia/src/julia_interface.cc:270-420`) no tiene rama para `Dict`: cada elemento termina en `Variable.err("Unexpected variable type")`. Aunque llegara un arreglo, `variable_to_python` (`TaskPane/pipe_client.py:578`) saca `columns` de `arr.colnames` y Julia no los fija, así que `_parse_slots_from_variable` devuelve `[]` y el handler responde el `debug_raw` | Lectura de código; no se ejecutó ControlJulia (no se arrancan servicios) |

El flujo anterior (visor-julia-json) citó "dos errores": son el 1 y el 2. El 3 y el 4 estaban detrás de ellos.

## Arreglo (commit de la rama `julia-argnames`)

`datalab_handler.py`:
- `_julia_literal(obj)`: valor de Python a literal de Julia (`nothing`, `true`, números, `Dict{String, Any}(...)`, `Any[...]`, cadenas con `\\`, `"`, `$` y caracteres de control escapados). Sin JSON3 ni interpolación.
- `_julia_studio_lines(...)`: carga el `.Studio.jl`, incluye `J4XCL-Visor.jl` si `_nv_json_write` no está definido, construye los datos como literal, convierte los parámetros a `Dict{Symbol, Any}` y llama `F_Studio(datos; params...)`. La última línea es `_nv_json_write(_neven_result)`: los slots viajan como una sola cadena JSON.
- `_handle_julia_function`: si la respuesta es `str`, la lee con `json.loads` y la devuelve como slots. El camino `columns/rows` (R) queda igual.

Tests (`src/tests/test_datalab_handler.py`): escapes del literal, ausencia de JSON3, ruta completa con un cliente de pipe falso, y una prueba que ejecuta de verdad el código generado en Julia (`J4XCL-AD-Descriptiva.Studio.jl` con columnas cuyo nombre lleva `"` y `$`).

## Dependencia y límites

- DataLab Julia necesita `C:\NEVEN\functions\J4XCL-Visor.jl` (usa su serializador `_nv_json_write`). Hoy no existe en producción: lo despliega el paquete `graficos-visor` y también este paquete (mismo contenido, mismo sha256).
- No se probó contra un ControlJulia vivo (no se arrancan servicios). Lo comprobado es el código que se envía y su ejecución en Julia, y el parseo con `variable_to_python` simulado. Primera prueba real: Data Lab, idioma Julia, `AD_Descriptiva`.
- Los parámetros llegan tal como los manda el frontend. `AD_Descriptiva_Studio` declara `Decimales::Int`: si el frontend manda `"4"` como texto, fallará con `MethodError`. No se tocó.
- Dos pruebas de `test_datalab_handler.py` ya fallaban en e8e9acb y no se tocaron: `test_handle_run_unsupported_language` (el código ya admite `python`) y `test_handle_run_no_columns_assigned` (`ModuleNotFoundError: pipe_client`, que vive en `TaskPane`).
