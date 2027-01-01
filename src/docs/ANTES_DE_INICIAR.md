# NEVEN — Antes de Iniciar

Guía rápida para una experiencia satisfactoria con NEVEN. Léala antes de abrir Excel por primera vez después de instalar.

---

## 1. Requisitos previos

### Runtimes de lenguaje

NEVEN necesita al menos un motor de lenguaje instalado en su máquina:

| Motor | Requerido | Descarga | Notas |
|:---|:---:|:---|:---|
| **R** | Sí (recomendado) | [https://cran.r-project.org](https://cran.r-project.org) | Versión 4.6.1. Instale desde CRAN. |
| **Julia** | Opcional | [https://julialang.org/downloads](https://julialang.org/downloads) | Versión 1.12.6. Si no la instala, las funciones `=J.func()` retornarán un mensaje indicando que Julia no está disponible. |
| **Python** | Opcional | [https://www.python.org/downloads](https://www.python.org/downloads) | Versión 3.12.10 de python.org. La ruta queda en la clave `NEVEN.Python.home` de `neven-config.json`. |

> Las versiones son las medidas con esta entrega; NEVEN no se ha probado con otras.

**NEVEN funciona perfectamente solo con R instalado.** Julia y Python son opcionales y el sistema se adapta automáticamente a los motores disponibles.

### Sistema operativo

- Windows 10 o superior (64 bits)
- Microsoft Excel 2013 o superior (idealmente Microsoft 365)
- WebView2 Runtime (preinstalado en Windows 10/11)

---

## 2. Configuración de Excel (IMPORTANTE)

### Modo de cálculo

**Antes de trabajar con fórmulas NEVEN, cambie Excel a cálculo manual:**

1. Vaya a **Fórmulas → Opciones de cálculo → Manual**
2. O presione `Ctrl+F9` para recalcular manualmente cuando lo necesite

**¿Por qué?** En modo automático, Excel recalcula TODAS las fórmulas cada vez que cambia una celda. Si tiene 50 fórmulas NEVEN en una hoja, cada cambio dispararía 50 llamadas simultáneas a R/Julia, saturando la comunicación y potencialmente congelando Excel durante varios segundos.

**Recomendación:** Trabaje en modo manual y use `F9` o `Ctrl+Shift+F9` para recalcular cuando esté listo.

---

## 3. Primera vez que abre Excel después de instalar

### Tiempo de arranque

- **Con R:** Excel abre en 5-10 segundos (R conecta rápidamente)
- **Con Julia (sin imagen, el caso normal):** ControlJulia responde en ~0,3 s y las funciones `J.*` están listas a los ~3 s. La primera llamada a una función `J.*` tarda 5-6 s en cada sesión de Julia.
- **Con Julia (con la imagen opcional):** responde en ~1 s y queda listo a los ~4,5 s.

### Costo de la primera vez con paquetes de Julia
**Costo de la primera vez (Julia).** Las funciones `J.*` de NEVEN tardan 5-6 s en su primera llamada de cada sesión de Julia (compilan el código propio de NEVEN), con o sin imagen. Los paquetes de usuario (DataFrames, Distributions, CairoMakie) se compilan la primera vez que se usan en un depot de Julia nuevo: hasta ~10 minutos, una sola vez (cota medida con depot vacío: DataFrames 96-114 s, Distributions 20-31 s, CairoMakie 370-389 s, más ~80 s en la primera carga de los `.jl` por compilar dependencias de la stdlib). Después, en cada sesión de Julia, `using CairoMakie` tarda ~3,3-3,6 s y el primer gráfico ~10,8-13,9 s. Es el costo normal. Medido en una sola máquina (`.agents/tasks/pluto-etapa0/mediciones.md`).

### Imagen de Julia (opcional, avanzada)
NEVEN no requiere la imagen de Julia (`neven_julia.dll`): el instalador no la genera ni la distribuye por defecto y no se le da mantenimiento. Cuesta ~1 GiB en disco, ~770 MB más de memoria en reposo y ~0,7-0,9 s más de arranque; deja `using CairoMakie` en ~0,002 s y el primer gráfico en ~0,8 s. No ayuda a las funciones `J.*` de NEVEN. Si falta o no coincide con la versión de Julia, ControlJulia arranca con `jl_init()` sin errores.

Si la quiere: `Install-NEVEN.ps1 -GenerarSysimage` o `julia C:\NEVEN\scripts\build-julia-sysimage.jl` (5-10 minutos, con Excel cerrado).

### Verificación rápida

Después de abrir Excel, pruebe en una celda:

```
=NEVEN.r("1+1")
```

Si retorna `2`, todo está funcionando. Si retorna `#NOMBRE?`, consulte la sección de solución de problemas más abajo.

---

## 4. Windows SmartScreen y antivirus

### SmartScreen bloquea el instalador o los ejecutables

Windows puede mostrar un aviso "Windows protegió su PC" al ejecutar NEVEN por primera vez. Esto ocurre porque los binarios no están firmados con un certificado comercial (es un proyecto académico open source).

**Solución:**
1. Haga clic en "Más información"
2. Haga clic en "Ejecutar de todas formas"

### Antivirus bloquea ControlR.exe / ControlJulia.exe

Algunos antivirus pueden marcar los procesos hijo de NEVEN como sospechosos porque:
- Son ejecutables que se comunican via Named Pipes
- Se lanzan automáticamente al abrir Excel

**Solución:** Agregue `C:\NEVEN\` como exclusión en su antivirus:
- **Windows Defender:** Configuración → Seguridad → Protección contra virus → Exclusiones → Agregar carpeta → `C:\NEVEN\`
- **Otros antivirus:** Busque "exclusiones" o "lista blanca" en la configuración

---

## 5. Paquetes R necesarios

Las funciones estadísticas de NEVEN dependen de paquetes R que deben estar instalados. El instalador no los instala (NEVEN no instala paquetes): al final muestra la lista y el comando. Si una función retorna un error de paquete faltante, el mensaje nombra el paquete; instálelo desde una celda con `=R.Instalar("paquete")` o así:

Abra R directamente (no desde Excel) y ejecute:

```r
install.packages(c("jsonlite", "rpivotTable", "htmlwidgets", "ggplot2", "plotly",
                   "lme4", "survival", "plm", "forecast", "psych"))
```

---

## 6. Al compartir archivos Excel con fórmulas NEVEN

### El destinatario NO tiene NEVEN instalado

Si comparte un archivo Excel que contiene fórmulas NEVEN (`=R.MR_Lineal(...)`, `=NEVEN.v(...)`, etc.) con alguien que no tiene NEVEN:
- Todas las fórmulas mostrarán `#NOMBRE?`
- Los datos en las celdas donde NEVEN ya calculó se perderán

**Recomendación antes de compartir:**
1. Seleccione las celdas con resultados de NEVEN
2. Copie (`Ctrl+C`)
3. Pegue como valores (`Ctrl+Shift+V` → Valores)
4. Ahora los resultados están fijos como texto/números y no dependen de NEVEN

### Seguridad al recibir archivos

Si recibe un archivo Excel de una fuente no confiable que contiene fórmulas NEVEN, el sandbox de seguridad bloqueará automáticamente cualquier intento de ejecutar comandos del sistema, acceder a archivos, o conectarse a la red. No necesita hacer nada — la protección es automática.

---

## 7. Solución de problemas comunes

| Síntoma | Causa probable | Solución |
|:---|:---|:---|
| `#NOMBRE?` en todas las fórmulas | XLL no cargó | Cerrar Excel completamente, esperar 5 segundos, reabrir |
| Excel se congela al abrir | Proceso zombie en puerto 1234 | Abrir Task Manager → matar `julia.exe` → reabrir Excel |
| Julia tarda minutos | Primer uso de un paquete de Julia (DataFrames, Distributions, CairoMakie) en un depot nuevo | Esperar: hasta ~10 min, una sola vez por depot |
| "R service unavailable" | R no está instalado o no fue detectado | Verificar instalación de R. Reiniciar Excel |
| Sandbox bloquea código legítimo | El sandbox es conservador por diseño | Para desarrollo: editar `neven-config.json` → `"sandboxEnabled": false` |
| Gráficos no se abren | WebView2 no disponible | Verificar Windows 10+. Instalar Edge si fue removido |
| Ribbon "NEVEN" no aparece | COM Add-in no registrado | Ejecutar `Install-NEVEN.ps1 -RegisterOnly` como administrador |

---

## 8. Estructura de carpetas del usuario

Después de instalar, su carpeta de trabajo es:

```
Documents\NEVEN\
├── functions\     → Coloque aquí sus archivos .R, .jl, .py
│                    Se registran automáticamente como fórmulas Excel
├── notebooks\     → Coloque aquí notebooks .jl, .R, .py
│                    Aparecen en =NEVEN.notebook.list()
├── prompts\       → Templates de AI editables (.txt)
└── graphics\      → Salida de gráficos R
```

Los audiolibros que genera Studio quedan fuera de esa carpeta, en `C:\NEVEN\Audiobook-Outputs\output`
(con `uploads` y `models` al lado). El desinstalador conserva esas tres carpetas: son datos suyos.

**Para agregar una función personalizada:**
1. Cree un archivo `mi_funcion.R` en `Documents\NEVEN\functions\`
2. Reinicie Excel
3. Use `=R.mi_funcion(...)` en cualquier celda

---

## 9. Rendimiento

| Operación | Tiempo esperado | Notas |
|:---|:---|:---|
| Abrir Excel (con R) | 5-10 segundos | Normal |
| Primera llamada a una función `J.*` | 5-6 segundos | En cada sesión de Julia (compila el código de NEVEN) |
| Primer uso de un paquete de Julia en un depot nuevo | hasta ~10 minutos | Una sola vez por depot (cota medida) |
| Llamada típica R (regresión, ACP) | < 1 segundo | Depende del tamaño de datos |
| Llamada típica Julia (álgebra, EDO) | < 1 segundo | Después del JIT |
| Dashboard interactivo | 2-5 segundos | Genera HTML + abre visor |
| Quarto render | 5-30 segundos | Depende de la complejidad del documento |

---

## 10. Crear funciones nuevas con su propio agente de IA

NEVEN Studio ya no trae el asistente "Crear función NEVEN" en la pestaña Data IA. En su lugar, el instalador copia a `C:\NEVEN\skills\neven-crear-funcion\` un SKILL en formato Agent Skills que usted puede agregar al agente de IA que ya utiliza (Claude, Kiro u otro compatible). El agente le ayuda a escribir la función, la prueba con un valor de referencia que usted aprueba y solo agrega archivos propios `usr_*` a `C:\NEVEN\functions` cuando usted lo autoriza.

Pasos y requisitos en `C:\NEVEN\skills\neven-crear-funcion\COMO_USAR_CON_TU_AGENTE.md`.

---

## 11. Soporte

- **Documentación completa:** Botón "Documentación" en la pestaña NEVEN del Ribbon
- **Diccionario de funciones:** Botón "Diccionario" — las funciones registradas, con ejemplos
- **Diagnóstico:** `=NEVEN.status()` muestra el estado de todos los motores
- **Log del sistema:** `C:\NEVEN\neven.log` — registro detallado de operaciones
- **Código fuente:** [https://github.com/minorbonillagomez/NEVEN](https://github.com/minorbonillagomez/NEVEN)

---

*NEVEN v3.0.0 — Minor Bonilla Gómez*