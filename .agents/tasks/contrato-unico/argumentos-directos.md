# Paso de argumentos en las fórmulas directas R./J./P. (investigación de solo lectura)

Base: repositorio `F:\ANTIGRAVITY\2026\NEVEN` en `8f48b56`, producción `C:\NEVEN\`. No se cambió código, ni producción, ni CHAT.md. No se envió nada a ningún ControlR. Los scripts de reproducción y sus salidas están en `.agents\tasks\contrato-unico\_repro\`.

## Resumen

1. **R.KNN(X,Y,5,1) no usa K=1.** La fórmula guardada en `Ensayo!C12` es `=_xll.R.KNN(DatosML!$A$1:$B$20,DatosML!$C$1:$C$20,1,1)`, con **K=1** escrito. El texto `...,5,1)` que se tomó como control está en `C5`, que es una etiqueta y no una fórmula. El resultado `=== KNN (K=1) -- Metricas ===` corresponde a lo que tenía la celda. Con el código actual, una llamada sin huecos llega a R por posición y K=5 llega como 5 (reproducido en R, ver §2.1). La impresión de que KNN "siempre devuelve el mismo resultado" tiene otra causa: los datos de `DatosML` son dos grupos muy separados y dan Accuracy LOO-CV = 100 % con K=1 y con K=5. Solo cambia la línea de cabecera `K=`. No hay evidencia de que los escalares de las fórmulas R.<f> sin huecos lleguen mal.
2. **La causa real es la compactación de huecos en R, y sí es grave.** El XLL solo nombra los argumentos si la definición del lenguaje trae `"named_arguments": true`. El `bert-languages.json` original de BERT lo tenía para R, pero el `neven-languages.json` de NEVEN lo perdió (repo y producción). Sin nombres, `RCallSEXP` descarta los `kMissing` y llama `do.call` por posición, así que todo lo que va detrás de un hueco se corre a la izquierda.
3. **"parse error" no es un error de sintaxis.** Lo escribe ControlR (`RCall`, `rinterface_common.cc:892-893`) ante cualquier error de R durante la llamada, y el mensaje de R se pierde. En R2, `MR_Lineal(Y,X,,,Filtro,,,12)` llega como `MR_Lineal(Y,X,Filtro,12)`: Categorica recibe el rango Filtro y Escala recibe 12. En R 4.6.1 eso falla con `the condition has length > 1` (reproducido).
4. **Julia y Python no compactan.** El hueco llega en su posición como `nothing` (Julia) o `None` (Python), y la función revienta en `Int(nothing)` o `int(None)`. Julia devuelve el texto `julia exception` y Python devuelve `#VALUE!`. En ambos casos el mensaje real se pierde.
5. **Alcance.** De las fórmulas directas de `src\libreria\EJEMPLOS` (134 llamadas en mi recuento, 129 según report.md), **53 tienen huecos intermedios, todas en R** (45 `MR_Lineal`, 4 `MR_Lineal.C`, 1 `MR_Poisson.C`, 1 `MR_Tobit.C`, 1 `ST_Filtro`, 1 `AD_ACP.C`), repartidas en 9 libros. Ninguna fórmula J./P. de los libros tiene huecos. Las 53 están rotas o dan otra salida en cuanto se recalculan con R 4.6.1. Los valores que muestran hoy (`R4XCL_ModeloEstimado`, `R4XCL_InflacionDeVarianza...`) vienen de una época en que los huecos sí respetaban la posición.
6. **Arreglo mínimo recomendado:** agregar `"named_arguments": true` a la entrada R de `neven-languages.json`. Es el comportamiento original de BERT, no requiere compilar, y hace que un hueco tome el valor por defecto de la función. Conviene hacerlo **antes de la Fase 1**, porque rompe el patrón de fórmula más usado del material real. Cambia el comportamiento visible (los huecos pasan de "corrimiento" a "defecto"), así que necesita la aprobación del usuario.

## 1. Camino de una fórmula directa (XLL → motor)

| Paso | Dónde | Qué hace |
|---|---|---|
| Registro | `src\Core\src\excel_api_functions.cc:247-307` | Cada función se registra como `RJ_FunctionCall<index>`, con tipo `"UQQQQQQQQQQQQQQQQ"` (16 Q), nombre `<prefijo>.<alias o name>` y lista de argumentos tomada de `entry->arguments_`. En R esos nombres son `formals()` de la función (`C:\NEVEN\startup\startup.r:50-78`, `NEVEN$list.functions`). |
| Entrada | `src\Core\include\basic_functions.h:254-272` (macro `BFC`) → `src\Core\src\basic_functions.cc:55-125` (`RJ_FunctionCall`) | Junta los 16 `LPXLOPER12`. **Recorta los `xltypeMissing` de cola** (línea 97). Para cada argumento restante llama `Convert::XLOPERToVariable` y **solo le pone nombre si `language_service_->named_arguments()`** es verdadero (líneas 100-107). |
| Conversión | `src\Core\include\type_conversions.h:602-690` | `xltypeNum` → `real` (5 llega como 5.0), `xltypeMissing` → `missing`, `xltypeNil` (celda vacía referenciada) → `nil`, `xltypeMulti` → `arr` en orden columna-mayor. Un escalar escrito en la fórmula no llega como rango 1x1. |
| Flag | `src\Core\src\language_desc.cc:41` | `named_arguments_` solo se activa si el JSON trae `"named_arguments"`. Por defecto es `false` (`language_desc.h:57,71`). |
| Config | `C:\NEVEN\neven-languages.json`, `src\Install\neven-languages.json`, `src\Install\Dist\neven-languages.json` | **Ninguno tiene `named_arguments`.** El original de BERT (`sdllc/Basic-Excel-R-Toolkit`, `Build/bert-languages.json`) tiene `"named_arguments": true` para R y `false` para Julia. En el historial de git la clave nunca aparece en un JSON (`git log -S named_arguments` solo encuentra el código C++ de `47b2231` y `918e511`). |
| ControlR | `src\ControlR\src\rinterface_common.cc:328-406` (`RCallSEXP`, rama `flags != 1`) | Construye `names` y `sargs` **omitiendo todo argumento `kMissing`** (líneas 357-372). Luego `SetNames` y `do.call(<función>, sargs)`. Con nombres vacíos la lista es posicional y compactada. |
| Error | `rinterface_common.cc:885-901` (`RCall`) | Si `R_tryEval` marca error devuelve `"parse error"`. No consulta `R_curErrorBuf()`, a diferencia de `RExec` (líneas 940-948). |
| Julia | `src\ControlJulia\src\julia_interface.cc:35-37,1043-1066` | `VariableToJlValue` no tiene `case kMissing`, así que el valor queda en `jl_nothing`. `jl_call` es posicional. Si hay excepción devuelve `"julia exception"` (línea 1078); el detalle va a stderr. |
| Python | `src\ControlPython\src\python_interface.cc:43-94,206-252` | `default:` → `None`. La tupla es posicional y no admite kwargs. Si hay excepción devuelve `err.message = "Python function call failed: <f>"`, que `VariableToXLOPER` convierte en `#VALUE!` (`type_conversions.h:541-545`). |

Descarté varias hipótesis del brief. El XLL no desplaza índices: `arglist[i]` ↔ `input_i`, y el número de función es `num-1000`. Para KNN no hay alias en conflicto: hay una sola definición R (`C:\NEVEN\functions\R4XCL-RG-ML-Avanzado.R:155`), ninguna en `startup` ni `libreria`, y nada en `.neven_aliases`. El 5 no pasa a lógico ni a NA: `as.integer(5)` da 5. Los nombres no se aplican en otro orden porque hoy no se aplica ninguno.

## 2. Evidencia por caso

### 2.1 R1 (R.KNN)

Fórmulas reales del libro, leídas del XML de `Ensayo` (`xl\worksheets\sheet4.xml`):

```
C12  _xll.R.KNN(DatosML!$A$1:$B$20,DatosML!$C$1:$C$20,1,1)   -> "=== KNN (K=1) -- Metricas ==="
B12  _xll.R.KNN(DatosML!$A$1:$B$20,DatosML!$C$1:$C$20,,1)    -> "=== KNN (K=1) -- Outputs Disponibles ==="
```

`make_ensayo.py:111` generó el control con `5,1`, y el usuario lo cambió a mano antes de guardar. Reproduje en Rscript 4.6.1 lo que hace `RCallSEXP`: `do.call("KNN", lista con nombres "")`, usando la función de producción (`_repro\knn.R`, salida en `_repro\knn.out`):

```
KNN(X,Y,5,1) posicional   -> "=== KNN (K=5) -- Metricas ===" "Accuracy LOO-CV: 100 %" ...
KNN(X,Y,1)   (compactado) -> "=== KNN (K=1) -- Outputs Disponibles ===" ...   (= B12, hipótesis A)
KNN(X,Y,1,1)              -> "=== KNN (K=1) -- Metricas ===" "Accuracy LOO-CV: 100 %" ...  (= C12)
KNN(X,Y,TipoOutput=1)     -> "=== KNN (K=5) -- Metricas ===" ...   (lo que daría con named_arguments)
```

La nota del usuario dice que, con cualquier K, siempre sale K=1. El código y la reproducción no explican eso. Las causas probables están en el lado de Excel:

- `C12:C19` es una fórmula matricial heredada (CSE). Si se edita y se pulsa Enter en lugar de Ctrl+Mayús+Enter, Excel no la acepta y la celda conserva la fórmula anterior.
- Editar `C5` no cambia nada, porque es texto.

Verificación sugerida al usuario: seleccionar `C12:C19`, cambiar el tercer argumento a 5 en la barra de fórmulas y confirmar con Ctrl+Mayús+Enter. Lo esperado es `=== KNN (K=5) -- Metricas ===`. Con TipoOutput=4 se ve la matriz de confusión con `K=5` en la cabecera. La accuracy seguirá en 100 % porque los datos son separables.

### 2.2 R2 (R.MR_Lineal)

- Con huecos (`D12`), la llamada se compacta a `MR_Lineal(Y, X, Filtro, 12)`. En el Rscript (`_repro\mrl.R`, `_repro\mrl.out`), con las funciones internas de producción y datos como los convierte `VariableToSEXP` (matriz de lista con cabecera), sale `ERROR R: the condition has length > 1` y el aviso `NAs introduced by coercion` en `R4XCL_INT_DATOS`. ControlR lo traduce a `"parse error"`, que se repite en toda la matriz.
- El control real (`E12`) **no usa 12**: es `...,1,E11)` con `E11 = 2`, o sea TipoOutput=2, la predicción dentro de muestra. Además `MR_Lineal` devuelve un `data.frame`. `SEXPToVariable` (`rinterface_common.cc:620-670`) añade los nombres de fila, y `VariableToXLOPER` (`type_conversions.h:484-523`) los pinta como primera columna con cabecera vacía. Como la matriz `E12:E41` tiene una sola columna, solo se ven `""` y los nombres de fila `1..8`. Los valores quedan en una segunda columna fuera del rango. El control funcionó, pero no prueba nada sobre los residuos.
- En R, `(Y,X,0,0,Filtro,P,1,12)` y la forma nombrada `(Y,X,Filtro=Filtro,TipoOutput=12)` dan los mismos 8 residuos: `0.1217, -0.0779, -0.3062, -0.1751, 0.4272, 0.2276, 0.0217, -0.2390`. **Esos valores no coinciden con los esperados en `D7`/`E7` del libro** (`0.2358; -0.2981; ...`). Lo más probable es que esa expectativa de `make_ensayo.py` esté mal calculada; hay que revisarla antes de reutilizar el ensayo.

### 2.3 J1 (J.JML_KNN) y P1 (P.KNN)

- Julia: `C:\NEVEN\functions\functions.jl:513` define `JML_KNN(SetDatosX, SetDatosY, K=3, TipoOutput=0)`. El hueco llega como `nothing` en la posición 3 y TipoOutput=1, así que `k = Int(K)` en la línea 523 lanza MethodError y la celda muestra `julia exception` (hipótesis C). El control con 3 funciona.
- Python: `C:\NEVEN\functions\ml_classification.py:183` define `KNN(datos_X, datos_Y, K=5, TipoOutput=1)`. El hueco llega como `None`, `int(None)` lanza TypeError en la línea 188 y la celda muestra `#VALUE!` (hipótesis C). El control con 5 da `=== KNN (K=5) — Métricas ===`.

## 3. Semántica actual de un argumento omitido

| Motor | Hueco intermedio `f(a,,c)` | Hueco de cola `f(a,b,)` / `f(a,b)` | Celda vacía referenciada |
|---|---|---|---|
| R | **Se elimina y los siguientes se corren a la izquierda** (`RCallSEXP` + `named_arguments=false`). Con `named_arguments=true` se usaría el defecto de la función. | Lo recorta el XLL (`basic_functions.cc:97`), así que se usa el defecto. | Llega `NULL` en su posición (`kNil` → `R_NilValue`), sin compactar. |
| Julia | Llega `nothing` en su posición. | Lo recorta el XLL, así que se usa el defecto. | `nothing`. |
| Python | Llega `None` en su posición. | Lo recorta el XLL, así que se usa el defecto. | `None`. |

Los huecos de cola se recortan solo si son `xltypeMissing`. Una referencia a una celda vacía al final no se recorta.

## 4. Alcance

El recuento sale de `_repro\scan.py`, con resultado en `_repro\formulas_directas.json`. Encontré 134 llamadas `R./J./P.` en `src\libreria\EJEMPLOS` (R 86, J 47, P 1). 53 tienen huecos intermedios, todas en R y en 9 libros, y ninguna tiene huecos de cola. El patrón dominante es `MR_Lineal(Y,X,,,Filtro,,,TipoOutput)` (CAP03 a CAP07b de Wooldridge, más R4XL-Poisson, R4XL-Tobit y R4XL-SeriesDeTiempo).

Dos valores en caché ya muestran el fallo actual: `CAP06.xlsm 6.1!N1 ... ,,$L$4,J1:J507,,,$L$2 → #VALUE!` y `ST_Filtro(C1:C169,3,$H$2,,,$H$3) → 0`. Los demás muestran resultados de una ejecución anterior. Un ejemplo es `CAP03 3.6!N1 → R4XCL_InflacionDeVarianza.Variables`, que solo sale si TipoOutput llegó en la posición 8.

Las fórmulas sin huecos (las otras 33 de R, 47 de J y 1 de P) no se ven afectadas por este mecanismo. Para saber si una fórmula está afectada, basta con buscar `,,` o `(,` dentro de los argumentos de una llamada `R.`; `scan.py` lo hace para un directorio de libros.

## 5. Recomendaciones (no implementadas)

1. **Antes de la Fase 1, activar `named_arguments` para R.**
   - Agregar `"named_arguments": true` a la entrada `"R"` de `src\Install\neven-languages.json` y de `src\Install\Dist\neven-languages.json`, y desplegar en `C:\NEVEN\neven-languages.json`. Después hay que reiniciar Excel.
   - Efecto: cada argumento hasta `arguments_.size()` viaja con su nombre formal, el hueco se omite y R aplica el defecto (`KNN(X,Y,,1)` da K=5 y Métricas; `MR_Lineal(Y,X,,,F,,,12)` da residuos). Los argumentos más allá de las formales van sin nombre, como hoy, y los `...` van sin nombre (`rinterface_common.cc:360`).
   - Riesgo: si una función se redefine en R con otras formales sin volver a registrar las funciones, R da el error "unused argument". También cambia el resultado de cualquier fórmula de usuario que dependiera del corrimiento. Esto es un cambio visible y requiere el visto bueno del usuario.
   - Tests:
     - (a) GTest en `src\tests` que cargue el `neven-languages.json` del repo y compruebe que la entrada R tiene `named_arguments_ == true`.
     - (b) GTest sobre `RJ_FunctionCall` con un motor mock con `named_arguments: true` (siguiendo `tests\integration_tests.cc:33`). Llamarlo con `(arr, arr, missing, 1)` y comprobar que la `CompositeFunctionCall` enviada tiene nombres `SetDatosX, SetDatosY, K, TipoOutput` y el tercer argumento `missing`.
     - (c) Regresión en R con `_repro\knn.R` y `_repro\mrl.R` (forma nombrada).
   - Verificación final: recalcular `ensayo-huecos.xlsx` y un libro de CAP03.
2. **Alternativa más robusta, para la Fase 2.** En `RCallSEXP`, en lugar de eliminar los `kMissing`, pasar `R_MissingArg` en su posición. Así el hueco toma el defecto aunque falten los nombres. Requiere recompilar ControlR. Si se hace, conviene mantenerlo junto con el punto 1.
3. **Julia y Python (Fase 2, contrato único).** Hoy la semántica es "hueco = nothing/None". Para cumplir "hueco = defecto" hay dos caminos:
   - Python: que ControlPython construya kwargs con los nombres, usando `PyObject_Call` con un dict, igual que en R.
   - Julia: los posicionales no se pueden saltar, así que el contrato debe exigir que las funciones traten `nothing` como defecto (por ejemplo, un helper `_def(x, d) = x === nothing ? d : x`). La otra opción es que ControlJulia rellene el valor por defecto a partir de los metadatos de la función.
4. **Mensajes de error (enlaza con D5, `#NEVEN!`).** En `RCall`, sustituir `"parse error"` por `R_curErrorBuf()`, como ya hace `RExec`. En Julia, devolver el `showerror` que hoy solo va a stderr. En Python, adjuntar el texto de la excepción. Sin esto el usuario no puede saber la causa.
5. **Corregir el ensayo antes de repetirlo.**
   - Poner la fórmula control del caso R1 con 5 y confirmarla con Ctrl+Mayús+Enter.
   - En R2, usar 12 en lugar de `E11` y una matriz de 2 columnas, para ver los valores y no solo los nombres de fila.
   - Recalcular las expectativas de `D7`/`E7`, que no coinciden con R.
   - Usar datos KNN donde K cambie la accuracy.

## 6. Límites

- No se reprodujo contra un ControlR vivo. El ControlR de Studio (`\\.\pipe\neven_r`) no existe en esta sesión: solo están los pipes `RJ2XCL2-PIPE-*-198756` del Excel abierto, que el brief prohíbe tocar. La reproducción se hizo con Rscript 4.6.1 sobre las funciones de producción, imitando `RCallSEXP`.
- Que BERT tuviera `named_arguments: true` está verificado en su repositorio público. Que la versión anterior de NEVEN que calculó los valores en caché de los libros lo tuviera es una inferencia a partir de esos valores.
- No se reprodujo en Excel la afirmación de que "cambiar K no cambia la cabecera". El código no la explica, y la sección 2.1 deja una verificación para el usuario.
