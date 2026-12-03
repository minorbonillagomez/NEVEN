# Retiro de la forma antigua de ACP en Julia y Python

El commit 8d50a28 borra `_acp_legado` en `J4XCL-AD-ACP.jl` y `ad_acp.py`. Un número en la posición 2 ahora devuelve `#NEVEN! J.ACP: la posicion 2 es SetDatosY (rango); use =J.ACP(Datos,,Escala,,,TipoOutput)`, o la misma frase con `P.ACP`. R queda intacto porque `uso.md` termina en `DECISION_R: CONSERVAR`. Los tests de paridad de Julia y Python esperan ahora el error.

Watch for: la documentación `CONTRATO_FUNCIONES.md` línea 155 sigue describiendo `_acp_legado` (confirmed, no bloqueante).

**Verdict**: APPROVED

## High-level view

Las dos rutas antiguas se sustituyen por una llamada a `_err` con el texto de D5. El texto coincide carácter por carácter con el pedido, y el prefijo `J.` o `P.` lo pone `_err`. La rama nueva de `ACP` no cambió. R no se tocó, así que las ramas gráficas (TipoOutput 3, 12, 99) quedan intactas.

<details>
<summary>Issues (1)</summary>

1. **Doc desactualizada** (confirmed) — `src/docs/CONTRATO_FUNCIONES.md:155` menciona `_acp_legado`, que ya no existe. Actualizar la nota en la tarea de migración de libros o en este mismo cambio.

</details>

<details>
<summary>Details</summary>

## Error D5 en la posición 2

El diff solo cambia la rama de entrada. En Julia la condición `SetDatosY isa Real && !(SetDatosY isa Bool)` se conserva, y en Python se conserva `_es_numero(SetDatosY)`. Un `Bool` en Julia sigue pasando a la ruta nueva. El mensaje que devuelve `_err` es una sola línea de menos de 300 caracteres, como exige D5.

## Tests de paridad

Los tests de Julia y Python verifican el mensaje exacto para `(Xn, 2.0, 0.0)` y para `(Xn, 2, 1)`, es decir con valor flotante y entero. También verifican que la forma nueva con `TipoOutput=0` sigue devolviendo la lista de 14 salidas. Las pruebas numéricas de la ruta nueva, que ya existían, no se modificaron.

Not tested: el caso `Bool` en la posición 2, y la forma antigua con 2 argumentos. Ninguno es bloqueante.

El test de R (`test_acp_paridad.R`) no está en el diff y R no cambió. Eso es coherente con CONSERVAR.

## Resultados registrados por el autor

El mensaje del commit registra pytest `test_acp_paridad.py` con 57 passed, `test_acp_paridad.jl` con salida 0, `neven_lint.py --enforce` OK y 8 tests de lint passed. Rscript no está instalado y no hubo cambios en R. ctest no aplica, porque no hay cambios en C++. No volví a ejecutar las suites, según lo pedido.

## Alcance

El diff toca solo 4 archivos: las dos librerías y los dos tests. En el checkout principal hay cambios sin confirmar en `CHAT.md` y archivos sin seguimiento de `a03-descarga`, pero son anteriores a esta rama y no aparecen en el diff. No hay copias a `C:\NEVEN` en el commit.

</details>

<details>
<summary>File map</summary>

- `src/libreria/JULIA/J4XCL-AD-ACP.jl`: borra `_acp_legado`, devuelve el error D5.
- `src/libreria/PYTHON/ad_acp.py`: borra `_acp_legado`, devuelve el error D5.
- `src/tests/test_acp_paridad.jl`: el test de la forma antigua espera el error.
- `src/tests/test_acp_paridad.py`: el test de la forma antigua espera el error.

Diff completo: `git -C F:\ANTIGRAVITY\2026\NEVEN\.worktrees\acp-sin-legado diff master...HEAD`

</details>
