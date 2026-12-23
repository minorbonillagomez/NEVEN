# NEVEN Installer — Directorio de Instalación

Este directorio contiene todo lo necesario para construir y distribuir el instalador de NEVEN v3.2.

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
| `Dist/` | Artefactos compilados para distribución |
| `neven-config.json` | Plantilla de configuración por defecto |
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
cmake --build build --config Release
```

### Paso 2: Crear el directorio Dist
El directorio `Dist/` debe contener:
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
│   └── neven-crear-funcion/ # SKILL.md, references/, assets/, scripts/ y COMO_USAR_CON_TU_AGENTE.md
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
- Los paquetes de usuario (DataFrames, Distributions, CairoMakie) se compilan la primera vez que se usan en un depot de Julia nuevo: hasta ~10 minutos, una sola vez (cota medida con depot vacio). Despues, en cada sesion de Julia, `using CairoMakie` tarda ~3,5 s y el primer grafico ~11-14 s.
- La imagen, si se quiere (`Install-NEVEN.ps1 -GenerarSysimage`, avanzado y sin mantenimiento): ~1 GiB en disco, ~770 MB mas de memoria en reposo y ~0,7-0,9 s mas de arranque. Deja `using` y el primer grafico en 0,002 s y 0,8 s.
- Fuente de las cifras: `.agents/tasks/pluto-etapa0/mediciones.md`.

---
*NEVEN v3.2 — Universidad de Costa Rica — Minor Bonilla Gómez*
*Setiembre 2026*
