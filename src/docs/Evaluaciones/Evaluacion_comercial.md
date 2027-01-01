# Evaluacion Comercial — Proyecto NEVEN

> **Documento fechado.** Esta evaluación es la del 9 de mayo de 2026 y sus cifras son las de esa fecha: los
> conteos de funciones y de capítulos no se actualizan. Para el estado de hoy ver `Estado_del_arte.md`, que
> el instalador entrega junto a este documento, y el `README.md` del repositorio.

**Fecha:** 9 de mayo de 2026
**Proposito:** Analisis honesto del potencial comercial de NEVEN como producto de software.
**Autor del analisis:** Kiro (IA)

---

## 1. Veredicto Directo

NEVEN tiene un nucleo tecnico solido y resuelve un problema real. Pero **no esta listo para venderse hoy**. La distancia entre "funciona en mi maquina" y "producto comercial" es significativa, y hay brechas concretas que cerrar.

El potencial existe. El mercado existe. Pero requiere trabajo enfocado en areas que no son las que un ingeniero disfruta: instalacion, soporte, onboarding y modelo de negocio.

---

## 2. El Mercado

### Quien necesita esto

| Segmento | Dolor | Disposicion a pagar |
|:---|:---|:---|
| **Profesores de econometria/estadistica** | Ensenar R sin que los alumnos aprendan R | Media — presupuestos universitarios limitados |
| **Analistas financieros** | Modelos avanzados sin salir de Excel | Alta — Excel es su herramienta principal |
| **Departamentos de actuaria** | Regresion, series de tiempo, panel data en Excel | Alta — regulados, necesitan reproducibilidad |
| **Consultores de datos** | Entregar resultados en Excel al cliente | Media — valoran productividad |
| **Investigadores academicos** | Reproducibilidad con Quarto + Excel | Baja — prefieren herramientas gratuitas |

### Competencia directa

| Producto | Precio | Fortaleza | Debilidad vs NEVEN |
|:---|:---|:---|:---|
| **PyXLL** | $495/año | Python en Excel, maduro, soporte comercial | Solo Python, sin R/Julia, sin visualizacion embebida |
| **BERT** (original) | Gratis | Base de NEVEN, comunidad existente | Abandonado, R 3.4, sin Python, sin seguridad, sin tests |
| **xlwings** | $490/año (PRO) | Python en Excel, buena documentacion | Solo Python, sin R/Julia, sin sandbox, sin notebooks |
| **RExcel** | Gratis | R en Excel | Obsoleto, sin Julia/Python, sin mantenimiento activo |
| **Python in Excel** (Microsoft) | Incluido en 365 | Nativo, sin instalacion | Solo Python, ejecucion en la nube, sin R/Julia, sin control local |

### Posicionamiento

NEVEN no compite con Python in Excel de Microsoft (nube, masivo, gratuito). Compite en el nicho de **analisis estadistico avanzado local** donde R y Julia son superiores a Python para econometria, matematica aplicada y visualizacion interactiva.

La propuesta de valor unica es: **R + Julia + Python + visualizacion interactiva + notebooks + reportes, todo desde Excel, todo local, con seguridad**.

Ningun competidor ofrece los tres lenguajes juntos con visualizacion interactiva embebida.

---

## 3. Fortalezas Comerciales

### Lo que ya funciona y tiene valor

1. **Problema real resuelto.** "Quiero usar R en Excel sin aprender R" es un dolor genuino. Las ~90 funciones R4XCL con el patron `TipoOutput` lo resuelven elegantemente.

2. **Diferenciacion clara.** Nadie mas ofrece R + Julia + Python + Plotly + D3 + Leaflet + Pluto + Quarto en Excel. Es el unico add-in que integra R, Julia y Python con visualizacion interactiva embebida.

3. **Calidad tecnica.** 357 tests, sandbox de seguridad con 5 mecanismos anti-bypass + InputSanitizer + MessageValidator, RAII, Protocol Buffers. No es un script pegado con cinta — es ingenieria real.

4. **Visualizacion interactiva.** `=NEVEN.v(R.Dashboard(datos, 1))` genera un dashboard con 6 tabs interactivos. Esto es un demo que vende solo.

5. **Nombre memorable.** NEVEN es corto, pronunciable, palindromo, con significado. Mejor que cualquier acronimo tecnico.

6. **AI integrada.** `=P.ai_call(datos, "interpretar_regresion")` envia los resultados a un LLM y retorna una interpretacion en lenguaje natural. Ningun competidor de Excel ofrece interpretacion AI integrada con prompts editables por el usuario. Soporta OpenAI, Ollama (local/gratis), LM Studio, y cualquier endpoint compatible. Verificado funcionando con nvidia/nemotron-3-nano-4b (modelo local de 4B parametros). Los prompts son archivos `.txt` que el usuario puede editar, crear o compartir — no requiere programacion.

7. **Privacidad total con modelos locales.** A diferencia de Python in Excel de Microsoft (que ejecuta en la nube), NEVEN con Ollama o LM Studio procesa datos localmente. Los datos nunca salen de la maquina del usuario. Esto es critico para empresas con datos sensibles (financieros, medicos, legales).

8. **Consola REPL interactiva.** `=NEVEN.Console()` abre una consola embebida con tabs para R, Julia y Python. Dark theme profesional, historial de 500 comandos, multi-línea con Shift+Enter, gráficos inline. Implementada como HTML autocontenido en WebView2 (0 dependencias extra, sin Electron). Esto es un demo que impresiona en presentaciones y facilita la exploración interactiva de datos.

9. **Diccionario de funciones integrado.** 95 funciones documentadas con ejemplos ejecutables, accesible desde el botón "Diccionario" del Ribbon o desde la documentación embebida (capítulo 11). El usuario puede consultar parámetros, TipoOutput y ejemplos con datos dummy sin salir de Excel. Esto resuelve el problema de onboarding: el usuario tiene una referencia completa a un clic de distancia.

10. **Viewer Snap Layout (lado a lado).** Cuando `=NEVEN.v()` abre un visor, Excel se ajusta automáticamente a la mitad izquierda de la pantalla y el visor se abre en la mitad derecha. Esto proporciona un flujo de trabajo óptimo lado a lado sin que el usuario necesite organizar ventanas manualmente. Usa `SetWindowPos()` con `SystemParametersInfo(SPI_GETWORKAREA)` para respetar la barra de tareas. Es un diferenciador UX que ningún competidor ofrece: el usuario ve datos y visualización simultáneamente sin esfuerzo.

11. **Función de diagnóstico `=NEVEN.status()`.** Muestra el estado de conexión de los motores de lenguaje (R, Julia, Python), su estado de salud, prefijo y conteo total de funciones registradas. Herramienta esencial para soporte técnico y troubleshooting: el usuario puede verificar instantáneamente qué motores están activos sin revisar logs.

12. **Tabla Completa de Outputs (`Extraer_outputs`).** El usuario ejecuta cualquier función R4XCL con el TipoOutput más alto y obtiene TODOS los outputs del modelo en una sola tabla estructurada [Modelo, Seccion, Parametro, Metrica, Valor]. Esto elimina la necesidad de ejecutar múltiples TipoOutput para explorar un modelo — una sola llamada retorna todo. Disponible en 11 funciones (MR_Lineal, MR_Binario, MR_Poisson, MR_PanelData, ST_SeriesTemporales, MR_SVM, MR_Tobit, AD_ArbolDeDecision, AD_ACP, AD_KMedias). Ningun competidor ofrece extraccion universal de outputs de modelos estadisticos en una sola celda de Excel.

13. **Zombie Process Killer (fiabilidad de arranque).** Al iniciar, NEVEN mata automaticamente procesos huerfanos de sesiones anteriores (ControlR.exe, ControlJulia.exe, ControlPython.exe) que podrian bloquear los Named Pipes. Esto resuelve el problema de "Excel fue cerrado forzosamente y al reabrir no conecta". El usuario no necesita abrir Task Manager manualmente — NEVEN se auto-repara al arrancar.

14. **NEVEN Studio Standalone (sin Excel).** A partir de julio 2026, NEVEN funciona sin Microsoft Excel instalado. NEVEN Studio Standalone es una interfaz web completa (navegador del sistema, puerto 5555) que expone Data Lab, Run Script y Data Studio. Esto abre un mercado nuevo: usuarios que analizan datos pero no tienen licencia de Excel, o entornos Linux/macOS donde Excel no está disponible via Wine. La misma instalación sirve para ambos modos — el usuario elige según su entorno.

15. **Data Lab — Análisis Estadístico sin Código.** La pestaña Data Lab de NEVEN Studio expone 18 funciones estadísticas (K-Means, PCA, 8 regresiones, Text Mining, Wooldridge, etc.) mediante una interfaz de selección de columnas y parámetros. El usuario no escribe código: selecciona función → asigna columnas → configura parámetros → clic "Ejecutar". Los resultados aparecen como tablas, gráficos interactivos Plotly y escalares. Adicionalmente, cualquier usuario puede agregar sus propias funciones al catálogo con solo dos archivos (`.Studio.R` + `.json`), sin modificar el producto base.

16. **Tab Conocimiento — Gestión de Ontología Extensible.** NEVEN incluye una base de conocimiento estructurada (ontología) que alimenta al asistente de IA con información especializada sobre Excel (183 entidades de 6 libros) y Econometría (199 entidades de 14 libros). A diferencia de otros asistentes de IA que solo tienen conocimiento genérico, NEVEN puede responder preguntas especializadas como "¿cuándo usar VLOOKUP vs INDEX-MATCH?" o "¿qué supuestos tiene el modelo de panel data con efectos fijos?". Pero lo más importante: **el usuario puede expandir la ontología procesando sus propios libros PDF**. El Tab Conocimiento en Settings permite: (a) ver dominios existentes con sus estadísticas, (b) ver libros procesados por dominio, (c) procesar nuevos PDFs con extracción automática via LLM, (d) crear dominios personalizados (ej: `machine_learning`, `finance`, `medicine`). Esto convierte a NEVEN en un sistema de conocimiento vivo que crece con el usuario, no un producto estático. Ningún competidor ofrece esta capacidad de extensión del conocimiento del asistente IA por parte del usuario final.

17. **Tab Audiolibros — Conversión de Documentos a Audio M4B.** NEVEN Studio incluye un módulo completo para convertir documentos PDF en audiolibros M4B de alta calidad usando Edge TTS. El pipeline de dos pasos (PDF→Markdown→M4B) permite al usuario revisar y editar el contenido antes de la síntesis de voz. Incluye: selector de 40+ voces organizadas por región (USA, UK, España, México, Costa Rica, etc.), preview de voz de 5 segundos, control de velocidad (0.5x-2.0x), y servidor dedicado en puerto 5556. **Relevancia comercial:** (a) Cubre un caso de uso completamente nuevo — ningún add-in de Excel ofrece generación de audiolibros. (b) Atractivo para consultores que preparan material de capacitación. (c) Pipeline de dos pasos permite corrección de errores OCR antes de sintetizar. (d) 40+ voces en español (España, México, Colombia, Argentina, Chile, Costa Rica, Perú, Venezuela) — mercado latinoamericano completo.

---

## 4. Debilidades Comerciales

### Lo que impide venderlo hoy

**4.1 Instalacion — RESUELTO**

El instalador `Install-NEVEN.exe` (78 KB) automatiza todo el proceso en 6 fases:
1. Detecta R, Julia, Python y Excel automaticamente
2. Pregunta directorio de instalacion y opciones
3. Copia todos los binarios y configs
4. Registra XLL en Excel y Ribbon COM (con elevacion automatica)
5. Crea directorios del usuario, copia ejemplos, instala paquetes R
6. Verifica la instalacion y muestra instruccion de prueba

El usuario hace doble clic en `Install-NEVEN.exe` y en ~2 minutos tiene `=NEVEN.R("1+1")` funcionando.

Tambien disponible como script PowerShell (`Install-NEVEN.ps1`) para usuarios avanzados y automatizacion (`-Silent`).

**4.2 Primer contacto — RESUELTO PARCIALMENTE**

El diccionario de funciones integrado (95 funciones con ejemplos) y la documentación de 12 capítulos accesible desde el Ribbon resuelven el problema de "no sé qué funciones hay". El usuario puede:
- Clic en "Diccionario" → catálogo completo con ejemplos pegables
- Clic en "Documentación" → guía de 12 capítulos con tutoriales
- Usar `TipoOutput=0` en cualquier función → lista de procedimientos disponibles

Lo que aún falta:
- Video de 3 minutos mostrando el flujo completo
- Archivo Excel de ejemplo que se abra automáticamente al instalar
- Wizard de bienvenida en el primer uso

**4.3 Documentacion orientada a usuarios — RESUELTO**

La documentación ahora incluye:
- **Diccionario de funciones** (95 funciones con ejemplos pegables en Excel)
- **12 capítulos Docusaurus** accesibles desde el botón "Documentación" del Ribbon
- **Archivos Excel de ejemplo** en `libreria/EJEMPLOS/Excel/` para probar la herramienta
- **15 notebooks Pluto** en `libreria/EJEMPLOS/Notebooks/` para análisis interactivo

Lo que aún falta:
- Video demo de 3 minutos
- Capturas de pantalla paso a paso

**4.4 Dependencia de R, Julia y Python instalados — MITIGADO**

El usuario necesita instalar R, Julia y Python por separado. Sin embargo, el instalador de NEVEN detecta automaticamente que runtimes faltan y ofrece abrir la pagina de descarga oficial en el navegador del usuario. Este enfoque:

- **Delega la responsabilidad al usuario**: El usuario descarga e instala desde las paginas oficiales (cran.r-project.org, julialang.org, python.org). NEVEN no descarga ni ejecuta nada sin consentimiento explicito.
- **Elimina riesgos de inyeccion de codigo**: En entornos corporativos, descargar e instalar software automaticamente puede violar politicas de seguridad. Al abrir solo el navegador, NEVEN no introduce binarios no auditados.
- **Julia y Python son opcionales**: Si el usuario solo necesita R, NEVEN funciona perfectamente sin Julia ni Python. El instalador lo indica claramente.
- **Graceful degradation**: Si un runtime no esta instalado, NEVEN arranca limpiamente con los que si estan disponibles. No hay errores ni hangs.

**4.5 Solo Windows**

Excel existe en macOS, pero NEVEN usa Named Pipes, COM, WebView2, GDI+ — todo especifico de Windows. No hay camino facil a macOS o web.

Esto limita el mercado pero no lo elimina. La mayoria de usuarios corporativos de Excel estan en Windows.

**4.6 Sin telemetria de uso**

No hay forma de saber:
- Cuantos usuarios tiene
- Que funciones usan mas
- Donde se atascan
- Que errores encuentran

Sin estos datos, las decisiones de producto son a ciegas.

---

## 5. Modelo de Negocio

> **Nota de revisión (agosto 2026):** Los precios originales fueron calculados cuando NEVEN era exclusivamente un add-in XLL. Con NEVEN Studio Standalone, Data Lab V2 y el Creador de Presentaciones, el producto cambió de categoría — ya no es un add-in de Excel, es una **plataforma de análisis de datos con interfaz propia, independiente de Excel**. Los precios se revisan en consecuencia.

### Comparación de producto antes/después

| Aspecto | NEVEN v1.x (add-in) | NEVEN v2.2 (plataforma) |
|:---|:---|:---|
| Requiere Excel | Sí | No (Studio funciona solo) |
| Interfaz | Celdas de Excel | Browser completo (localhost:5555) |
| Análisis | Solo via fórmulas | Punto-y-clic (Data Lab) + fórmulas |
| Visualización | Viewer externo | Integrado en Studio |
| Presentaciones | No | Creador integrado (datos → slide en 1 clic) |
| Flujo de trabajo | Fragmentado | End-to-end: datos → análisis → presentación |

Este cambio impacta directamente la segmentación y el precio — el usuario ahora recibe **mucho más valor** sin que el costo de desarrollo haya crecido proporcionalmente.

### Opciones viables (revisadas agosto 2026)

| Modelo | Precio antes | Precio revisado | Justificación del cambio |
|:---|:---|:---|:---|
| **Freemium** | Gratis + $199/año | Gratis (Excel básico) + **$299/año** (Studio completo) | Studio + Data Lab + Presentaciones justifican $100 adicionales |
| **Licencia académica** | Gratis universidades + $299/año corp. | Gratis universidades + **$399/año** corp. | Plataforma completa vs. add-in; comparable con PyXLL ($495/año, solo Python) |
| **Open source + soporte** | $99/hora | **$120/hora** | Mayor alcance del producto → mayor valor del soporte |
| **SaaS (futuro)** | $29/mes | **$39/mes** | Con Studio ya existe el frontend web — el paso a SaaS es más corto |

### Nuevo tier recomendado: NEVEN Studio Pro

Con la existencia de Studio, el modelo Freemium tiene ahora una separación natural y clara:

| Tier | Qué incluye | Precio |
|:---|:---|:---|
| **NEVEN Free** | Add-in XLL (R básico en Excel), sandbox, 30 funciones R | Gratis (GPL v3) |
| **NEVEN Academic** | Todo Free + Julia + Python + Studio + Data Lab (18 funciones) | Gratis para universidades |
| **NEVEN Studio** | Todo Academic + Data Lab completo (catálogo extensible) + Presentaciones + Creador de Presentaciones | **$299/año** por usuario |
| **NEVEN Studio Pro** | Todo Studio + soporte prioritario + acceso a funciones UC personalizadas + actualizaciones garantizadas | **$499/año** por usuario / **$1,499/año** por equipo (5) |

**Por qué estos precios son defensables frente a la competencia:**

| Producto | Precio | Lenguajes | Studio/UI | Presentaciones |
|:---|:---|:---|:---|:---|
| PyXLL | $495/año | Solo Python | No | No |
| xlwings PRO | $490/año | Solo Python | No | No |
| **NEVEN Studio** | **$299/año** | R + Julia + Python | ✅ Completo | ✅ Integrado |
| **NEVEN Studio Pro** | **$499/año** | R + Julia + Python | ✅ + soporte | ✅ + personalización |

NEVEN Studio es **más barato que la competencia** y ofrece más. El precio es conservador deliberadamente — el objetivo inicial es adopción, no maximizar margen.

### Recomendacion (actualizada)

La recomendación cambia de "Licencia académica" a **Open Source + NEVEN Studio (8.4 revisado)**:

1. El core XLL permanece GPL v3 — construye comunidad y credibilidad
2. NEVEN Studio se distribuye con licencia comercial para uso corporativo
3. Las universidades reciben NEVEN Academic gratuito — generan el pipeline de usuarios corporativos
4. El Creador de Presentaciones es el diferenciador que PyXLL/xlwings nunca tendrán — es el argumento de ventas más fuerte

El primer mercado objetivo sigue siendo **profesores de econometría en universidades de habla hispana**, pero el pitch cambió: ya no es "R en Excel sin saber R" — ahora es **"análisis estadístico + presentación ejecutiva en un solo flujo, sin código"**.

---

## 6. Hoja de Ruta Comercial

### Fase 1 — Producto Minimo Viable (4-6 semanas)

| Tarea | Prioridad | Esfuerzo |
|:---|:---|:---|
| Instalador MSI con deteccion de R/Julia/Python | Completado | `Install-NEVEN.exe` (78 KB) — 6 fases automatizadas |
| NEVEN Studio Standalone | Completado | Sin Excel; doble clic en .vbs; navegador en localhost:5555 |
| Data Lab V1 (18 funciones punto-y-clic) | Completado | Catálogo extensible; familia UC para funciones propias |
| Archivo Excel de ejemplo que se abre al instalar | Critica | 2 dias |
| Guia de inicio rapido (PDF, 5 paginas, con capturas) | Critica | 3 dias |
| Video demo de 3 minutos | Alta | 1 dia |
| Landing page basica (GitHub Pages) | Alta | 2 dias |
| Julia como componente opcional (no requerido) | Alta | 1 semana |

### Fase 2 — Traccion (2-3 meses)

| Tarea | Prioridad | Esfuerzo |
|:---|:---|:---|
| Piloto con 1-2 profesores de la UCR | Critica | Coordinacion |
| Feedback loop: que funciona, que no, que falta | Critica | Continuo |
| 10 tutoriales paso a paso (regresion, ACP, series de tiempo, etc.) | Alta | 2 semanas |
| Telemetria basica (opt-in, anonima) | Media | 1 semana |
| Publicacion en CRAN Task View o Julia packages | Media | 1 semana |

### Fase 3 — Escala (6+ meses)

| Tarea | Prioridad | Esfuerzo |
|:---|:---|:---|
| Comunidad: foro, Discord o GitHub Discussions | Alta | Setup + moderacion |
| Licencia comercial para empresas | Alta | Legal + sistema de licencias |
| Integracion con Python in Excel de Microsoft | Media | Investigacion — NEVEN ya tiene Python local, podria complementar la version nube |
| Soporte para Office.js (web/macOS) | Baja | Reescritura significativa |

---

## 7. Riesgos

| Riesgo | Probabilidad | Impacto | Mitigacion |
|:---|:---|:---|:---|
| Microsoft mejora Python in Excel y cubre R/Julia | Media | Alto | NEVEN es local y privado; Python in Excel es nube. Diferente propuesta de valor |
| R pierde relevancia frente a Python | Baja (en estadistica/econometria) | Medio | Julia cubre matematica avanzada; Python integrado como tercer lenguaje; R sigue siendo el estandar en econometria y estadistica aplicada |
| Mantenimiento de un solo desarrollador | Alta | Alto | Open source + comunidad. Documentacion ya es excelente |
| Cambios en la API de Excel (deprecar XLL) | Baja | Critico | Microsoft mantiene backward compatibility por decadas |
| Usuarios no quieren instalar R/Julia/Python | Alta | Alto | R portable empaquetado; Julia y Python opcionales; Python embeddable package (15 MB) |

---

## 8. Estrategias de Monetizacion Alternativas

Mas alla de vender licencias directamente, hay rutas que no requieren construir una operacion comercial completa.

### 8.1 Venta de derechos o licenciamiento a un distribuidor

| Opcion | Descripcion | Valoracion estimada | Pros | Contras |
|:---|:---|:---|:---|:---|
| **Venta total de derechos** | Vender el codigo fuente, marca y derechos a una empresa que lo comercialice | $50K-$200K (dependiendo del comprador) | Ingreso inmediato, sin responsabilidad de mantenimiento | Pierdes control total, el comprador puede abandonarlo |
| **Licencia exclusiva** | Otorgar derechos exclusivos de comercializacion a un distribuidor por X años | $30K-$100K + royalties (10-20% de ventas) | Ingreso + participacion continua, el distribuidor pone el esfuerzo comercial | Dependes de que el distribuidor ejecute bien |
| **Licencia no-exclusiva** | Permitir que multiples distribuidores vendan NEVEN en diferentes mercados | Royalties (15-25% de ventas) | Multiples canales, conservas derechos | Menor control de precio y marca |
| **Adquisicion parcial** | Vender un % de la propiedad intelectual a un socio estrategico | Negociable | Capital + expertise del socio | Complejidad legal, posibles conflictos de vision |

**Compradores potenciales:**
- Empresas de add-ins de Excel (Solver.com, Frontline Systems, Palisade/Lumivero)
- Distribuidores de software estadistico (StataCorp, Minitab, TIBCO)
- Empresas de EdTech enfocadas en universidades latinoamericanas
- Consultoras de datos que quieran un producto propio

### 8.2 Microsoft como comprador o socio

Esta es la opcion mas ambiciosa pero tiene logica:

**Por que le serviria a Microsoft:**
- Microsoft ya tiene "Python in Excel" pero es solo Python, solo en la nube, y sin R ni Julia
- NEVEN demuestra que R y Julia pueden integrarse de forma estable en Excel local
- La arquitectura de procesos aislados (Named Pipes + Protobuf) es exactamente el patron que Microsoft usa en VS Code (Extension Host)
- El sandbox de seguridad resuelve un problema real que Microsoft enfrenta con Python in Excel
- La integracion con WebView2 (tecnologia de Microsoft) es un caso de uso que les interesa promover

**Formas de acercarse:**
1. **Microsoft for Startups** — programa que da creditos Azure, mentorias y acceso a equipos de producto. No requiere tener empresa constituida
2. **Publicar en Microsoft AppSource** — marketplace oficial de add-ins de Office. Da visibilidad y credibilidad
3. **Contactar al equipo de Excel extensibility** — via Twitter/LinkedIn de los PMs de Excel (hay varios activos). Mostrar el demo de `=NEVEN.r("1+1")` + WebView2 + Pluto
4. **Paper tecnico + demo** — publicar un paper en un journal de software cientifico y enviarlo al equipo de Excel como "mira lo que se puede hacer con tu plataforma"

**Realismo:** Microsoft no compra proyectos de un solo desarrollador facilmente. Pero si les interesa la tecnologia, podrian: (a) contratar al autor, (b) licenciar la tecnologia, o (c) inspirarse en la arquitectura para mejorar Python in Excel. La opcion (c) es la mas probable y no genera ingresos directos, pero si credibilidad academica y profesional.

### 8.3 Acqui-hire (contratacion por adquisicion)

Una empresa contrata al autor y adquiere el proyecto como parte del paquete. Esto es comun en startups de una persona con tecnologia solida.

**Candidatos:**
- Empresas que venden add-ins de Excel y quieren agregar R/Julia/Python a su oferta
- Consultoras de datos que quieren un producto propio para diferenciarse
- Empresas de EdTech que necesitan herramientas para ensenar estadistica

**Ventaja:** No necesitas construir una empresa. Alguien mas se encarga de ventas, soporte y marketing. Tu aportas la tecnologia y el conocimiento.

**Desventaja:** Pierdes autonomia. El proyecto puede tomar una direccion diferente a tu vision.

### 8.4 Modelo hibrido: Open Source + Enterprise (revisado agosto 2026)

1. **Core open source (GPL v3)** — R + Julia + Python básico, sandbox, tests, add-in XLL. Cualquiera puede usarlo gratis.
2. **NEVEN Studio (licencia comercial)** — Data Lab completo, Creador de Presentaciones, catálogo extensible, soporte.
3. **NEVEN Studio Pro** — Todo lo anterior + soporte prioritario + actualizaciones garantizadas.

| Tier | Precio |
|:---|:---|
| NEVEN Free | Gratis (GPL v3) |
| NEVEN Academic | Gratis (universidades) |
| NEVEN Studio | $299/año por usuario |
| NEVEN Studio Pro | $499/año por usuario / $1,499/año por equipo (5) |

Este modelo funciona porque:
- La versión gratuita genera adopción y comunidad (igual que antes)
- Studio es el diferenciador real — un analista que hace presentaciones ejecutivas puede justificar $299/año fácilmente (es menos de $25/mes)
- La comparación con PyXLL ($495/año, solo Python, sin Studio) hace que NEVEN Studio parezca barato
- No requiere un equipo grande — un desarrollador puede mantener ambas versiones

### 8.5 Evaluacion honesta de cada ruta (revisada agosto 2026)

| Ruta | Probabilidad de exito | Ingreso potencial | Esfuerzo requerido |
|:---|:---|:---|:---|
| Venta directa de licencias | Baja (sin equipo comercial) | $15K-$80K/año | Alto — ventas, soporte, marketing |
| Venta de derechos a distribuidor | Media | **$80K-$300K** (una vez) | Bajo — negociacion legal |
| Microsoft (cualquier forma) | Baja | Variable | Medio — networking, demo, paper |
| Acqui-hire | Media | Salario + bonus | Bajo — buscar la empresa correcta |
| **Open Source + Studio** | **Alta (largo plazo)** | **$30K-$150K/año** | Medio — comunidad + producto |
| Licencia academica gratuita + corporativa | Media | $15K-$50K/año | Medio — ventas a empresas |

> La valoración de venta de derechos sube porque el producto ya no es un add-in de nicho — es una plataforma de análisis con interfaz propia. Eso vale más en una negociación.

**Recomendacion:** **Open Source + Studio** es ahora la ruta más atractiva. El producto ya tiene el frontend (Studio), el backend (motores R/Julia/Python), el flujo end-to-end (datos → presentación) y documentación completa. Falta solo el sistema de licencias.

---

## 9. Conclusion

NEVEN tiene las bases tecnicas de un producto comercial viable. Lo que le falta no es ingenieria — es **empaquetado, onboarding y distribucion**.

El camino mas corto a validacion comercial es:

1. Hacer un instalador que funcione en un click
2. Crear un Excel de ejemplo que demuestre valor en 5 minutos
3. Ponerlo en manos de 5 profesores de econometria
4. Escuchar que dicen

Si 3 de 5 lo adoptan para su curso, hay producto. Si no, hay que pivotar la propuesta de valor antes de invertir mas.

El nucleo tecnico esta. La pregunta no es "¿funciona?" — funciona. La pregunta es "¿alguien pagaria por esto?" y eso solo se responde poniendolo frente a usuarios reales.

---

*Documento interno de orientacion comercial.*
*NEVEN v2.0 — Universidad de Costa Rica*
*Actualizado: 30 de julio de 2026 (versión original: 9 de mayo de 2026)*

---

## ACTUALIZACIÓN — 2 de agosto de 2026 (NEVEN v2.2)

### Nuevas fortalezas comerciales (sesión 2026-08-02)

**16. Creador de Presentaciones integrado.** El tab "Presentaciones" de NEVEN Studio permite crear presentaciones Impress.js directamente desde el browser. El usuario puede enviar tablas y gráficos generados en DataLab/DataStudio a slides con un clic ("Enviar a Slide"). Los objetos son controlables: zoom del contenido (escala fuentes y celdas), offset X/Y para reposicionarlos dentro del slide, rotación y escala del slide en el espacio de Impress. El panel de propiedades flotante permite ajustar todos los parámetros mientras se ve la presentación en tiempo real.

**Relevancia comercial:** Cierra el ciclo completo de trabajo del analista: datos → análisis → gráficos → tabla resumen → **presentación**, todo sin salir de NEVEN Studio. Ningún competidor (PyXLL, xlwings, Python in Excel) ofrece este flujo integrado.

### Impacto en viabilidad comercial

| Aspecto | Antes | Después |
|:---|:---|:---|
| Flujo end-to-end | Datos → Análisis → Gráficos | Datos → Análisis → Gráficos → Presentación |
| Diferenciación vs. PyXLL/xlwings | R+Julia+Python+visualización | + Presentaciones interactivas generadas desde datos |
| Propuesta para el demo de ventas | Dashboard en 3 clics | Dashboard + Presentación lista en 5 clics |


---

## ACTUALIZACIÓN — Setiembre de 2026 (NEVEN v2.3)

### Nuevas fortalezas comerciales

**17. Sistema de Ontologías Dinámicas.** NEVEN ahora incluye un grafo de conocimiento estructurado en formato JSONL (append-only) que documenta 113+ funciones de Excel nativas y 40+ funciones propias de NEVEN. Las ontologías viven fuera del repositorio git (`ONTOLOGIA/`) permitiendo personalización por usuario sin afectar el código base.

**Relevancia comercial:**
- El sistema "aprende" con cada función nueva que el agente crea
- Cada usuario puede expandir su dominio de conocimiento procesando libros PDF
- Diferenciador único: ningún competidor tiene un sistema de conocimiento que crece con el uso

**18. Excel Consultant (modo especializado de IA).** El agente AI ahora tiene un modo "Excel Consultant" que puede:
- **Auditar** hojas de cálculo (detectar errores, fórmulas frágiles, hardcoding)
- **Documentar** qué hace cada sección de una hoja
- **Optimizar** sugiriendo fórmulas más eficientes
- **Educar** explicando funciones desconocidas
- **Crear** funciones R/Julia/Python nuevas bajo demanda

Se activa desde el botón "Analizar Hoja" en NEVEN Studio.

**Relevancia comercial:**
- Resuelve el problema de "heredé esta hoja y no sé qué hace"
- El Excel Consultant es consultable en lenguaje natural, no requiere comandos especiales
- Cierra el círculo: el agente usa la ontología para dar respuestas precisas sobre funciones

**19. Procesamiento de Libros para Ontologías.** El usuario puede colocar PDFs en `ONTOLOGIA/{dominio}/` y pedirle al agente: *"procesa el libro CursoPractico.pdf"*. El agente extrae funciones, las parafrasea (compliance de derechos de autor) y las agrega al grafo de conocimiento.

**Libros procesados a la fecha:**
| Libro | Funciones extraídas |
|:---|:---|
| CFI Excel Book.pdf | 45 funciones |
| Curso Práctico Excel.pdf | 38 funciones |
| Excel Bible 2021.pdf | 30 funciones |

**Relevancia comercial:**
- El usuario personaliza NEVEN para su dominio específico (finanzas, actuaría, econometría)
- El conocimiento es acumulativo y persistente
- Ningún competidor ofrece un sistema de expansión de conocimiento controlado por el usuario

### Impacto en viabilidad comercial (revisado)

| Aspecto | NEVEN v2.2 | NEVEN v2.3 |
|:---|:---|:---|
| Flujo end-to-end | Datos → Análisis → Presentación | Datos → Análisis → Presentación + **Auditoría de hojas** |
| Sistema de conocimiento | Estático (funciones hardcoded) | **Dinámico** (ontologías que crecen) |
| Diferenciación vs. competencia | R+Julia+Python+Presentaciones | + **Consultoría IA + Conocimiento expansible** |
| Propuesta para el demo | Dashboard + Presentación en 5 clics | + "Explícame qué hace esta hoja" → respuesta inteligente |

### Nuevo posicionamiento comercial

Con las ontologías y el Excel Consultant, NEVEN ya no es solo "R/Julia/Python en Excel". Ahora es:

> **NEVEN: El asistente inteligente que entiende tus hojas de cálculo, las documenta, las audita, y las mejora — mientras aprende de tu dominio.**

Este posicionamiento es radicalmente diferente a PyXLL/xlwings (que solo ejecutan código) y a Python in Excel de Microsoft (que no tiene ontologías ni auditoría).

### Actualización de precios recomendada

| Tier | Precio anterior | Precio revisado | Justificación |
|:---|:---|:---|:---|
| NEVEN Free | Gratis | Gratis | Sin cambio |
| NEVEN Academic | Gratis | Gratis | Sin cambio |
| NEVEN Studio | $299/año | **$349/año** | +Excel Consultant +Ontologías |
| NEVEN Studio Pro | $499/año | **$549/año** | +Soporte prioritario +Personalización de ontologías |

El incremento de $50/año se justifica porque el Excel Consultant y las ontologías resuelven problemas que antes requerían contratar un consultor humano.

---

*Actualizado: Setiembre de 2026*
*NEVEN v2.3 — Sistema de Ontologías y Excel Consultant*


---

## ACTUALIZACIÓN — 19 de agosto de 2026 (NEVEN v2.4)

### Nuevas fortalezas comerciales

**20. Data Binding Reactivo (Excel → NEVEN Studio).** Cuando el usuario carga datos desde Excel con "Leer de Excel", NEVEN Studio ahora **escucha cambios en tiempo real**. Si el usuario modifica una celda o presiona F9 (recálculo de fórmulas), los gráficos GROUP BY y Quick Chart se actualizan automáticamente sin intervención manual.

**Implementación técnica:**
- `sheet.onChanged` — detecta edición manual de celdas
- `sheet.onCalculated` — detecta F9 y recálculo de fórmulas
- `_lastGroupByConfig` / `_lastQuickChartConfig` — guardan la configuración del último gráfico
- `_rerunGroupBy()` / `_rerunQuickChart()` — re-ejecutan los gráficos con datos actualizados
- Toast de confirmación: "📊 Quick Chart actualizado"
- Corrección del 31-12-2026: el detector compara el contenido del rango y no la longitud del JSON, de modo que varias ediciones seguidas se reflejan. Si la recarga falla, el panel muestra el error.

**Relevancia comercial:**
- **Flujo de trabajo en vivo:** El analista puede tener Excel y NEVEN Studio lado a lado, modificar hipótesis en Excel, y ver el impacto inmediato en los gráficos sin repetir pasos.
- **Demostración impactante:** En una presentación de ventas, el presentador cambia un número en Excel y el gráfico se actualiza en tiempo real frente a la audiencia.
- **Diferenciador único:** Ningún competidor (PyXLL, xlwings, Python in Excel) ofrece actualización reactiva de visualizaciones. Todos requieren re-ejecutar manualmente.

### Impacto en viabilidad comercial

| Aspecto | NEVEN v2.3 | NEVEN v2.4 |
|:---|:---|:---|
| Flujo de datos | Excel → Studio (una vez) | Excel ↔ Studio (reactivo, bidireccional) |
| Actualización de gráficos | Manual (re-ejecutar) | **Automática** (cambio en Excel → gráfico se actualiza) |
| Demo de ventas | "Mira este gráfico" | "Cambia ese número y mira qué pasa" (wow factor) |
| Propuesta de valor | Análisis + Presentación | Análisis **en vivo** + Presentación |

### Nuevo posicionamiento (revisado)

> **NEVEN: El único sistema donde tus gráficos se actualizan solos cuando cambias los datos en Excel.**

Este es un mensaje de una línea que cualquier usuario de Excel entiende inmediatamente. La reactividad es el diferenciador más visible y demostrable.

---

*Actualizado: 19 de agosto de 2026*
*NEVEN v2.4 — Data Binding Reactivo*


---

## ACTUALIZACIÓN — Agosto de 2026 (NEVEN v2.4+)

### Nuevas fortalezas comerciales

**21. Tab Settings — Configurador Visual sin Código.** NEVEN Studio incluye un configurador completo accesible desde la pestaña "Settings" que permite gestionar múltiples perfiles de IA y conexiones de base de datos sin editar archivos JSON ni usar consolas.

**Características clave:**
- **Múltiples perfiles AI:** OpenAI, Claude, Azure, Ollama, LM Studio — el usuario puede cambiar entre proveedores con un clic
- **Múltiples conexiones DB:** PostgreSQL, MySQL, SQL Server, SQLite, DuckDB — todas gestionables visualmente
- **Botón "Probar Conexión":** Feedback visual inmediato de si las credenciales son correctas
- **Credenciales seguras:** API keys y passwords almacenados en Windows Credential Manager, no en archivos JSON
- **Migración automática:** Configuraciones v1 se migran automáticamente a v2.0 sin intervención
- **Editor de prompts:** Los prompts de IA son editables por categoría directamente en la UI

**Relevancia comercial:**
- **Onboarding simplificado:** Un usuario no técnico puede configurar NEVEN completo en 2 minutos sin leer documentación
- **Reducción de soporte:** El 80% de tickets de soporte en software similar son "cómo configuro X" — el Tab Settings elimina esa categoría
- **Seguridad enterprise:** Las credenciales en Windows Credential Manager cumplen requisitos de auditoría corporativa
- **Flexibilidad de proveedores:** El usuario puede probar Ollama (gratis, local) y después migrar a OpenAI (cloud, pagado) sin cambiar código

**Diferenciador vs. competencia:**

| Producto | Configuración | Múltiples proveedores | Credenciales seguras |
|:---|:---|:---|:---|
| PyXLL | Archivo YAML manual | No | No |
| xlwings | Código Python | No | No |
| Python in Excel | Microsoft config | Solo Microsoft | Microsoft managed |
| **NEVEN Studio** | **UI visual** | **Sí (5 proveedores AI, 5 tipos DB)** | **Windows Credential Manager** |

### Impacto en viabilidad comercial

| Aspecto | NEVEN v2.3 | NEVEN v2.4+ |
|:---|:---|:---|
| Configuración inicial | Editar JSON + documentación | **Formulario visual en 2 minutos** |
| Cambio de proveedor AI | Editar config + reiniciar | **Un clic en radio button** |
| Gestión de credenciales | Texto plano en JSON | **Encriptado en Windows** |
| Soporte requerido | Alto (configuración manual) | **Bajo (auto-explicativo)** |

### API de Configuración (bonus técnico)

El Tab Settings expone 20+ endpoints REST que permiten automatización:

```
GET/POST /api/config/ai-profiles      — CRUD perfiles IA
GET/POST /api/config/db-connections   — CRUD conexiones DB  
GET/POST /api/config/prompts          — Edición de prompts
POST     /api/config/reload           — Recargar configuración
```

Esto permite que DevOps configure NEVEN programáticamente en despliegues automatizados.

---

*Actualizado: Agosto de 2026*
*NEVEN v2.4+ — Tab Settings y API de Configuración*


---

## ACTUALIZACIÓN — 20 de agosto de 2026 (NEVEN v2.6)

### Nuevas fortalezas comerciales

**20. RAG Engine — Respuestas fundamentadas en libros de referencia.**

El asistente de IA de NEVEN ahora consulta una base de conocimiento de 9 libros de econometría, estadística y Excel (3,690 chunks indexados) antes de responder. Las respuestas incluyen las fuentes consultadas con número de página y score de relevancia.

**Relevancia comercial:**
- Diferenciador único: ningún competidor (PyXLL, xlwings, Python in Excel) tiene RAG integrado
- Las respuestas del AI son verificables — el usuario puede revisar la fuente original
- El popup de fuentes con preview del texto genera confianza en entornos corporativos

**21. Ontología como metaheurística de búsqueda.**

El RAG no busca "a ciegas" en todos los chunks. Usa 213 entidades de ontología para:
1. Detectar el dominio de la pregunta (econometría, estadística, Excel)
2. Expandir la query con sinónimos y términos relacionados
3. Filtrar la búsqueda al dominio relevante

**Relevancia comercial:**
- Búsquedas más precisas = menos "alucinaciones" del AI
- El sistema "entiende" el contexto del usuario (ej: "ACP" → econometría, no "Acuerdo Comercial")
- Es extensible: el usuario puede agregar sus propias ontologías

**22. Soporte multi-idioma en RAG.**

El sistema traduce automáticamente queries entre EN/ES/PT/FR. Un usuario que pregunta "¿Qué es el ACP?" obtiene resultados de libros en inglés que hablan de "PCA" y libros en español que hablan de "componentes principales".

**Relevancia comercial:**
- Mercado latinoamericano: usuarios preguntan en español, libros están en inglés
- Mercado académico: terminología varía entre idiomas
- Diccionario de ~40 términos econométricos bidireccionales

### Impacto en propuesta de valor

| Aspecto | Antes (v2.5) | Después (v2.6) |
|:---|:---|:---|
| Respuestas del AI | Basadas en conocimiento del modelo | Fundamentadas en libros de referencia |
| Verificabilidad | Ninguna | Popup con fuente, página y preview |
| Búsqueda RAG | N/A | Guiada por ontología (metaheurística) |
| Idiomas | Solo español | EN/ES/PT/FR bidireccional |

### Nuevo argumento de ventas

El pitch para clientes corporativos ahora incluye:

> *"Las respuestas del asistente están fundamentadas en libros de referencia de econometría y estadística. Cada respuesta muestra las fuentes consultadas con número de página. No es una caja negra — es conocimiento verificable."*

Esto es crítico para:
- **Auditoría**: el departamento de compliance puede verificar las fuentes
- **Capacitación**: los nuevos empleados aprenden de los libros mientras usan la herramienta
- **Confianza**: las "alucinaciones" del AI son detectables porque la fuente está visible

### Actualización de precios sugeridos

El RAG con ontología justifica un tier adicional:

| Tier | Qué incluye | Precio anterior | Precio revisado |
|:---|:---|:---|:---|
| NEVEN Studio | Data Lab + Presentaciones | $299/año | $299/año |
| **NEVEN Studio + RAG** | + Base de conocimiento + fuentes verificables | N/A | **$399/año** |
| NEVEN Studio Pro | + Soporte + actualizaciones | $499/año | $599/año |

El delta de $100/año por RAG es defendible porque:
- La indexación de libros tiene costo computacional (embeddings)
- El mantenimiento de ontologías requiere actualización continua
- El valor para el cliente (respuestas verificables) es alto en entornos regulados

---

## ACTUALIZACIÓN — 19 de agosto de 2026 (NEVEN v2.7)

### Nuevas fortalezas comerciales

**23. MarkItDown de Microsoft — Mejor extracción de documentos.**

NEVEN ahora usa [MarkItDown](https://github.com/microsoft/markitdown) de Microsoft para extraer texto de PDFs y documentos Office. Esto mejora significativamente la calidad del conocimiento base del RAG.

**Comparación:**

| Aspecto | Antes (PyMuPDF) | Ahora (MarkItDown) |
|:---|:---|:---|
| Tablas | Se pierden o distorsionan | Preservadas como Markdown |
| Headings | Heurístico (poco confiable) | Semánticos del documento |
| DOCX/XLSX/PPTX | No soportado | Nativo |
| Calidad de chunks | Variable | Consistentemente alta |

**Relevancia comercial:**

- **Mejor calidad de respuestas**: chunks con estructura → RAG más preciso
- **Más formatos soportados**: el cliente puede indexar sus propios DOCX, XLSX, PPTX
- **Respaldo de marca**: "usa tecnología de Microsoft" genera confianza
- **Arquitectura resiliente**: fallback automático si MarkItDown falla

**Métricas actualizadas:**

| Métrica | Valor |
|:---|:---|
| Documentos indexados | 10 |
| Chunks totales | 3,709 |
| Dominios | 4 (excel, econometria, estadistica, neven) |
| Formatos soportados | PDF, DOCX, XLSX, PPTX, HTML, MD |

**Nuevo argumento de ventas:**

> *"NEVEN puede indexar sus documentos internos (Word, Excel, PowerPoint) directamente en la base de conocimiento. Sus analistas pueden preguntar sobre sus propios manuales y políticas, no solo libros externos."*

---

*Actualizado: 19 de agosto de 2026*
*NEVEN v2.7 — MarkItDown para extracción de documentos*

---

*Actualizado: 20 de agosto de 2026*
*NEVEN v2.6 — RAG con Ontología como Metaheurística*
