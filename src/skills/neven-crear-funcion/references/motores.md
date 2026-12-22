# Restricciones y patrones por motor

Fuente: contrato (`src/docs/CONTRATO_FUNCIONES.md`, secciones 3, 4, 5.1 a 5.3, 8 y 13), reglas CF-07 y CF-08 del lint y las reglas de paquetes de Julia de `librerias.md`, y el código de NEVEN citado en cada punto. Las plantillas están en `assets/plantillas/`.

## Qué motor elegir

| El cálculo es... | Motor |
|---|---|
| Un modelo estadístico o econométrico, pruebas de hipótesis, o ya existe un paquete de R que lo hace | R |
| Numérico pesado, ecuaciones diferenciales, álgebra lineal, optimización propia, simulación | Julia |
| Texto, archivos, bibliotecas de ciencia de datos de Python (pandas, scikit-learn) | Python |

Si el usuario indica el motor, se usa ese. Un cálculo que necesita un paquete que su motor no permite (ver `librerias.md`) puede cambiar de motor solo si el usuario lo acepta.

## Reglas comunes

- Archivo: `usr_<Procedimiento>.<ext>` (`.R`, `.jl` o `.py`) en la **carpeta principal** de `C:\NEVEN\functions` (al arrancar, NEVEN solo lee esa carpeta, no las subcarpetas: `rj2xcl.cc:483-495`). Una sola función pública por archivo, más auxiliares.
- Todos los archivos del mismo motor se cargan en **un solo espacio de nombres** (el `globalenv()` de R, `Main` de Julia, el espacio de ControlPython). Un nombre repetido pisa la función de otro archivo. Por eso los auxiliares llevan el prefijo `.<proc>_` (R), `_<proc>_` (Julia, Python) o son locales a la función.
- El prefijo `usr_` evita pisar los archivos `R4XCL-*.R` y `J4XCL-*.jl` que el instalador de NEVEN reescribe al actualizar, y hace que el archivo se cargue después de `R4XCL-0-*` y `J4XCL-0-*` (el orden de lectura es el de `FindFirstFileA`, el del sistema de archivos).
- No se crea ningún archivo `.sha256`: si existe uno junto a un script, NEVEN rechaza el script cuando no coincide (`SecurityService.cc`).
- Sin efectos secundarios en el nivel superior del archivo. Al arrancar, el nivel superior se ejecuta una vez al cargar. Solo se definen funciones (y, en Julia, la categoría).
- Prohibido en el código de la función (el verificador lo detecta como `SEGURIDAD`): ejecutar comandos del sistema, evaluar código dinámico (`eval`, `parse(text=)`, `source`, `exec`, `include`), acceso a la red, escribir, borrar o abrir archivos, instalar paquetes, leer `neven-config.json` o credenciales. Si el cálculo exige alguno, no es una función para este SKILL: se detiene y se avisa al usuario.
- Un texto escrito por el usuario que deba interpretarse como fórmula (como las ecuaciones de `J.ResolverEDO`) **no se ejecuta**: se analiza y se valida contra una lista blanca de operaciones. Ejemplo completo en `assets/ejemplos/resolver-edo/`.
- Nada de `print`, `cat`, `println` ni mensajes: solo se devuelve el valor. Sin gráficos (contrato.md, punto 9).
- Los datos llegan como rangos con encabezado en la fila 1 (D4). Las celdas vacías llegan como `NULL`, `nothing` o `None`, o como cadena vacía. La función valida y devuelve un error legible.
- Qué se devuelve: una tabla (data.frame, matriz o lista de listas) con encabezado, un vector o un escalar. Excel la despliega. Cifras con la precisión completa del cálculo (sin `round`) salvo que el usuario pida decimales como parámetro.

## R

Plantilla: `assets/plantillas/Plantilla.R`. Ejemplo completo: `assets/ejemplos/regresion-boxcox/usr_RegresionBoxCox.R`.

- **ASCII puro sin BOM** (CF-07; INV-NX-01 de la ontología de NEVEN para los `.R`). Regla D: sin tildes ni eñe (la eñe se escribe `nh`) y sin escapes `\uXXXX` en comentarios, cadenas, ayudas ni cabeceras. Única excepción: la categoría de `attr(f, "category")`, que se escribe con escapes (`á` `\u00e1`, `é` `\u00e9`, `í` `\u00ed`, `ó` `\u00f3`). Comprobar al terminar que ningún byte supera 127 (el verificador lo hace con CF-07). Una cabecera de columna se escribe sin tilde: `data.frame("Estimacion" = b, check.names = FALSE)`.
- Llaves `{}` balanceadas (CF-07).
- **Sin `library()` ni `require()` en el nivel superior (CF-08).** Un paquete opcional se usa dentro de la función:
  ```r
  if (!requireNamespace("MASS", quietly = TRUE)) {
    stop("Falta el paquete MASS. Instalelo en Excel con =R.Instalar(\"MASS\") y vuelva a calcular.")
  }
  MASS::boxcox(...)
  ```
  Usar siempre `paquete::función`.
- Errores: `stop("mensaje")`. No devolver `data.frame(R4XCL_Error = ...)`.
- Argumentos: los huecos de la fórmula toman el valor por defecto de la firma. Una celda vacía referenciada llega `NULL`: tratarla en los extras numéricos (`def <- function(x, d) if (is.null(x) || length(x) == 0L || is.na(x[[1L]])) d else x`).
- Ayudantes de producción que se pueden usar, definidos en `C:\NEVEN\functions\R4XCL-0-Interno-1.R` y `-3.R`: `R4XCL_INT_DATOS(SetDatosX=, SetDatosY=, Escala=, Filtro=, Categorica=)` (rango con encabezado a `data.frame`, aplica `Escala`, `Filtro` y `Categorica`; agrega una columna `PESOS` que hay que quitar), `R4XCL_INT_DATOS_YX(SetDatosX, SetDatosY, Escala, Filtro, Categorica)` (devuelve `list(Y=, X=)`), `R4XCL_INT_SALIDAS(vector_de_salidas)` (la tabla de `TipoOutput = 0`) y `R4XCL_INT_VACIO(x)`. Antes de usarlos, comprobar que existen: `Select-String -Path C:\NEVEN\functions\R4XCL-0-Interno-*.R -Pattern "R4XCL_INT_SALIDAS"`. Si falta alguno, escribir el código sin ese ayudante.
- Aleatoriedad: si la función simula, recibe una semilla como parámetro y no llama a `set.seed` sin restaurar la semilla anterior (cambia el generador de toda la sesión).
- Los rangos de la prueba se construyen como los entrega ControlR: matriz de listas con el encabezado en la primera fila (ver `mkH` en `assets/ejemplos/regresion-boxcox/probar_RegresionBoxCox.R`).

## Julia

Plantilla: `assets/plantillas/Plantilla.jl`. Ejemplo completo: `assets/ejemplos/resolver-edo/usr_ResolverEDO.jl`.

- **Paquetes: `using` en el nivel superior solo para la biblioteca estándar.** NEVEN no requiere la imagen de Julia (`neven_julia.dll`), así que no existen paquetes "de la imagen": `evaluar_entorno.py` informa `stdlib`, `instalado` o `ausente` (y `imagen` solo si ese archivo existe en la instalación). ControlJulia usa el entorno y el depot de Julia del usuario, así que cualquier paquete instalado en su Julia se puede usar. **CF-15 es una regla del repositorio de NEVEN** (su biblioteca `src/libreria/JULIA`, que debe cargar en cualquier máquina), no un límite del motor ni de este SKILL. Todo paquete fuera de la stdlib se carga **dentro de la función**, con `Base.identify_package` y `Base.require`, y se llama con `Base.invokelatest` (el módulo se carga después de compilar la función). Un `using` de nivel superior de un paquete ausente hace fallar el archivo entero, y uno de un paquete pesado suma segundos a cada arranque de Excel (`OrdinaryDiffEq`: 35 a 44 s la primera vez, 5 a 6 s después, frente a los 30 s de `fileTimeoutMs`). `using` dentro de una función es un error de sintaxis. Medido en la máquina de desarrollo: `DifferentialEquations`, `OrdinaryDiffEq`, `Optim` y `GLM` no están instalados; `Roots` y `StaticArrays` están instalados en el entorno.
- **Paquete ausente: el SKILL no instala nada en Julia.** La función devuelve en una línea `#NEVEN! J.Proc: Falta el paquete X. Instálelo en su Julia (consola con Excel cerrado: julia -e "using Pkg; Pkg.add(\"X\")") y reinicie Excel.` y el agente le dice al usuario, en la conversación, qué ejecutar, cuánto suele tardar y ocupar y que la instalación es suya (`librerias.md`). Patrón completo, con el mensaje, en `assets/plantillas/Plantilla.jl` (`_plantilla_paquete`):
  ```julia
  function _edo_paquete()
      id = Base.identify_package("OrdinaryDiffEq")
      id === nothing && error("Falta el paquete OrdinaryDiffEq. Instálelo en su Julia (consola con Excel cerrado: julia -e \"using Pkg; Pkg.add(\\\"OrdinaryDiffEq\\\")\") y reinicie Excel.")
      return Base.require(id)
  end
  # dentro de la función:  OD = _edo_paquete();  prob = Base.invokelatest(OD.ODEProblem, f, u0, tspan, p)
  ```
- Cuando el usuario no quiere instalar el paquete, la salida es una **implementación propia** con la biblioteca base (por ejemplo, el integrador Dormand-Prince de `J.ResolverEDO`) o detenerse y avisar.
- Opcionales: `nothing` explícito en cada parámetro (`K = isnothing(K) ? 5 : Int(K)`).
- Error: capturar la excepción y devolver el texto `"#NEVEN! J.Proc: " * mensaje` (una línea, 300 caracteres como máximo). Con `error("...")` dentro de un `try` y `e.msg` se obtiene el mensaje sin la traza.
- Todo `function Nombre(...)` cuyo nombre no empiece por `_` se publica como `J.Nombre`: los auxiliares llevan `_` inicial.
- **Ayuda del cuadro fx por docstring**: una frase y luego `# Arguments` con una viñeta ``- `Nombre`: texto`` por parámetro, con los nombres de la definición con más argumentos (`NEVEN.ListFunctions`, `functions.jl`). El bloque con la firma no se usa. Cada texto, 253 caracteres como máximo.
- **Categoría.** `NEVEN.ListFunctions` toma la categoría de la tabla `Main._neven_categorias`, que define `J4XCL-0-Categorias.jl` (un archivo de NEVEN que el SKILL no puede editar); lo que no figura queda en "Julia" (`functions.jl:113`). La plantilla agrega **solo la entrada propia a esa tabla en memoria**, al cargar el archivo, con `isdefined(Main, :_neven_categorias) && (Main._neven_categorias["Proc"] = "Categoría")`. No modifica ningún archivo ni ninguna función de NEVEN, y la entrada desaparece al cerrar la sesión. Como `usr_...jl` se ordena después de `J4XCL-0-Categorias.jl`, la tabla ya existe al cargar. `verificar_funcion.py` informa la categoría que Excel recibirá. Si el usuario no acepta ni siquiera esa escritura en memoria, se omite la línea: la función queda en la categoría "Julia" y la categoría correcta solo figura en el sidecar (el verificador marcará `CATEGORIA`; se informa al usuario y se deja constancia).
- Los rangos llegan como `Matrix{Any}` con el encabezado en la fila 1. Los números llegan `Float64` (o `Int`), el texto `String`, las celdas vacías `nothing` o `missing`.
- **Ámbito de variables.** Una función interna que asigna a un nombre que ya existe en la función que la envuelve modifica esa variable en lugar de crear una local (error típico en analizadores con cierres anidados). Usar nombres distintos para el resultado final y para las variables de las funciones internas.
- **Texto de ecuaciones o fórmulas del usuario.** No se ejecuta: se analiza con un descenso recursivo propio (números, nombres de variables y parámetros, `+ - * / ^`, paréntesis, y una lista blanca de funciones) y cualquier otro nombre da un error `#NEVEN!`. Ver `assets/ejemplos/resolver-edo/` solo como referencia de estructura, nunca para copiar la función.
- La prueba se corre con el mismo Julia que el motor: `julia probar_<Proc>.jl` (la ruta de `julia.exe` la informa `scripts/evaluar_entorno.py`). Solo si existe `C:\NEVEN\neven_julia.dll` (imagen opcional) se antepone `-J C:\NEVEN\neven_julia.dll`; sin ella no se pasa `-J`.

## Python

Plantilla: `assets/plantillas/Plantilla.py`.

- `register_function(nombre, descripcion, categoria, argumentos)` **al final del archivo**. Sin ese registro la función no aparece en Excel (contrato 5.3). La plantilla lo envuelve en `try/except NameError` para que el archivo también se pueda importar en una prueba.
- `None` explícito en cada parámetro opcional (`K = 5 if K is None else int(K)`).
- Error: capturar y devolver `"#NEVEN! P.Proc: " + mensaje`.
- Los paquetes de terceros se importan **dentro de la función** (o con `try/except ImportError` que devuelve un mensaje con `=P.Instalar("paquete")`). Un `import` fallido en el nivel superior hace fallar el archivo completo.
- Un docstring que contenga una ruta de Windows (`C:\NEVEN`) es una cadena cruda: `r"""..."""` (de otro modo `\N` es un error de sintaxis y la función no carga; es un defecto real que apareció al probar la plantilla).
- Los rangos llegan como listas de listas con el encabezado en la fila 0.
- El intérprete es el de ControlPython (`python3.dll`, Stable ABI). `scripts/evaluar_entorno.py` informa el `python.exe` correspondiente y dice si no pudo resolverlo.
