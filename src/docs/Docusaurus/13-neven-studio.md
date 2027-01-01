---
id: neven-studio
title: "Capitulo 13 - NEVEN Studio Standalone"
sidebar_label: 13. NEVEN Studio
sidebar_position: 13
---

# Capitulo 13: NEVEN Studio Standalone

**Disponible desde:** Julio 2026

NEVEN Studio Standalone es el modo de operación de NEVEN **sin Microsoft Excel**. Abre una interfaz web completa en el navegador del sistema que permite ejecutar análisis estadísticos, cargar datos y usar el catálogo de funciones Data Lab — todo sin necesitar una licencia de Excel.

---

## 13.1 Arranque rápido

```
1. Doble clic en:   C:\NEVEN\taskpane\NEVEN Studio.vbs
2. Se abre el navegador en:  http://localhost:5555
3. Listo.
```

---

## 13.2 Pestañas del Studio

La barra de pestañas tiene ocho pestañas de trabajo, más el engranaje de configuración y la ayuda:

| Pestaña | Función |
|:---|:---|
| **Data Studio** | Carga de archivos CSV, Parquet, JSON → tabla `dataset` |
| **Data Lab** | Análisis punto-y-clic sin código (33 envoltorios `.Studio` de R) |
| **Data IA** | Integración con un modelo local o en la nube para interpretar resultados |
| **Econometría** | Flujos econométricos guiados |
| **Presentaciones** | Creador de presentaciones a partir de los resultados |
| **Run Script** | Editor de código R / Julia / Python con ejecución directa |
| **Visor** | Visor de resultados y gráficos |
| **Audiolibros** | Conversión de EPUB y PDF a M4B |

> **Congelado:** el asistente «Crear función NEVEN» de la pestaña Data IA no aparece. La clave
> `TaskPane.creadorFunciones` de `neven-config.json` vale `false` por defecto. Lo que se entrega en su
> lugar es el skill de agente `neven-crear-funcion`, que el usuario agrega al agente de IA que ya
> utiliza (ver `skills/neven-crear-funcion/COMO_USAR_CON_TU_AGENTE.md`).

---

## 13.3 Data Lab

El Data Lab expone el catálogo de funciones analíticas de NEVEN mediante una interfaz guiada.

### Flujo de uso

```
1. Cargar datos
   Data Studio → "Cargar archivo" → seleccionar CSV / Parquet / JSON
   (o enviar desde Excel via Bridge)

2. Seleccionar función
   Data Lab → dropdown "Familia" → lista de funciones

3. Asignar columnas a roles
   Panel de columnas: clic en columna → clic en rol (X, Y, T, ID)

4. Configurar parámetros
   Controles automáticos según tipo (spinner, checkbox, dropdown)

5. Ejecutar
   Clic en "Ejecutar análisis"

6. Ver resultados
   Slots tipificados: tablas, gráficos HTML, escalares, vectores
```

### Familias disponibles

| Familia | Código | Funciones |
|:---|:---|:---|
| Análisis de Datos | **AD** | K-Medias, Componentes Principales (PCA), Clustering Jerárquico |
| Regresión | **RG** | Lineal, Logística, Árbol de Decisión, Datos Panel, Poisson, Series de Tiempo, SVM, Tobit |
| Conjuntos de Datos | **DS** | Wooldridge (115 datasets de econometría) |
| Text Mining | **TM** | Análisis de texto (PDF, DOCX, TXT) |
| Mis Funciones | **UC** | Plantillas para funciones personalizadas |

### Resultados (Slots)

Los resultados se presentan en secciones tipificadas:

| Tipo | Presentación |
|:---|:---|
| `table` | Tabla HTML con scroll |
| `html` | Gráfico interactivo Plotly en iframe |
| `scalar` | Valor en `<pre>` |
| `vector` | Lista en `<pre>` |

Los resultados **Tier 1** aparecen expandidos por defecto.
Los resultados **Tier 2** aparecen en la sección "Detalles técnicos" colapsada.

---

## 13.4 Run Script

Ejecuta código directamente en los motores de lenguaje.

```
Pestaña "Run Script"
  → Seleccionar lenguaje: R | Julia | Python
  → Escribir código
  → Clic "Ejecutar"
  → Ver resultado
```

**Ejemplo R:**
```r
df <- data.frame(x = 1:5, y = c(2,4,5,4,5))
cor(df$x, df$y)
```

**Ejemplo Python:**
```python
import duckdb
conn = duckdb.connect()
conn.execute("SELECT COUNT(*) FROM dataset").fetchone()
```

---

## 13.5 Data Studio

Permite cargar datos al `dataset` activo que usa el Data Lab.

| Formato | Soporte |
|:---|:---|
| CSV | Si - Auto-detección de separador y encoding |
| Parquet | Si |
| JSON | Si (array de objetos) |
| Excel (via Bridge) | Si - Desde NEVEN para Excel |

Los datos se almacenan en **DuckDB in-memory** como la tabla `dataset`.

La carga desde Excel (`/api/load`) rechaza los encabezados repetidos, sin distinguir mayúsculas. El panel muestra el error con los nombres repetidos y la tabla `dataset` anterior se conserva. Tras **Leer de Excel**, el panel escucha `onChanged` y `onCalculated` de la hoja y recarga la tabla cuando cambia el contenido del rango, incluidas las ediciones que no alteran la longitud del valor. El botón de desvincular da de baja esos manejadores.

---

## 13.6 Text Mining con IA

La función **TM → Text Analysis** produce:

1. **Estadísticas léxicas** — total palabras, vocabulario, riqueza léxica
2. **Análisis de sentimiento** — positivo / neutro / negativo
3. **Resumen contextual (IA)** — generado por LMStudio (si está activo)
4. **Resumen extractivo (TF-IDF)** — top N oraciones por relevancia
5. **Gráfico de frecuencias** — barras horizontales Plotly
6. **Nube de palabras** — espiral de Arquímedes con Plotly

### Configurar LMStudio

En `C:\NEVEN\neven-config.json`:

```json
"AI": {
  "enabled": true,
  "provider": "lmstudio",
  "model": "nvidia/nemotron-3-nano-4b",
  "endpoint": "http://localhost:1234/v1/chat/completions",
  "maxTokens": 1000,
  "temperature": 0.3,
  "timeout": 120
}
```

Si LMStudio no está corriendo, el slot de resumen IA simplemente no aparece — los demás resultados funcionan normalmente.

---

## 13.7 Agregar funciones propias

Cualquier usuario puede agregar sus propias funciones al catálogo Data Lab con dos archivos:

**Archivo 1: `MiFuncion.Studio.R`**
```r
MiFuncion.Studio <- function(data_X, Param1 = 3L) {
  resultado <- list(
    tabla = mi_analisis(data_X),
    valor = 42.5
  )
  tier_map <- c(tabla = 1L, valor = 2L)
  return(r_object_to_slots(resultado, tier_map = tier_map))
}
```

**Archivo 2: `MiFuncion.json`**
```json
{
  "id": "MiFuncion",
  "family": "UC",
  "family_label": "Mis Funciones",
  "name": "Mi Análisis",
  "description": "Descripción breve.",
  "languages": ["r"],
  "function_name": "MiFuncion.Studio",
  "file": "MiFuncion.Studio.R",
  "variable_roles": {
    "X": { "label": "Variables", "types": ["numeric"], "multiple": true, "required": true }
  },
  "parameters": [
    { "name": "Param1", "label": "Parámetro", "type": "integer", "default": 3, "tier": 1 }
  ]
}
```

Copiar ambos archivos a `C:\NEVEN\functions\` y reiniciar NEVEN Studio.

Ver guía completa: `C:\NEVEN\functions\COMO_AGREGAR_FUNCIONES.md`

---

## 13.8 Diferencias con NEVEN para Excel

| Característica | NEVEN Excel | NEVEN Studio |
|:---|:---:|:---:|
| Requiere Excel | Si | No |
| Funciones como fórmulas `=R.func()` | Si | No |
| Data Lab punto-y-clic | No | Si |
| Run Script (R/Julia/Python) | Parcial | Si |
| Carga de archivos CSV/Parquet | No | Si |
| AI / LMStudio integration | Parcial | Si |
| WebView2 Viewer | Si | No |
| Pluto.jl Notebooks | Si | No |
| Quarto Reportes | Si | No |
| Ribbon COM nativo | Si | No |
| Mismos motores R/Julia/Python | Si | Si |
| Mismos binarios C++ | Si | Si |

Ambos modos se instalan juntos — la misma instalación en `C:\NEVEN\` sirve para los dos.

---

## 13.9 Sistema de Aliases

NEVEN permite invocar funciones usando nombres cortos (aliases) en lugar del nombre completo. Esto simplifica el uso desde Excel y el Studio.

### Ejemplos de aliases

| Alias | Funcion real | Uso |
|:---|:---|:---|
| `ACP` | `AD_ACP.C` | Analisis de Componentes Principales |
| `KMeans` | `AD_KMeans.C` | Clustering K-Medias |
| `RegLineal` | `RG_Lineal.C` | Regresion Lineal |
| `Logistica` | `RG_Logistica.C` | Regresion Logistica |
| `PanelData` | `RG_Panel.C` | Datos de Panel |

### Uso en Excel

```
=R.ACP(A1:D20)                    Equivale a =R.AD_ACP.C(A1:D20)
=NevenX.R("KMeans", A1:D20, 3)    Equivale a =NevenX.R("AD_KMeans.C", A1:D20, 3)
```

### Uso en NEVEN Studio

En el Data Lab, el dropdown de funciones muestra tanto el nombre completo como los aliases disponibles.

### Donde se definen los aliases

Los aliases se definen en dos lugares:

1. **Dispatcher R:** `C:\NEVEN\functions\R4XCL-0-NevenX.R` → tabla `.neven_aliases`
2. **Sidecar de aliases:** `C:\NEVEN\functions\aliases.json` (el servidor HTTP lo lee para el Tab Ayuda)

Para agregar un nuevo alias, modificar ambos archivos. Ver guia completa en:
`src/docs/CONTRATO_FUNCIONES.md`, seccion 7.

---

## 13.10 Troubleshooting

**El Studio no carga:**
- Verificar que Python este instalado
- Usar el boton "Iniciar Servidor" en el Ribbon (grupo Studio)

**Data Lab no muestra funciones:**
- Verificar que los archivos .json esten en `C:\NEVEN\functions\`
- Reiniciar el servidor HTTP

**Run Script no ejecuta:**
- Verificar que el motor correspondiente este activo en `neven-config.json`

---

## 13.11 Tab Settings — Configurador de Perfiles AI y Conexiones DB

**Disponible desde:** Agosto 2026

El Tab Settings permite configurar NEVEN sin editar archivos JSON manualmente. Es accesible desde la pestaña "Settings" en NEVEN Studio.

### Sub-tabs disponibles

| Sub-tab | Función |
|:---|:---|
| **Motor IA** | Gestionar perfiles de proveedores AI (OpenAI, Claude, Azure, Ollama, LM Studio) |
| **Conexiones DB** | Gestionar conexiones a bases de datos (PostgreSQL, MySQL, SQL Server, SQLite, DuckDB) |
| **Prompts** | Editar prompts de IA por categoría |

### Motor IA — Perfiles múltiples

NEVEN soporta múltiples perfiles de IA. Solo uno puede estar activo a la vez.

**Proveedores soportados:**

| Proveedor | Modelos | Notas |
|:---|:---|:---|
| OpenAI | gpt-4o, gpt-4-turbo, gpt-3.5-turbo | Requiere API key |
| Azure OpenAI | Configurable | Requiere endpoint + API key |
| Anthropic | claude-3-5-sonnet, claude-3-opus | Requiere API key |
| Ollama | Modelos locales | Gratis, local, sin API key |
| LM Studio | Modelos locales | Gratis, local, sin API key |

**Flujo de uso:**

```
1. Settings → Motor IA
2. Clic "Nuevo Perfil"
3. Seleccionar proveedor
4. Completar credenciales
5. Clic "Probar Conexión" (verificar)
6. Clic "Guardar"
7. Seleccionar perfil → radio button para activarlo
```

### Conexiones DB — Múltiples conexiones

Gestiona conexiones a bases de datos para el Data Studio y consultas SQL.

**Bases de datos soportadas:**

| Tipo | Puerto default | Notas |
|:---|:---|:---|
| PostgreSQL | 5432 | Requiere host/user/password |
| MySQL | 3306 | Requiere host/user/password |
| SQL Server | 1433 | Windows Auth o SQL Auth |
| SQLite | — | Solo ruta al archivo .db |
| DuckDB | — | Solo ruta al archivo .duckdb |

**Flujo de uso:**

```
1. Settings → Conexiones DB
2. Clic "Nueva Conexión"
3. Seleccionar tipo de BD
4. Completar datos de conexión
5. Clic "Probar Conexión"
6. Clic "Guardar"
```

### Seguridad de credenciales

Las credenciales sensibles (API keys, passwords de BD) se almacenan en **Windows Credential Manager**, no en el archivo JSON. Esto significa:

- Las credenciales están encriptadas por Windows
- El archivo `neven-config.json` solo contiene referencias (IDs)
- Si alguien copia el JSON, no obtiene las credenciales

### Migración automática

Si tienes un `neven-config.json` del formato anterior (v1), NEVEN lo migra automáticamente:

1. Detecta el formato v1
2. Mueve la API key al Credential Manager
3. Crea un perfil "migrated" con los datos existentes
4. Preserva las secciones legacy (WebView2, TaskPane)

### Archivos de configuración

| Archivo | Contenido |
|:---|:---|
| `C:\NEVEN\neven-config.json` | Perfiles AI/DB (sin credenciales) |
| `C:\NEVEN\prompts\*.txt` | Prompts editables |
| `C:\NEVEN\prompts\prompts_config.json` | Categorías de prompts |
| Windows Credential Manager | API keys y passwords |

---

## 13.12 API de Configuración (Endpoints HTTP)

El servidor HTTP expone endpoints para gestionar la configuración programáticamente.

### Perfiles de IA

| Método | Endpoint | Descripción |
|:---|:---|:---|
| GET | `/api/config/ai-profiles` | Lista todos los perfiles |
| GET | `/api/config/ai-profiles/{id}` | Obtener perfil específico |
| POST | `/api/config/ai-profiles` | Crear nuevo perfil |
| POST | `/api/config/ai-profiles/{id}` | Actualizar perfil |
| POST | `/api/config/ai-profiles/{id}/delete` | Eliminar perfil |
| POST | `/api/config/ai-profiles/{id}/activate` | Activar perfil |
| POST | `/api/config/ai-profiles/{id}/test` | Probar conexión |

### Conexiones de BD

| Método | Endpoint | Descripción |
|:---|:---|:---|
| GET | `/api/config/db-connections` | Lista todas las conexiones |
| GET | `/api/config/db-connections/{id}` | Obtener conexión específica |
| POST | `/api/config/db-connections` | Crear nueva conexión |
| POST | `/api/config/db-connections/{id}` | Actualizar conexión |
| POST | `/api/config/db-connections/{id}/delete` | Eliminar conexión |
| POST | `/api/config/db-connections/{id}/activate` | Activar conexión |
| POST | `/api/config/db-connections/{id}/test` | Probar conexión |

### Metadata y utilidades

| Método | Endpoint | Descripción |
|:---|:---|:---|
| GET | `/api/config/providers` | Lista proveedores AI y modelos |
| GET | `/api/config/db-types` | Lista tipos de BD y puertos default |
| GET | `/api/config/prompts` | Lista prompts por categoría |
| GET | `/api/config/prompts/{id}` | Obtener contenido de prompt |
| POST | `/api/config/prompts` | Guardar prompt (backup automático) |
| POST | `/api/config/reload` | Recargar configuración desde archivo |

### Ejemplo de uso con curl

```bash
# Listar perfiles de IA
curl http://localhost:5555/api/config/ai-profiles

# Activar un perfil
curl -X POST http://localhost:5555/api/config/ai-profiles/openai-default/activate

# Probar conexión de BD
curl -X POST http://localhost:5555/api/config/db-connections/postgres-local/test
```

---

## 13.13 Tab Ayuda — Documentación y Recursos

**Disponible desde:** Agosto 2026

El Tab Ayuda centraliza el acceso a la documentación y recursos de NEVEN directamente desde el TaskPane, sin necesidad de usar el Ribbon.

### Contenido del Tab

| Sección | Descripción |
|:---|:---|
| **Documentación** | Abre el manual de NEVEN (22 capítulos) en el visor |
| **Diccionario de Funciones** | Catálogo de las funciones registradas, con ejemplos ejecutables |
| **Videos Tutoriales** | Enlaces a demos y tutoriales (cuando disponibles) |
| **Acerca de** | Versión, autor, licencia y créditos |

### Acceso a la documentación

```
NEVEN Studio → Tab "Ayuda"
  → Clic "Abrir Documentación"
  → Se abre neven-docs.html en el visor WebView2
```

La documentación incluye:
- Guía de instalación
- Arquitectura del sistema
- Referencia de funciones R/Julia/Python
- Guía de NEVEN Studio
- Sistema de ontologías
- Troubleshooting

### Diccionario de funciones

El diccionario permite buscar funciones por nombre o categoría:

| Familia | Ejemplos |
|:---|:---|
| **AD** (Análisis de Datos) | ACP, KMeans, Clustering |
| **RG** (Regresión) | Lineal, Logística, Tobit, Panel |
| **ST** (Series de Tiempo) | ARIMA, VAR, Cointegración |
| **TM** (Text Mining) | WordCloud, Sentimiento, N-gramas |

Cada función muestra:
- Sintaxis y parámetros
- Ejemplo con datos dummy
- TipoOutput disponibles

### Acerca de NEVEN

Muestra información del sistema:

```
NEVEN v2.3
Motores: R 4.6.1 | Julia 1.12.6 | Python 3.12.10
Autor: Minor Bonilla Gómez
Universidad de Costa Rica — Tesis de Maestría
Licencia: GPL v3 (core) / Comercial (Studio)
```

### Relación con el Ribbon

El Tab Ayuda reemplaza los botones "Documentación" y "Acerca de" del Ribbon, permitiendo un Ribbon más limpio enfocado en acciones frecuentes.

| Antes (Ribbon) | Ahora (TaskPane) |
|:---|:---|
| Botón "Documentación" | Tab Ayuda → Documentación |
| Botón "Acerca de" | Tab Ayuda → Acerca de |

---

## 13.14 Tab Notebooks — Gestión de Pluto.jl

**Disponible desde:** Agosto 2026

El Tab Notebooks (dentro de Settings) centraliza la gestión de notebooks Pluto.jl que antes requería múltiples botones en el Ribbon.

### Controles disponibles

| Control | Función |
|:---|:---|
| **Estado Pluto** | Indicador verde/rojo del servidor Pluto |
| **Iniciar Pluto** | Arranca el servidor de notebooks reactivos |
| **Detener Pluto** | Apaga el servidor Pluto |
| **Biblioteca** | Lista de notebooks disponibles en `C:\NEVEN\notebooks\` |

### Biblioteca de notebooks

La biblioteca muestra los notebooks `.jl` disponibles:

| Notebook | Descripción |
|:---|:---|
| `intro_julia.jl` | Introducción a Julia desde Excel |
| `analisis_datos.jl` | Pipeline de análisis con DataFrames |
| `visualizacion.jl` | Gráficos interactivos con Plots.jl |
| `econometria.jl` | Modelos econométricos |
| ... | (15 notebooks incluidos) |

### Flujo de uso

```
1. Settings → Notebooks
2. Verificar estado (indicador)
3. Si está apagado: clic "Iniciar Pluto"
4. Seleccionar notebook de la lista
5. Clic "Abrir" → se abre en WebView2
```

### Relación con el Ribbon

El Tab Notebooks reemplaza los botones "Biblioteca" y "Detener" del grupo Notebooks en el Ribbon. Solo el botón "Pluto.jl" (inicio rápido) permanece en el Ribbon.

| Antes (Ribbon) | Ahora (TaskPane) |
|:---|:---|
| Botón "Biblioteca" | Settings → Notebooks → Lista |
| Botón "Detener" | Settings → Notebooks → Detener Pluto |
| Botón "Pluto.jl" | **Permanece en Ribbon** (inicio rápido) |

---

## 13.15 Controles de Motores en Settings

**Disponible desde:** Agosto 2026

Los toggles para habilitar/deshabilitar motores de lenguaje al inicio ahora están en el Tab Settings, en lugar del Ribbon.

### Controles disponibles

| Control | Función |
|:---|:---|
| **Toggle R** | Habilita/deshabilita R al arrancar Excel |
| **Toggle Julia** | Habilita/deshabilita Julia al arrancar Excel |
| **Toggle Python** | Habilita/deshabilita Python al arrancar Excel |
| **Estado motores** | Indicadores verde/rojo de conexión |

### Cuándo deshabilitar un motor

- **R deshabilitado:** Si solo usas Python/Julia y quieres arranque más rápido
- **Julia deshabilitada:** Si no necesitas notebooks Pluto ni funciones Julia
- **Python deshabilitado:** Si solo trabajas con R (estadística clásica)

### Persistencia

Los cambios se guardan en `neven-config.json`:

```json
{
  "Engines": {
    "R": { "enabled": true },
    "Julia": { "enabled": false },
    "Python": { "enabled": true }
  }
}
```

Los cambios toman efecto en el próximo reinicio de Excel.

### Relación con el Ribbon

Los toggles R/Julia/Python se movieron del Ribbon al TaskPane para simplificar la interfaz. El Ribbon conserva solo los botones de uso frecuente.

| Antes (Ribbon) | Ahora (TaskPane) |
|:---|:---|
| Toggle "R" | Settings → Motores → Toggle R |
| Toggle "Julia" | Settings → Motores → Toggle Julia |
| Toggle "Python" | Settings → Motores → Toggle Python |
| Botón "Estado" | Settings → Motores → Indicadores |

---

## 13.16 Tab Audiolibros — Conversión de Documentos a Audio

**Disponible desde:** Agosto 2026

El Tab Audiolibros permite convertir documentos PDF en audiolibros M4B de alta calidad utilizando Edge TTS. El proceso es de dos pasos para permitir revisión y edición del contenido antes de la síntesis de voz.

### Flujo de trabajo

```
Paso 1: PDF → Markdown
  1. Cargar archivo PDF (arrastrar o clic en "Subir PDF")
  2. Clic "1) Convertir a Markdown"
  3. Revisar y editar el contenido en el editor de texto
  4. (Opcional) Guardar el Markdown editado

Paso 2: Markdown → M4B
  1. Seleccionar voz (40+ voces en 8 regiones)
  2. Ajustar velocidad de lectura (0.5x - 2.0x)
  3. Probar la voz con texto personalizado (botón "Probar")
  4. Clic "2) Generar Audiolibro (M4B)"
  5. Esperar procesamiento (muestra progreso por capítulo)
  6. Descargar el archivo M4B resultante
```

### Por qué dos pasos

El pipeline de dos pasos tiene beneficios importantes:

| Beneficio | Descripción |
|:---|:---|
| **Control de calidad** | El usuario revisa el Markdown antes de sintetizar |
| **Corrección de errores OCR** | PDFs escaneados pueden tener errores que se corrigen en el Markdown |
| **Edición de contenido** | Se pueden eliminar índices, notas al pie, o secciones no deseadas |
| **Reutilización** | El Markdown se puede guardar y regenerar el audio con diferentes voces |

### Voces disponibles

El selector incluye 40+ voces organizadas por región con banderas emoji:

| Región | Voces | Notas |
|:---|:---|:---|
| 🇺🇸 USA | 12 voces | Jenny, Guy, Aria, Eric, etc. |
| 🇬🇧 UK | 4 voces | Sonia, Ryan, Libby, Mia |
| 🇦🇺 Australia | 4 voces | Natasha, William, Freya, Kim |
| 🇮🇪 Irlanda | 2 voces | Emily, Connor |
| 🇮🇳 India | 3 voces | Neerja, Prabhat, Aarav |
| 🇪🇸 España | 4 voces | Elvira, Álvaro, etc. |
| 🇲🇽 México | 2 voces | Dalia, Jorge |
| 🇨🇴 Colombia | 2 voces | Salomé, Gonzalo |
| 🇦🇷 Argentina | 2 voces | Elena, Tomas |
| 🇨🇱 Chile | 2 voces | Catalina, Lorenzo |
| 🇨🇷 Costa Rica | 2 voces | María, Juan |
| 🇵🇪 Perú | 2 voces | Camila, Alex |
| 🇻🇪 Venezuela | 2 voces | Paola, Sebastián |

### Preview de voz

El botón "Probar" permite escuchar una muestra de 5 segundos de la voz seleccionada:

```
1. Seleccionar voz del dropdown
2. (Opcional) Escribir texto personalizado en el campo
3. Clic "Probar"
4. Se reproduce un audio de muestra en el navegador
```

### Servidor de Audiolibros

El módulo de audiolibros usa un servidor Python separado en el puerto 5557 (configurable en `neven-config.json`, clave `Audiobook.port`).

**Iniciar el servidor:**
```
Opción 1: Botón "Iniciar Servidor" en el Tab Audiolibros
Opción 2: Manualmente: python C:\NEVEN\Audiobook\neven_audiobook_server.py
```

**Verificar estado:**
El indicador junto a "Iniciar Servidor" muestra:
- 🟢 Verde: Servidor activo
- 🔴 Rojo: Servidor detenido

### Requisitos técnicos

| Componente | Requisito |
|:---|:---|
| Python | 3.12.10 con pip |
| Dependencias | edge-tts, pydub, flask, flask-cors |
| FFmpeg | Requerido por pydub para generar M4B |
| Puerto | 5557 (configurable) |

### Archivos generados

| Archivo | Ubicación | Descripción |
|:---|:---|:---|
| `*.md` | `C:\NEVEN\Audiobook-Outputs\output` | Markdown extraído |
| `*.m4b` | `C:\NEVEN\Audiobook-Outputs\output` | Audiolibro final |
| Chunks temporales | `%TEMP%\audiobook\` | Se eliminan automáticamente |

### Troubleshooting

**El servidor no inicia:**
- Verificar que Python esté instalado
- NEVEN no instala paquetes de Python. Studio nombra los que faltan al pulsar Iniciar; instalarlos es una acción del usuario, desde una celda con `=P.Instalar("edge-tts pydub flask flask-cors")` o con `pip install edge-tts pydub flask flask-cors`
- Verificar que el puerto 5557 no esté en uso

**El preview de voz no funciona:**
- Verificar conexión a internet (Edge TTS requiere conexión)
- Verificar que el navegador permita reproducción de audio

**El M4B no se genera:**
- Verificar que FFmpeg esté instalado y en el PATH
- Verificar espacio en disco suficiente

---

*Documentación actualizada: Agosto 2026*

*NEVEN Studio Standalone — Julio 2026*
*Universidad de Costa Rica — Tesis de Maestría*
