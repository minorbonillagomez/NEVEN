# NEVEN Installer — Directorio de Instalación

Este directorio contiene todo lo necesario para construir y distribuir el instalador de NEVEN v3.0.0.

## Contenido

| Archivo/Directorio | Descripción |
|-------------------|-------------|
| `Install-NEVEN.ps1` | Script principal de instalación (PowerShell) |
| `Install-NEVEN.exe` | Instalador ejecutable (generado con ps2exe) |
| `Install-NEVEN.cmd` | Wrapper para ejecutar el instalador |
| `Uninstall-NEVEN.ps1` | Script de desinstalación |
| `Uninstall-NEVEN.exe` | Desinstalador ejecutable |
| `Uninstall-NEVEN.cmd` | Wrapper para el desinstalador |
| `Set-InstallPermissions.ps1` | Endurece y audita los permisos del directorio instalado (`-AuditOnly`, `-Probe`) |
| `Repair-NEVENTaskPane.ps1` | Registra, repara y quita NEVEN Studio en Office (`-DryRun` por defecto, `-Apply`, `-Uninstall`) |
| `Build-Installers.ps1` | Genera los .exe a partir de los .ps1 |
| `Build-Setup.ps1` | Puebla `Dist/` desde el repo y la compilación, verifica los binarios por SHA-256, escribe `Dist/install-manifest.json` y genera el ZIP |
| `Test-CleanInstall.ps1` | Auditoría de solo lectura de una instalación (ver `LEEME-CleanInstall.md`) |
| `assets/` | `NEVEN Studio.vbs`, `NEVEN_studio.ico` y las imágenes del asistente, versionados |
| `Sync-Dist.ps1` | Obsoleto: copia desde `C:\NEVEN`, no desde el repo. No lo use para empaquetar |
| `Dist/` | Artefactos compilados para distribución |
| `neven-config.template.json` | Plantilla de configuración por defecto (`Build-Setup.ps1` la copia a `Dist/neven-config.json`); incluye `NEVEN.logLevel` (`info`), `logMaxBytes` y `logMaxFiles` |
| `neven-languages.json` | Plantilla de rutas de lenguajes |
| `packages-manifest.json` | Manifiesto de paquetes R/Julia/Python |
| `functions/` | Sidecars JSON de funciones |
| `prompts/` | Plantillas de prompts para IA |
| `license.txt` | Licencia GPL v3 |

## Cómo Construir el Instalador

### Prerrequisitos
- Windows 10/11 64-bit
- PowerShell 5.1+
- Visual Studio 2022 (para compilar los binarios)
- ps2exe (se instala automáticamente)

### Paso 1: Compilar el proyecto principal
```powershell
# Desde la raíz del repositorio NEVEN/
cmake -S src -B src\Build -A x64 -DCMAKE_BUILD_TYPE=Release
cmake --build src\Build --config Release --parallel
```

### Paso 2: Crear el directorio Dist
```powershell
.\Build-Setup.ps1 -SkipZip          # puebla Dist/, verifica binarios y escribe install-manifest.json
.\Build-Setup.ps1                   # lo mismo y genera NEVEN-v3.0.0-Setup.zip
.\Build-Setup.ps1 -VerifyOnly       # solo compara los binarios de Dist/ con la compilación (exit 1 si difieren)
```n
Los binarios se copian de `-BuildDir` (por defecto `src\Build`), nunca de `C:\NEVEN`. NEVEN-SIM está congelado (decisión del autor, 24-12): el instalador no lo ofrece y `Build-Setup.ps1` ya no tiene `-IncludeSim`. Su código sigue en `src\NEVEN-SIM`.

El directorio `Dist/` queda con:
- Binarios: `NEVEN64.xll`, `ControlR.exe`, `ControlJulia.exe`, `ControlPython.exe`, `NEVENRibbon.dll`
- Configs: `neven-config.json`, `neven-languages.json`
- Carpetas: `startup/`, `taskpane/`, `examples/`, `docs/`, `functions/`, `libreria/`, `prompts/`

### Paso 3: Generar los ejecutables
```powershell
cd Install
.\Build-Installers.ps1
```

Esto genera `Install-NEVEN.exe` y `Uninstall-NEVEN.exe`.

## Contenido de Dist/

```
Dist/
├── NEVEN64.xll              # Add-in XLL principal
├── ControlR.exe             # Motor R embebido
├── ControlJulia.exe         # Motor Julia embebido
├── ControlPython.exe        # Motor Python embebido
├── NEVENRibbon.dll          # COM Add-in para Ribbon
├── neven-config.json        # Configuración
├── neven-languages.json     # Rutas de lenguajes
├── packages-manifest.json   # Paquetes requeridos
├── NEVEN Studio.vbs         # Launcher del Studio
├── NEVEN_studio.ico         # Icono
├── manifest.xml             # Manifiesto único de NEVEN Studio (copia de src/TaskPane/manifest.xml)
├── startup/                 # Scripts de inicio
│   ├── startup.r
│   ├── startup.jl
│   ├── startup.py
│   └── neven_http_server.py
├── taskpane/                # NEVEN Studio (TaskPane)
│   ├── taskpane.html
│   ├── taskpane.js
│   ├── taskpane.css
│   ├── datalab.js
│   ├── start_studio.py
│   └── presentaciones/
├── docs/                    # Documentación
│   └── neven-docs.html
├── examples/                # Ejemplos por lenguaje
├── functions/               # Sidecars JSON
├── libreria/                # Funciones R/Julia/Python
│   ├── R/
│   ├── JULIA/
│   └── PYTHON/
├── prompts/                 # Templates IA
├── skills/                  # SKILLS para el agente de IA del usuario (Agent Skills)
│   ├── neven-crear-funcion/ # SKILL.md, references/, assets/, scripts/ y COMO_USAR_CON_TU_AGENTE.md
│   ├── citation-verification/, econometria/, excel-consultant/,
│   └── statistical-analysis/, unslop-academic/   # SKILLS que usa Studio (Profesor de Economía, Excel Consultant)
├── scripts/ontology/        # chart_handlers.py, chart_ontology.py, convert_anyplot.py, __init__.py (Galería de gráficos)
└── notebooks/               # Notebooks Pluto
```

## SKILL para el agente de IA del usuario

El asistente "Crear función NEVEN" de Studio está congelado (`TaskPane.creadorFunciones=false` en
`neven-config.json`, plantilla incluida). La creación de funciones se ofrece como un SKILL en formato
Agent Skills que el usuario agrega a su propio agente. La fuente es `src/skills/neven-crear-funcion/`:

- `Sync-Dist.ps1` y `Build-Setup.ps1` la copian a `Dist/skills/neven-crear-funcion/` (el destino se vacía
  antes; no viajan `__pycache__`, `*.pyc` ni artefactos de prueba).
- `NEVEN-Setup.nsi` e `Install-NEVEN.ps1` la dejan en `<carpeta de NEVEN>\skills\neven-crear-funcion\`.
  El desinstalador retira solo esa carpeta, y `skills\` únicamente si queda vacía.
- La guía para el usuario es `COMO_USAR_CON_TU_AGENTE.md`, dentro del SKILL.
- Otros 5 skills (`citation-verification`, `econometria`, `excel-consultant`, `statistical-analysis`,
  `unslop-academic`) los usa Studio y viajan de la misma forma; el desinstalador retira cada uno por nombre.

## Galería de gráficos

`/api/charts/*` y la Galería de gráficos de Studio necesitan `scripts\ontology` (4 módulos: `chart_handlers.py`,
`chart_ontology.py`, `convert_anyplot.py`, `__init__.py`; vienen de `src/scripts/ontology/ontology/`),
`docs\ontologia\graficos` (362 YAML, de `src/docs/ontologia/graficos/`) y PyYAML, que NEVEN no instala:
`=P.Instalar("pyyaml")`. Sin PyYAML, `/api/charts` responde una lista vacía con el motivo en `warning`. Los YAML derivan de anyplot (MIT, (c) 2025-2026 Markus Neusinger, https://github.com/MarkusNeusinger/anyplot/blob/main/LICENSE); el aviso viaja en `external\anyplot\LICENSE`, junto al código, y `Sync-ChartCatalog.ps1` deja una copia byte a byte en `docs\ontologia\graficos\LICENSE-anyplot`.

## Audiobook
El servidor de audiolibros que Studio arranca desde el botón Audiobook vive en `src/Audiobook/`.
- `Build-Setup.ps1` y `Sync-Dist.ps1` lo copian a `Dist/Audiobook/` sin los `.bat` (scripts de desarrollo),
  `main_server.py`, `start_server.py`, `__pycache__` ni pruebas. `Build-Setup.ps1 -ContentOnly -DistDir <carpeta>`
  muestra qué viajaría sin compilar nada.
- `NEVEN-Setup.nsi` e `Install-NEVEN.ps1` lo dejan en `<carpeta de NEVEN>\Audiobook\`. El desinstalador quita esa
  carpeta y `audiobook-server.log`. Conserva `Audiobook-Outputs\uploads`, `Audiobook-Outputs\output` y `Audiobook-Outputs\models` (y los `uploads`, `output` y `models` de versiones anteriores), que son datos del usuario; solo quita las carpetas que queden vacias.
- `Set-InstallPermissions.ps1` incluye `Audiobook-Outputs`, `Audiobook-Outputs\uploads`, `Audiobook-Outputs\output`, `Audiobook-Outputs\models` y `audiobook-server.log` en la clase datos (los `uploads`, `output` y `models` antiguos siguen en la clase datos mientras existan, para que el servidor pueda moverlos),
  porque el servidor los escribe sin elevar.
- NEVEN no instala sus paquetes ni FFmpeg. El instalador imprime la lista y el comando que el usuario ejecuta:
  `python -m pip install flask ebooklib lxml PyMuPDF markitdown pyttsx3 edge-tts` (o `=P.Instalar("...")` desde una
  celda) y `winget install Gyan.FFmpeg`. Opcionales: qrcode, piper-tts, argostranslate, deepl, marker-pdf.
- Si falta el servidor o un paquete, Studio lo dice al pulsar Iniciar (`audiobook_not_installed` y
  `audiobook_missing_packages`) en lugar de fallar sin explicación.
## Registro de NEVEN Studio en Office

`src/TaskPane/manifest.xml` es el único manifiesto de NEVEN Studio. `Build-Setup.ps1` y
`Sync-Dist.ps1` lo copian a `Dist/manifest.xml`; los instaladores (`NEVEN-Setup.exe` e
`Install-NEVEN.ps1`) lo dejan en `C:\NEVEN\manifest.xml` y llaman a
`Repair-NEVENTaskPane.ps1`, que escribe un valor cuyo nombre es el Id del manifiesto (`a1b2c3d4-e5f6-7890-abcd-ef1234567890`) en
`HKCU\Software\Microsoft\Office\16.0\WEF\Developer` y retira los registros antiguos de NEVEN.
No hay carpetas compartidas ni catálogos de confianza.

Reparar una instalación existente (con Excel cerrado):

```powershell
powershell -NoProfile -File C:\NEVEN\Repair-NEVENTaskPane.ps1 -DryRun   # muestra el plan
powershell -NoProfile -File C:\NEVEN\Repair-NEVENTaskPane.ps1 -Apply    # aplica, con copia en C:\NEVEN_backup_taskpane_<fecha>
```

## Publicar una Release

1. Verificar que el proyecto compila: `cmake --build build --config Release`
2. Actualizar versión en:
   - `CMakeLists.txt` (project VERSION)
   - `Install/Build-Installers.ps1` (-version parameter)
   - `Install/Install-NEVEN.ps1` (banner)
3. Crear/actualizar `Dist/` con los artefactos
4. Generar ejecutables: `.\Build-Installers.ps1`
5. Probar el instalador en una máquina limpia
6. Crear ZIP de distribución

## Uso del Instalador

### Instalación interactiva
```powershell
.\Install-NEVEN.exe
```

### Instalación silenciosa
```powershell
.\Install-NEVEN.exe -Silent
```

### Instalación en directorio personalizado
```powershell
.\Install-NEVEN.ps1 -InstallDir "D:\MiNEVEN"
```

## Qué hace el Instalador

1. **Pre-flight checks**: Verifica Windows 64-bit, PowerShell 5.1+, detecta R/Julia/Python
2. **User choices**: Confirma directorio de instalación (default: C:\NEVEN)
3. **File deployment**: Copia binarios, configs, scripts, ejemplos
4. **Registration**: Registra XLL en Excel, registra Ribbon COM, configura TaskPane
5. **User setup**: Crea directorios de usuario, accesos directos opcionales
6. **Verification**: Genera desinstalador personalizado, muestra resumen

### Julia: costo de la primera vez e imagen opcional
NEVEN no requiere la imagen de Julia (`neven_julia.dll`): el instalador no la genera (tampoco con `-Silent`) ni la distribuye. Sin ella, `ControlJulia.exe` arranca con `jl_init()`.

- Las funciones `J.*` de NEVEN tardan 5-6 s en su primera llamada de cada sesion (compilacion del codigo propio), con o sin imagen.
- NEVEN no instala paquetes (regla "NEVEN no instala nada"). El instalador solo detecta R, Julia y Python y sus versiones, y al final imprime (y registra en install.log) los paquetes que usan las funciones y los comandos para instalarlos: en R `=R.Instalar("pkg")` o `Rscript -e "install.packages(c(...))"`; en Python `=P.Instalar("pkg")` o `python -m pip install ...`; en Julia `julia -e "import Pkg; Pkg.add([\"CairoMakie\",\"Colors\",\"ColorSchemes\"])"` (la Galería de gráficos en Julia los usa). `=R.Instalar`, `=P.Instalar` y `=J.Instalar` son acciones explícitas del usuario desde una celda; ningún instalador las invoca. Una función que necesita un paquete ausente devuelve un mensaje con el nombre del paquete y el comando. src/tests/test_install_sin_pkg_add.py falla si un script de instalación ejecuta Pkg.add, install.packages( o pip install (ni ensurepip).
- Los paquetes de usuario (DataFrames, Distributions, CairoMakie) se compilan la primera vez que se usan en un depot de Julia nuevo: hasta ~10 minutos, una sola vez (cota medida con depot vacio). Despues, en cada sesion de Julia, `using CairoMakie` tarda ~3,5 s y el primer grafico ~11-14 s.
- La imagen, si se quiere (`Install-NEVEN.ps1 -GenerarSysimage`, avanzado y sin mantenimiento): ~1 GiB en disco, ~770 MB mas de memoria en reposo y ~0,7-0,9 s mas de arranque. Deja `using` y el primer grafico en 0,002 s y 0,8 s.
- Fuente de las cifras: `.agents/tasks/pluto-etapa0/mediciones.md`.

---
*NEVEN v3.0.0 — Universidad de Costa Rica — Minor Bonilla Gómez*
*Setiembre 2026*
