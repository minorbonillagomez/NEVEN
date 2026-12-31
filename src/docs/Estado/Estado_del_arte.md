# Estado del Arte — NEVEN v2.0

**Fecha**: 19 de agosto de 2026
**BukloLAB**

------------------------------------------------------------------------

## 1. Contexto Academico

### La Tesis
- **Titulo**: NEVEN — Sistema Multilenguaje para la Democratizacion del Analisis de Datos en Microsoft Excel
- **Autor**: Minor Bonilla-Gómez
- **Afiliación**: BukloLAB

### Problema que Resuelve
Excel es universal pero estadisticamente limitado. R y Julia son potentes pero requieren programacion. NEVEN cierra esta brecha exponiendo funciones de R y Julia como formulas nativas de Excel, con visualizacion interactiva via WebView2 y notebooks reactivos via Pluto.jl.

### Evolucion del Proyecto
| Version | Periodo | Alcance |
|:---|:---|:---|
| R4XCL (tesis original) | 2023 | R en Excel via BERT, 50+ funciones estadisticas |
| NEVEN v1.0 | Ene-Mar 2026 | Fork de BERT, R 4.6.1 + Julia 1.12.6 |
| NEVEN v2.0 | Abr 2026 | WebView2, Pluto.jl, Quarto, Ribbon COM, 125+ funciones (cifra de esa fecha) |
| NEVEN v2.1 | Jul 2026 | NEVEN Studio Standalone, Data Lab V1, AI integration |
| NEVEN v2.2 | Ago 2026 | Creador de Presentaciones V2, Depuración Fase A |
| NEVEN v2.3 | Ago 2026 | 8 funciones econométricas avanzadas (2SLS, HECKIT, VAR, ECM) |
| **NEVEN v3.0** | **Ago 2026** | **RAG Engine (DuckDB + fastembed), 12 formatos offline** |
| **NEVEN v3.1** | **Ago 2026** | **Ontología NEVEN-core, procesador de libros multi-formato** |
| **NEVEN v3.2** | **Ago 2026** | **342 tests, 200+ UDFs, documentación 17 capítulos, score 9.71/10** |

------------------------------------------------------------------------

## 2. Ecosistema Tecnologico

### Motores de Lenguaje

| Motor | Version | Rol | Funciones |
|:---|:---|:---|:---|
| **R** | 4.6.1 | Estadistica, econometria, graficos | 97 nombres registrados: 57 en el Asistente y 40 alias ocultos |
| **Julia** | 1.12.6 | Matematica, ML, optimizacion | 47 nombres registrados: 28 en el Asistente y 19 alias ocultos |
| **Python** | 3.12.10 | AI/LLM, Data Science, Quarto | 42 nombres registrados: 32 en el Asistente y 10 alias ocultos |
| **Quarto** | 1.9.18 | Reportes profesionales (.qmd → HTML) | Renderizado via CreateProcess |

### Subsistemas

| Subsistema | Tecnologia | Funcion |
|:---|:---|:---|
| **WebView2** | Edge Chromium | Visualizacion interactiva (Plotly, D3.js, HTML) |
| **Pluto.jl** | Julia notebooks | Notebooks reactivos con datos de Excel |
| **Ribbon COM** | ATL/COM DLL | Pestana nativa en Excel con iconos R/Julia/Quarto |
| **PostMessage Bridge** | JS ↔ C++ | Comunicacion bidireccional WebView2-Excel |
| **Viewer Snap Layout** | Win32 API | Ajuste automatico Excel (izquierda) + Viewer (derecha) |
| **RAG Engine** | DuckDB + fastembed | Busqueda semantica en 12 formatos de documentos |
| **Ontología NEVEN-core** | YAML + SPARQL-like | 300+ entidades técnicas, relaciones jerárquicas |
| **NEVEN Studio** | Python + HTML | Servidor HTTP standalone (puerto 5555), taskpane web |
| **Data Lab** | Python + JS | Catálogo de funciones punto-y-clic con sidecar JSON |
| **DuckDB** | Python in-memory | Base de datos SQL embebida para dataset activo + RAG |
| **Julia Sysimage** | neven_julia.dll | Imagen de sistema opcional (~1 GiB reales); no es requisito, no ayuda a las funciones J.* propias |

### Comunicacion

```
Excel (XLL) <---- Named Pipe (Protobuf) ----> ControlR.exe <----> R 4.6.1
                                           ControlJulia.exe <----> Julia 1.12.6
                                           ControlPython.exe <----> Python 3.12.10
Excel (XLL) <---- COM automation ----> WebView2 (STA thread)
Excel (XLL) <---- COM automation ----> WebView2 REPL (REPLManager + REPLBridge)
Excel (XLL) <---- CreateProcess ----> Quarto CLI --> HTML
Excel (XLL) <---- TSV file ----> Pluto.jl (proceso separado)
```

------------------------------------------------------------------------

## 3. Catalogo de Funciones

> **Referencia completa:** El diccionario de funciones con 95 entradas documentadas (parámetros, TipoOutput, ejemplos con datos dummy) está disponible en `docs/DICCIONARIO_FUNCIONES.md` y como capítulo 11 de la documentación embebida (accesible desde el botón "Diccionario" del Ribbon).

### Julia -- Funciones con Rangos (nombres cortos)

| Funcion | Modulo | Procedimientos |
|:---|:---|:---|
| `=J.Algebra(rango,vector,tipo)` | Algebra lineal | 12: LU, QR, SVD, eigenvalores, det, rango, normas, pseudoinversa |
| `=J.Calculo(X,Y,param,tipo)` | Calculo numerico | 7: derivada, integrales, biseccion, interpolacion, Taylor |
| `=J.EDO(intervalo,CI,h,tipo)` | Ecuaciones diferenciales | 4: Euler, RK4, oscilador, 2do orden |
| `=J.Estadistica(datos,Y,tipo)` | Estadistica descriptiva | 8: descriptiva, correlacion, covarianza, t-test, normalizar, outliers |
| `=J.KNN(X,Y,K,tipo)` | Clasificacion KNN | 5: clasificacion, precision/recall/F1, confusion, prediccion, distancias |
| `=J.Regresion(X,Y,param,tipo)` | Regresion lineal | 5: coeficientes, prediccion, residuos, resumen, intervalos confianza |
| `=J.Clustering(datos,K,seed,tipo)` | K-Medias | 6: asignacion, centros, WCSS, codo, descriptivas |
| `=J.Optimizar(A,b,lr,iter,tipo)` | Optimizacion | 7: gradiente, momentum, Newton, seccion aurea, simplex, NNLS, QP |
| `=J.Transformar(datos,col,val,tipo)` | Transformacion | 6: transponer, ordenar, filtrar, seleccionar, unicos, frecuencias |
| `=J.Utilidades(p1,p2,p3,tipo)` | Utilidades | 5: fecha, secuencias, aleatorios normal/uniforme, redondeo |

### R -- Funciones Estadisticas

| Modulo | Funciones | Descripcion |
|:---|:---|:---|
| Regresion | MR_Lineal, MR_Binario, MR_Poisson, MR_Tobit, MR_PanelData, MR_SVM | Modelos supervisados |
| Analisis de Datos | AD_ACP, AD_KMedias, AD_Descriptiva, AD_Psicometria | No supervisados |
| Series de Tiempo | ST_SeriesTemporales, ST_Autoregresivos, ST_Filtro | ARIMA, GARCH, filtros |
| Graficos | GR_PlotlyView, GR_QuickPlot | 15 tipos de graficos (R base + ggplot2 + Plotly) |
| Mixtos | RG_Mixtos, RG_Supervivencia, RG_Bayesiana | Modelos avanzados |
| Pronostico | RG_Pronostico, RG_Supuestos | Prediccion y diagnostico |
| **Universal** | **Extraer_outputs(modelo)** | **Tabla completa de outputs de cualquier modelo R** |

### R -- Analisis de Datos Interactivo

| Funcion | Libreria | Tipos |
|:---|:---|:---|
| `=R.Pivot(rango, tipo)` | rpivotTable | Pivot libre, Heatmap, Barras |
| `=R.Esquisse(rango, tipo)` | Plotly.js | Scatter, Barras, Lineas, Box, Histograma, Heatmap |
| `=R.D3(rango, tipo)` | D3.js v7 | Treemap, Sankey, Sunburst, Force Graph |
| `=R.Dashboard(rango, tipo)` | rpivotTable + Plotly + D3 | 6 tabs todo-en-uno |
| `=R.Map(rango, tipo)` | Leaflet.js | Marcadores, Mapa de calor, Circulos proporcionales |

### Funciones del Sistema

| Funcion | Descripcion |
|:---|:---|
| `=NEVEN.r("codigo")` | Ejecutar codigo R arbitrario |
| `=NEVEN.j("codigo")` | Ejecutar codigo Julia arbitrario |
| `=NEVEN.p("codigo")` | Ejecutar codigo Python arbitrario |
| `=NEVEN.v(html_o_ruta)` | Abrir contenido en WebView2 |
| `=NEVEN.q("archivo.qmd")` | Renderizar documento Quarto |
| `=NEVEN.Console()` | Consola REPL interactiva (R/Julia en tabs, WebView2) |
| `=NEVEN.pluto.start/stop/status()` | Control del servidor Pluto.jl |
| `=NEVEN.pluto.data(rango,"nombre")` | Enviar datos de Excel a Julia/Pluto |
| `=NEVEN.notebook.open/list()` | Gestionar notebooks Pluto |
| `=NEVEN.about/help()` | Informacion y ayuda |
| `=NEVEN.status()` | Diagnostico: estado de conexion, salud y prefijo de cada motor, mas el tamano de la lista de registro (259 indices con los tres motores descubiertos) |

### Python -- Funciones AI y Quarto

| Funcion | Descripcion |
|:---|:---|
| `=P.ai_call(datos, prompt)` | Enviar datos a un LLM y obtener interpretacion en lenguaje natural |
| `=P.ai_setup(provider, model, key)` | Configurar proveedor AI (OpenAI, Ollama, LM Studio) |
| `=P.ai_list_prompts()` | Listar prompts disponibles (archivos .txt editables) |
| `=P.quarto_render(archivo)` | Renderizar documento Quarto via Python |

### Data Lab — Funciones Studio (punto-y-clic, sin código)

Funciones accesibles desde la pestaña Data Lab de NEVEN Studio. Cada función tiene un Sidecar JSON que define su interfaz.

| Familia | ID | Función | Descripción |
|:---|:---|:---|:---|
| **AD** | AD_KMedias | K-Medias | Clustering K-Means con 4 algoritmos |
| **AD** | AD_ACP | Componentes Principales | PCA con biplot interactivo |
| **AD** | AD_ClusteringJerarquico | Clustering Jerárquico | hclust con dendrograma |
| **RG** | RG_Lineal | Regresión Lineal | lm() con coeficientes y residuos |
| **RG** | RG_Logistica | Regresión Logística | glm(binomial) con odds ratios |
| **RG** | RG_ArbolDecision | Árbol de Decisión | rpart con importancia de variables |
| **RG** | RG_DatosPanel | Datos Panel | plm con test de Hausman |
| **RG** | RG_Poisson | Regresión Poisson | glm(poisson) con IRR |
| **RG** | RG_SeriesTiempo | Series de Tiempo | auto.arima con pronóstico |
| **RG** | RG_SVM | SVM | e1071::svm clasificación/regresión |
| **RG** | RG_Tobit | Regresión Tobit | AER::tobit con efectos marginales |
| **DS** | DS_Wooldridge | Datos Wooldridge | 115 datasets del libro de econometría |
| **TM** | TM_TextAnalysis | Análisis de Texto | PDF/DOCX/TXT + resumen LLM + WordCloud |
| **UC** | UC_EjemploBasico | Estadísticas Descriptivas | Plantilla mínima para funciones propias |
| **UC** | UC_EjemploAvanzado | Correlaciones Y~X | Plantilla completa con gráfico Plotly |
| **UC** | UC_EjemploFactoMineR | ACP con FactoMineR | Plantilla con librería externa |

> **Funciones GR (Gráficos) — Data Lab (actualizado 31 jul 2026)**

| Familia | ID | Función | Descripción |
|:---|:---|:---|:---|
| **GR** | GR_Barras | Gráfico de Barras | Agrupado/apilado, vertical/horizontal (Modo agrupado/apilado, múltiples Y, ordenar, etiquetas) |
| **GR** | GR_Lineas | Gráfico de Líneas | Líneas por grupo; X opcional (genera índice si no se asigna) |
| **GR** | GR_SeriesTiempo | Serie de Tiempo | Serie temporal con Plotly; X opcional |
| **GR** | GR_Histograma | Histograma | Distribución de frecuencias con selector de paleta |
| **GR** | GR_Correlaciones | Mapa de Correlaciones | Heatmap de correlaciones con selector de paleta |
| **GR** | GR_EjemploBasico | Scatter Mínimo | Scatter plot básico (reemplaza a GR_Scatter eliminado) |
| **GR** | GR_EjemploAvanzado | Burbujas | Scatter con tamaño y color; color numérico → colorscale continua; color categórico → trazas por grupo (Burbujas con color continuo/categórico) |

> **Funciones Econométricas Avanzadas — Data Lab (nuevo agosto 2026)**

| Familia | ID | Función | Descripción | Paquete |
|:---|:---|:---|:---|:---|
| **RG** | RG_RESET | Prueba RESET de Ramsey | Detecta errores de forma funcional en MCO. p<0.05 → problema de especificación | `lmtest` |
| **RG** | RG_Davidson_MacKinnon | J-Test Davidson-MacKinnon | Selección entre modelos no anidados. Determina cuál modelo captura mejor Y | `lmtest` |
| **RG** | RG_Newey_West | Errores Estándar HAC | Robustez ante heterocedasticidad + autocorrelación. Rezagos automáticos | `sandwich` |
| **RG** | RG_FGLS | FGLS (WLS 2 etapas) | Coeficientes eficientes con heterocedasticidad modelada. Wooldridge Cap. 8 | `sandwich` |
| **RG** | RG_2SLS | 2SLS / Variables Instrumentales | Corrección de endogeneidad. Diagnósticos F, Wu-Hausman, Sargan incluidos | `AER` |
| **RG** | RG_HECKIT | Heckman / Heckit | Corrección de sesgo de selección muestral. Razón de Mills inversa. Wooldridge Cap. 17 | `sampleSelection` |
| **ST** | ST_VAR | VAR — Vectores Autorregresivos | Sistema dinámico de series. Selección p automática. Pronóstico IC 95% | `vars` |
| **ST** | ST_ECM | ECM / VECM | ADF → Johansen → VECM. Velocidad de ajuste ECT. Wooldridge Cap. 18 | `vars` + `urca` |

### Documentacion para el Usuario

| Recurso | Acceso | Contenido |
|:---|:---|:---|
| Diccionario de Funciones | Boton "Diccionario" en Ribbon | Las funciones registradas, con parametros, TipoOutput y ejemplos ejecutables |
| Documentacion (22 capitulos) | Boton "Documentacion" en Ribbon | Instalacion, arquitectura, funciones, ejemplos, mantenimiento |
| Archivos Excel de ejemplo | `libreria/EJEMPLOS/Excel/` | Libros con datos y formulas listas para probar |
| Notebooks Pluto | `libreria/EJEMPLOS/Notebooks/` | 15 notebooks interactivos (PCA, algebra, optimizacion) |

------------------------------------------------------------------------

## 4. Calidad del Software

### Evolucion de la Calificacion

| Fecha | Nota | Hito |
|:---|:---:|:---|
| 14 abril | 4.3 | Estado original — prototipo con deuda tecnica |
| 15 abril | 6.8 | Seguridad, RAII, mutex, retry limits |
| 16 abril | 8.1 | Python, mantenibilidad, confiabilidad |
| 19 abril | 8.9 | WebView2, Plotly interactivo |
| 22 abril | 9.0 | Pluto.jl, PLUTO.DATA, toolbar |
| 23 abril | 9.1 | Quarto, notebook generico |
| 27 abril | 9.2 | Ribbon COM, callback thread, depuracion, KNN/Regresion |
| 2 mayo | 9.6 | Rename NEVEN, 5 nuevas visualizaciones, 228 tests |
| Mayo 2026 | 9.4 | Security remediation: 36/36 hallazgos cerrados |
| Julio 2026 | 9.5 | NEVEN Studio Standalone, Data Lab V1, AI integration |
| **Agosto 2026** | **9.71** | **RAG Engine, 342 tests, 200+ UDFs, 17 capítulos documentación** |

### Dimensiones Actuales (v2.0)

| Dimension | Nota | Detalle |
|:---|:---:|:---|
| Funcionalidad | 10 | R + Julia + Python + Quarto + Pluto + WebView2 + RAG |
| Calidad de Codigo | 9.5 | 0 std::cout en produccion, Doxygen completo |
| Seguridad | 9.5 | 36/36 audit findings resolved, InputSanitizer, MessageValidator |
| Mantenibilidad | 9.5 | Repositorio reorganizado, Common/ con Security/ e IPC/ |
| Confiabilidad | 9.5 | CI/CD pipeline, Julia sin imagen obligatoria (la imagen es opcional) |
| Testing | 10 | 536 tests (GTest + rapidcheck PBT), E2E + sandbox |
| Documentacion | 10 | 23 capitulos, arquitectura, RAG guide, diccionario de las funciones registradas |

### Testing

Reparto por suite de la ejecucion del 28 de diciembre de 2026. Cada prueba cuenta en una sola fila.

| Categoria | Tests |
|:---|:---:|
| Sandbox (R + Julia + Python) | 158 |
| Extremo a extremo, Studio y matriz de motores | 69 |
| Fiabilidad y reinicio de motores | 43 |
| Funciones basicas, COM y registro en Excel | 41 |
| Visor profesional y WebView2 | 39 |
| Entorno de R, Julia y Pluto | 35 |
| Config, Security, Discovery | 33 |
| Higiene del repositorio y construccion | 28 |
| InputSanitizer | 21 |
| Conversiones de tipo, RAII, callbacks | 21 |
| Mensajes de error | 16 |
| IPC, Protobuf y tuberias | 15 |
| Reactivacion de Python | 12 |
| Registro de eventos | 5 |
| **Total** | **536** |

------------------------------------------------------------------------

## 5. Comparacion con Alternativas

| Caracteristica | BERT (original) | NEVEN v2.0 | Excel + VBA | Python xlwings |
|:---|:---|:---|:---|:---|
| Lenguajes | R 3.5 | R 4.6.1 + Julia 1.12.6 + Python 3.12.10 | VBA | Python |
| Funciones como formulas | Si | Si | No (macros) | Parcial |
| Graficos interactivos | No | Plotly + WebView2 | No | No |
| Notebooks reactivos | No | Pluto.jl | No | Jupyter (externo) |
| Reportes profesionales | No | Quarto | No | No |
| Ribbon nativo | No | COM Add-in | Si | No |
| Sandbox de seguridad | No | 5 mecanismos + InputSanitizer + MessageValidator | No | No |
| Tests automatizados | 0 | 536 | 0 | Variable |
| Pipeline datos Excel-->ML | No | PLUTO.DATA | No | Si |
| Presentaciones | No | Impress.js editor | No | No |
| Visualizaciones D3/Leaflet | No | Treemap, Sankey, Sunburst, Force, Map | No | No |
| Snap Layout (lado a lado) | No | Excel + Viewer automatico | No | No |

------------------------------------------------------------------------

## 6. Infraestructura

### Estructura del Repositorio

```
NEVEN/
+-- Core/                      # NEVEN_Core (NEVEN.dll) -- corazon del proyecto
+-- Common/                    # Common.lib -- utilidades compartidas
|   +-- Security/              # InputSanitizer, SandboxVerifier
|   \-- IPC/                   # MessageValidator, SafePipeHandle, REPLBridge, pipe
+-- ControlR/                  # ControlR.exe -- integracion con R
+-- ControlJulia/              # ControlJulia.exe -- integracion con Julia
+-- ControlPython/             # ControlPython.exe -- integracion con Python
+-- PB/                        # PB.lib -- Protocol Buffers (variable.proto)
+-- Ribbon/                    # NEVENRibbon.dll -- COM Ribbon
+-- Addin/                     # Empaquetado XLL
+-- Include/                   # Mock headers de R, Julia, Excel SDK
+-- OfficeTypes/               # Type libraries COM pre-generadas
+-- libreria/
|   +-- R/                     # 78 archivos .R (97 nombres registrados, R4XCL)
|   \-- JULIA/                 # 17 archivos .jl (47 nombres registrados, J4XCL)
+-- Ejemplos/
|   +-- R/                     # Funciones R de ejemplo
|   +-- Julia/                 # Funciones Julia de ejemplo
|   +-- Quarto/                # Documentos .qmd de ejemplo
|   \-- Java/                  # Ejemplo D3.js
+-- startup/                   # Scripts de inicio R y Julia
+-- notebooks/                 # 15 notebooks Pluto precargados
+-- tests/                     # 536 tests con GTest v1.14.0 + rapidcheck PBT
+-- scripts/                   # Scripts de build y utilidades
+-- docs/                      # Documentacion completa
+-- Build/                     # Directorio de build CMake (generado)
\-- Install/                   # Scripts de instalacion
```

### Estructura en Produccion (C:\NEVEN\)

```
C:\NEVEN\
+-- NEVEN64.xll              # Add-in Excel
+-- NEVENRibbon.dll           # COM Add-in (Ribbon)
+-- ControlR.exe / ControlJulia.exe / ControlPython.exe
+-- neven_julia.dll             # Imagen opcional (~1 GiB reales; no se distribuye por defecto)
+-- neven-config.json / neven-languages.json
+-- startup\                   # Scripts inicio R y Julia
+-- notebooks\                 # 15 notebooks Pluto
+-- data\                      # Datasets compartidos Excel<-->Pluto
+-- quarto\                    # Documentos Quarto
+-- CreadorPresentaciones\     # Editor Impress.js
+-- crashes\                   # Telemetria local
+-- taskpane\                  # NEVEN Studio Standalone (HTML + JS + Python)
|   +-- taskpane.html          # UI principal del Studio
|   +-- taskpane.js            # Lógica general del Studio
|   +-- datalab.js             # Módulo Data Lab
|   +-- pipe_client.py         # Cliente de Named Pipes
|   +-- neven_http_server.py   # Servidor HTTP (puerto 5555)
|   +-- start_studio.py        # Lanzador del Studio
|   \-- NEVEN Studio.vbs       # Lanzador de doble clic
+-- functions\                 # Catálogo Data Lab (Studio wrappers + sidecar JSONs)
\-- webview2-data\             # HTML temporales
```

### Dependencias Externas

| Componente | Version | Proposito |
|:---|:---|:---|
| R | 4.6.1 | Motor estadistico |
| Julia | 1.12.6 | Motor matematico/ML |
| Quarto | 1.9.18 | Reportes (requiere junction C:\Quarto) |
| Pandoc | 3.6+ | Conversion de documentos (incluido con Quarto) |
| WebView2 Runtime | Edge | Visualizacion (preinstalado en Windows 10/11) |
| Pluto.jl | 0.20+ | Notebooks reactivos |

> Las versiones son las medidas con esta entrega; NEVEN no se ha probado con otras.

------------------------------------------------------------------------

## 7. Ribbon COM -- Interfaz Nativa

Pestana "NEVEN" en la cinta de Excel con 5 grupos:

| Grupo | Botones |
|:---|:---|
| **Motores** | Consola R (logo R), Consola Julia (logo Julia), Actualizar, Instalar Paquete R, Instalar Paquete Julia, Paquetes R, Paquetes Julia |
| **Visualizacion** | Abrir HTML, Presentaciones, Cerrar Visores |
| **Pluto.jl** | Iniciar Pluto, Notebooks, Detener Pluto |
| **Quarto** | Renderizar QMD (logo Quarto) |
| **Configuracion** | Carpeta Scripts, Config JSON, Acerca de |

Iconos oficiales de R, Julia y Quarto embebidos como PNG en el recurso del DLL.

------------------------------------------------------------------------

## 8. Configuracion (neven-config.json)

Archivo canonico en `Install/neven-config.json`. Solo contiene campos que el codigo C++ lee activamente:

```json
{
  "NEVEN": {
    "functionsDirectory": "%USERPROFILE%\\Documents\\NEVEN\\functions",
    "graphicsDirectory": "%USERPROFILE%\\Documents\\NEVEN\\graphics",
    "logFile": "%NEVEN_HOME%\\neven.log",
    "openConsole": false,
    "useJobObject": true,
    "callTimeoutMs": 600000,
    "maxRetries": 2,
    "sandboxEnabled": true,
    "R": { "home": "", "minMajor": 3, "minMinor": 5, "maxMajor": 99 },
    "Julia": { "home": "", "minMajor": 1, "minMinor": 6, "maxMajor": 99 }
  },
  "WebView2": { "enabled": true, "maxViewers": 8, "maxMemoryMB": 512 },
  "Pluto": { "port": 1234 }
}
```

Secciones eliminadas en la reorganizacion de mayo 2026:
- `Python` -- deprecado, el codigo no lee esta seccion
- `Quarto` -- integracion abortada, los 5 campos no se leen en ningun .cc

------------------------------------------------------------------------

## 9. Lineas Futuras

| Tema | Prioridad | Estado |
|:---|:---|:---|
| Instalador MSI/NSIS | Completado | `Install-NEVEN.exe` + ZIP portable |
| PLUTO.READ (Pluto → Excel) | Media | Patron TSV inverso |
| Viewer reuse | Completado | Navigate + cache invalidation |
| CrashHandler (telemetria local) | Media | Implementado, pendiente integracion estable |
| CI/CD pipeline | Completado | GitHub Actions |
| Julia sysimage | Completado | `neven_julia.dll` opcional (~1 GiB reales); ya no es requisito del producto |
| `=NEVEN.status()` diagnostico | Completado | Estado de conexion, salud, prefijo y funciones |
| Viewer Snap Layout | Completado | Excel (izquierda) + Viewer (derecha) |
| RAG Engine | Completado | DuckDB + fastembed, 12 formatos offline |
| Ontología NEVEN-core | Completado | 300+ entidades, relaciones jerárquicas |
| Procesador de libros multi-formato | Completado | PDF, DOCX, EPUB, PPTX, XLSX via MarkItDown |
| Tab IA en NEVEN Studio | Media | Consolidar funcionalidad AI dispersa |
| Data Lab Python/Julia | Media | Soporte multi-lenguaje (actualmente solo R) |
| Probar instalador en máquina limpia | Alta | Pendiente |

------------------------------------------------------------------------

*NEVEN — 536 tests. 186 nombres registrados en Excel, 117 en el Asistente. RAG Engine. R + Julia + Python + Quarto.*
*BukloLAB — Team Vikingos — SKÅL!*
