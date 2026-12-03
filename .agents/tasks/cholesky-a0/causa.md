# Causa: MM_Cholesky "SetDatosX es requerido" desde Excel

## Conclusion
La causa del orquestador es correcta en lo esencial (el sidecar pone la matriz en a1 y la convencion de las funciones de un solo rango es a0), pero la explicacion completa es otra y el arreglo del sidecar por si solo no basta.

## Mecanismo real (verificado en codigo)
1. `src/Core/src/basic_functions.cc` `NevenX_R`: pasa Proceso + A1..A15 a `RJ_Call_Dispatch`. Un argumento omitido en Excel (`,,`) llega como `xltypeMissing`; solo se recortan los Missing del final. `XLOPERToVariable` (`type_conversions.h`) lo serializa como `Variable.missing`.
2. `src/ControlR/src/rinterface_common.cc` `RCallSEXP` (rama sin `flags==1`): construye la lista de argumentos y NOMBRES saltandose todo argumento `kMissing` (lineas con `!= ValueCase::kMissing`). Los argumentos omitidos se descartan y los restantes se compactan en posiciones consecutivas; el `do.call` es posicional.
3. Por eso `=NevenX.R("Cholesky",,A1:C4,1)` llega al dispatcher como `.nevenx_dispatch("Cholesky", a0=<A1:C4>, a1=1)`, no como `a1=<A1:C4>, a2=1`. Con el sidecar anterior a0 se llama `SetDatosY` (el dispatcher lo filtra porque `MM_Cholesky` no tiene ese parametro) y a1 (=1) se asigna a `SetDatosX`: `MM_Cholesky(SetDatosX = 1)` devuelve exactamente `MM_Cholesky: SetDatosX es requerido (header + datos).` Reproducido en R con el dispatcher real y el sidecar anterior.
4. La EXCEPCION documentada del dispatcher ("Excel comprimio las comas vacias") es la misma compresion, pero solo cubre el caso a0 escalar.

## Por que el arreglo propuesto (a0 en el sidecar) no basta
Con la matriz en a0, `=NevenX.R("Cholesky",A1:C4,,1)` sigue llegando como `a0=<A1:C4>, a1=1` (la coma vacia se descarta tambien). El dispatcher asigna a1 a `SetDatosX` (nombre por defecto, el sidecar no declara a1) y pisa la matriz: mismo error. Con a0 solo funciona la llamada sin TipoOutput (`=NevenX.R("Cholesky",A1:C4)`). Verificado en R.

## Arreglo aplicado
- `MT_Cholesky_R.json`: matriz en `a0` (`SetDatosX`), como `AD_ACP.C`; descripcion con la llamada documentada.
- `R4XCL-0-NevenX.R`: segunda excepcion de compresion. Si el sidecar declara a0 y no declara a1, a2 esta vacio y a1 es un escalar numerico, a1 es el TipoOutput. No afecta a funciones que declaran a1 (p. ej. MR_ROC con a0 y a1), ni a las que pasan a2.
- Llamada: `=NevenX.R("Cholesky",A1:C4,,1)` o `=NevenX.R("Cholesky",A1:C4,1)` (equivalentes por la compresion) y `=NevenX.R("Cholesky",A1:C4)` (TipoOutput 1). Efecto lateral beneficioso: `AD_ACP.C` y otras de un solo rango con a0 aceptan TipoOutput en la posicion 3 o 4.

## MR_ROC
`RG_ROC.json` declara a0 (Y) y a1 (score), ambos obligatorios. `=NevenX.R("ROC",Y,P,2)` no tiene huecos, asi que no se comprime. Cubierto por el test del dispatcher (AUC, CurvaROC). Limitacion general (no corregida): un hueco antes de Filtro (a4, posicion 6) desplaza los argumentos siguientes porque la compresion es del XLL/ControlR.

## Julia y Python
`nevenx_dispatch` (`startup.jl` linea 344, `startup.py` linea 258) pasa los argumentos posicionalmente a la funcion (Julia corta en el primer missing/nothing; Python filtra None). `=NevenX.J("JM_Cholesky",A2:C4,1)` -> `JM_Cholesky(Matriz, 1)` y `=NevenX.P("PM_Cholesky",A2:C4,1)` -> `PM_Cholesky(matriz, 1)`: coherente, sin cambios de codigo. Solo se agrego la llamada a las descripciones de los sidecars.

## Pruebas
`tests/test_mr_roc_cholesky.R`: todas las expectativas OK con el arreglo; sin el (dispatcher y sidecar de HEAD) fallan 7. Incluye `.nevenx_dispatch("Cholesky", a0=<df>, a2=1)`, la forma comprimida de Excel (a0=<df>, a1=1/2/4/0) y la reproduccion del fallo con el sidecar anterior. Con la matriz en a1 y a0 NULL el dispatcher funciona (el fallo no esta ahi): el error solo se reproduce con (a0=matriz, a1=1).