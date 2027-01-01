# Contrato único de funciones de NEVEN

Este documento es la única referencia para escribir, nombrar y registrar una función de Excel en NEVEN. Sustituye a `COMO_AGREGAR_FUNCIONES.md` y a la parte de `NevenX` de `SIDECAR_FORMAT.md`. Las decisiones del autor que lo sustentan están en `.agents/tasks/contrato-unico/decisiones.md` (D1 a D7, F1-1 a F1-4, B1 a B4).

Alcance de esta versión (Fase 1): solo documentación, código R/Julia/Python y metadatos. El comportamiento de los huecos en Julia y Python y el formato de error de esos dos motores se corrigen en la Fase 2, que toca C++.

## 1. Forma oficial

```
=Motor.Procedimiento(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, [extras desde la posición 8])
```

`Motor` es `R`, `J` o `P`. `Procedimiento` es el nombre corto de la función (`R.RegresionLineal`, `R.ACP`, `J.Cholesky`). El nombre del procedimiento cumple `^[A-Z][A-Za-z0-9]*$`: inicial mayúscula, sin guion bajo, sin punto, sin prefijo de familia y sin sufijo (CF-16). Las funciones con nombre anterior siguen funcionando como alias (sección 12).

| Pos. | Argumento | Contenido | Valor por defecto |
|---|---|---|---|
| 1 | `SetDatosX` | Rango de las variables explicativas, con encabezado en la primera fila | obligatorio |
| 2 | `SetDatosY` | Rango de la variable dependiente, con encabezado | `NULL` |
| 3 | `Escala` | 1 centra y escala los datos, 0 no | 0 |
| 4 | `Categorica` | 1 pregunta qué columnas son numéricas, 2 las detecta sola, 0 detecta sola si hay texto | 0 |
| 5 | `Filtro` | Rango de una columna con encabezado: 0 incluye la fila, distinto de 0 la excluye | `NULL` |
| 6 | `TipoOutput` | Qué devuelve la función. 0 devuelve la ayuda con las salidas disponibles | 0 en funciones nuevas, 1 en las que ya existían |
| 7 | `SetDatosPredecir` | Rango con encabezado de observaciones nuevas, solo para las salidas de predicción | `NULL` |
| 8 en adelante | extras propios | Parámetros propios de la función (`K`, `NivelAlpha`, `Rezagos`...) | según la función |

## 2. Reglas

| Id | Regla |
|---|---|
| D1 | El parámetro de centrado y escalado se llama `Escala`. `CentrarDatos` no se usa. |
| D2 | `SetDatosX` va primero y `SetDatosY` segundo. Las funciones antiguas con Y primero (`MR_*`) se conservan como compatibles. |
| D3 | Las 7 posiciones estándar están reservadas siempre, aunque la función no use alguna (la deja con su valor por defecto y la ignora). Los parámetros propios van desde la posición 8, nunca antes ni en lugar de las 7. |
| D4 | Los rangos llevan siempre encabezado en la primera fila. Si una función necesita la matriz pura (p. ej. Cholesky), la propia función descarta esa fila. El usuario no tiene que recordar excepciones. |
| D5 | Los errores se devuelven en la celda como `#NEVEN! <Motor>.<Procedimiento>: <mensaje>`. |
| D6 | Los nombres oficiales son cortos, en español y sin prefijo de familia. Los nombres largos pasan a alias y siguen funcionando. |
| D7 | La familia (`AD_`, `MR_`, `ST_`, `MM_`...) deja de ser parte del nombre y pasa a ser la categoría de la función (sección 8). |
| D8 | NEVEN asume matrices dinámicas de Excel 365/2021+ (desbordamiento automático). Las fórmulas se escriben sin llaves `{}` ni Ctrl+Mayús+Enter. |
| D9 | Nombres de fila: ControlR no los envía a Excel cuando son enteros positivos en texto, sin ceros a la izquierda ni repetidos, estrictamente crecientes (`"1".."n"` y ids con huecos como `"1","2","4"`). Se conservan los demás (texto, repetidos, desordenados, cero o negativos). Si una función necesita mostrar la numeración (p. ej. número de grupo), la devuelve como columna explícita con encabezado (`AD_KMedias.C` TipoOutput 2: `R4XCL_Cluster`). Un data.frame del usuario con años como nombres de fila (`"2019","2020"`) también se quita. Aplica a data.frame y a matrices con `dimnames`. |

Dos funciones del mismo nombre en distintos motores hacen lo mismo (`R.Cholesky`, `J.Cholesky`, `P.Cholesky`). Dentro de un motor, un alias nunca puede llamarse igual que una función real.

Una función de Excel recibe como máximo 16 argumentos.

## 3. Argumentos omitidos (medido)

Medición hecha en `.agents/tasks/contrato-unico/argumentos-directos.md`. Un argumento omitido es un hueco en la fórmula, por ejemplo `=R.Lineal(X,Y,,,Filtro,,,12)`.

| Motor | Hueco intermedio | Hueco de cola | Celda vacía referenciada |
|---|---|---|---|
| R | Toma el valor por defecto de la función. Desde `d6d2d91` la entrada R de `neven-languages.json` lleva `"named_arguments": true`: ControlR omite los huecos y llama a la función con los argumentos por nombre. | Valor por defecto (el XLL lo recorta) | Llega `NULL` en su posición |
| Julia | Llega `nothing` en su posición. Una función que haga `Int(K)` falla con `julia exception`. | Valor por defecto | `nothing` |
| Python | Llega `None` en su posición. Una función que haga `int(K)` falla con `#VALUE!`. | Valor por defecto | `None` |

Consecuencias al escribir funciones nuevas:

- En R puede usarse el valor por defecto de la firma: el hueco lo respeta.
- En Julia y Python, hasta la Fase 2, cada parámetro opcional debe tratar `nothing`/`None` de forma explícita (`K = isnothing(K) ? 5 : K` en Julia, `K = 5 if K is None else K` en Python). La Fase 2 hará que el hueco tome el valor por defecto en los tres motores.
- `NevenX.R` conserva sus propias reglas de compactación (INV-NX-03 de la ontología P2). No se usa para funciones nuevas.

## 4. Formato de error

El formato es `#NEVEN! <Motor>.<Procedimiento>: <mensaje>`, en una línea y con un máximo de 300 caracteres.

- R: ya implementado en ControlR (`RCall`, `r_call_args.h`). Una función R solo debe llamar a `stop("mensaje claro")`. No devuelve `data.frame(R4XCL_Error = ...)`: ese formato queda solo por compatibilidad en funciones antiguas y en `NevenX.R`.
- Julia y Python: pendiente de la Fase 2. Mientras tanto, la función lanza la excepción con un mensaje claro y, si puede, captura y devuelve el texto `#NEVEN! J.Procedimiento: mensaje` o `#NEVEN! P.Procedimiento: mensaje` ella misma.

El mensaje dice qué dato o parámetro falló y cómo corregirlo (`SetDatosXB (posición 8) es obligatorio`), no el nombre de una variable interna.

## 5. Cómo agregar una función

Antes de empezar, buscar si el procedimiento ya existe: `git grep -n "NombreProcedimiento" src/libreria`. El código vive en una sola ubicación, `src/libreria`. No se copia a `src/Install/functions`.

### 5.1 R

1. Elegir el nombre corto (sección 8) y crear o abrir el archivo `src/libreria/R/R4XCL-<FAM>-<Tema>.R`. Los archivos `.R` nuevos son ASCII sin BOM, con llaves balanceadas y sin `library()` ni `require()` en el nivel superior (CF-07, CF-08). `R4XCL-0-NevenX.R` está obligado a cumplirlo (INV-NX-01/02).
2. Escribir la función con las 7 posiciones estándar y los extras desde la 8:

```r
Procedimiento <- function(
    SetDatosX,
    SetDatosY = NULL,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    Param1 = 3          # extra, posicion 8
)
{
  if (TipoOutput <= 0) return(data.frame(TipoOutput = 1:2, Salida = c("Tabla", "Resumen")))
  DT <- R4XCL_INT_DATOS(SetDatosY = SetDatosY, SetDatosX = SetDatosX, Escala = Escala,
                        Filtro = Filtro, Categorica = Categorica)
  if (TipoOutput == 1) return(...)
  stop(sprintf("TipoOutput %s no existe; use 0 para ver las salidas.", TipoOutput))
}
```

3. Preparar los rangos siempre con `R4XCL_INT_DATOS` (o `R4XCL_INT_DATOS_YX` para pares Y y X). No reescribir el manejo del encabezado, del filtro ni de la escala.
4. Si el cálculo ya existe como `NombreFuncion.Studio` (Data Lab), no duplicarlo: la función de Excel es un envoltorio que prepara los rangos, llama a la función `.Studio` y elige la salida con `R4XCL_INT_SLOTS(Slots, TipoOutput)`. Ejemplos: `R4XCL-RG-Econometria.R`, `R4XCL-ST-Multivariadas.R`, `R4XCL-AD-ClusteringJerarquico.R`. La ayuda (`TipoOutput = 0`) la devuelve `R4XCL_INT_SALIDAS(nombres)` antes de leer datos.
5. Si la función solo cambia de nombre (D6), definir la función con el nombre corto y el nombre largo como asignación: `AD_ACP.C <- ACP`. El nombre largo queda registrado en Excel con el mismo comportamiento, fuera del Asistente de funciones: se agrega a `IsLegacyAlias` (sección 7).
6. Si la función tiene sidecar (sección 6), poner en `function_name_xll` el nombre corto exacto.
7. Alias nuevos (sección 7).
8. Verificar sin Excel:
   - `python src/scripts/neven_lint.py --repo-root .` (sección 9).
   - Un script de R que cargue `R4XCL-0-Interno-1.R`, `-2.R`, `-3.R` y el archivo nuevo, y llame a la función con rangos construidos como matrices de listas con encabezado (así los entrega ControlR). Ver `.agents/tasks/contrato-fase1/c3_wrappers_check.R`.
9. Desplegar copiando el `.R` a `C:\NEVEN\functions\` con `[System.IO.File]::Copy($src, $dest, $true)` (nunca `Copy-Item`, corrompe UTF-8) y reiniciar Excel.

### 5.2 Julia

1. Crear o abrir `src/libreria/JULIA/J4XCL-<FAM>-<Tema>.jl`.
2. Escribir la función con el nombre corto y los 7 estándar:

```julia
function Procedimiento(SetDatosX, SetDatosY=nothing, Escala=0, Categorica=0, Filtro=nothing,
                       TipoOutput=0, SetDatosPredecir=nothing, K=nothing)
    k = isnothing(K) ? 5 : Int(K)
    ...
end
```

3. Todo `function Nombre(...)` del archivo cuyo nombre no empieza por `_` se publica como `J.Nombre`. Las funciones auxiliares llevan `_` al inicio.
3a. El asistente de funciones de Excel toma los nombres de los parámetros de la definición con más argumentos (los de `function Nombre(a, b=1, ...)`, no los de un método más corto que generan los valores por defecto). La descripción es el docstring sin el bloque de código con la firma, en una línea y de 253 caracteres como máximo. Escribir el docstring así: firma en un bloque `julia`, y debajo el texto corto. Julia no tiene todavía ayuda por argumento (el equivalente de `attr(f, "description")` de R): el XLL recibe solo los nombres y rotula cada casilla "Argument". Declararla exige ampliar el formato de `NEVEN.ListFunctions` y `ListScriptFunctions` (`julia_interface.cc`).
4. Un nombre largo anterior se conserva con una línea de alias: `JML_KNN(a...) = KNN(a...)` o `@neven_alias JML_KNN KNN`, y se agrega a `IsLegacyAlias` (sección 7). La macro `@neven_alias` no se publica como función (`NEVEN.ListFunctions` omite los nombres que empiezan por `@`).
5. Tratar `nothing` en cada parámetro opcional (sección 3).
6. Copiar el archivo a `C:\NEVEN\functions\` y reiniciar Excel.

### 5.3 Python

1. Crear o abrir `src/libreria/Python/<tema>.py`.
2. Escribir la función con el nombre corto, los 7 estándar y los extras desde la 8, y registrarla al final del archivo:

```python
def Procedimiento(SetDatosX, SetDatosY=None, Escala=0, Categorica=0, Filtro=None,
                  TipoOutput=0, SetDatosPredecir=None, K=None):
    K = 5 if K is None else int(K)
    ...

register_function("Procedimiento",
    "Descripcion corta. TipoOutput: 0=ayuda, 1=...",
    "Categoria",
    [{"name": "SetDatosX", "description": "Variables (rango con encabezado)"},
     ...])
```

3. `register_function(nombre, descripcion, categoria, argumentos)` es lo que hace visible la función como `P.Procedimiento`. Una función sin registro no aparece en Excel.
4. Tratar `None` en cada parámetro opcional (sección 3).
5. Copiar el archivo a `C:\NEVEN\functions\` y reiniciar Excel.

### 5.3.1 Función modelo: ACP

`ACP` es la primera función con paridad total (D10): la misma firma de 7 posiciones y las mismas salidas 0 a 14 en `R.ACP`, `J.ACP` y `P.ACP`. Sirve de modelo para las demás:

- Archivos: `R4XCL-AD-ACP.R`, `J4XCL-AD-ACP.jl` y `ad_acp.py`.
- Ayudantes comunes de Julia y Python, con los mismos nombres: `_def` (argumento omitido), `_entero`, `_matriz_con_encabezado` (descarta el encabezado una sola vez), `_mascara_filtro`, `_err` y `_ejecutar` (error de entrada como `#NEVEN! J.ACP: mensaje`). Están en `J4XCL-0-Contrato.jl` y `neven_contrato.py`.
- Una prueba de paridad por motor compara las salidas con los valores que genera R (`src/tests/acp_golden.R` escribe `src/tests/data/acp/`): `test_acp_paridad.R`, `test_acp_paridad.jl` y `test_acp_paridad.py`, con tolerancia 1e-8 y sin Excel.
- La forma antigua ya no existe en R, J ni P. Una llamada con un número escalar en la posición 2 (SetDatosY) devuelve `#NEVEN! R.ACP: SetDatosY debe ser un rango; la forma antigua (X, Escala, Filtro, TipoOutput) ya no se admite, use =R.ACP(X,,Escala,,Filtro,TipoOutput)` (equivalente en J y P).

### 5.3.2 Funciones de matrices num?ricas: ?lgebra lineal
`Descomposicion`, `PropiedadesMatriz` y `ResolverSistema` (`R.`, `J.`) aplican el contrato a funciones cuya entrada y salida son matrices. Archivos: `R4XCL-MT-AlgebraLineal.R` y `J4XCL-MT-AlgebraLineal.jl`; sidecars `MT_<Funci?n>_<Motor>.json` con categor?a `?lgebra lineal`.
- Decisi?n D4 para matrices: `SetDatosX` (y `SetDatosY` en `ResolverSistema` 1) exige el encabezado en la primera fila y lo descarta una sola vez, como `Cholesky`. La salida es num?rica pura (`Float64`, doble precisi?n completa, sin redondeo), sin encabezado ni nombres de fila, para usarla directamente en otras f?rmulas. Solo la ayuda (`TipoOutput = 0`) es texto.
- Se ignoran `Escala`, `Categorica`, `Filtro` y `SetDatosPredecir` (D3): filtrar filas romper?a la matriz cuadrada. `SetDatosY` solo lo usa `ResolverSistema` 1 (el vector b, una columna con encabezado).
- Errores `#NEVEN!` (una l?nea) para matriz no cuadrada (determinante, traza, inversa), matriz singular en `ResolverSistema`, celdas vac?as, texto, NaN o infinitos, y `TipoOutput` fuera del cat?logo.
- Cat?logos de `TipoOutput`, id?nticos en R y J (0 = ayuda sin datos):

| Funci?n | TipoOutput |
|:---|:---|
| `Descomposicion` | 1 L, 2 U, 3 P (permutaci?n, `P*A = L*U`), 4 Q, 5 R, 6 U de la SVD, 7 valores singulares (columna), 8 Vt, 9 valores propios, 10 vectores propios, 11 pseudoinversa |
| `PropiedadesMatriz` | 1 determinante, 2 rango, 3 traza, 4 n?mero de condici?n, 5 norma Frobenius, 6 norma 1, 7 norma 2, 8 norma infinito |
| `ResolverSistema` | 1 soluci?n x de `Ax = b`, 2 inversa de A |

- Convenciones comunes (paridad R/J): LU con pivoteo parcial; QR con la diagonal de R no negativa; cada vector de la SVD y propio con su primer componente no nulo no negativo; valores propios en orden descendente (con valores complejos la salida son columnas [Re Im]).
- Alias antiguos, con su entrada original y num?rica a precisi?n completa: `JM_Algebra(Matriz, VectorB, TipoOutput)` y `J.Algebra` (sin encabezado, numeraci?n antigua 1 a 12, los bloques se apilan en vertical), y `MM_Algebra.C(SetDatosX, TipoOutput)` (con encabezado, numeraci?n antigua 1 a 8, mismos resultados de siempre). `Algebra` es alias de NevenX de `MM_Algebra.C` (`.neven_aliases` y `aliases.json`).
- Mapa de `JM_Algebra` antiguo a la forma nueva: 1 = `Descomposicion` 1 y 2; 2 = 4 y 5; 3 = 6, 7 y 8; 4 = 9; 5 = 9 sobre 10; 6 = `PropiedadesMatriz` 1; 7 = 2; 8 = 5 a 8; 9 = 4; 10 = `Descomposicion` 11; 11 = `PropiedadesMatriz` 3; 12 = `ResolverSistema` 1.
- Python no tiene equivalente (solo `PM_Cholesky`).
### 5.4 Qué comprobar siempre

- `TipoOutput = 0` devuelve la ayuda sin necesidad de datos.
- Un rango sin encabezado o con columnas de menos produce un error `#NEVEN!` con una causa legible.
- Los valores por defecto de los extras coinciden con los del sidecar.
- Se pueden omitir los argumentos 2 a 5 con huecos (R) o con valores explícitos (J y P) sin cambiar el resultado.
- Si la función produce un gráfico, lo publica con el helper del visor (apartado 11) y devuelve su texto. Nunca abre un dispositivo gráfico ni escribe un PNG por su cuenta.

## 6. El sidecar JSON (opcional)

El sidecar `src/Install/functions/<Nombre>.json` no es necesario para que una función exista en Excel. Sirve para la ayuda del Tab Ayuda, el asistente y Data Lab. Es el único tipo de archivo que sigue en `src/Install/functions`.

Campos principales (formato completo en `SIDECAR_FORMAT.md`, que describe Data Lab):

| Campo | Uso |
|---|---|
| `id`, `family`, `family_label`, `name`, `description`, `languages`, `function_name`, `file` | Identificación y descripción en Data Lab |
| `function_name_xll` | Nombre corto exacto de la función de Excel. Sin él, la función no aparece como "usable desde Excel" en el Tab Ayuda. Debe existir como función en el código (regla CF-05). |
| `categoria` | Categoría de la sección 8 |
| `tipo_outputs` | Lista `{id, label}`; el id 0 es la ayuda |
| `nevenx_positions` | Solo para quien llama por `NevenX.R`. Mapea `a0` a `SetDatosY`, `a1` a `SetDatosX`, `a3` a `Escala`, `a4` a `Filtro` y `a6` a `a8` a rangos extra. Los escalares extra de `NevenX.R` llegan como `Param_1` a `Param_3` y una función con parámetros propios no los recibe por esa vía. Para esas funciones se usa la forma directa. |
| `variable_roles`, `parameters` | Data Lab (selección de columnas y controles) |

Un sidecar cuyo `function_name_xll` apunta a una función que no existe es un error: el Tab Ayuda muestra una fórmula que falla. Si la función solo existe en Data Lab, el sidecar no lleva `function_name_xll`.

Reglas de formato (INV-SJ): JSON válido; `function_name_xll` idéntico al nombre de la función; `file` es solo el nombre del archivo, sin ruta; `id` único entre todos los sidecars.

## 7. Aliases

Un alias es un nombre alternativo para una función. Se usa para los nombres largos anteriores (D6) y para sinónimos cortos (`PCA` para `ACP`).

La tabla de aliases vive en dos sitios que se editan a la vez:

1. `src/Install/functions/aliases.json`: los mapas `alias_to_function` y `function_to_aliases` (el servidor HTTP lee el segundo para el Tab Ayuda).
2. La tabla `.neven_aliases` de `src/libreria/R/R4XCL-0-NevenX.R` (la usa `NevenX.R`). Ese archivo es ASCII sin BOM y con llaves balanceadas (INV-NX-01/02).

El servidor HTTP (`neven_http_server.py`) no tiene una tabla propia de aliases: lee `aliases.json`. No hay que editarlo para agregar un alias.

Reglas:

- El destino de un alias es una función que existe (CF-06). Si la función se renombra, el alias se redirige en los dos sitios.
- Un alias no puede coincidir con el nombre de una función real del mismo motor (CF-01). Por eso, cuando `ACP` pasó a ser la función, el alias `ACP` se retiró y quedó `AD_ACP.C` como alias.
- Antes de borrar un alias hay que comprobar que ningún libro, documento, código ni prueba lo use. La Fase 1 lo comprobó para los 13 que se borraron (sección 10).
- Los aliases fuera de `NevenX.R` (por ejemplo `=R.AD_ACP.C(...)`) funcionan porque el nombre largo sigue definido como función.
- Un nombre anterior que se registra en Excel (`R.AD_ACP.C`, `J.JML_KNN`, `P.KMeans`) va además en la lista `IsLegacyAlias` de `src/Core/include/excel_visibility.h`, en el conjunto de su motor (`kLegacyR`, `kLegacyJ`, `kLegacyP`). El XLL lo registra con macro type 0: no figura en el Asistente de funciones y sigue calculando en las fórmulas ya escritas (verificado en Excel el 16-12; ver sección 12). Esa lista es la única fuente; el lint, `listar_funciones_excel.py` y `simular_registro.py` la leen del header. Nunca lleva un nombre del catálogo final: CF-01 falla si un nombre nuevo o el destino de un alias está en la lista, si un alias registrado falta en ella (quedaría con macro type 1, visible) o si la lista tiene un nombre que no es un alias registrado. Las únicas excepciones documentadas son funciones reales con nombre viejo: `J.JML_Clasificacion` (detrás del alias `J.Clasificacion`), `J.JM_Algebra`, `J.JM_Calculo` y `R.MM_Algebra.C` (su nombre nuevo se dividió en varias funciones). `J.JC_Archivos` y `J.JC_Utilidades` son alias normales de `J.Archivos` y `J.Utilidades`.

## 8. Categorías

La categoría es metadato. Se declara en el sidecar (`categoria`), en `register_function` (Python) o en el atributo de la función, y la usan el Tab Ayuda y la documentación. La categoría de cada función la decide su contenido.

| Categoría | Prefijo antiguo habitual |
|---|---|
| Análisis de datos | `AD_`, `JML_Clustering`, `JML_Estadistica`, `FX_Distancias` |
| Regresión | `MR_`, `RG_`, `JML_Regresion` |
| Series de tiempo | `ST_` |
| Álgebra lineal | `MM_` (`Algebra`, `Cholesky`) |
| Cálculo numérico | `MM_` (`Calculo`) |
| Ecuaciones diferenciales | `MM_` (`EDO`) |
| Optimización | `JO_` |
| Aprendizaje automático | `JML_`, `ML-Avanzado`, `MR_SVM`, `AD_ArbolDeDecision.C` |
| Manejo de datos | `JC_`, `DB_`, `DS_` |
| Gráficos y mapas | `GR_`, `MP_` |
| Probabilidad y simulación | `FX_` |
| Minería de texto | `TM_` |
| Sistema y utilidades | `UT_`, `NEVEN.`, `instalar`, `quarto_*`, `ai_*` |
| Ejemplos | `IMC`, `InteresCompuesto` |

El XLL registra cada función con su propia categoría (`entry->category_` en `excel_api_functions.cc`) y solo usa `Exported <motor> Functions` cuando la función no declara ninguna (la última que quedaba así, `R.Referencias`, antes `R.UT_Referencias` que sigue como alias oculto, declara `Sistema y utilidades`). La categoría fija `NEVEN` ya no se aplica a las funciones de los motores. En R la categoría es `attr(f, "category")` (con escapes `\uXXXX` para las tildes, porque los `.R` son ASCII). En Julia viene del `Dict` de `J4XCL-0-Categorias.jl`, que consulta `NEVEN.ListFunctions` como tercer elemento; lo que no figura ahí queda en `Julia`. En Python es el tercer argumento de `register_function`. El alias lleva la misma categoría que el nombre nuevo. No se ha comprobado en un Excel real cómo muestra el asistente las tildes.

## 9. Lint

`python src/scripts/neven_lint.py --repo-root .` mide la conformidad con este contrato y escribe un informe. No ejecuta R, Julia, Python ni Excel. Opciones: `--prod-dir C:\NEVEN\functions` (agrega CF-10), `--out-json`, `--out-md`. Para listar lo que se registra en Excel, por motor y con su estado, `python src/scripts/listar_funciones_excel.py --repo-root . --out <directorio>` escribe `registro_final.md` y `registro_final.json`.

| Regla | Qué comprueba |
|---|---|
| CF-01 | Nombre público único por motor; sin colisión entre alias y función real. Incluye la lista `IsLegacyAlias` de `excel_visibility.h` (sección 7): todo alias registrado está en ella (macro type 0) y ningún nombre del catálogo final lo está (`listar_funciones_excel.verificar_alias`) |
| CF-02 | Firma estándar: las 7 posiciones fijas en orden; extras solo desde la 8 |
| CF-03 | `TipoOutput` existe, con ese nombre y valor por defecto 0 |
| CF-04 | Metadato mínimo: descripción, categoría y `tipo_outputs` (y registro en Python) |
| CF-05 | `function_name_xll` de cada sidecar existe como función en el código |
| CF-06 | El destino de cada alias existe como función real |
| CF-07 | Archivos `.R` de `libreria`: ASCII sin BOM y llaves balanceadas |
| CF-08 | Sin `library()` ni `require()` en el nivel superior de un `.R` |
| CF-09 | Aridad de 16 argumentos como máximo |
| CF-10 | La función de producción está versionada en `src/libreria` |
| CF-11 | El nombre de la función aparece en algún test del repositorio (heurística) |
| CF-12 | Documentos sin fórmulas con una función `NEVEN.R` (la función se llama `NevenX.R`) ni citas a una tabla de aliases que el servidor HTTP no tiene |
| CF-13 | La ayuda de la función y la de cada argumento (`attr(f, "description")`) miden 255 caracteres o menos. Es el límite de `xlfRegister`: con más, Excel rechaza el registro, la función no existe y la celda da `#NOMBRE!`. Se exige con `--enforce` sin lista blanca, también a las funciones existentes. Para detallar las salidas de `TipoOutput`, basta una lista corta y remitir a `TipoOutput=0` |
| CF-14 | Gráficos: en `src/libreria` no aparecen `BERT.graphics.device`, `png(`, `jpeg(`, `svg(`, `bmp(`, `tiff(`, `pdf(`, `dev.new(`, `ggsave(`, `savefig(` ni `plt.show(`, salvo en los helpers del visor (`R4XCL-0-Visor.R`, `J4XCL-Visor.jl`, `neven_visor.py`) y en las funciones `.Studio`. Se exige con `--enforce` sin lista blanca |
| CF-15 | Julia, biblioteca de NEVEN: todo `using` o `import` de los `.jl` de `src/libreria/JULIA` nombra una stdlib de Julia, un paquete del entorno de Julia del usuario que crea el instalador (CairoMakie, ColorSchemes, Colors, DataFrames, Distributions) o el módulo `NEVEN`. Motivo: un paquete que falta en la máquina del usuario hace fallar la carga del fichero completo y sus funciones no existen. Se exige con `--enforce` sin lista blanca. **Pluto y PackageCompiler no son entorno garantizado**: NEVEN no instala paquetes de Julia, los instala el usuario, y ningún `.jl` de la biblioteca los importa. Pluto corre en su propio proceso con el entorno `@pluto` (si falta, `NEVEN.Pluto.Start` devuelve el comando exacto para instalarlo); PackageCompiler solo lo necesita quien reconstruya la imagen opcional. **No limita al usuario**: ControlJulia usa el entorno y el depot de Julia del usuario, y la imagen opcional (`neven_julia.dll`, no requerida) solo acelera la carga. Una función creada por el usuario (o con el SKILL `neven-crear-funcion`) puede usar cualquier paquete instalado en su Julia. Todo paquete fuera de la stdlib se carga dentro de la función (`Base.identify_package`, `Base.require` y `Base.invokelatest`), para que su ausencia o su tiempo de carga no afecten al resto del archivo ni al arranque de Excel. Si el paquete falta, la función devuelve un mensaje que pide al usuario instalarlo en su Julia: el usuario instala; NEVEN no. Sin imagen no hay paquetes fijados; si el usuario conserva la imagen opcional, las versiones que trae pueden limitar la instalación de otros paquetes |
| CF-16 | El nombre público de una función de Excel (R, Julia, Python, sin contar alias, nombres de `IsLegacyAlias` ni funciones ocultas) cumple `^[A-Z][A-Za-z0-9]*$` y no empieza por un prefijo de familia (`AD_`, `MR_`, `ST_`, `MM_`, `JM_`, `JML_`, `JO_`, `JC_`, `DB_`, `DS_`, `FX_`, `GR_`, `MP_`, `TM_`, `UT_`, `UC_`, `RG_`, `PM_`). La lista de ocultas que usa el lint (`is_hidden_from_excel`) es la de `Core/include/excel_visibility.h` y un test comprueba que coinciden. Las excepciones anteriores están en la lista blanca, que solo puede encogerse |
| CF-17 | Ayuda de las funciones visibles en el cuadro de argumentos de Excel (sección 13). Ningún parámetro se llama `a`, `x`, `x1..xn`, `args`, `kwargs`, `...` ni `Parametro`/`ParametroN`; la descripción de la función tiene de 3 a 30 palabras y no es genérica (`Exported Function`, `Funcion`); cada parámetro tiene ayuda no vacía de 255 caracteres como máximo; en R las etiquetas de la lista de ayuda coinciden con `formals` en nombre y orden; los alias heredan la ayuda de su destino. La lista blanca de CF-17 está vacía y solo puede encogerse. Una función nueva la cumple desde el primer commit |

Librerías de terceros: en R y Python la instalación está contemplada en NEVEN (`R.Instalar`, `P.Instalar`, con sus `Verificar` y `Paquetes`). En Julia la resuelve el usuario en su propia instalación: NEVEN y el SKILL no instalan paquetes de Julia. `J.Instalar` se conserva como acción explícita del usuario desde una celda, igual que `R.Instalar` y `P.Instalar`: los instaladores de NEVEN, NEVEN por su cuenta y el SKILL o el agente nunca las ejecutan (el agente solo puede mencionarlas al usuario como opción). Los paquetes se instalan con `julia` (con `-J <NEVEN>\neven_julia.dll` solo si ese archivo existe), con Excel cerrado. `=J.Librerias()` muestra lo que hay instalado.

En esta fase el lint es informativo: las funciones anteriores al contrato incumplen CF-02, CF-03 y CF-04 y se adaptarán en la Fase 2. Una función nueva debe cumplir todas las reglas.

## 10. Una sola ubicación por función

El código de cada función vive solo en `src/libreria` (`R/`, `JULIA/`, `Python/`). `src/Install/functions` contiene únicamente sidecars `.json` y `aliases.json`. En la Fase 1 se retiraron de `src/Install/functions` las diez copias de código (`*.Studio.R`, `TM_TextAnalysis.Studio.py`). `Build-Setup.ps1` empaqueta `libreria\R`, `libreria\JULIA` y `libreria\Python` y `Install-NEVEN.ps1` los copia a `C:\NEVEN\functions`; ninguno de los dos dependía de las copias retiradas. Además, `Build-Setup.ps1` empaqueta `libreria\DOCUMENTACION\R` (PDFs de referencia de paquetes R que usa `R.Referencias`) e `Install-NEVEN.ps1` los instala en `<NEVEN home>\libreria\DOCUMENTACION\R`.

Copias en producción (`C:\NEVEN\functions`), repositorio y `Dist` se sincronizan siempre desde `src/libreria`:

| Producción | Repositorio |
|---|---|
| `C:\NEVEN\functions\R4XCL-*.R`, `*.Studio.R` | `src\libreria\R\` |
| `C:\NEVEN\functions\*.jl` | `src\libreria\JULIA\` |
| `C:\NEVEN\functions\*.py` | `src\libreria\Python\` |
| `C:\NEVEN\functions\*.json` | `src\Install\functions\` |

## 11. Gráficos y visor

Toda salida gráfica de una función se publica en el visor y no en un archivo suelto ni en un dispositivo gráfico. El helper de cada motor escribe una envoltura JSON en `C:\NEVEN\bridge\visor\<clave>.json` y la pestaña **Visor** del TaskPane (`visor.js`) la dibuja con `buildSlotElement`. Cuando la función se recalcula porque cambiaron los datos de la hoja, la clave es la misma y la tarjeta se reemplaza en su sitio.

| Motor | Helper | Archivo |
|---|---|---|
| R | `.neven_visor(grafico, nombre, titulo = nombre, huella = NULL, celda = NULL)` | `libreria/R/R4XCL-0-Visor.R` |
| Julia | `_neven_visor(grafico; nombre, titulo, huella, celda)` | `libreria/JULIA/J4XCL-Visor.jl` |
| Python | `neven_visor(grafico, nombre, titulo=None, huella=None, celda=None)` | `libreria/Python/neven_visor.py` |

- Paleta de colores: el visor tematiza los gráficos Plotly con la paleta de NEVEN Studio (`plotly-palette.js`) y los redibuja al cambiar de paleta. Cada traza declara su tipo de color en su campo `meta` de Plotly: `{"neven": {"color": "categorical"|"sequential"|"fixed", "index": 0}}`. `categorical` toma un color de la paleta, `sequential` una escala continua (mapas de calor) y `fixed` o sin `meta` deja los colores como están (alertas rojo/verde, colores con significado). Flechas y etiquetas: `layout.meta.neven.annotations` con el mismo formato. En R, `.neven_visor_color()`.
- La celda devuelve el texto `Grafico en el visor: <titulo>`. Un error se señala con `stop()` (R), `error()` (Julia) o una excepción (Python), con el formato `#NEVEN!` del apartado 4.
- `nombre` es obligatorio (1 a 60 caracteres, se normaliza a `[A-Za-z0-9_.-]`). Convención: `<Procedimiento>.<TipoOutput>`, por ejemplo `ACP.12`.
- `huella` es el vector de nombres de columna de los datos. La clave es `<Motor>.<nombre>.<h8>`, con `h8` los 8 primeros caracteres hexadecimales del md5 de la huella. Cambiar valores no cambia la clave; cambiar las columnas crea otra tarjeta.
- `grafico` acepta una lista o diccionario Plotly con la clave `data`, un objeto `plotly` o `ggplot` (R), una figura de matplotlib o de plotly (Python), texto HTML (empieza por `<`), una ruta `.png`, `.jpg`, `.gif`, `.svg` o `.html`, o en R una función sin argumentos que dibuja con gráficos base (el helper la captura como PNG).
- Máximo 5 MB por valor. Se conservan 12 claves como máximo y se borran las de más de 7 días.

Esquema `v:1` (UTF-8 sin BOM, escritura atómica `.tmp` + renombrado):

```json
{"v":1,"clave":"R.ACP.12.a1b2c3d4","titulo":"Biplot ACP","motor":"R","proc":"ACP",
 "tipo":"plotly","hash":"<32 caracteres hexadecimales>","actualizado":"2026-12-02T12:41:07Z",
 "valor":"<neven-plotly>BASE64</neven-plotly>"}
```

`tipo` es `plotly` (el JSON va en base64 y solo con caracteres ASCII), `html`, `image` (URI `data:image/...;base64`), `pdf` o `latex`. El `hash` cubre `tipo`, `titulo` y `valor`: si es igual al publicado, el helper no escribe. Los tipos `pdf` y `latex` los usará `NEVEN.View` (Etapa 2); los helpers de los motores publican `plotly`, `html` e `image`.

## 12. Nombres oficiales y nombres anteriores

El nombre visible de una función de Excel es `<MOTOR>.<PROCEDIMIENTO>`. El nombre nuevo es la función y el nombre anterior queda como alias de una línea (`MR_Lineal <- RegresionLineal` en R, `JML_Clustering(a...) = KMedias(a...)` en Julia, `KMeans = KMedias` en Python). Ambos devuelven lo mismo. El nombre nuevo se registra con macro type 1 y figura en el Asistente de funciones. El nombre anterior sigue registrado con macro type 0 (lista `IsLegacyAlias`, sección 7): no figura en el Asistente de funciones y sigue calculando en las fórmulas ya escritas, así que ningún libro existente debería dejar de calcular.

**Nombres anteriores ocultos (verificado en Excel el 16-12).** La documentación de Microsoft de `xlfRegister` solo dice que con macro type 0 la función no se lista en el Asistente de funciones. No documenta si el autocompletado de la celda (la lista que aparece al escribir `=R.MR_`) también la oculta, ni si una fórmula guardada con el nombre anterior se vuelve a enlazar al abrir el libro. El autor lo probó en Excel el 16-12: las fórmulas guardadas con nombres anteriores calculan, esos nombres no aparecen en el Asistente ni en el autocompletado, y `J.Clasificacion` calcula. El XLL pasa el tipo como texto (`"0"`) y Excel lo acepta. Si una fórmula antigua dejara de calcular en otra instalación, el plan B es retirar el alias y reescribir las fórmulas con el nombre nuevo. Procedimientos con el mismo nombre en dos motores hacen lo mismo (`R.KMedias`, `J.KMedias`, `P.KMedias`).

**Espacio del sistema.** `NEVEN.*` y `NevenX.*` no siguen el patrón. `NEVEN.R`, `NEVEN.J` y `NEVEN.P` (y su variante `.Call`) ejecutan un fragmento de código directamente en el motor; `NEVEN.View`, `NEVEN.Quarto`, `NEVEN.Pluto.*`, `NEVEN.Notebook.*`, `NEVEN.Slide.*`, `NEVEN.About`, `NEVEN.Status` y `NEVEN.Help` son de la aplicación. No existen `NEVEN.V` ni `NEVEN.Q`. `NevenX.R`, `NevenX.J` y `NevenX.P` son el despachador por nombre de procedimiento. `NEVEN.Pluto.*` y `NEVEN.Notebook.*` necesitan Pluto instalado por el usuario en el entorno `@pluto` de Julia (NEVEN no lo instala): si falta, devuelven el comando de instalación en lugar de fallar por tiempo de espera.

**Nombres anteriores y nuevos.** Todos conservan su categoría salvo los indicados.

| Motor | Nombre anterior | Nombre nuevo |
|---|---|---|
| R | `AD_KMedias.C`, `AD_NonParRolCor`, `FX_Distancias` | `KMedias`, `CorrelacionMovil`, `Distancias` |
| R | `MR_Lineal`, `MR_Binario.C`, `MR_2SLS`, `MR_PanelData.C`, `MR_Poisson.C`, `MR_Tobit.C` | `RegresionLineal`, `RegresionBinaria`, `Regresion2SLS`, `RegresionPanel`, `RegresionPoisson`, `RegresionTobit` |
| R | `Heckit`, `FGLS`, `NeweyWest`, `RESET`, `DavidsonMacKinnon` | `RegresionHeckit`, `RegresionFGLS`, `RegresionNeweyWest`, `PruebaRESET`, `PruebaDavidsonMacKinnon` |
| R | `ST_SeriesTemporales`, `ST_Autoregresivos`, `ST_Filtro` | `SeriesTemporales`, `ARIMA`, `Suavizado` |
| R | `MM_Cholesky`, `AD_ArbolDeDecision.C`, `MR_SVM` | `Cholesky`, `ArbolDecision`, `SVM` |
| R | `DB_Pivote`, `DB_Recodificar`, `DB_Unicos`, `DB_Union`, `DS_ObtenerDatos`, `DS_Wooldridge`, `Pivot` | `Pivote`, `Recodificar`, `Unicos`, `Combinar`, `ObtenerDatos`, `Wooldridge`, `TablaDinamica` |
| R | `GR_Graficos.D`, `GR_GraficoInteractivo`, `GR_PlotlyView`, `GR_QuickPlot`, `Map` | `Grafico`, `GraficoInteractivo`, `Plotly`, `GraficoRapido`, `Mapa` |
| R | `FX_AleatorioNormal`, `FX_AleatorioUniforme`, `FX_Muestreo`, `TM_TextMining` | `AleatorioNormal`, `AleatorioUniforme`, `Muestreo`, `AnalizarTexto` |
| R | `instalar`, `paquetes`, `verificar` | `Instalar`, `Paquetes`, `Verificar` |
| Julia | `JML_Clustering`, `Clustering`; `JML_Estadistica`, `Estadistica` | `KMedias`; `Descriptiva` |
| Julia | `JML_Regresion`, `Regresion`; `JML_KNN`; `JM_Cholesky`; `JM_EDO`; `JO_Optimizar` | `RegresionLineal`; `KNN`; `Cholesky`; `EDO`; `Optimizar` |
| Julia | `JC_Archivos`, `JC_Utilidades` | `Archivos`, `Utilidades` |
| R y Julia | `MM_Algebra.C`, `JM_Algebra`; `JM_Calculo` | `Descomposicion`, `PropiedadesMatriz`, `ResolverSistema`; `Derivada`, `Integral`, `Raices`, `Interpolacion`, `Taylor` |
| Python | `KMeans`, `DecisionTree`, `NeuralNetwork`, `LogisticRegression` | `KMedias`, `ArbolDecision`, `RedNeuronal`, `RegresionBinaria` |
| Python | `distancia`, `DataSQL`, `Timeline`, `Geodata`, `PM_Cholesky` | `Distancias`, `SQL`, `LineaTiempo`, `Geodatos`, `Cholesky` |
| Python | `instalar`, `paquetes`, `verificar` | `Instalar`, `Paquetes`, `Verificar` |

Cambios de comportamiento: `RegresionBinaria` agrega los `TipoOutput` 10 (curva ROC) y 11 (AUC, Gini y N), que dan lo mismo que `MR_ROC`. `KMedias` en R agrega `SetDatosPredecir` al final de su lista y `TipoOutput` 11 para clasificar datos nuevos. `J.JML_KNN` pasa a ser alias de `J.KNN` y usa sus valores por defecto (`K=5`, `TipoOutput=1`). `P.Descomposicion`, `P.PropiedadesMatriz`, `P.ResolverSistema`, `P.Cholesky` y `P.AnalizarTexto` son nuevas en Python.

**Choque de mayúsculas.** Excel no distingue mayúsculas en los nombres de función, de modo que `R.instalar` y `R.Instalar` serían el mismo nombre. En R y Python se define `Instalar` y `instalar` queda como alias. El XLL registra por motor una sola función entre las que difieren solo en mayúsculas: la que empieza con mayúscula. `=R.instalar()` se resuelve a `R.Instalar` porque Excel no distingue. En Python `instalar` está definida pero no se registra. `NevenX.R("instalar")` sigue funcionando porque el despachador sí distingue mayúsculas.

**Funciones ocultas.** No se registran en Excel, pero siguen invocables por nombre desde `NevenX`, Studio y Data Lab: los envoltorios `*.Studio` y `*_Studio`, `r_object_to_slots`, `NEVEN.pluto_*`, `UT_INSTALACION_*`, `UC_Ejemplo*`, `AD_prueba`, `GraficoInteractivo` y `GR_GraficoInteractivo` (R; Studio cubre esa función), y en Python `render_plot`, `check_package`, `get_available_packages`, `quarto_*` y `ai_*`. Las reglas están en `src/Core/include/excel_visibility.h` (`IsHiddenFromExcel`) y se conservan los filtros previos (`R4XCL_INT`, `.neven_`, nombres que empiezan con `_` y cuatro nombres fijos).

**Segunda pasada (depuración 2).** `MP_MapaISO03` pasa a `MapaISO`, `UT_Computo_Vars` a `Dummies`, `JC_Transformar` a `Transformar` (Julia), `Geodatos` a `Mapa` (Python) y `SeriesTiempo` pasa a ser alias de `SeriesTemporales`. Cada nombre anterior queda como alias. En Julia, `JM_Calculo` se divide en `Derivada`, `Integral`, `Raices`, `Interpolacion` y `Taylor`; `JM_Calculo` y `Calculo` conservan su firma y delegan en ellas. Se eliminan `R.MR_ROC` (sus salidas están en `RegresionBinaria`, `TipoOutput` 10, 11 y 12), `R.AD_KmediasClasificar` (es `KMedias` con `TipoOutput` 11). `J.JML_Clasificacion` y su alias `J.Clasificacion` no se eliminan: se registran con macro type 0 (lista `IsLegacyAlias`), no figuran en el Asistente de funciones y las fórmulas `=J.Clasificacion(...)` de un libro vuelven a calcular en lugar de dar `#¿NOMBRE?` (verificado en Excel el 16-12). Para fórmulas nuevas se usa `J.KNN` o `J.RegresionLineal`. `R.GraficoInteractivo` también queda oculta.

**Cierre de la depuración de nombres (16-12).** `JC_Archivos` pasa a `Archivos` y `JC_Utilidades` a `Utilidades` en Julia; los nombres anteriores quedan como alias de una línea con macro type 0. `Utilidades` ya existía como alias de `JC_Utilidades` y ahora es la función real: no hay dos funciones con ese nombre. `JM_Algebra`, `JM_Calculo` y `MM_Algebra.C` son nombres anteriores de `Descomposicion`, `PropiedadesMatriz`, `ResolverSistema` (álgebra) y de `Derivada`, `Integral`, `Raices`, `Interpolacion`, `Taylor` (cálculo): siguen funcionando con su firma original, se registran con macro type 0 y no figuran en el Asistente. CF-16 se aplica también al registro: un nombre visible en el Asistente con prefijo de familia, sufijo `.C`, `.D` o `.Studio` o inicial en minúscula hace fallar `listar_funciones_excel.py` y las pruebas.
**Sin cambio de nombre y pendientes de decisión.** Se mantienen con su nombre las funciones de Python `Send`, `Receive`, `GeoLive`, `LeerPDF`, `LeerDOCX`, `FrecuenciaPalabras`, `Sentimiento`, `ResumirTexto`, `BuscarEnTexto` y `bridge_*` (estas últimas no se registran). Las que se registran y no cumplen CF-16 están en la lista blanca hasta que el autor decida su nombre.

## 13. Ayuda en el cuadro de argumentos de Excel (CF-17)

Al escribir `=J.Algebra(` y pulsar el botón fx, Excel muestra la descripción de la función, el nombre de cada argumento y una ayuda por argumento. El XLL toma esos textos de la función registrada en el motor, así que se declaran en el código de cada función. Reglas del registro (`Core/include/excel_registration_text.h`, casos dorados en `tests/data/registro_reglas.json`):

- La ayuda de la función se recorta a 253 caracteres, sin saltos de línea. Sin descripción se muestra el nombre `Motor.Procedimiento`.
- La ayuda de cada argumento se recorta a 253 caracteres. Sin texto se muestra el nombre del argumento.
- Los nombres de los argumentos van unidos con `, ` y caben en 255 caracteres. Se registran 16 argumentos como máximo.
- El último argumento lleva dos espacios al final de su ayuda: sin ellos Excel corta la última letra (se veía "Argumen").
- El largo se mide en caracteres UTF-16, de modo que los acentos no cuentan doble.

**R.** `attr(f, "description")` es una lista con una etiqueta `Detalle` (la descripción de la función, de 3 a 30 palabras) y una etiqueta por cada parámetro, con el nombre exacto y en el orden de `formals`. Los textos repetidos se toman de `DialogosXCL` (`R4XCL-0-Interno-2.R`: `SetDatosX`, `SetDatosY`, `Categorica`, `Filtro`, `Escala`, `SetDatosPredecir`, `Detalle.<proc>`, `TipoOutput.<proc>`). Los acentos se escriben con `\uXXXX` para mantener el archivo en ASCII. El alias `Viejo <- Nuevo` va después del último `attr()` para heredar la ayuda. Una cadena única como `description` se toma como descripción de la función.

```r
MiFuncion <- function(SetDatosX, Escala = 0, TipoOutput = 0) { ... }
attr(MiFuncion, "description") <- list(
  Detalle = "Calcula la media de cada columna.",
  SetDatosX = DialogosXCL$SetDatosX,
  Escala = DialogosXCL$Escala,
  TipoOutput = "Tipo de salida (0:Lista de salidas, 1:Medias)")
```

**Julia.** El docstring de la función lleva primero la descripción (una frase) y luego un bloque `# Arguments` con una viñeta por parámetro: ``- `Nombre`: texto``. `NEVEN.ListFunctions` entrega cada argumento como `nombre\x1ftexto`. Los alias se declaran con `@neven_alias Viejo Nuevo`, que hereda nombres, descripción y ayuda del destino.

```julia
"""
Calcula la media de cada columna.

# Arguments
- `DatosX`: Rango con encabezado.
- `TipoOutput`: Tipo de salida (0:Lista de salidas, 1:Medias).
"""
function Medias(DatosX, TipoOutput = 0) ... end
@neven_alias JM_Medias Medias
```

**Python.** `register_function(nombre, descripcion, categoria, argumentos)` recibe la descripción de la función, su categoría y una lista de diccionarios `{"name": ..., "description": ...}`, uno por cada parámetro del `def`. Los alias se registran con `register_alias(alias, destino)`, que copia descripción, categoría y argumentos.

`python src/scripts/simular_registro.py` ejecuta los tres motores y escribe, por función visible, el texto que recibiría Excel (`pxArgumentText`, `pxFunctionHelp`, `pxArgumentHelp1..n`). Con `--estricto` sale con error si hay nombre genérico, ayuda vacía o genérica, texto de más de 255 caracteres, falta del relleno del último argumento o un acento corrupto.
