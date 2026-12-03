# Defectos post-despliegue (commit e3447f2): causas y arreglos

Investigación de solo lectura. No se cambió código, ni `C:\NEVEN`, ni CHAT.md. No se llamó a `/api/functions` ni se tocaron servicios.

## Resumen

| # | Defecto | Causa | Arreglo mínimo | Dónde |
|---|---------|-------|----------------|-------|
| 1 | `=R.ACP()` da `#NOMBRE!` | Excel rechaza `xlfRegister` de `R.ACP` y `R.AD_ACP.C` porque la ayuda del argumento `TipoOutput` mide 361 caracteres y el límite es 255. La función existe en R, pero no se registra en Excel. | Acortar esa cadena a ≤255 caracteres, más una regla del lint que lo exija. | `R4XCL-AD-ACP.R:314` (R) y `neven_lint.py` |
| 2 | `TipoOutput=12` muestra 1..8 | `MR_Lineal` TipoOutput 12 devuelve un `data.frame` con nombres de fila de tipo carácter `"1".."8"` (vienen de `resid()`). ControlR los añade como primera columna con cabecera vacía. Los residuos quedan en la 2ª columna, fuera de un rango de 1 columna. | No emitir nombres de fila cuando son exactamente `"1".."n"`. Conservar los significativos. | ControlR, `rinterface_common.cc:650-656` |
| 3 | El ControlR de Studio no tiene `NEVEN` ni `ACP` | No es una regresión del relanzamiento. El ControlR de Studio (`neven_r`) nunca carga `startup.r` ni `functions\`. Esa carga la hace solo el XLL, sobre su propio ControlR. | Ninguno para DataLab. Para `/api/r` hay una opción, descrita abajo. | `language_service.cc:165-190`, `start_studio.py:628-698` |

Orden recomendado: **1 → 2 → 3**. El defecto 1 se corrige con un cambio en un archivo R y reiniciar Excel. El defecto 2 es la decisión de Fase 2 y requiere recompilar ControlR (si se elige C++). El defecto 3 es de documentación o de bajo riesgo.

---

## Defecto 1: `=R.ACP()` → `#NOMBRE!`

### Causa raíz

`neven.log` de la sesión de arranque de hoy (Excel reiniciado a las 09:45:53) registra solo dos fallos de registro entre unas 160 funciones registradas:

```
[2026-12-02 09:45:53] [ERROR] ERR register function 1000: 0 (name: R.ACP, args: 5)
[2026-12-02 09:45:53] [ERROR] ERR register function 1001: 0 (name: R.AD_ACP.C, args: 5)
[2026-12-02 09:45:53] [DEBUG] Registered function 1002: R.AD_ACP.Studio (3 args)
```

Fuente del mensaje: `src/Core/src/excel_api_functions.cc:306`. Se imprime cuando `err != 0` o cuando `xlRegisterID->xltype != xltypeNum` (línea ~299-305). Aquí `err=0`, o sea que Excel aceptó la llamada pero devolvió un error en lugar de un ID. La causa es una cadena de ayuda de argumento demasiado larga.

Mecanismo:
- `RegisterFunctions()` copia la ayuda de cada argumento tal cual a `xlParmPtrs[10+i]` (`excel_api_functions.cc:295`).
- La descripción de la función sí se trunca a 253 caracteres (líneas ~285-290), pero la de los argumentos no.
- Excel exige ≤255 caracteres por cadena de ayuda de argumento en `xlfRegister`. Con más, el registro devuelve un error y la función no existe: `#NOMBRE!`.
- `R4XCL-AD-ACP.R:314` (idéntico byte a byte en repo `src/libreria/R/` y en `C:\NEVEN\functions\`, SHA-256 `19FA4C8C...AB50`) define `TipoOutput = "1:Matriz de Correlaci?n, ... 14:Informe visual en el Viewer"` con **361 caracteres**.
- `AD_ACP.C <- ACP` (línea 318) copia la función con sus atributos, así que falla igual.
- Antes del despliegue, `=R.ACP` era la ACP de ML (3 argumentos, ayudas cortas). El log de 29/11 a 01/12 muestra `Registered function 1000: R.ACP (3 args)`. Por eso no había fallo.
- Las 8 funciones nuevas funcionan porque sus ayudas de argumento son cortas.

### Reproducción sin Excel

Script (`Rscript` 4.6.1, mismo orden alfabético que `FindFirstFileA` en `LanguageService::LoadFunctionFiles`, `language_service.cc:471-490`; archivos `.r/.R` sin distinguir mayúsculas). Carga `startup.r` (definición de `NEVEN$list.functions`) y todos los archivos de `C:\NEVEN\functions`, luego llama a `NEVEN$list.functions()` y mide las descripciones de argumento. Resultado:

```
total funcs: 106   dup: 0
ACP in list: TRUE   AD_ACP.C: TRUE
visible R funcs: 85
arg desc >255:
 "ACP:TipoOutput=361"  "AD_ACP.C:TipoOutput=361"
max nargs: 11
```

Solo esas dos funciones superan 255, que son exactamente las que fallan en el log. Coinciden las dos observaciones independientes.

### Hipótesis descartadas (con evidencia)

| Hipótesis | Resultado |
|-----------|-----------|
| (a) Otro archivo redefine o borra `ACP` | Descartada. Tras cargar los archivos `.r/.R` de `C:\NEVEN\functions`, `ACP` y `AD_ACP.C` están en `ls(globalenv())` y `list.functions()` no tiene duplicados. Solo `R4XCL-AD-ACP.R` define `ACP <-` (búsqueda en `C:\NEVEN\functions` y `startup`). `R4XCL-RG-ML-Avanzado.R` ya no la define. |
| (b) Error al cargar el archivo en la sesión real | Descartada. Carga sin error y el log muestra "File watch: matched ...R4XCL-AD-ACP.R to R". El registro llega a intentarse con 5 argumentos (los correctos). |
| (c) Límite de funciones | Descartada. `MAX_FUNCTIONS 2048` y hay 2048 exportaciones `BFC(1000..3047)` (`basic_functions.cc:2552-4599`, `rj2xcl.def`). Se registran ~160 funciones. R.ACP es el índice 1000, el primero. |
| (d) Colisión de nombre / alias | Descartada. El filtro de `excel_api_functions.cc:230-246` no excluye `ACP`; el log muestra el intento de registro. |
| (e) Caché `functions_catalog.json` | Descartada. El registro usa `engine->function_list_` (`excel_api_functions.cc:229`), no el catálogo. |

Nota lateral (no causa del fallo): el XLL reserva `xlParms[32]` (`excel_api_functions.cc:~195`), así que `10 + argumentos ≤ 32`, o sea máximo 22 argumentos. Además `RJ_FunctionCall` solo admite 16 (`MAX_ARGS 16`, `basic_functions.h`). Hoy el máximo es 11.

### Arreglo mínimo

1. En `src/libreria/R/R4XCL-AD-ACP.R:314`, acortar `TipoOutput` a ≤255 caracteres (por ejemplo `"1:Correlacion, 2:Covarianza, 3:Grafico correlaciones, 4:Cargas y valores propios, 5:Coord. individuos, 6:COS2 individuos, 7:Contrib. individuos, 8:Varianza explicada, 9:COS2 variables, 10:Contrib. variables, 11:Prediccion, 12:Biplot, 13:Tabla completa, 14:Informe visual"`; comprobar con `nchar()` antes de desplegar). Aprovechar para quitar los `?` que ya aparecen en el texto (ya estaban en la fuente; no son del despliegue).
2. Regla del lint: en `src/scripts/neven_lint.py` (cerca de la detección de `description`, línea ~205), error si alguna cadena de ayuda de `attr(f, "description")` supera 255 caracteres. Añadirla al contrato (`CONTRATO_FUNCIONES.md`, sección CF-04) como límite técnico de Excel. Hoy el lint solo comprueba presencia (CF-04).
3. Test: en `src/tests/test_neven_lint_enforce.py`, un caso con una ayuda de 256 caracteres que debe fallar, y otro que recorra `src/libreria/R/*.R` y compruebe que ninguna ayuda supera 255 (hoy solo falla `ACP`).
4. Mejora opcional en C++ (sin urgencia, requiere recompilar el XLL): truncar a 255 la ayuda de cada argumento en `excel_api_functions.cc:295`, igual que ya se hace con la descripción de la función, y registrar `xlRegisterID->xltype` en el log de error (hoy `err=0` confunde).
5. Despliegue: copiar el archivo con `[System.IO.File]::Copy()` a `C:\NEVEN\functions\` y reiniciar **solo Excel**. No hay que parar Studio.

### Comprobación en Excel (para el usuario, tras el despliegue)

- `=NEVEN.R("paste(exists('ACP'),exists('AD_ACP.C'),nchar(attr(ACP,'description')$TipoOutput))")`: antes del arreglo da `TRUE TRUE 361`. Después debe dar `TRUE TRUE` y un número ≤ 255.
- `=R.ACP(<rango con encabezado>)` ya no da `#NOMBRE!`.

---

## Defecto 2: `TipoOutput=12` de `R.MR_Lineal` devuelve 1..8

### Confirmación del diagnóstico

Es el diagnóstico de `argumentos-directos.md` §2.2, pero con una precisión: la causa no es "cualquier nombre de fila", sino nombres de fila **de tipo carácter**.

1. `src/libreria/R/R4XCL-RG-Lineal.R:154-156`: `OutPut <- data.frame("R4XCL_Residuos"= resid(Modelo))`. `resid()` devuelve un vector con nombres `"1".."n"`, y `data.frame()` los toma como `row.names` de tipo carácter.
2. `src/ControlR/src/rinterface_common.cc:650-656` añade los nombres de fila **solo si** `isString(names)`. `getAttrib(R_RowNamesSymbol)` expande los nombres automáticos compactos a enteros, que no pasan el `isString`, así que los automáticos no se emiten. Los que vienen de `resid()` son carácter, sí se emiten.
3. `src/Core/include/type_conversions.h:484-523` (`VariableToXLOPER`): si `rownames_size() == rows`, agrega una columna a la izquierda (`cols++`), con `""` en la cabecera y los nombres de fila debajo (línea 517).
4. Resultado: la tabla es de 2 columnas (id, valor). Un rango de 1 columna (`E12:E41`) muestra solo `"", 1, 2, ..., 8`. El usuario ve los ids y no los residuos. Los residuos están en `F12:F41`.

Reproducción en R (Rscript 4.6.1), con `lm(y ~ x)` sobre un `data.frame` de 8 filas:

```
d <- data.frame(R4XCL_Residuos = resid(m))
.row_names_info(d)                                   # 8  (positivo = no automáticos)
is.character(attr(d,"row.names"))                    # TRUE
identical(rownames(d), as.character(seq_len(nrow(d))))  # TRUE
```

y con `unname(resid(m))`: `.row_names_info(d2)` es `-8`, o sea automáticos, y no se emiten. Con `mtcars` los nombres son significativos (`"Mazda RX4"` ...) y sí deben mostrarse.

### Alcance

- **Funciones afectadas:** cualquier función que devuelva un `data.frame` cuyos nombres de fila sean de tipo carácter. Es sobre todo el patrón `data.frame(X = resid(m))`, `fitted(m)`, `predict(m)` y salidas parecidas de `lm`/`glm`. No se pudo enumerar sin ejecutar todas las funciones con datos. Hay evidencia del patrón: Varios archivos `.Studio.R` (más de 15 líneas en `src/libreria/R`) ya hacen `rownames(x) <- NULL` para evitar justo esto (`R4XCL-RG-Lineal.Studio.R:46`, `R4XCL-AD-ACP.Studio.R:63`, etc.). Las funciones de Excel (no `.Studio`) no lo hacen.
- **Qué cambia de forma:** salidas con nombres `"1".."n"` pasarían de `n × (k+1)` a `n × k`. Las salidas con nombres significativos (nombres de variable, `mtcars`, ids de observación no consecutivos tras un `Filtro`) no cambian.
- **Libros del autor** (se leyeron las fórmulas `_xll.R.*` dentro de los `.xlsx/.xlsm` de repo, `C:\NEVEN\examples` y `F:\ordenar`, excluyendo `.worktrees` y el backup): 362 fórmulas en 114 libros, de ellos 49 fórmulas `MR_Lineal` distintas. Casi todas están en `CAP03..CAP07b.xlsm`, `R4XL-RegresionLineal*.xlsx`, `OLS-IA.xlsx` y `ensayo-huecos*.xlsx`. Los rangos guardados de `MR_Lineal` en los libros de CAP son de 1 columna (`K1:K21`, `J1:J19`, ...), así que esos libros no muestran una columna de ids hoy y el cambio no les afecta. Los que sí se reajustarían son los que usen una salida con ids 1..n y un rango de 2 o más columnas (por ejemplo `ensayo-huecos.xlsx`, `F12:F41`). Esta lista es de fórmulas, no de resultados: hay que abrir cada libro tras el cambio para confirmarlo. El libro `ensayo-huecos-v2.xlsx` del autor ya se ajustó (todas sus fórmulas dieron resultados satisfactorios, según el usuario).
- `.agents\tasks\contrato-unico\ensayo-huecos-v2.xlsx` usa `Filtro` (`Datos!$D$1:$D$13`). Con filtro, `lm` conserva los ids originales de las filas que quedan (por ejemplo `"1","2","4",...`). Esos **sí** son significativos y la regla de abajo los conserva.

### Arreglo propuesto: ¿ControlR (C++) o funciones R?

Se recomienda **C++, en `SEXPToVariable`**, con una regla estrecha. Razones:
- Una sola regla cubre las ~90 funciones y las futuras. Hacerlo en R exige tocar cada función y fácilmente se omite una, repitiendo el defecto.
- Ya hay precedente de convención en el proyecto (`rownames(x) <- NULL` en los `.Studio.R`), lo que indica que la intención es "tabla sin columna de ids".
- Respeta el contrato: `CONTRATO_FUNCIONES.md` D4 define "tabla con fila de encabezado" y no promete una columna de ids.

Regla (en `rinterface_common.cc:650-656`): no llamar a `add_rownames` cuando el vector de nombres sea idéntico a `"1".."n"` (comparación de cadenas, `n = nrow`). Mantener los demás. Implementar el predicado como función pura (`bool IsDefaultRowNames(const std::vector<std::string>&)`) para poder probarla sin R.

Alternativa en R, solo si no se quiere recompilar `ControlR.exe`: helper `R4XCL_INT_SALIDA(df)` en `R4XCL-0-Interno-*.R` que haga `if (identical(rownames(df), as.character(seq_len(nrow(df))))) rownames(df) <- NULL`, aplicado en `MR_Lineal` TipoOutput 12 (y en las funciones que Fase 2 migre al contrato). Es el arreglo mínimo inmediato: una línea (`R4XCL-RG-Lineal.R:156`, `data.frame(R4XCL_Residuos = unname(resid(Modelo)))`), pero deja el defecto latente en las demás funciones.

Test:
- C++ (GTest, `src/tests/`): caso con `{"1","2","3"}` → no se emiten (`rownames_size()==0`); caso `{"a","b","c"}` → se emiten; caso `{"1","2","4"}` → se emiten (ids filtrados). Hoy no hay ninguna prueba de `rownames` en `src/tests` (solo `controlpython_convert_tests.cc` toca conversión).
- R (Rscript), para la alternativa: `MR_Lineal(..., TipoOutput=12)` sobre datos de 8 filas devuelve `data.frame` con `nrow == 8`, `.row_names_info(d) < 0`.
- En Excel: `=R.MR_Lineal(...,12)` en un rango de 1 columna debe mostrar los 8 residuos.

Decisión pendiente del autor: la regla C++ también hace desaparecer la columna de ids en cualquier salida existente que hoy la tenga. Si algún libro la usa, hay que avisar antes de desplegar.

---

## Defecto 3: ControlR de Studio sin `NEVEN`, `ACP` ni `AD_ACP.C`

### Causa

No es consecuencia del `EngineSupervisor`. El ControlR de Studio **nunca** ha cargado `startup.r` ni `functions\`.

Evidencia:
- `startup.r` y las funciones los carga el **XLL**, no ControlR:
  - `LanguageService::Initialize` (`src/Core/src/language_service.cc:165-190`) lee el `startup_resource` de `neven-languages.json` (`startup\startup.r`) y lo envía línea a línea al ControlR **propio del XLL**.
  - `LanguageService::LoadFunctionFiles` y `rj2xcl.cc:479-495` envían cada archivo con `ReadSourceFile` (`read-source-file`, `language_service.cc:450`).
  - ControlR no contiene ninguna referencia a `startup.r` ni lee `functions\` por sí mismo (búsqueda en `src/ControlR`).
- Studio lanza su ControlR con `launch_control` (`src/TaskPane/start_studio.py:628-698`): `ControlR.exe -p neven_r -r <R_HOME>`, con `RJ2XCL_HOME` y `PATH` de R. No pasa ni envía `startup.r`.
- El relanzamiento (`EngineSupervisor.ensure`, `start_studio.py:895-926`) llama a la **misma** `launch_control` con los **mismos** argumentos que el arranque inicial. No hay diferencia entre el primer arranque y el relanzamiento.
- Proceso vivo ahora mismo: `C:\NEVEN\ControlR.exe -p neven_r -r C:\PROGRA~1\R\R-46~1.1`, iniciado a las 09:56:24, después de que el XLL arrancara a las 09:45 y matara los motores (Zombie cleanup). Es el relanzamiento. Su línea de comando es la esperada y no contiene nada más.
- El XLL usa pipe propio (`RJ2XCL2-PIPE-R-<pid>`, `language_service.cc:~125-135`) y no `neven_r`. Son dos procesos R distintos. Por eso `exists('NEVEN')` da error en el de Studio y `ACP` no existe: no se le envió nada.
- La Ontología P2 INV-SB-09 y el commit `c29b351` describen el relanzamiento como "motor propio de Studio", sin mencionar carga de funciones.

### Impacto en DataLab

Ninguno. `datalab_handler.py` hace `source()` por su cuenta en cada ejecución (`_build_r_script`, líneas ~765-805):
- `source('.../startup/r_object_to_slots.R', local=FALSE)` si faltan `r_object_to_slots` o `.neven_fmt_metricas`.
- `rm(<id>.Studio)` y `source('<archivo .Studio.R>', local=FALSE)` del archivo de la función.
- La asignación al entorno `NEVEN` está protegida con `exists('NEVEN', ...)`.
- Los archivos `*.Studio.R` y `RG_*.Studio.R` son autosuficientes: no usan `R4XCL_INT_*`, `NEVEN$` ni `Extraer_outputs` (búsqueda en `src/libreria/R/*.Studio.R`: sin coincidencias). Funcionan sin `startup.r`.

Lo que sí no está disponible en `neven_r`: código que llame por `/api/r` a funciones de `functions\` (por ejemplo `ACP(...)`, `NEVEN$list.functions()`, `Extraer_outputs`) o a `R4XCL_INT_*`. No se encontró en `neven_http_server.py` ningún uso de esas funciones por `/api/r`.

### Recomendación

1. Decidir que es diseño y documentarlo: "el ControlR de Studio (`neven_r`) carga solo lo que DataLab hace `source()`; las funciones de `functions\` viven en el ControlR del XLL". Añadirlo a la ontología P2 (INV-SB-09) para evitar el falso diagnóstico.
2. No es necesario cambiar código para que las pruebas del contrato funcionen. Las pruebas de funciones deben hacerse por `=NEVEN.R(...)` en Excel o con `Rscript` (como en el defecto 1), no por `/api/r`.
3. Solo si en el futuro `/api/r` debe ver las funciones: añadir en `EngineSupervisor._connect`, tras `client.connect()` y antes de registrar en `_factory`, un `source()` de `startup.r` y `functions\*.R`. Se desaconseja ahora: duplicaría la carga que ya hace el XLL, el `startup.r` pre-carga paquetes (puede tardar más que `CONNECT_TIMEOUT` de 60 s) y el sandbox del XLL no se aplica en ese camino. Test sugerido en `src/tests/test_studio_engine_relaunch.py`.

---

## Conclusiones

- Los tres defectos tienen causa identificada y reproducida. Ninguno viene de un `ACP` redefinido, del orden de carga ni del límite de 2048 funciones.
- El defecto 1 está acotado a una cadena de 361 caracteres y se corrige con un archivo R y el reinicio de Excel. Conviene añadir la regla del lint ahora, porque la Fase 2 va a migrar más funciones con `TipoOutput` largos (el patrón se repetirá).
- El defecto 2 necesita una decisión de contrato antes de la Fase 2: "las tablas no llevan columna de ids 1..n". La regla C++ propuesta conserva los nombres de fila significativos. Falta confirmar con el autor si algún libro depende hoy de esa columna.
- El defecto 3 no es un fallo: es el reparto de responsabilidades entre el XLL y Studio. Basta con documentarlo.
