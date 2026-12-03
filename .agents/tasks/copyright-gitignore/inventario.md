# Inventario de material de terceros rastreado (PASO 1, solo lectura)

Fuente: `git ls-files` en el worktree `.worktrees/copyright-gitignore` (master c29b351). 2562 archivos rastreados. No se modificó nada.
Tamaños en bytes (MB = bytes/1 048 576).

## Hallazgos que corrigen el brief

- **Los `checkpoints/` y `page_index/` de `android/ontologia/` NO contienen texto literal de libros.** Son metadatos: ruta local del PDF (`F:\MisBibliotecas\...`), título, número de páginas, lista de índices de página con texto, cobertura y conteo de palabras. Los checkpoints son JSON de unos 200-460 bytes (14 `completed`, 4 `metadata_only`). Van a la sección B.
- **El riesgo de texto literal está en otro sitio:** los `graph.jsonl` de ontología (`definition`, `reference.book/chapter/pages`) contienen paráfrasis o resúmenes de conceptos de libros con cita de libro y páginas. No son copias literales de capítulos, pero derivan de libros. Van a la sección B.
- **`.gitignore` ya tiene** `ontologia-fuentes/LIBROS*/` y `*.pdf`, pero no surte efecto porque los archivos ya estaban rastreados. Aviso: `*.pdf` es global y también ocultaría PDFs propios de NEVEN (p. ej. `src/docs/Paper/main.pdf`) si se añaden nuevos. No hay otros PDF/EPUB rastreados aparte de los 11 de la sección A.
- No hay EPUB, DJVU, MOBI, ZIP, CSV de datos ni .dta/.rds rastreados.

---

## Sección A. Claramente protegido (propuesta: sacar del índice)

### A1. PDFs de libros completos: `ontologia-fuentes/` (11 archivos, 99 815 806 B = 95.2 MB)

Confianza alta salvo donde se indica. Todos son libros o manuales comerciales o académicos completos.

| Ruta | Bytes | Motivo | Confianza |
|---|---|---|---|
| `ontologia-fuentes/LIBROS ECONOMETRIA/wooldridge_j-_2002_econometric_analysis_of_cross_section_and_panel_data.pdf` | 3 818 230 | Wooldridge 2002, MIT Press. Copia completa | Alta |
| `ontologia-fuentes/LIBROS ECONOMETRIA/100 Statistical Tests In R by N.D. Lewis.pdf` | 1 249 519 | Libro comercial (Lewis) | Alta |
| `ontologia-fuentes/LIBROS ECONOMETRIA/A-Portable-Workbook-for-Data-Analysis-R-for-the-Social-Sciences-1766019185.pdf` | 5 391 562 | Libro/workbook de tercero | Media-alta (puede tener licencia abierta; no verificado) |
| `ontologia-fuentes/LIBROS ECONOMETRIA/An Introduction to Spatial Data Analysis in R.pdf` | 24 581 438 | Libro Anselin/Bivand/Pebesma | Alta |
| `ontologia-fuentes/LIBROS ECONOMETRIA/Fundamentals of causal inference using R.pdf` | 8 304 435 | Brumback, CRC Press | Alta |
| `ontologia-fuentes/LIBROS ECONOMETRIA/Time-Series-Analysis-with-Applications-in-R-Second-Edition.pdf` | 5 757 941 | Cryer & Chan, Springer | Alta |
| `ontologia-fuentes/LIBROS ECONOMETRIA/AER.pdf` | 532 585 | Documentación/libro de tercero (paquete AER, Kleiber & Zeileis). No se pudo verificar el contenido | Media |
| `ontologia-fuentes/LIBROS ECONOMETRIA/ITER.pdf` | 4 546 191 | Documento de tercero, título no verificado | Media |
| `ontologia-fuentes/LIBROS EXCEL/CFI-Excel-eBook.pdf` | 6 643 135 | eBook de CFI | Alta |
| `ontologia-fuentes/LIBROS EXCEL/Curso-Practico-Paso-a-Paso-de-Cero-a-Avanzado.pdf` | 11 538 254 | Libro comercial en español | Alta |
| `ontologia-fuentes/LIBROS EXCEL/dokumen.pub_microsoft-excel-365-bible-1nbsped-1119835100-9781119835103.pdf` | 27 452 516 | Excel 365 Bible, Wiley (copia de dokumen.pub) | Alta |

### A2. Libros de ejercicios Excel con datos/ejercicios de Wooldridge: `src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/` (6 archivos, 7 582 105 B = 7.2 MB)

Motivo: libros de trabajo por capítulo del texto de Wooldridge (datasets y ejercicios del libro). Confianza media-alta (el contenido es del autor del repo en parte: fórmulas NEVEN, pero incorpora datos y ejercicios del libro). Orquestador los marcó como protegidos.

| Ruta | Bytes |
|---|---|
| `.../WOOLDRIDGE/CAP03.xlsm` | 975 398 |
| `.../WOOLDRIDGE/CAP04.xlsm` | 1 173 440 |
| `.../WOOLDRIDGE/CAP05.xlsm` | 1 000 987 |
| `.../WOOLDRIDGE/CAP06.xlsm` | 1 302 609 |
| `.../WOOLDRIDGE/CAP07.xlsm` | 2 018 233 |
| `.../WOOLDRIDGE/CAP07b.xlsm` | 1 111 438 |

**Total sección A: 17 archivos, 107 397 911 B (102.4 MB).**

---

## Sección B. Dudoso (decide el usuario)

### B1. Libros `CAP08`..`CAP19.xlsm` de Wooldridge (12 archivos, 100 380 B = 98 KB)
`src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/CAP08.xlsm` ... `CAP19.xlsm` (8365 B cada uno, idénticos en tamaño). Son plantillas vacías, probablemente sin datos del libro. Recomendación: dejarlas rastreadas, o sacarlas por coherencia con la carpeta. Confianza de que sean protegidas: baja.

### B2. `src/libreria/EJEMPLOS/Excel/BONILLA/R4XL-Wooldridge.xlsx` (1 archivo, 109 606 B)
Libro propio del autor que sigue ejemplos de Wooldridge. Posiblemente incluye datos de bases del libro. Confianza baja. El resto de `BONILLA/*.xlsx` son propios (no se listan). `NEvEN-GermanCredit.xlsx` (9 713 663 B) contiene el dataset German Credit (UCI, licencia CC BY 4.0): permitido con atribución, no se propone sacarlo.

### B3. Metadatos de libros: `checkpoints/` y `page_index/` (sin texto literal)
Contienen ruta local del PDF, título, conteo de páginas y de palabras. No reproducen contenido. Revelan la ruta `F:\MisBibliotecas\...` y los títulos de los libros que se usaron. Confianza de que sean protegidos: baja.

| Carpeta | Archivos | Bytes |
|---|---|---|
| `android/ontologia/checkpoints/` | 22 | 7 450 |
| `android/ontologia/ontologia/checkpoints/` (duplicado) | 22 | 7 450 |
| `android/ontologia/page_index/` | 11 | 53 429 |
| `android/ontologia/ontologia/page_index/` (duplicado) | 11 | 53 429 |
| **Subtotal** | **66** | **121 758** |

Ejemplos de nombre: `Econometric Analysis of Cross Section and Panel Data (Wooldridge)_econometria_67153ec3d85c.json`, `Microsoft Excel 365 Bible_excel_0ba58249c1e5.json`, `Introduccion a la econometria-Wooldridge_econometria_fa12c986f504.json`.

### B4. Grafos de ontología derivados de libros (paráfrasis con cita de libro y página)
Cada nodo tiene `definition` redactada (no copia literal comprobada) y `reference {book, chapter, pages}`. Más de 3500 referencias a "Introduccion a la econometria-Wooldridge.pdf" y unas 2000 a ISLR en `src/Install/ontology/econometria/graph.jsonl`. Es obra derivada: riesgo bajo-medio. El grafo es parte funcional de NEVEN (lo usa el RAG), por lo que sacarlo rompería funciones.

| Ruta | Bytes |
|---|---|
| `src/Install/ontology/econometria/graph.jsonl` | 4 222 815 |
| `src/Install/data/ontology/econometria/graph.jsonl` | 4 215 733 |
| `docs/ontologia/excel/graph.jsonl` | 3 397 256 |
| `ontologia-fuentes/LIBROS ECONOMETRIA/memory/ontology/` (graph*.jsonl, 5 archivos) | 286 429 |
| `ontologia-fuentes/LIBROS EXCEL/memory/ontology/graph.jsonl` | 105 221 |
| `src/docs/ontologia/econometrics/graph*.jsonl`, `android/ontologia/_archived_econometrics/` y `.../ontologia/_archived_econometrics/` | unos 154 000 cada carpeta |
| **Subtotal aproximado** (sin duplicados de android) | **unos 12.4 MB** |

Nota: los visores `graph_visualization*.html` (322 156 y 185 734 B en LIBROS ECONOMETRIA, 141 384 B en LIBROS EXCEL) derivan del mismo grafo. Misma valoración.

### B5. `src/Install/data/rag_index.duckdb` (1 archivo, 12 857 344 B = 12.3 MB)
Índice RAG binario. Contiene textos "Wooldridge" (117 coincidencias), "Excel 365 Bible", "Hamilton" y otros nombres de libros. No verifiqué si guarda fragmentos de texto de los libros. Si los guarda, sería la fuente más probable de texto literal. Confianza: media. Requiere inspección con DuckDB antes de decidir.

### B6. Scripts y notas dentro de `ontologia-fuentes/LIBROS*/` (propios, 23 archivos aprox.)
`scratch/*.py` (build_mit_*_expansion.py, build_expansion_bible_curso.py, etc.), `.agents/skills/*/SKILL.md`, `CHAT.md` (46 119 B), `memory/ontology/schema.yaml`, `generate_visualization.py`. Son código y notas del autor, pero la regla `ontologia-fuentes/LIBROS*/` del `.gitignore` los cubriría. Los scripts `build_mit_*_expansion.py` (unos 28 KB c/u) pueden incluir texto de apuntes MIT 14.382/14.384/14.387 incrustado en forma de entidades. No verificado. Confianza baja. Subtotal sin grafos ni visores: unos 0.25 MB.

### B7. Otros revisados y descartados (no se proponen)
`src/OfficeTypes/*.tlh|*.tli` (cabeceras generadas de Microsoft Office, 5.5 MB las mayores; son salida de compilador, redistribución típica en proyectos). `android/ontologia/graficos/*.yaml` y `docs/ontologia/graficos` (YAML propios; contienen términos como "stock" que no implican copyright). `.kiro/evals/ontologia-econometria/wooldridge_encoding.yaml` y `src/Install/functions/*Wooldridge*` (código/metadatos propios de NEVEN). Imágenes `android/FONDO.jpg` y capturas: procedencia de FONDO.jpg no verificada, fuera del alcance.

---

## Resumen de tamaños

| Sección | Archivos | Bytes | MB |
|---|---|---|---|
| A. Claramente protegido | 17 | 107 397 911 | 102.4 |
| B1 plantillas CAP08-19 | 12 | 100 380 | 0.10 |
| B2 R4XL-Wooldridge.xlsx | 1 | 109 606 | 0.10 |
| B3 checkpoints/page_index | 66 | 121 758 | 0.12 |
| B4 grafos derivados (aprox.) | unos 20 | unos 12 400 000 | unos 11.8 |
| B5 rag_index.duckdb | 1 | 12 857 344 | 12.3 |
| B6 scripts/notas en LIBROS* | unos 23 | unos 250 000 | unos 0.24 |

## Propuesta para aprobar o ajustar

1. Aprobar la sección A completa (17 archivos, 102.4 MB): `git rm --cached` y reglas `.gitignore` por carpeta (`ontologia-fuentes/LIBROS*/*.pdf` y `src/libreria/EJEMPLOS/Excel/WOOLDRIDGE/CAP0[3-7]*.xlsm`).
2. De la sección B, mi recomendación: sacar B3 (rutas locales y títulos, sin función en runtime; confirmar que Android no los lee), inspeccionar B5 antes de decidir y dejar B1, B2, B4 y B6 rastreados.
3. Sustituir `*.pdf` global del `.gitignore` por reglas acotadas a carpetas de libros, para no ocultar PDFs propios.
4. Confirmar si `AER.pdf`, `ITER.pdf` y `A-Portable-Workbook...pdf` son de tercero con copyright (los incluyo por defecto).
