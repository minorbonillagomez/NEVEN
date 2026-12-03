# Contrato único de funciones de NEVEN: decisiones del autor

Fecha: 29-11-2026. Autor: Minor Bonilla Gómez. Base: `report.md` de esta carpeta, sección 5.10.

## Forma oficial

`=Motor.Procedimiento(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, [extras...])`, con `Motor` en {`R`, `J`, `P`}.

## Decisiones

| Id | Decisión del autor |
|---|---|
| D1 | El parámetro de centrado y escalado se llama `Escala`. `CentrarDatos` no se usa. |
| D2 | `SetDatosX` va primero y `SetDatosY` segundo. Las funciones actuales con Y primero (`MR_*` y otras) se conservan como compatibles. |
| D3 | Las 7 posiciones estándar son fijas y están reservadas siempre. Solo si es estrictamente necesario, una función agrega parámetros propios en la posición 8, 9 y siguientes, nunca antes ni en lugar de las 7 estándar. |
| D4 | Los rangos de datos van siempre con encabezado en la primera fila. Si una función necesita la matriz pura (p. ej. Cholesky), la propia función descarta internamente la primera fila: el usuario no tiene que recordar ninguna excepción. |
| D5 | Los errores se devuelven en una celda con el formato `#NEVEN! <Motor>.<Procedimiento>: <mensaje>`, para que el usuario sepa en su hoja qué motor y qué función lo produjo. `R4XCL_Error` queda solo como compatibilidad. |
| D6 | Los nombres oficiales son cortos, en español y sin prefijo de familia (`R.Lineal`, `R.ACP`, `R.Cholesky`). Los nombres largos actuales (`MR_Lineal`, `AD_ACP.C`, `MM_Cholesky`) pasan a ser alias y siguen funcionando. |

## Alcance y prioridades

- ROC/AUC y Cholesky quedan congelados (desplegados en producción con su forma actual). Se retoman y se adaptan al contrato después de poner en orden las funciones.
- Orden de trabajo: Fase 0 (medir y fijar la línea base) y Fase 1 (documento único y lint obligatorio para funciones nuevas) antes de tocar C++.
- Regla de compatibilidad: ningún nombre ni libro existente deja de funcionar; los cambios de comportamiento que alteren resultados se miden antes y se activan de forma controlada.

## Decisiones para la Fase 1 (01-12-2026)

| Id | Decisión del autor |
|---|---|
| F1-1 | Sidecars (8) y aliases (28) fantasma: la Fase 1 entrega la lista con lo encontrado para cada uno (p. ej. `MR_FGLS` existe como `RG_FGLS.Studio.R`) y el autor decide caso por caso borrar o implementar. |
| F1-2 | Nombre oficial del ACP: `R.ACP()` (forma `Motor.Procedimiento`, "más corto, mejor"). Las demás implementaciones conservan su nombre largo como alias. Qué implementación queda detrás de `R.ACP` (la de `ML-Avanzado` que hoy responde a `R.ACP`, o `AD_ACP.C`) se decide tras comparar ambas. |
| F1-3 | Una sola ubicación por función en el repositorio: `src/libreria`; se retiran los duplicados de `src/Install/functions`. |
| F1-4 | Las 6 funciones cuya versión del repositorio difiere de producción: comparar primero (diff y qué cambia en el comportamiento) y luego decide el autor cuál queda. |

## Decisiones adicionales (01-12-2026)

| Id | Decisión del autor |
|---|---|
| F1-2 (resuelta) | `R.ACP()` corresponde a `AD_ACP.C`. La función `ACP` de `R4XCL-RG-ML-Avanzado.R` deja de ocupar el nombre corto (se le asigna otro nombre o se retira, según la comparación del Paso B). `AD_ACP.C` sigue funcionando como alias. |
| D7 | Los prefijos de familia (`AD_` = Análisis de Datos, `MR_`, `ST_`, `MM_`, etc.) salen del nombre público y pasan a ser metadato de categoría de la función, como hace Excel con sus categorías (Financieras, Matemáticas, Estadísticas...). La categoría se declara en el metadato de cada función y se usa en el asistente de Excel, el Tab Ayuda y la documentación. Mapeo inicial a definir en `CONTRATO_FUNCIONES.md` (p. ej. AD -> "Análisis de datos", MR -> "Regresión", ST -> "Series de tiempo", MM -> "Matemáticas"). |

| D7 (confirmado) | Mapeo confirmado por el autor: AD -> "Análisis de datos", MR -> "Regresión", ST -> "Series de tiempo". MM ("Matemáticas") es demasiado amplio: se divide por campo de las matemáticas, p. ej. "Álgebra lineal", "Optimización", "Cálculo" y los demás que aparezcan al clasificar las funciones (ecuaciones diferenciales, estadística matemática, numérico, etc.). La categoría de cada función la decide su contenido, no su prefijo actual. |

## Decisiones de la Pausa 1 de la Fase 1 (01-12-2026), sobre `fase1-decisiones.md`

| Id | Decisión del autor |
|---|---|
| B1.a | Se crean las 8 funciones de Excel que envuelven a los `.Studio.R` existentes (Jerarquico, DavidsonMacKinnon, FGLS, Heckit, NeweyWest, RESET, ECM, VAR), con nombre corto, firma del contrato y categoría. Sus sidecars dejan de ser fantasma porque su `function_name_xll` apunta a una función real. |
| B1.b | Antes de borrar cualquiera de los 15 aliases propuestos (y de los otros 13), validar que no estén en uso en ningún sitio: libros de ejemplo del repo y de `C:\NEVEN`, libros del autor (p. ej. `F:\ordenar\*.xlsx`), documentación, TaskPane/Studio/DataLab, código y tests. Solo se borra lo que tenga impacto cero; lo demás se redirige al nombre real. |
| B2 | Se elimina la ACP de `R4XCL-RG-ML-Avanzado.R`; no se crea `R.ACPResumen` (sería incoherente: para eso existe `TipoOutput`). `R.ACP()` = `AD_ACP.C`. Si alguna salida de la ACP de ML no existe en `AD_ACP.C`, se agrega como un nuevo valor de `TipoOutput` en `R.ACP()`, para no perder funcionalidad. Corregir la salida 11 rota de `AD_ACP.C`. |
| B3 | De acuerdo con la recomendación: conservar la versión del repositorio en Binaria, Aleatorios, ACP y 2SLS; probar `UT-InstalaPaqueterias` antes; en `functions.jl` conservar producción para KNN y Regresion. |
| B4 | Se aceptan los nombres cortos y las 14 categorías propuestas. En la colisión `J.KNN` prevalece `JML_KNN` (clasificación); el otro `KNN` de Julia queda como alias o se retira tras validar que no está en uso (misma regla que B1.b). |

## Decisiones del 02-12-2026

| Id | Decisión del autor |
|---|---|
| D8 | Matrices dinámicas: NEVEN asume Excel 365/2021+ con desbordamiento automático; no se usan llaves `{}` ni Ctrl+Mayús+Enter. |
| D9 | Nombres de fila: no se muestran cuando son enteros positivos crecientes (numeración 1..n, también con huecos por filas descartadas). Se conservan los significativos (texto). `AD_KMedias.C` devuelve el número de grupo como columna explícita `R4XCL_Cluster`. Años como nombres de fila en código propio del usuario también se quitarían (aceptado). |
| D10 | Paridad entre motores: `J.ACP` y `P.ACP` adoptan la firma del contrato y el mismo catálogo de `TipoOutput` que `R.ACP` (0..14). ACP es la primera función con paridad total y sirve de modelo. |
| D11 | Gráficos: se elimina el legado de BERT (`BERT.graphics.device`). Todas las salidas gráficas se muestran en el visor de NEVEN (manifiesto + office.js), que permite ver el gráfico actualizarse cuando cambian los valores de la hoja. |

## Decisiones sobre los diseños (02-12-2026)

**graficos-visor** (`.agents\tasks\graficos-visor\diseno.md`):
- Q1: el visor es una pestaña "Visor" dentro del TaskPane. Se embebe `NEVEN.View` en el TaskPane (antes era ventana aparte porque el TaskPane no funcionaba en la misma hoja). Debe manejar todo tipo de gráficos e imágenes que hoy maneja `NEVEN.View`, no solo Plotly.
- Q2: se migran de una vez las 7 funciones que hoy devuelven HTML para `=NEVEN.v(...)`.
- Q3: `TipoOutput 99` de `R.ACP` es el mismo gráfico; solo cambia el destino (visor del TaskPane en lugar de la hoja).
- Q4: se elimina `BERT.graphics.device` (superado).
- Q5: `TipoOutput 3` de `R.ACP` pasa a mapa de calor (mapa de color) de correlaciones.
- Q6 y Q7: aprobadas como se propusieron.

**acp-paridad** (`.agents\tasks\acp-paridad\diseno.md`): Q1-Q6 aprobadas tal cual (7 posiciones en R, J y P; compatibilidad por detección; gráficos 3 y 12 de J/P pendientes del visor; 13 como tabla larga; Categorica con error claro en J/P; NEVEN-SIM fuera de alcance).
