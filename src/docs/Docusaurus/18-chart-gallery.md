---
id: chart-gallery
title: "Capitulo 18 - Chart Gallery"
sidebar_label: 18. Chart Gallery
sidebar_position: 18
---

# Capitulo 18: Chart Gallery

**Disponible desde:** Agosto 2026

Chart Gallery es una galería interactiva de **362 gráficos profesionales** integrada en NEVEN Studio. Permite explorar el código de cada gráfico, copiarlo, insertarlo en Run Script y ejecutar los gráficos JavaScript directamente en el TaskPane.

---

## 18.1 Qué es Chart Gallery

Chart Gallery integra la biblioteca **anyplot** — una colección curada de 362 gráficos estadísticos y de visualización de datos. Salvo `chromaticity-cie1931-gamut`, que en el origen solo trae Python, cada gráfico está implementado en cuatro lenguajes:

| Lenguaje | Librerías | Gráficos |
|:---|:---|:---|
| **JavaScript** | ECharts, Chart.js, D3.js | 361 |
| **R** | ggplot2 | 361 |
| **Python** | matplotlib, plotly, seaborn y otras | 362 |
| **Julia** | CairoMakie | 361 |

**Total:** 5 440 archivos de implementación en 15 librerías. El instalador entrega el catálogo completo (código, especificaciones y aviso de licencia): 5 803 archivos, 36,60 MiB.

---

## 18.2 Acceso a Chart Gallery

```
NEVEN Studio -> pestaña de datos (Data Studio) -> tarjeta "Gráfico rápido" -> botón "Galería"
```

El botón está junto a «Generar» en la tarjeta del gráfico rápido. No hay entrada en el Ribbon ni atajo de teclado
para abrir la galería.

---

## 18.3 Interfaz de la Galería

### Filtros disponibles

| Filtro | Descripción |
|:---|:---|
| **Búsqueda** | Texto libre para buscar por nombre |
| **Lenguaje** | JavaScript, R, Python, Julia, o Todos |
| **Librería** | ECharts, ggplot2, matplotlib, CairoMakie, etc. |
| **Clasificación** | Estándar o Avanzados |

### Tabs de clasificación

| Tab | Descripción | Cantidad |
|:---|:---|:---|
| **Estándar** | Gráficos con patrón Y~X (barras, líneas, scatter, pie, etc.) | 111 |
| **Avanzados** | Gráficos con estructuras especiales (sankey, candlestick, treemap, etc.) | 251 |

---

## 18.4 Tipos de gráficos

### Gráficos Estándar (Tab "Estándar")

Estos gráficos siguen el patrón clásico Y~X y son compatibles con la función "Usar mis datos":

| Familia | Ejemplos |
|:---|:---|
| **Barras** | bar-basic, bar-grouped, bar-stacked, bar-horizontal |
| **Líneas** | line-basic, line-multi, line-smooth, line-step |
| **Área** | area-basic, area-stacked, area-gradient |
| **Dispersión** | scatter-basic, scatter-bubble, scatter-regression |
| **Pastel** | pie-basic, pie-donut, pie-rose |
| **Histogramas** | histogram-basic, histogram-kde, histogram-cumulative |
| **Box plots** | box-basic, box-grouped, box-violin |
| **Otros** | lollipop, stem, ridgeline, density |

### Gráficos Avanzados (Tab "Avanzados")

Estos gráficos requieren estructuras de datos específicas:

| Familia | Ejemplos | Estructura requerida |
|:---|:---|:---|
| **Financieros** | candlestick, ohlc, kagi | Date + OHLC (5 cols) |
| **Flujo** | sankey, chord, alluvial | Source, Target, Value |
| **Jerárquicos** | treemap, sunburst, icicle | Padre, Hijo, Valor |
| **Redes** | network, force, hive | Nodos + Aristas |
| **Geoespaciales** | choropleth, bubble-map | Región + Valor |
| **Multi-eje** | parallel, radar, ternary | N variables |

---

## 18.5 Código y acciones

Al seleccionar un gráfico de la galería se muestra el código completo en el lenguaje y la librería elegidos. No hay
vista previa de la imagen antes de ejecutar: el gráfico solo se dibuja al pulsar «Ejecutar», y eso solo existe para
JavaScript (ECharts, Chart.js y D3).

Botones de acción:
- **Copiar código:** copia al portapapeles.
- **Insertar en el editor:** lleva el código a la pestaña Run Script, con el lenguaje ya elegido.
- **Ejecutar:** solo para JavaScript (ECharts, Chart.js, D3); se dibuja en el navegador.
- **Usar mis datos:** inyecta datos de Excel (solo gráficos JavaScript estándar).
- **Guardar como:** guarda el gráfico JavaScript en la biblioteca personal.

---

## 18.6 Ejecutar gráficos

### Gráficos JavaScript (ejecución inmediata)

Los gráficos ECharts, Chart.js y D3.js se ejecutan directamente en el navegador:

```
1. Seleccionar gráfico JavaScript
2. Clic "Ejecutar"
3. El gráfico se dibuja en el panel de resultado
4. Interactuar: zoom, hover, tooltips
```

Las librerías se descargan de internet (jsDelivr) la primera vez; no requiere los motores R, Python ni Julia.

### Gráficos R, Python y Julia (desde Run Script)

La galería ya no ejecuta el código de R, Python y Julia. Se puede ver, copiar e insertar en Run Script:

```
1. Seleccionar el gráfico R, Python o Julia
2. Clic "Insertar en el editor"
3. En Run Script, revisar el código y ejecutarlo
```

El código pasa por la verificación de seguridad de NEVEN como cualquier otro script. Los scripts de la galería usan
llamadas como `library()`, `Sys.getenv`, `ENV` o `importlib` que esa verificación bloquea, así que pueden dar el error
«sandbox_bloqueado» al ejecutarlos en Run Script. El motor correspondiente (R, Python o Julia) y sus librerías deben
estar instalados.

---

## 18.7 Usar mis datos

La función "Usar mis datos" permite reemplazar los datos de ejemplo del gráfico con datos reales de Excel.

### Flujo de uso

```
1. En Excel: seleccionar rango de datos (ej: A1:C20)
2. Abrir Chart Gallery
3. Ir a Tab "Estándar"
4. Seleccionar un gráfico compatible (ej: bar-basic)
5. Clic botón "Usar mis datos" (morado)
6. El código se modifica automáticamente con tus datos
7. Clic "Ejecutar"
```

### Cómo funciona la inyección

NEVEN detecta la estructura de tus datos:
- **Columna 1:** Categorías (etiquetas del eje X)
- **Columnas 2+:** Series numéricas (valores del eje Y)

El código original se comenta como referencia y se inyectan los datos de Excel:

```javascript
// ══════════════════════════════════════════════════════════════
// DATOS DE EJEMPLO (comentados)
// ══════════════════════════════════════════════════════════════
// const months = ["Jan", "Feb", "Mar", "Apr"];
// const sales = [150, 230, 180, 290];

// ══════════════════════════════════════════════════════════════
// TUS DATOS (inyectados desde Excel: Sheet1!A1:B5)
// Columnas: Producto, Ventas | Filas: 5
// ══════════════════════════════════════════════════════════════
const months = ["Laptop", "Mouse", "Teclado", "Monitor", "Webcam"];
const sales = [1500, 300, 450, 890, 120];

// (resto del código del gráfico)
```

### Limitaciones

- Solo disponible para gráficos **Estándar** (tab Estándar)
- Los gráficos **Avanzados** requieren estructuras específicas
- El mapeo automático asume primera columna = categorías

---

## 18.8 Guardar gráficos personalizados

Puedes guardar gráficos modificados en tu biblioteca personal:

```
1. Modificar el código del gráfico
2. Clic "Guardar como"
3. Ingresar nombre descriptivo
4. El gráfico se guarda en C:\NEVEN\user-charts\
```

### Estructura de archivos guardados

```
C:\NEVEN\user-charts\
├── index.json          ← Catálogo de gráficos del usuario
├── my-sales-chart.js   ← Código del gráfico
├── monthly-report.js
└── ...
```

Los gráficos guardados aparecen en una sección "Mis Gráficos" al inicio de la galería.

---

## 18.9 Enviar a Slide

Los gráficos ejecutados pueden enviarse directamente a PowerPoint:

```
1. Ejecutar el gráfico
2. Clic botón "Enviar a Slide" (ícono de presentación)
3. Se captura el gráfico como imagen
4. Se inserta en la diapositiva activa de PowerPoint
```

**Requisitos:**
- PowerPoint debe estar abierto
- Solo para gráficos que se ejecutaron en la galería (JavaScript)

---

## 18.10 Familias de gráficos por librería

### ECharts (JavaScript)

| Categoría | Gráficos |
|:---|:---|
| Básicos | bar, line, pie, scatter |
| Estadísticos | boxplot, histogram, heatmap |
| Financieros | candlestick, k-line |
| Geográficos | map, geo |
| Relaciones | graph, sankey, chord |
| Otros | gauge, funnel, radar, tree |

### ggplot2 (R)

| Categoría | Geometrías |
|:---|:---|
| Básicos | geom_bar, geom_line, geom_point |
| Distribuciones | geom_histogram, geom_density, geom_boxplot |
| Estadísticos | geom_smooth, geom_violin, geom_rug |
| Facetas | facet_wrap, facet_grid |
| Temas | theme_minimal, theme_classic, theme_bw |

### matplotlib/seaborn (Python)

| Categoría | Funciones |
|:---|:---|
| Básicos | plt.bar, plt.plot, plt.scatter |
| Distribuciones | plt.hist, sns.kdeplot, sns.boxplot |
| Matrices | sns.heatmap, plt.imshow |
| Categorías | sns.catplot, sns.swarmplot |
| Regresión | sns.regplot, sns.lmplot |

### CairoMakie (Julia)

| Categoría | Funciones |
|:---|:---|
| Básicos | barplot, lines, scatter |
| Distribuciones | hist, density, boxplot |
| Superficies | surface, contour, heatmap |
| 3D | scatter3d, surface3d |
| Animaciones | record, animate |

---

## 18.11 Atajos de teclado

La galería no define atajos de teclado propios.

---

## 18.12 Troubleshooting

**El gráfico JavaScript no se renderiza:**
- Verificar que el código no tenga errores de sintaxis
- Revisar la consola del navegador (F12 → Console)

**El código R/Python/Julia no se ejecuta o da «sandbox_bloqueado»:**
- La galería no lo ejecuta: insértelo en Run Script y ejecútelo allí
- Si el motor responde 403 «sandbox_bloqueado», el código usa una llamada que la verificación de seguridad no permite
- Verificar que el motor esté activo y que las librerías estén instaladas (ragg, ggplot2, matplotlib, etc.)

**"Usar mis datos" no funciona:**
- Solo disponible para gráficos del Tab "Estándar"
- Verificar que haya datos seleccionados en Excel
- La primera columna debe ser texto (categorías)

**El gráfico se ve cortado:**
- Expandir el panel de preview
- Usar el botón de pantalla completa

---

## 18.13 Requisitos de librerías

Para ejecutar gráficos backend, asegúrate de tener instaladas las librerías:

**NEVEN no instala paquetes de R, Python ni Julia.** El instalador no los descarga: al terminar
muestra la lista de los que faltan y el comando que los instala, y cuando una función tropieza con un
paquete ausente la celda devuelve ese mismo comando. Instalarlos es una acción del usuario.

### R
Desde una celda: `=R.Instalar("ggplot2 ragg dplyr scales tidyr tibble")`. Desde una consola de R:
```r
install.packages(c("ggplot2", "ragg", "dplyr", "scales", "tidyr", "tibble"))
```

### Python
Desde una celda: `=P.Instalar("matplotlib plotly seaborn pandas pillow scipy")`. Desde una consola:
```bash
pip install matplotlib plotly seaborn pandas pillow scipy
```

### Julia
`=J.Instalar(...)` existe como acción explícita desde una celda. En Julia la instalación la resuelve
el usuario en su propia instalación, con Excel cerrado:
```julia
using Pkg
Pkg.add(["CairoMakie", "Colors", "ColorSchemes"])
```
`=J.Librerias()` muestra lo que hay instalado.

---

*Documentación actualizada: Agosto 2026*

*Chart Gallery — Agosto 2026*
*Universidad de Costa Rica — Tesis de Maestría*

