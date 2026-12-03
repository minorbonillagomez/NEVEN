# Lista aprobada para sacar del índice de git

Base: worktree `.worktrees/copyright-gitignore` (master c29b351). Nada se borra del disco: solo `git rm --cached`.

**Total: 97 archivos, 107 620 379 B (102.6 MB).**

| Grupo | Archivos | Bytes |
|---|---|---|
| A. PDFs de libros en `ontologia-fuentes/LIBROS*/` (incluye AER.pdf, ITER.pdf, A-Portable-Workbook) | 11 | 99 815 806 |
| A+B1. Carpeta completa `src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/` (CAP03..CAP19, CAP07b y 2 archivos de bloqueo `~$CAP03.xlsm`, `~$CAP04.xlsm`) | 20 | 7 682 815 |
| B3. Metadatos `checkpoints/` y `page_index/` de `android/ontologia/` y su duplicado `ontologia/ontologia/` | 66 | 121 758 |

Corrección sobre el inventario: la carpeta WOOLDRIDGE tiene 20 archivos rastreados, no 18, por los 2 archivos de bloqueo de Excel.

## Qué se saca del índice (rutas exactas)

Lista completa, una ruta por línea, en `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\copyright-gitignore\sacar-del-indice.txt`. Resumen:

- `ontologia-fuentes/LIBROS ECONOMETRIA/` : `100 Statistical Tests In R by N.D. Lewis.pdf`, `A-Portable-Workbook-for-Data-Analysis-R-for-the-Social-Sciences-1766019185.pdf`, `AER.pdf`, `An Introduction to Spatial Data Analysis in R.pdf`, `Fundamentals of causal inference using R.pdf`, `ITER.pdf`, `Time-Series-Analysis-with-Applications-in-R-Second-Edition.pdf`, `wooldridge_j-_2002_econometric_analysis_of_cross_section_and_panel_data.pdf`
- `ontologia-fuentes/LIBROS EXCEL/` : `CFI-Excel-eBook.pdf`, `Curso-Practico-Paso-a-Paso-de-Cero-a-Avanzado.pdf`, `dokumen.pub_microsoft-excel-365-bible-1nbsped-1119835100-9781119835103.pdf`
- `src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/*` (20 archivos)
- `android/ontologia/checkpoints/*` (22), `android/ontologia/page_index/*` (11), `android/ontologia/ontologia/checkpoints/*` (22), `android/ontologia/ontologia/page_index/*` (11)

## Se mantienen rastreados (decisión del usuario)

- `src/libreria/EJEMPLOS/Excel/BONILLA/R4XL-Wooldridge.xlsx`
- Grafos derivados (`graph*.jsonl`, visores `graph_visualization*.html`)
- Scripts, notas y ontologías propias dentro de `ontologia-fuentes/LIBROS*/` (35 archivos)
- `src/Install/data/rag_index.duckdb` (no se saca en esta tarea; ver hallazgo abajo)

## Patrones propuestos para `.gitignore` (raíz)

Reemplazar estas dos líneas actuales (la regla `ontologia-fuentes/LIBROS*/` y el `*.pdf` global):

```
ontologia-fuentes/LIBROS*/
*.pdf
```

por:

```
# Libros y materiales con derechos de autor (se conservan en disco, fuera del repositorio)
ontologia-fuentes/LIBROS*/**/*.pdf
src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/
android/ontologia/checkpoints/
android/ontologia/page_index/
android/ontologia/ontologia/checkpoints/
android/ontologia/ontologia/page_index/
```

Verificación hecha con `git check-ignore --no-index` y un archivo de exclusión temporal con estos patrones (no se tocó ningún `.gitignore`):
- Los 97 archivos de la lista quedan ignorados.
- Los demás archivos rastreados no coinciden con los patrones nuevos. Los 35 archivos propios de `ontologia-fuentes/LIBROS*/` solo los ignora la regla vieja `.gitignore:34`, que se elimina.
- `git check-ignore -v` confirma: `CFI-Excel-eBook.pdf` (regla vieja, línea 34), `WOOLDRIDGE/CAP03.xlsm` (patrón nuevo 2) y `android/ontologia/ontologia/page_index/x.json` (patrón nuevo 6).

**Aviso sobre `src/docs/Paper/main.pdf`:** el `*.pdf` global no es lo que lo ignora. Lo ignora `src/.gitignore:119` (`docs/Paper/`), que lleva ahí desde antes y lo deja sin rastrear. Hay además reglas `docs/Paper/figures/*.pdf` y `docs/Paper/sections/*.pdf` en ese archivo. Quitar `*.pdf` de la raíz no cambia esto. Si se quiere versionar `main.pdf`, hay que editar `src/.gitignore`. No está en esta aprobación.

El worktree solo tiene 11 PDFs rastreados, todos de la lista, así que quitar `*.pdf` no deja ningún PDF propio sin cubrir.

## Hallazgo B5: `src/Install/data/rag_index.duckdb` (solo lectura, no se saca)

**Sí guarda texto literal de libros.** Abierto con DuckDB 1.5.5 en modo `read_only`. Tiene dos tablas: `documents` (9 filas) y `chunks` (3 690 filas, con columnas `content`, `page`, `page_end` y `embedding` de 384 dimensiones). La columna `content` suma 6 025 239 caracteres.

| Documento | Dominio | Fragmentos | Caracteres | Páginas |
|---|---|---|---|---|
| Wooldridge - Panel Data | econometria | 804 | 1 753 355 | 2 a 741 |
| Excel 365 Bible | excel | 1 048 | 1 715 661 | 3 a 1074 |
| Time Series Analysis in R | econometria | 602 | 1 002 205 | 2 a 501 |
| 100 Statistical Tests in R | estadistica | 331 | 474 775 | 2 a 332 |
| Causal Inference in R | econometria | 255 | 426 236 | 2 a 249 |
| R for Social Sciences | estadistica | 294 | 317 403 | 1 a 284 |
| Spatial Data Analysis in R | econometria | 130 | 164 003 | 1 a 121 |
| CFI Excel eBook | excel | 206 | 150 465 | 1 a 206 |
| Excel Basics Tutorial | excel | 20 | 21 136 | 1 a 20 |

Fragmentos de unos 1 000 a 2 200 caracteres, con número de página. Ejemplos del primer fragmento de cada documento:
- Wooldridge, p. 2: "Econometric Analysis of Cross Section and Panel Data Je¤rey M. Wooldridge The MIT Press Cambridge, Massachusetts London, England"
- 100 Statistical Tests in R, p. 2: "100 STATISTICAL TESTS IN R What to choose, how to easily calculate, with over 300 illustrations and examples N.D Lewis Heather Hills Press Copyright 2013 by N.D Lewis. All rights reserved. ..."
- Excel 365 Bible, p. 3: "Microsoft ® Excel ® 365 Bible"
- CFI Excel eBook, p. 1: "The Corporate Finance Institute Excel 1 corporatefinanceinstitute.com Excel"

Es el texto extraído del PDF, no un resumen. El archivo tiene unos 6 millones de caracteres de libros con copyright (la mayor parte de seis de los nueve documentos). Es el artefacto con más riesgo del repositorio. Queda rastreado y sin tocar según la decisión del usuario. Tampoco está en `ontologia-fuentes/`: va dentro de `src/Install/data/`, por lo que ningún patrón de arriba lo cubre. Recomiendo decidir en una tarea aparte si se saca y se regenera localmente (por ejemplo con `src/Install/scripts/index_books.py`).
