# Informe: alias viejos ocultos del Asistente de funciones (macro type 0)

Rama `alias-ocultos` (base `6be8ad6`, cabeza `3639869`; el último commit solo añade `.agents`, el código es el de `f116bb1`), worktree `F:\ANTIGRAVITY\2026\NEVEN\.worktrees\alias-ocultos`. Este informe parte de `categorias-alias\informe.md` (secciones 3, 4, 5.3 y 5.4) y de `nombres-depuracion\informe.md`. No se desplegó nada: `C:\NEVEN` no se tocó, Excel y Studio siguen como estaban, no se abrió ningún libro y no se escribió en CHAT.md.

## 1. Resumen

- El XLL registra con `pxMacroType = 0` los nombres viejos (alias) de los tres motores. Microsoft documenta que con tipo 0 la función no figura en el Asistente de funciones y se puede llamar desde una celda ([xlfRegister Form 1](https://learn.microsoft.com/en-us/office/client-developer/excel/xlfregister-form-1)). La decisión vive en una sola lista, `IsLegacyAlias(prefijo, nombre)` de `src\Core\include\excel_visibility.h`, y `ExcelMacroType` la traduce a 0 o 1 en `RegisterFunctions()`.
- **No está probado en Excel** que el autocompletado de celda oculte esos nombres, ni que una fórmula guardada (`_xll.R.MR_Lineal(...)`) se reenlace a una función registrada con tipo 0, ni que Excel acepte `"0"` como cadena en `pxMacroType`. Eso lo prueba el autor con la sección 5 de este informe. Mientras tanto, la vía 2 (retirar alias y reescribir fórmulas) queda solo como plan B (sección 6).
- `J.Clasificacion` y `J.JML_Clasificacion` dejan de estar bloqueadas por regla: se registran, con tipo 0, y calculan (sección 3).
- `R.UT_Referencias` recibe la categoría `Sistema y utilidades` (sección 4).
- Paquete de despliegue listo en `deploy\`, probado solo con `-DryRun` y con una copia temporal con rutas cambiadas (sección 7).

## 2. Alias ocultos por motor

Fuente: `final\lf\registro_final.json` (`listar_funciones_excel.py`) y `final\sim\simulacion_registro.json` (`simular_registro.py` con los motores reales R, Julia y Python). Los dos coinciden.

| Motor | Registradas en Excel | Visibles en el Asistente (macro 1) | Alias ocultos (macro 0) | Antes (base `6be8ad6`) registradas |
|---|---|---|---|---|
| R | 94 | 56 | **38** | 94 |
| Julia | 45 | 29 | **16** | 43 |
| Python | 41 | 31 | **10** | 41 |
| Total | 180 | 116 | **64** | 178 |

En la base el simulador no distinguía alias: contaba R 94, J 43 y P 41 "visibles". Hallazgos del simulador en los tres motores: 0. Errores de carga: 1 en Julia y 1 en Python (en los dos casos son los archivos `.Studio` ocultos, como en la base).

Además, `verificar_alias` (nueva comprobación de `neven_lint.py --enforce`) no da errores: ningún nombre del catálogo final ni destino de un alias está en la lista, y todo alias registrado está en la lista.

### 2.1 R (38)

| Nombre oculto (macro 0) | Nombre visible | Categoría |
|---|---|---|
| `R.AD_ACP.C` | `R.ACP` | Análisis de datos |
| `R.AD_ArbolDeDecision.C` | `R.ArbolDecision` | Aprendizaje automático |
| `R.AD_KMedias.C` | `R.KMedias` | Análisis de datos |
| `R.AD_NonParRolCor` | `R.CorrelacionMovil` | Análisis de datos |
| `R.DavidsonMacKinnon` | `R.PruebaDavidsonMacKinnon` | Regresión |
| `R.DB_Pivote` | `R.Pivote` | Manejo de datos |
| `R.DB_Recodificar` | `R.Recodificar` | Manejo de datos |
| `R.DB_Unicos` | `R.Unicos` | Manejo de datos |
| `R.DB_Union` | `R.Combinar` | Manejo de datos |
| `R.DS_ObtenerDatos` | `R.ObtenerDatos` | Manejo de datos |
| `R.DS_Wooldridge` | `R.Wooldridge` | Manejo de datos |
| `R.FGLS` | `R.RegresionFGLS` | Regresión |
| `R.FX_AleatorioNormal` | `R.AleatorioNormal` | Probabilidad y simulación |
| `R.FX_AleatorioUniforme` | `R.AleatorioUniforme` | Probabilidad y simulación |
| `R.FX_Distancias` | `R.Distancias` | Análisis de datos |
| `R.FX_Muestreo` | `R.Muestreo` | Probabilidad y simulación |
| `R.GR_Graficos.D` | `R.Grafico` | Gráficos y mapas |
| `R.GR_PlotlyView` | `R.Plotly` | Gráficos y mapas |
| `R.GR_QuickPlot` | `R.GraficoRapido` | Gráficos y mapas |
| `R.Heckit` | `R.RegresionHeckit` | Regresión |
| `R.Map` | `R.Mapa` | Gráficos y mapas |
| `R.MM_Cholesky` | `R.Cholesky` | Álgebra lineal |
| `R.MP_MapaISO03` | `R.MapaISO` | Gráficos y mapas |
| `R.MR_2SLS` | `R.Regresion2SLS` | Regresión |
| `R.MR_Binario.C` | `R.RegresionBinaria` | Regresión |
| `R.MR_Lineal` | `R.RegresionLineal` | Regresión |
| `R.MR_PanelData.C` | `R.RegresionPanel` | Regresión |
| `R.MR_Poisson.C` | `R.RegresionPoisson` | Regresión |
| `R.MR_SVM` | `R.SVM` | Aprendizaje automático |
| `R.MR_Tobit.C` | `R.RegresionTobit` | Regresión |
| `R.NeweyWest` | `R.RegresionNeweyWest` | Regresión |
| `R.Pivot` | `R.TablaDinamica` | Manejo de datos |
| `R.RESET` | `R.PruebaRESET` | Regresión |
| `R.ST_Autoregresivos` | `R.ARIMA` | Series de tiempo |
| `R.ST_Filtro` | `R.Suavizado` | Series de tiempo |
| `R.ST_SeriesTemporales` | `R.SeriesTemporales` | Series de tiempo |
| `R.TM_TextMining` | `R.AnalizarTexto` | Minería de texto |
| `R.UT_Computo_Vars` | `R.Dummies` | Manejo de datos |

### 2.2 Julia (16)

| Nombre oculto (macro 0) | Nombre visible | Categoría |
|---|---|---|
| `J.Algebra` | `J.JM_Algebra` | Álgebra lineal |
| `J.Calculo` | `J.JM_Calculo` | Cálculo numérico |
| `J.Clasificacion` | `J.JML_Clasificacion` | Aprendizaje automático |
| `J.Clustering` | `J.KMedias` | Análisis de datos |
| `J.Estadistica` | `J.Descriptiva` | Análisis de datos |
| `J.JC_Transformar` | `J.Transformar` | Manejo de datos |
| `J.JM_Cholesky` | `J.Cholesky` | Álgebra lineal |
| `J.JM_EDO` | `J.EDO` | Ecuaciones diferenciales |
| `J.JML_Clasificacion` | (función propia, sin nombre nuevo) | Aprendizaje automático |
| `J.JML_Clustering` | `J.KMedias` | Análisis de datos |
| `J.JML_Estadistica` | `J.Descriptiva` | Análisis de datos |
| `J.JML_KNN` | `J.KNN` | Aprendizaje automático |
| `J.JML_Regresion` | `J.RegresionLineal` | Regresión |
| `J.JO_Optimizar` | `J.Optimizar` | Optimización |
| `J.Regresion` | `J.RegresionLineal` | Regresión |
| `J.Utilidades` | `J.JC_Utilidades` | Manejo de datos |

### 2.3 Python (10)

| Nombre oculto (macro 0) | Nombre visible | Categoría |
|---|---|---|
| `P.DataSQL` | `P.SQL` | Manejo de datos |
| `P.DecisionTree` | `P.ArbolDecision` | Aprendizaje automático |
| `P.distancia` | `P.Distancias` | Análisis de datos |
| `P.Geodata` | `P.Mapa` | Gráficos y mapas |
| `P.Geodatos` | `P.Mapa` | Gráficos y mapas |
| `P.KMeans` | `P.KMedias` | Análisis de datos |
| `P.LogisticRegression` | `P.RegresionBinaria` | Regresión |
| `P.NeuralNetwork` | `P.RedNeuronal` | Aprendizaje automático |
| `P.PM_Cholesky` | `P.Cholesky` | Álgebra lineal |
| `P.Timeline` | `P.LineaTiempo` | Gráficos y mapas |

Los 3 alias de Python `P.instalar`, `P.paquetes`, `P.verificar` (estado `viejo-no-registrado`) no se registran en Excel y no entran en la lista.

### 2.4 Diferencia 64 contra 61

El informe de nombres (sec. 2) daba 61 nombres viejos (R 37, J 15, P 9). El código da 64. Diferencia nombre por nombre (`alias_vs_nombres_depuracion.txt`, generado por `planB_formulas.ps1`):

- Están en el código y no en aquel informe: `J.JML_Clasificacion`, `J.JC_Transformar`, `P.Geodatos`, `R.MP_MapaISO03` y `R.UT_Computo_Vars`. Aquel informe sí contaba `J.Clasificacion` como nombre viejo, pero no `J.JML_Clasificacion`: la regla `IsHiddenFromExcel` la ocultaba y no se registraba. Ahora se registra con macro type 0 y entra en la lista.
- Estaban en aquel informe y no están hoy: `J.Transformar` (la tabla lo marcaba como viejo de `JC_Transformar`, y el código lo trata al revés: `Transformar` es el nombre nuevo y `JC_Transformar` el viejo) y `R.GR_GraficoInteractivo` (sigue oculta por la regla `IsHiddenFromExcel`, no se registra).
- Neto: +5 −2 = +3, de 61 a 64. No se forzó el 61: se usó lo que sale del código.

## 3. `J.Clasificacion` y `J.JML_Clasificacion`

- En la base eran `oculto` por la regla `IsHiddenFromExcel` (no se registraban) y cualquier fórmula guardada con ellas daba `#¿NOMBRE?`. El escaneo de libros encuentra 12 fórmulas `J.Clasificacion` en todas las copias, 3 en `C:\NEVEN\examples`.
- Ahora las dos salen de `IsHiddenFromExcel` y entran en `IsLegacyAlias("J", ...)`. Se registran con tipo 0 (fuera del Asistente), en la categoría `Aprendizaje automático`.
- `J.JML_Clasificacion` no es alias de código: es la función real, con el nombre viejo `JML_` y sin nombre nuevo. Está en una lista de "extras documentados" del header. `J.Clasificacion` es alias de ella.
- Se añadió la ayuda por argumento a `JML_Clasificacion` (`SetDatosX`, `SetDatosY`, `K`, `TipoOutput`) en `J4XCL-ML-Aprendizaje.jl`.
- Registrar la función real con tipo 0 significa que no hay en el Asistente ninguna función de clasificación KNN con nombre nuevo para ella. Esto no cambia respecto de la base (tampoco se veía), pero conviene que el autor decida si quiere un nombre nuevo.

## 4. Categoría de `R.UT_Referencias`

`R4XCL-0-UT-Ayuda.R` añade `attr(UT_Referencias, "category") <- "Sistema y utilidades"`. Verificado con `listar_funciones_excel.r_categories` (devuelve `Sistema y utilidades`) y con el test `test_ut_referencias_tiene_categoria` (pasa). Efecto esperado: desaparece la categoría `Exported R Functions` del desplegable. No pude confirmarlo en el simulador, porque `R.UT_Referencias` no figura en `registro_final.json` ni en la simulación (ni en la base); la comprobación es estática sobre el código. Con el XLL real se verá en el paso 8 de la prueba de la sección 5.

Además, `NEVEN.ListFunctions` de Julia ya no lista la macro `@neven_alias` (era el `ERR register function 1152: 32 (name: J.@neven_alias)` del log). Test `test_listfunctions_jl.jl`: 19 + 9 comprobaciones, rc 0.

## 5. Prueba manual en Excel (la hace el autor)

Para qué: decidir si basta la vía 1 (tipo 0) o hay que pasar al plan B. Hacer **después** de desplegar (con Excel y los motores de Studio cerrados, `Deploy-NEVEN.ps1 -Aprobado`) y con un libro guardado **antes** del despliegue.

Preparación (antes de desplegar, con el XLL actual):
1. En un libro nuevo, en celdas distintas, escribir `=R.MR_Lineal(` con datos (cualquier ejemplo de `C:\NEVEN\examples`), `=J.JML_Regresion(` con datos válidos y `=P.LogisticRegression(` con datos válidos. Comprobar que calculan. Guardar el libro como `prueba_alias.xlsx`.
2. Anotar cuántas funciones muestra Excel en el Asistente (Insertar función, categoría `Todo`) escribiendo en la búsqueda `R.` (línea base). Cerrar Excel.

Despliegue: `Deploy-NEVEN.ps1 -DryRun` y, con la aprobación del autor, `Deploy-NEVEN.ps1 -Aprobado`.

Prueba (anotar el resultado de cada paso):
1. Abrir Excel y `prueba_alias.xlsx`. Las tres celdas deben calcular igual que antes, sin `#¿NOMBRE?`. **Anotar:** ¿alguna da `#¿NOMBRE?`? (Esto responde si una fórmula guardada se reenlaza a una función de tipo 0. Si da `#¿NOMBRE?`, ir al plan B.)
2. Fórmulas > Insertar función, categoría `Todo`. Buscar `MR_Lineal`, `JML_Regresion`, `Regresion`, `LogisticRegression`, `ST_`. No deben aparecer los nombres viejos. Sí deben aparecer `R.RegresionLineal`, `J.RegresionLineal`, `P.RegresionBinaria` y `R.SeriesTemporales`. **Anotar:** si algún nombre viejo aparece.
3. En una celda vacía escribir `=R.MR_` y mirar la lista de autocompletado. **Anotar:** ¿aparece `R.MR_Lineal`? Repetir con `=R.ST_`, `=J.JML_` y `=P.Logistic`. Este es el dato que la documentación de Microsoft no da.
4. Escribir a mano `=R.MR_Lineal(` con datos: debe aceptarla y calcular. **Anotar** el resultado.
5. Escribir `=J.Clasificacion(` y `=J.JML_Clasificacion(` con un rango de datos `X`, un rango `Y` y `K`=3: deben calcular (antes daban `#¿NOMBRE?`). **Anotar** el resultado, y si aparecen en el Asistente (no deberían).
6. Escribir `=R.instalar()` y `=R.Instalar()` (la primera depende de que Excel resuelva el nombre sin distinguir mayúsculas; nunca se probó con un libro guardado).
7. Abrir `C:\NEVEN\neven.log` (solo lectura) y buscar `macro type 0`. La línea `Registered function ... macro type 0` es de nivel DEBUG: si el log del autor no registra DEBUG, no aparecerá, y eso no indica fallo. Comprobar que no hay `ERR register` nuevos y que `J.@neven_alias` ya no aparece. Contar las líneas `Registered function`: se esperan R 94, J 45, P 41 (180 en total; el log de antes del cambio tenía 181 con `J.@neven_alias` y otros).
8. En el desplegable de categorías del Asistente, comprobar que ya no existe `Exported R Functions`.

Criterio de decisión:
- Pasos 1 y 4 correctos y paso 2 limpio: la vía 1 sirve para fórmulas y Asistente. Si el paso 3 sigue mostrando los nombres viejos, es una limitación de Excel con tipo 0 que el autor decide aceptar o resolver con el plan B.
- Paso 1 con `#¿NOMBRE?` o paso 2 mostrando los nombres viejos: pasar al plan B, o hacer `Deploy-NEVEN.ps1 -Rollback -Aprobado`.
- Si Excel no aceptó `"0"` como cadena (el registro de esas funciones falla y aparece `ERR register`), el cambio a número (`xltypeNum`) queda para otra iteración: no se hizo sin poder probarlo.

## 6. Plan B (vía 2): retirar alias y reescribir fórmulas

No está aplicado ni ejecutado. Solo se generó la lista de fórmulas afectadas, **sin abrir ni tocar libros**.

Cuándo pasar a él: cualquiera de los criterios de la sección 5.

Qué implica: dejar de registrar los 64 nombres viejos (no hay `xlfRegister` para ellos) y reescribir las fórmulas guardadas con el nombre nuevo. Un libro no reescrito dará `#¿NOMBRE?`. Hay que reescribir con Excel (o con un script sobre copias de los libros), y el autor debe validar los resultados. Es el cambio de comportamiento más grande: los libros de terceros dejan de funcionar.

Lista de fórmulas: `planB_formulas.tsv` (columnas libro, hoja, celda, fórmula, nombre oculto, nombre nuevo sugerido). Se genera con `planB_formulas.ps1` (solo lectura) desde `nombres-depuracion\deploy\scan_libros.tsv` (433 filas de un escaneo anterior, no se escaneó de nuevo) y `registro_final.json`. Resultado:

- 412 fórmulas afectadas en 93 libros (todas las copias de los ejemplos); R 280, J 129, P 3.
- `C:\NEVEN\examples`: 100 fórmulas en 21 libros (R 68, J 32). `R.MR_Lineal` 47, que coincide con `categorias-alias\informe.md` sec. 4; el total por nombre también coincide (`J.Estadistica` 9, `J.Calculo` 8, `J.Utilidades` 6, `J.Clustering` 6, `J.Clasificacion` 3, `R.ST_Autoregresivos` 3, `R.MR_Binario.C` 3, `R.ST_SeriesTemporales` 2 y 1 cada una de las demás).
- En todas las copias: `R.MR_Lineal` 189 (el informe de nombres decía 190; ese conteo era por fórmula y el mío cuenta una fila por nombre y fórmula, así que una diferencia de 1 queda sin explicar), `J.Estadistica` 36, `J.Calculo` 32, `J.Utilidades` 24, `J.Clustering` 24, `R.ST_Autoregresivos` 12, `R.MR_Binario.C` 12, `J.Clasificacion` 12.
- El escaneo solo cubre carpetas de ejemplos. No cubre libros del autor fuera de ellas ni de terceros.
- Caso especial: `J.Clasificacion` pasaría a `J.JML_Clasificacion`, que a su vez es un nombre viejo sin nombre nuevo. Con el plan B habría que decidir un nombre visible para esa función antes de reescribir.

## 7. Verificación

Contra la base `6be8ad6` (salidas en `base\` y `final\`):

| Prueba | Base | Final |
|---|---|---|
| `ctest -C Release` | 494/494 | 498/498 (`ExcelVisibility` 15/15) |
| `pytest src\tests` | 740 passed, 3 failed (`test_audiobook_server_prod01`), 1 skipped | 754 passed, 1 skipped |
| testthat (`run_studio_tests.R`) | 151 | 151, todos pasan |
| Julia (`test_listfunctions_jl`, `duplicados_julia`, `nombres_julia`, `jm_cholesky`, `visor_jl`, `algebra_lineal`, `acp_paridad`) | rc 0 | rc 0; `listfunctions_jl` 19+9 (base 17+9) |
| `neven_lint.py --enforce` | OK | OK, sin violaciones nuevas |

Los 3 fallos de la base eran de `test_audiobook_server_prod01`, ajenos a esta rama; pasaron en la ejecución final, y no puedo afirmar por qué (no dependen de lo cambiado).

XLL (`dumpbin` solo lectura contra `C:\NEVEN\NEVEN64.xll`): `DllCharacteristics` `4160` en ambos; exports 2111 = 2111 (diff vacío); dependencias 11 = 11 (diff vacío). SHA-256 del XLL nuevo `78E9A72211A24266267CD7B00789DE038DE15A4C573E6C1702CD7F521CF98855` (`F:\aliasbuild\Dist\NEVEN64.xll` = `final\NEVEN64.xll`). El XLL desplegado hoy tiene SHA-256 que empieza por `653580455FB3`.

## 8. Paquete de despliegue

Carpeta `deploy\`: `Deploy-NEVEN.ps1`, `New-Manifest.ps1`, `manifest.json`, `files\`. Parte de `nombres-depuracion\deploy` y está en ASCII (sin tildes) por la codificación de Windows PowerShell 5.

Archivos que cambia la rama (`git diff 6be8ad6...HEAD`): 21. Se despliegan 8 de ellos, más el `NEVEN64.xll` compilado (9 destinos en total); los otros 13 no se despliegan (header y `.cc` se compilan en el XLL; `src\scripts`, `src\docs` y `src\tests` no van a producción). `New-Manifest.ps1` se detiene si aparece un archivo cambiado sin destino ni exclusión explícita.

| Destino en `C:\NEVEN` | Hash previo (desplegado hoy) | Hash nuevo |
|---|---|---|
| `NEVEN64.xll` | 653580455FB3 | 78E9A72211A2 |
| `functions\functions.jl` | 01DD1D48F007 | C06C682A85BE |
| `functions\J4XCL-ML-Aprendizaje.jl` | AD528D8FEB2F | 234F08CE916B |
| `functions\R4XCL-0-UT-Ayuda.R` | 9B52CF5D9694 | 4EDFE561BB01 |
| `skills\neven-crear-funcion\scripts\vendor\excel_visibility.h` | 6C9FC05FAD22 | 6E4F6565C6BF |
| `...\vendor\listar_funciones_excel.py` | 36402FDEB1E9 | B306BF8AAC50 |
| `...\vendor\neven_lint.py` | DA751CED6B42 | A7F61DD2AFEF |
| `...\vendor\simular_registro.py` | 531AC5F0B3D8 | CC984831276F |
| `...\vendor\LEEME.md` | 6B5B27F78B91 | F59B4C77C618 |

(Hashes SHA-256 completos en `manifest.json`; el previo se leyó de `C:\NEVEN` al generar el manifiesto. El despliegue real vuelve a comprobarlo y se niega si el destino cambió.)

Comportamiento del script:
- `-DryRun` no escribe nada. `-Aprobado` despliega. `-Rollback` (con `-DryRun` o `-Aprobado`) restaura desde el backup.
- Se niega si `EXCEL.EXE` está en ejecución (en `-DryRun` solo avisa). Nombra `ControlR`, `ControlJulia`, `ControlPython` y el servidor HTTP de Studio si están vivos, y **no los detiene**.
- Backup en `C:\NEVEN_backup_alias_<fecha>` (`C:\NEVEN_backup_alias_20261216-1720` en este manifiesto): copia verificada por hash de cada archivo que se va a sobrescribir. Se niega si la carpeta ya existe.
- El manifiesto lleva el hash previo de cada destino. Si el destino ya no coincide, se niega.
- Copia con `[System.IO.File]::Copy` (los `.R` y `.jl` por `ReadAllText`/`WriteAllText` UTF-8 sin BOM solo si la ida y vuelta es idéntica byte a byte; si no, copia directa) y verifica el hash de destino.
- Destinos permitidos: `NEVEN64.xll`, `functions\` y `skills\neven-crear-funcion\scripts\vendor\`. No toca `neven-config.json` ni `startup.r`.
- Limpia `__pycache__` de `functions`, `startup`, `TaskPane` y del vendor y los scripts del SKILL.
- Rollback: restaura cada archivo desde el backup (con hash) y verifica.

Pruebas del paquete (nada con `-Aprobado` contra `C:\NEVEN`):
1. `-DryRun` real: rc 0; avisó de que Excel (PID 282768) y los motores `ControlR`, `ControlJulia`, `ControlPython` estaban vivos ("en real se negaría"); listó 9 backups y 9 copias con hash previo y nuevo. Antes y después, hash idéntico de `C:\NEVEN\functions`, `C:\NEVEN\skills` y `NEVEN64.xll`; no se creó `C:\NEVEN_backup_alias_*`. Salida en `deploy\_dry_deploy.txt`.
2. `-Rollback -DryRun`: rc 0 (`deploy\_dry_rollback.txt`).
3. Sin interruptores: rc 1, pide `-DryRun` o `-Aprobado`.
4. Copia temporal en `%TEMP%\alias_deploy_test` (destinos, backup y manifiesto con rutas cambiadas; el script copia la comprobación de procesos a otro nombre): despliegue `-Aprobado` rc 0, 0 destinos distintos del manifiesto, `__pycache__` borrado, backup con 9 archivos; segundo despliegue rechazado (backup existente, rc 1); `-Rollback -Aprobado` rc 0 y los 9 destinos vuelven al hash previo.
5. Rechazo por Excel: en otra copia temporal, el proceso `powershell` hizo de `EXCEL`: `-Aprobado` terminó con rc 1 y `ERROR: EXCEL.EXE esta en ejecucion`, sin cambios en el árbol temporal y sin backup.

## 9. Limitaciones

- No verificado en Excel: autocompletado con tipo 0, reenlace de fórmulas guardadas `_xll.` a funciones de tipo 0, y aceptación de `"0"` como cadena en `pxMacroType` (hoy `"1"` como cadena funciona). La documentación de Microsoft solo afirma que el Asistente no lista las funciones de tipo 0.
- La línea de log `Registered function ... macro type N` es DEBUG.
- La lista `IsLegacyAlias` está escrita a mano en el header (por prefijo). Un alias nuevo exige editarla; `neven_lint.py --enforce` falla si un alias registrado queda fuera o si un nombre final entra en ella.
- Los alias de `NevenX.R` (`.neven_aliases`, `aliases.json`) no son funciones registradas en Excel y no cambian.
- El escaneo de libros del plan B cubre solo las carpetas de ejemplos.
- El XLL se compiló en `F:\aliasbuild`; no se probó cargándolo en Excel.
- `R.UT_Referencias`: categoría comprobada por análisis estático, no en el Asistente.