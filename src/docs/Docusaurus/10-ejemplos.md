---
id: ejemplos
title: "Capitulo 10 - Ejemplos Completos"
sidebar_label: 10. Ejemplos
sidebar_position: 10
---
# NEVEN v3.0.0 — Guia de Ejemplos para el Usuario

**BukloLAB**

Ejemplos listos para copiar y pegar en celdas de Excel.

------------------------------------------------------------------------

## Verificacion Rapida

```
=NEVEN.r("1+1")        --> 2
=NEVEN.j("sqrt(144)")  --> 12
=NEVEN.about()         --> Informacion del proyecto
=NEVEN.help()          --> Lista completa de funciones
```

------------------------------------------------------------------------

## 1. Julia -- Funciones con Rangos de Excel

Todas las funciones Julia usan `TipoOutput=0` para ver los procedimientos disponibles.

### 1.1 Utilidades y generacion de datos

| Formula | Resultado |
|:---|:---|
| `=J.Utilidades(0,0,0,0)` | Lista de procedimientos |
| `=J.Utilidades(0,0,0,1)` | Fecha y hora actual |
| `=J.Utilidades(1,100,1,2)` | Secuencia de 1 a 100 |
| `=J.Utilidades(A1,B1,C1,2)` | Secuencia de A1 a B1 con paso C1 |
| `=J.Utilidades(50,0,1,3)` | 50 aleatorios Normal(0,1) |
| `=J.Utilidades(A1,B1,C1,3)` | A1 aleatorios Normal(media=B1, sd=C1) |
| `=J.Utilidades(50,0,10,4)` | 50 aleatorios Uniforme(0,10) |

### 1.2 Algebra lineal

Matriz en A1:B2:

| Formula | Resultado |
|:---|:---|
| `=J.Algebra(A1:B2,0,0)` | Lista de 12 procedimientos |
| `=J.Algebra(A1:B2,0,6)` | Determinante |
| `=J.Algebra(A1:B2,0,4)` | Valores propios |
| `=J.Algebra(A1:B2,0,5)` | Vectores propios |
| `=J.Algebra(A1:B2,0,7)` | Rango |
| `=J.Algebra(A1:B2,0,11)` | Traza |
| `=J.Algebra(A1:B2,0,10)` | Pseudoinversa Moore-Penrose |
| `=J.Algebra(A1:B2,0,1)` | Factorizacion LU |
| `=J.Algebra(A1:B2,0,2)` | Factorizacion QR |
| `=J.Algebra(A1:B2,0,3)` | Descomposicion SVD |
| `=J.Algebra(A1:B2,0,9)` | Numero de condicion |
| `=J.Algebra(A1:B2,C1:C2,12)` | Resolver sistema Ax=b |

### 1.3 Calculo numerico

Firma: `=J.Calculo(VectorX, VectorY, Parametro, TipoOutput)`

El tercer argumento **Parametro** cambia de significado segun el procedimiento:

| TipoOutput | Procedimiento | Parametro significa |
|:---|:---|:---|
| 1 | Derivada numerica | No usado (poner 0) |
| 2 | Integral Trapecio | No usado (poner 0) |
| 3 | Integral Simpson | No usado (poner 0) |
| 4 | Raiz por Biseccion | Tolerancia (ej: 0.0001) |
| 5 | Interpolacion Lineal | Punto x donde evaluar |
| 6 | Interpolacion Lagrange | Punto x donde evaluar |
| 7 | Serie de Taylor | Punto x donde evaluar |

**Derivada, Integrales, Interpolacion** -- X en A1:A5, Y en B1:B5 (ejemplo: X=0,1,2,3,4 y Y=0,1,4,9,16 --> Y=X2):

| Formula | Resultado |
|:---|:---|
| `=J.Calculo(A1:A5,B1:B5,0,0)` | Lista de 7 procedimientos |
| `=J.Calculo(A1:A5,B1:B5,0,1)` | Derivada numerica --> {0, 2, 4, 6, 8} (aprox 2X) |
| `=J.Calculo(A1:A5,B1:B5,0,2)` | Integral Trapecio --> 22 |
| `=J.Calculo(A1:A5,B1:B5,0,3)` | Integral Simpson --> 21.33 (aprox 64/3) |
| `=J.Calculo(A1:A5,B1:B5,2.5,5)` | Interpolacion lineal en x=2.5 --> 6.5 |
| `=J.Calculo(A1:A5,B1:B5,2.5,6)` | Interpolacion Lagrange en x=2.5 --> 6.25 (exacto) |

**Biseccion** -- encontrar raiz de f(x) en un intervalo:

Datos: A1=0, A2=2 (intervalo), B1=-1, B2=3 (valores f(0)=-1, f(2)=3):
| Formula | Resultado |
|:---|:---|
| `=J.Calculo(A1:A2,B1:B2,0.0001,4)` | Raiz por biseccion --> 0.5 (donde f cruza cero) |

**Serie de Taylor** -- evaluar polinomio con coeficientes:

Datos: A1=0 (centro), B1=1, B2=0, B3=0.5 (coefs de 1 + 0x + 0.5x2 = cos(x) aprox):
| Formula | Resultado |
|:---|:---|
| `=J.Calculo(A1:A1,B1:B3,1.0,7)` | Taylor en x=1.0 --> 1.5 (1 + 0 + 0.5) |

### 1.4 Ecuaciones diferenciales

Firma: `=J.EDO(VectorX, VectorY, Parametro, TipoOutput)`

- **VectorX**: intervalo de tiempo [t0, tf]
- **VectorY**: condiciones iniciales
- **Parametro**: paso de integracion h -- controla la precision del metodo numerico. Valores mas pequenos (0.001) dan mayor precision pero mas filas de resultado. Valor tipico: 0.01

Datos en la hoja:

| Celda | Valor | Significado |
|:---|:---|:---|
| A1 | 0 | Tiempo inicial (t0) |
| A2 | 5 | Tiempo final (tf) |
| B1 | 1 | Condicion inicial y(0)=1 |
| B2 | 0 | Condicion inicial y'(0)=0 (para EDOs de 2do orden) |

| Formula | Resultado |
|:---|:---|
| `=J.EDO(A1:A2,B1:B2,0.01,0)` | Lista de 4 procedimientos |
| `=J.EDO(A1:A2,B1:B2,0.01,1)` | Euler explicito dy/dt=-y --> tabla [t, y] (y decae de 1 a ~0.007) |
| `=J.EDO(A1:A2,B1:B2,0.01,2)` | Runge-Kutta 4 dy/dt=-y --> tabla [t, y] (mas preciso que Euler) |
| `=J.EDO(A1:A2,B1:B2,0.01,3)` | Sistema EDOs RK4 (oscilador) --> tabla [t, y1, y2] |
| `=J.EDO(A1:A2,B1:B2,0.01,4)` | EDO 2do orden RK4 y''+y=0 --> tabla [t, y, y'] |

### 1.5 Estadistica descriptiva

Firma: `=J.Estadistica(SetDatosX, SetDatosY, TipoOutput)`

Datos de ejemplo en A1:C10 (3 columnas, 10 registros):

| | A (Edad) | B (Peso) | C (Altura) |
|---|---|---|---|
| 1 | 25 | 70 | 170 |
| 2 | 30 | 85 | 175 |
| 3 | 22 | 60 | 165 |
| 4 | 35 | 90 | 180 |
| 5 | 28 | 75 | 172 |
| 6 | 40 | 95 | 178 |
| 7 | 23 | 65 | 168 |
| 8 | 33 | 80 | 176 |
| 9 | 27 | 72 | 171 |
| 10 | 31 | 88 | 177 |

| Formula | Resultado |
|:---|:---|
| `=J.Estadistica(A1:C10,0,0)` | Lista de 8 procedimientos |
| `=J.Estadistica(A1:C10,0,1)` | Descriptiva --> N, Media, Std, Min, Q1, Mediana, Q3, Max por columna |
| `=J.Estadistica(A1:C10,0,2)` | Matriz de correlacion 3x3 (Edad-Peso ~0.95) |
| `=J.Estadistica(A1:C10,0,3)` | Matriz de covarianza 3x3 |
| `=J.Estadistica(A1:A10,B1:B10,4)` | Test t de Student entre Edad y Peso |
| `=J.Estadistica(A1:C10,0,5)` | Normalizacion MinMax (valores entre 0 y 1) |
| `=J.Estadistica(A1:C10,0,6)` | Estandarizacion Z-Score (media=0, std=1) |
| `=J.Estadistica(A1:A10,0,7)` | Percentiles de Edad (1,5,10,25,50,75,90,95,99) |
| `=J.Estadistica(A1:C10,0,8)` | Deteccion de outliers IQR --> Q1, Q3, IQR, #outliers por columna |

### 1.6 Clasificacion KNN

Firma: `=J.Clasificacion(SetDatosX, SetDatosY, K, TipoOutput)`

> **Nota:** La funcion `J.KNN` no existe. El nombre correcto es `J.Clasificacion`, que engloba KNN y regresion.

Usar el dataset Iris. Columnas A:D = medidas, E = especie (1, 2, 3):

| | A (SepalL) | B (SepalW) | C (PetalL) | D (PetalW) | E (Especie) |
|---|---|---|---|---|---|
| 1 | 5.1 | 3.5 | 1.4 | 0.2 | 1 |
| 2 | 4.9 | 3.0 | 1.4 | 0.2 | 1 |
| 3 | 7.0 | 3.2 | 4.7 | 1.4 | 2 |
| 4 | 6.4 | 3.2 | 4.5 | 1.5 | 2 |
| 5 | 6.3 | 3.3 | 6.0 | 2.5 | 3 |
| 6 | 5.8 | 2.7 | 5.1 | 1.9 | 3 |
| 7 | 5.0 | 3.4 | 1.5 | 0.2 | 1 |
| 8 | 6.7 | 3.1 | 4.4 | 1.4 | 2 |
| 9 | 6.3 | 2.5 | 5.0 | 1.9 | 3 |
| 10 | 5.4 | 3.9 | 1.7 | 0.4 | 1 |

X = A1:D10, Y = E1:E10:

| Formula | Resultado |
|:---|:---|
| `=J.Clasificacion(A1:D10,E1:E10,3,0)` | Lista de 8 procedimientos |
| `=J.Clasificacion(A1:D10,E1:E10,3,1)` | KNN in-sample (K=3) --> accuracy y tabla obs/real/predicho |
| `=J.Clasificacion(A1:D10,E1:E10,3,3)` | Regresion lineal --> R², R² ajustado, coeficientes |
| `=J.Clasificacion(A1:D10,E1:E10,3,4)` | Valores ajustados (prediccion) |
| `=J.Clasificacion(A1:D10,E1:E10,3,5)` | Coeficientes + R² (forma numerica) |
| `=J.Clasificacion(A1:D10,E1:E10,3,6)` | Residuos |

**Nota:** K=3 es el valor tipico para KNN. El tercer argumento solo aplica a TipoOutput=1.

### 1.7 Regresion lineal

Firma: `=J.Clasificacion(SetDatosX, SetDatosY, K, TipoOutput)`

> **Nota:** La funcion `J.Regresion` no existe. La regresion lineal esta dentro de `J.Clasificacion` (TipoOutput 3-6).

Usar los mismos datos Iris: X = A1:D10 (medidas), Y = E1:E10 (especie):

| Formula | Resultado |
|:---|:---|
| `=J.Clasificacion(A1:D10,E1:E10,0,0)` | Lista de 8 procedimientos |
| `=J.Clasificacion(A1:D10,E1:E10,0,3)` | Regresion lineal completa: R², R² ajustado, error estandar, coeficientes |
| `=J.Clasificacion(A1:D10,E1:E10,0,4)` | Valores ajustados (y estimado) |
| `=J.Clasificacion(A1:D10,E1:E10,0,5)` | Coeficientes + R² en formato numerico |
| `=J.Clasificacion(A1:D10,E1:E10,0,6)` | Residuos (e = y - y_estimado) |

### 1.8 Clustering K-Medias

Firma: `=J.Clustering(SetDatosX, K, Semilla, TipoOutput)`

Usar las 4 columnas numericas de Iris (sin la columna de especie):

X = A1:D10:

| Formula | Resultado |
|:---|:---|
| `=J.Clustering(A1:D10,3,12345,0)` | Lista de 6 procedimientos |
| `=J.Clustering(A1:D10,3,12345,1)` | Asignacion de clusters (K=3) --> vector con cluster de cada fila |
| `=J.Clustering(A1:D10,3,12345,2)` | Centros de clusters --> matriz 3x4 |
| `=J.Clustering(A1:D10,3,12345,3)` | Asignacion de clusters (igual que 1) |
| `=J.Clustering(A1:D10,3,12345,4)` | WCSS (Within-Cluster Sum of Squares) |
| `=J.Clustering(A1:D10,6,12345,5)` | Metodo del codo (K=1..6) --> vector de WCSS |
| `=J.Clustering(A1:D10,3,12345,6)` | Descriptivas por cluster (media y std) |

**Nota sobre parametros:**
- **K**: numero de clusters deseados
- **Semilla**: semilla aleatoria para reproducibilidad
- Con datos Iris completos (150 registros), K=3 deberia separar las 3 especies

### 1.9 Optimizacion

Firma: `=J.Optimizar(Matriz, Vector, Parametro, MaxIter, TipoOutput)`

- **Matriz**: matriz A del problema (o intervalo para seccion aurea)
- **Vector**: vector b (costos, restricciones)
- **Parametro**: tasa de aprendizaje o tolerancia
- **MaxIter**: maximo de iteraciones

**Problema cuadratico** -- minimizar 0.5x'Ax - b'x:

Matriz A en A1:B2 (simetrica definida positiva), vector b en C1:C2:

| | A | B | C |
|---|---|---|---|
| 1 | 4 | 1 | 1 |
| 2 | 1 | 3 | 2 |

Solucion exacta: x = [0.0909, 0.6364]

| Formula | Resultado |
|:---|:---|
| `=J.Optimizar(A1:B2,C1:C2,0,0,0)` | Lista de 7 procedimientos |
| `=J.Optimizar(A1:B2,C1:C2,0.01,1000,1)` | Descenso de gradiente --> [0.091, 0.636] |
| `=J.Optimizar(A1:B2,C1:C2,0.01,1000,2)` | Gradiente con momentum --> [0.091, 0.636] |
| `=J.Optimizar(A1:B2,C1:C2,0,0,3)` | Metodo de Newton (1 paso, exacto) --> [0.091, 0.636] |

**Seccion aurea** -- encuentra el minimo de f(x)=x2 en un intervalo:

Intervalo en A1:A2 (ej: A1=-5, A2=5). La funcion f(x)=x2 esta predefinida en el codigo:

| Formula | Resultado |
|:---|:---|
| `=J.Optimizar(A1:A2,0,0.0001,100,4)` | Seccion aurea --> 0 (minimo de x2) |

**Programacion lineal (Simplex)** -- maximizar beneficio con restricciones:

Problema: Maximizar `5x1 + 4x2` sujeto a:
- `6x1 + 4x2 <= 24` (restriccion de recurso 1)
- `x1 + 2x2 <= 6` (restriccion de recurso 2)
- `x1, x2 >= 0`

Preparar los datos en la hoja:

Matriz de restricciones [A|b] en A1:C2 (coeficientes + lado derecho):

| | A (coef x1) | B (coef x2) | C (lado derecho) |
|---|---|---|---|
| 1 | 6 | 4 | 24 |
| 2 | 1 | 2 | 6 |

Vector de costos (funcion objetivo) en D1:D2:

| | D (costos) |
|---|---|
| 1 | 5 |
| 2 | 4 |

| Formula | Resultado |
|:---|:---|
| `=J.Optimizar(A1:C2,D1:D2,0,100,5)` | Simplex --> [3, 1.5] (beneficio maximo = 21) |

**Nota:** La condicion x1, x2 >= 0 es implicita en el metodo Simplex (no requiere parametro adicional).

**Minimos cuadrados no-negativos (NNLS)** -- resolver Ax aprox b con x>=0:

Problema: Encontrar x que minimice ||Ax - b||2 con la restriccion de que todos los valores de x sean no-negativos. Util cuando las variables representan cantidades fisicas (pesos, concentraciones, proporciones).

Usar misma matriz A en A1:B2 y vector b en C1:C2:

| | A | B | C (b) |
|---|---|---|---|
| 1 | 4 | 1 | 1 |
| 2 | 1 | 3 | 2 |

La solucion sin restriccion seria [0.091, 0.636]. Con restriccion x>=0, el resultado es similar porque ambos valores ya son positivos.

| Formula | Resultado |
|:---|:---|
| `=J.Optimizar(A1:B2,C1:C2,0.001,1000,6)` | NNLS --> [0.091, 0.636] (x>=0 satisfecho) |

**Nota:** El tercer parametro (0.001) es la tasa de aprendizaje del algoritmo iterativo. Valores mas pequenos dan mayor precision pero requieren mas iteraciones.

**Programacion cuadratica (QP)** -- minimizar 0.5x'Qx + c'x con x>=0:

Problema: Minimizar una funcion cuadratica con restricciones de no-negatividad. Ejemplo: minimizar el costo de una mezcla de dos ingredientes donde Q representa las interacciones y c los costos lineales.

Usar misma matriz Q en A1:B2 (interacciones) y vector c en C1:C2 (costos lineales):

| | A (Q) | B (Q) | C (costos) |
|---|---|---|---|
| 1 | 4 | 1 | 1 |
| 2 | 1 | 3 | 2 |

El algoritmo busca x>=0 que minimice: 0.5*[x1,x2]*Q*[x1,x2]' + c'*[x1,x2]

| Formula | Resultado |
|:---|:---|
| `=J.Optimizar(A1:B2,C1:C2,0.01,1000,7)` | QP --> [0, 0] (minimo en el origen con x>=0) |

**Nota:** El resultado [0, 0] es correcto porque con costos positivos (c=[1,2]) y Q definida positiva, el minimo con x>=0 esta en el origen. Para obtener soluciones no triviales, usar costos negativos (ej: c=[-5, -4]).

### 1.10 Transformacion de datos

Datos en A1:D20:

| Formula | Resultado |
|:---|:---|
| `=J.Transformar(A1:D20,0,0,0)` | Lista de 6 procedimientos |
| `=J.Transformar(A1:D20,0,0,1)` | Transponer matriz |
| `=J.Transformar(A1:D20,2,0,2)` | Ordenar por columna 2 |
| `=J.Transformar(A1:D20,1,0,5)` | Valores unicos de columna 1 |
| `=J.Transformar(A1:D20,1,0,6)` | Tabla de frecuencias columna 1 |

### 1.11 Enviar datos a Pluto

```
=NEVEN.pluto.data(A1:D20, "datos")             --> Envia rango a Julia
=NEVEN.notebook.open("excel_data")             --> Abre dashboard con datos
```

------------------------------------------------------------------------

## 2. R -- Estadistica y Graficos con Rangos

### 2.1 Plotly interactivo desde rango

Datos en A1:C4 (encabezados en fila 1):

| Formula | Resultado |
|:---|:---|
| `=R.GR_PlotlyView(A1:C4,0,0,"Titulo",0)` | Lista de procedimientos |
| `=NEVEN.v(R.GR_PlotlyView(A1:C4,0,0,"Titulo",1))` | Lineas + Marcadores |
| `=NEVEN.v(R.GR_PlotlyView(A1:C4,0,0,"Titulo",2))` | Barras |
| `=NEVEN.v(R.GR_PlotlyView(A1:C4,0,0,"Titulo",3))` | Scatter |
| `=NEVEN.v(R.GR_PlotlyView(A1:C4,0,0,"Titulo",4))` | Area |
| `=NEVEN.v(R.GR_PlotlyView(A1:C4,0,0,"Titulo",5))` | Combinado |

### 2.2 QuickPlot -- R base (rapido, PNG)

| Formula | Resultado |
|:---|:---|
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",1))` | Barras agrupadas |
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",2))` | Lineas multiserie |
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",3))` | Scatter |
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",4))` | Histograma |
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",5))` | Box Plot |
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",6))` | Pie (circular) |

### 2.3 QuickPlot -- ggplot2 + Plotly (interactivo)

| Formula | Resultado |
|:---|:---|
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",7))` | ggplot2 Barras |
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",8))` | ggplot2 Lineas |
| `=NEVEN.v(R.GR_QuickPlot(A1:C4,0,0,"Titulo",9))` | ggplot2 Scatter |

### 2.4 Estadistica directa

| Formula | Resultado |
|:---|:---|
| `=NEVEN.r("mean(c(10,20,30,40,50))")` | Media |
| `=NEVEN.r("sd(c(10,20,30,40,50))")` | Desviacion estandar |
| `=NEVEN.r("cor(c(1,2,3,4,5), c(2,4,5,4,5))")` | Correlacion |
| `=NEVEN.r("t.test(c(10,20,30), c(15,25,35))$p.value")` | Test t (p-value) |

### 2.5 ggplot2 avanzado

```
=NEVEN.v(NEVEN.r("library(ggplot2); library(plotly); p <- ggplot(mtcars, aes(wt, mpg, color=factor(cyl))) + geom_point(size=3) + ggtitle('Motor Trend Cars'); f <- 'C:/NEVEN/webview2-data/mtcars.html'; htmlwidgets::saveWidget(ggplotly(p), f, selfcontained=TRUE); f"))
```

------------------------------------------------------------------------

## 3. R -- Analisis de Datos Interactivo

### 3.1 Tabla Pivote (rpivotTable)

Firma: `=R.Pivot(SetDatosX, TipoOutput)`

Datos de ejemplo en A1:E11 (ventas por region):

| | A (Region) | B (Producto) | C (Vendedor) | D (Ventas) | E (Trimestre) |
|---|---|---|---|---|---|
| 1 | Region | Producto | Vendedor | Ventas | Trimestre |
| 2 | Norte | Laptop | Ana | 1500 | Q1 |
| 3 | Sur | Tablet | Carlos | 800 | Q1 |
| 4 | Norte | Laptop | Ana | 2200 | Q2 |
| 5 | Este | Monitor | Luis | 950 | Q1 |
| 6 | Sur | Laptop | Carlos | 1800 | Q2 |
| 7 | Norte | Tablet | Ana | 600 | Q3 |
| 8 | Este | Laptop | Luis | 2100 | Q3 |
| 9 | Sur | Monitor | Carlos | 750 | Q3 |
| 10 | Norte | Laptop | Ana | 2500 | Q4 |
| 11 | Este | Tablet | Luis | 900 | Q4 |

| Formula | Resultado |
|:---|:---|
| `=R.Pivot(A1:E11, 0)` | Lista de procedimientos |
| `=NEVEN.v(R.Pivot(A1:E11, 1))` | Pivot interactivo (drag-and-drop libre) |
| `=NEVEN.v(R.Pivot(A1:E11, 2))` | Pivot con Heatmap |
| `=NEVEN.v(R.Pivot(A1:E11, 3))` | Pivot con barras horizontales |

**Nota:** En el pivot interactivo puede arrastrar columnas a filas, columnas, y seleccionar la agregacion (Count, Sum, Average, etc.).

### 3.2 Explorador de Datos (Plotly.js)

Firma: `=R.Esquisse(SetDatosX, TipoOutput)`

Genera un explorador interactivo con selectores para ejes X, Y, color y tipo de grafico.

| Formula | Resultado |
|:---|:---|
| `=R.Esquisse(A1:E11, 0)` | Lista de procedimientos |
| `=NEVEN.v(R.Esquisse(A1:E11, 1))` | Explorador interactivo |

**Tipos disponibles en el explorador:** Scatter, Barras, Lineas, Box Plot, Histograma, Heatmap. Seleccione el tipo y los ejes desde los controles en la barra superior.

### 3.3 Visualizaciones D3.js

Firma: `=R.D3(SetDatosX, TipoOutput)`

Visualizaciones avanzadas con D3.js. Los datos deben tener columnas categoricas (para jerarquias) y al menos una columna numerica (para valores).

| Formula | Resultado |
|:---|:---|
| `=R.D3(A1:E11, 0)` | Lista de procedimientos |
| `=NEVEN.v(R.D3(A1:E11, 1))` | Treemap (jerarquia por Region/Producto/Vendedor) |
| `=NEVEN.v(R.D3(A1:E11, 2))` | Sankey (flujo Region --> Producto) |
| `=NEVEN.v(R.D3(A1:E11, 3))` | Sunburst (jerarquia circular) |
| `=NEVEN.v(R.D3(A1:E11, 4))` | Force Graph (red de relaciones) |

**Nota:** El Force Graph permite arrastrar nodos interactivamente. El Treemap y Sunburst muestran tooltips al pasar el mouse.

### 3.4 Dashboard Todo-en-Uno

Firma: `=R.Dashboard(SetDatosX, TipoOutput)`

Combina Pivot + Explorador + Treemap + Sankey + Sunburst + Force Graph en una sola pagina con tabs.

| Formula | Resultado |
|:---|:---|
| `=R.Dashboard(A1:E11, 0)` | Lista de procedimientos |
| `=NEVEN.v(R.Dashboard(A1:E11, 1))` | Dashboard completo (6 tabs) |

**Tabs disponibles:** Pivot Table, Explorador, Treemap, Sankey, Sunburst, Force Graph. Cada tab se carga al hacer clic (lazy loading).

### 3.5 Mapas Interactivos (Leaflet.js)

Firma: `=R.Map(SetDatosX, TipoOutput)`

Datos: Col1=Latitud, Col2=Longitud, Col3=Etiqueta o Valor, Col4=Popup (opcional).

Datos de ejemplo en A1:D6 (ciudades de Costa Rica):

| | A (Lat) | B (Lon) | C (Ciudad) | D (Poblacion) |
|---|---|---|---|---|
| 1 | Lat | Lon | Ciudad | Poblacion |
| 2 | 9.93 | -84.08 | San Jose | 350000 |
| 3 | 10.00 | -84.12 | Heredia | 130000 |
| 4 | 10.01 | -83.85 | Cartago | 155000 |
| 5 | 10.47 | -84.01 | Alajuela | 290000 |
| 6 | 9.86 | -83.92 | Paraiso | 60000 |

| Formula | Resultado |
|:---|:---|
| `=R.Map(A1:D6, 0)` | Lista de procedimientos |
| `=NEVEN.v(R.Map(A1:D6, 1))` | Mapa con marcadores |
| `=NEVEN.v(R.Map(A1:D6, 2))` | Mapa de calor |
| `=NEVEN.v(R.Map(A1:D6, 3))` | Circulos proporcionales (tamano = poblacion) |

**Nota:** El mapa usa tiles CartoDB oscuros (dark theme). Detecta automaticamente las columnas de latitud y longitud por nombre (Lat, Lon, Latitude, Longitude).

------------------------------------------------------------------------

## 4. Quarto -- Reportes Profesionales

| Formula | Resultado |
|:---|:---|
| `=NEVEN.q("C:/NEVEN/quarto/test_report.qmd")` | Reporte basico |
| `=NEVEN.q("C:/NEVEN/quarto/data_report.qmd")` | Reporte de datos |
| `=NEVEN.q("C:/NEVEN/quarto/analisis_ventas.qmd")` | Analisis de ventas |
| `=NEVEN.q("C:/NEVEN/quarto/julia_stats.qmd")` | Capacidades Julia |

------------------------------------------------------------------------

## 5. Pluto.jl -- Notebooks Interactivos

### 5.1 Flujo basico

```
=NEVEN.pluto.start()                           --> Inicia servidor
=NEVEN.notebook.open("linalg_decomposition")   --> Abre notebook
=NEVEN.pluto.stop()                            --> Detiene servidor
```

### 5.2 Enviar datos de Excel a Pluto

```
=NEVEN.pluto.data(A1:D20, "datos")             --> Envia rango a Julia
=NEVEN.notebook.open("excel_data")             --> Abre dashboard con datos
```

### 5.3 Codigo Julia para celdas Pluto

**PCA:**
```julia
using MultivariateStats, LinearAlgebra
num_cols = [j for j in 1:length(headers) if raw_data[1,j] isa Number]
X = Float64[raw_data[i,j] for i in 1:size(raw_data,1), j in num_cols]
model = fit(PCA, X'; maxoutdim=2)
println("Varianza explicada: ", round.(principalvars(model) ./ tvar(model) * 100, digits=2), "%")
```

**Grafico:**
```julia
using Plots
labels = [string(raw_data[i,1]) for i in 2:size(raw_data,1)]
vals = [Float64(raw_data[i,2]) for i in 2:size(raw_data,1)]
bar(labels, vals, title="Datos desde Excel", ylabel="Valor")
```

------------------------------------------------------------------------

## 6. WebView2 -- Visualizacion Directa

| Formula | Resultado |
|:---|:---|
| `=NEVEN.v("<html><body><h1>Hola</h1></body></html>")` | HTML directo |
| `=NEVEN.v("C:/ruta/archivo.html")` | Archivo HTML |
| `=NEVEN.editor()` | Editor de presentaciones Impress.js |

------------------------------------------------------------------------

## 7. Ribbon -- Botones Disponibles

| Boton | Accion |
|:---|:---|
| **Consola** | Abre la consola REPL WebView2 (R, Julia, Python en tabs) |
| **Instalar Paquetes** | Dialogo unificado para instalar paquetes (R, Julia o Python) |
| **Actualizar** | Re-registra funciones R, Julia y Python |
| **Estado** | Muestra estado de conexion de los motores |
| **Abrir Visor** | Abre contenido HTML en el visor WebView2 |
| **Listar Visores** | Lista visores activos |
| **Cerrar Todos** | Cierra todas las ventanas WebView2 |
| **Iniciar Pluto** | Arranca servidor Pluto.jl |
| **Detener** | Detiene servidor Pluto.jl |
| **Biblioteca** | Lista de notebooks disponibles |
| **Nueva Presentacion** | Crea presentacion reveal.js |
| **Diccionario** | Abre el catalogo completo de funciones con ejemplos |
| **Documentacion** | Abre la documentacion de 22 capitulos en el visor |
| **Ajustes** | Abre neven-config.json |
| **Acerca de** | Informacion del proyecto |

------------------------------------------------------------------------

## 8. Recursos y Ejemplos

Los archivos de ejemplo se encuentran organizados en `libreria/EJEMPLOS/`:

| Carpeta | Contenido |
|:---|:---|
| `libreria/EJEMPLOS/Notebooks/` | 15 notebooks Pluto.jl precargados (PCA, algebra lineal, optimizacion, etc.) |
| `libreria/EJEMPLOS/Excel/` | Archivos Excel de ejemplo para probar las funciones NEVEN |
| `libreria/R/` | 78 archivos .R con 97 nombres registrados |
| `libreria/JULIA/` | Funciones Julia (17 archivos .jl, 47 nombres registrados) |
| `libreria/PYTHON/` | Funciones Python (AI, Quarto) |
| `libreria/QUARTO/` | Ejemplos de documentos .qmd |

### Archivos Excel de ejemplo

Los archivos en `libreria/EJEMPLOS/Excel/` contienen datos y formulas listas para usar. Abra cualquiera de ellos con NEVEN cargado para ver las funciones en accion.

### Notebooks Pluto

Los notebooks en `libreria/EJEMPLOS/Notebooks/` cubren:
- Algebra lineal (descomposiciones, sistemas)
- Calculo numerico (integrales, EDOs)
- Estadistica (descriptiva, correlacion)
- Machine Learning (KNN, clustering)
- Optimizacion (gradiente, simplex)

Para usarlos: `=NEVEN.pluto.start()` → `=NEVEN.notebook.open("nombre")`

------------------------------------------------------------------------

*NEVEN v3.0.0 — BukloLAB*

------------------------------------------------------------------------

## 9. NEVEN Studio — Data Lab

Ejemplos para la pestaña **Data Lab** de NEVEN Studio Standalone.
Requiere datos cargados en Data Studio (CSV/Parquet/JSON) antes de ejecutar.

### 9.1 K-Medias (Familia AD)

Datos numéricos en el `dataset` activo (ej: Iris sin la columna de especie):

| Paso | Acción |
|:---|:---|
| 1 | Data Lab → Familia: **Análisis de Datos** |
| 2 | Seleccionar: **K-Medias** |
| 3 | Asignar columnas numéricas al rol **X (Variables activas)** |
| 4 | Parámetros: K=3, Escala=No, Algoritmo=Hartigan-Wong |
| 5 | Ejecutar análisis |

**Resultados esperados:**
- `centers` — tabla de centroides por cluster (Tier 1)
- `cluster_assignments` — asignación de cada fila a un cluster (Tier 1)
- `within_ss`, `total_ss`, `between_ss` — métricas de cohesión (Tier 2)

### 9.2 Componentes Principales / PCA (Familia AD)

| Paso | Acción |
|:---|:---|
| 1 | Data Lab → **Análisis de Datos** → **Componentes Principales** |
| 2 | Asignar columnas numéricas al rol **X** |
| 3 | Parámetros: Escala=Sí, N_Componentes=0 (todos) |
| 4 | Ejecutar |

**Resultados esperados:**
- Varianza explicada por componente (tabla, Tier 1)
- Biplot interactivo con individuos y variables (HTML Plotly, Tier 1)
- Cargas por componente (tabla, Tier 1)
- Scores de individuos (tabla, Tier 2)

### 9.3 Regresión Lineal (Familia RG)

Datos con variable dependiente Y y variables independientes X:

| Paso | Acción |
|:---|:---|
| 1 | Data Lab → **Regresión** → **Regresión Lineal** |
| 2 | Asignar columna dependiente al rol **Y** |
| 3 | Asignar columnas independientes al rol **X** |
| 4 | Parámetros: Escala=No, Constante=Sí |
| 5 | Ejecutar |

**Resultados esperados:**
- Tabla de coeficientes con p-values y significancia (Tier 1)
- Métricas: R², R² ajustado, AIC, BIC, RMSE (Tier 1)
- Gráfico residuos vs valores ajustados (HTML, Tier 1)

### 9.4 Text Mining con IA (Familia TM)

| Paso | Acción |
|:---|:---|
| 1 | Data Lab → **Text Mining** → **Text Analysis** |
| 2 | En **Ruta del archivo**, escribir la ruta completa del documento |
| 3 | Ejemplo: `C:\Users\Nombre\Documents\informe.pdf` |
| 4 | N_Resumen=5 (top 5 oraciones), N_Palabras=25 (frecuencias) |
| 5 | Ejecutar |

**Resultados esperados (con LMStudio activo):**
- Estadísticas léxicas (tabla, Tier 1)
- Análisis de sentimiento (tabla, Tier 1)
- **Resumen contextual (IA)** — generado por LMStudio (HTML, Tier 1)
- Resumen extractivo TF-IDF — top 5 oraciones (HTML, Tier 1)
- Gráfico de frecuencias de palabras (HTML, Tier 1)
- Nube de palabras Plotly (HTML, Tier 1)
- Tabla completa de frecuencias (Tier 2)

Formatos soportados: `.pdf` `.docx` `.doc` `.txt`

### 9.5 Dataset Wooldridge (Familia DS)

| Paso | Acción |
|:---|:---|
| 1 | Data Lab → **Conjuntos de Datos** → **Datos Wooldridge** |
| 2 | Parámetro Dataset: seleccionar del dropdown (ej: `wage1`) |
| 3 | Ejecutar (no requiere dataset cargado previamente) |

**Datasets populares del libro de Wooldridge:**
- `wage1` — salarios, educación, experiencia
- `bwght` — peso al nacer, factores maternos
- `crime1` — tasas de criminalidad
- `mroz` — participación laboral femenina
- `gpa1` — GPA universitario

**Resultados:** Datos cargados como tabla + estadísticas descriptivas + metadata.

### 9.6 Función personalizada (Familia UC)

Las funciones UC son plantillas demostrativas. Para crear la tuya:

```
1. Copiar UC_EjemploBasico.Studio.R → MiFuncion.Studio.R
2. Editar la función con tu análisis
3. Crear MiFuncion.json (copiar UC_EjemploBasico.json como base)
4. Copiar ambos a C:\NEVEN\functions\
5. Reiniciar NEVEN Studio
6. Tu función aparece en Data Lab → "Mis Funciones"
```

Ver: `C:\NEVEN\functions\COMO_AGREGAR_FUNCIONES.md`

------------------------------------------------------------------------

*NEVEN v3.0.0 — BukloLAB*
