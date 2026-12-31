# NEVEN

[![NEVEN Build and Test](https://github.com/minorbonillagomez/NEVEN/actions/workflows/build-and-test.yml/badge.svg?branch=master)](https://github.com/minorbonillagomez/NEVEN/actions/workflows/build-and-test.yml)

*English below · [Español más abajo](#neven-español)*

---

**A Microsoft Excel add-in that runs R, Julia and Python from spreadsheet cells.**

NEVEN is an XLL add-in written in C++17 that embeds three scripting engines in separate processes
and exposes them as native Excel functions. A cell can call an R model, a Julia simulation or a
Python script and receive the result as a value, a table or an interactive chart.

```excel
=NEVEN.r("lm(mpg ~ wt, data = mtcars)")
=NEVEN.j("using Statistics; mean(rand(10_000))")
=NEVEN.P("import numpy as np; np.linalg.svd(A)")
```

## Architecture

Four layers, with the language engines isolated in child processes so that a failure inside a
language does not bring Excel down.

| Component | Role |
|---|---|
| `NEVEN64.xll` | Main add-in loaded by Excel. Registers the functions and orchestrates the rest |
| `ControlR.exe` | Embeds R 4.6.1 |
| `ControlJulia.exe` | Embeds Julia 1.12.6 |
| `ControlPython.exe` | Embeds Python 3.12.10 from python.org (Stable ABI) |
| `NEVENRibbon.dll` | Native Excel ribbon tab (COM add-in) |
| TaskPane | Web interface served locally: eight working tabs plus settings and help |

The XLL talks to the language processes over **Windows Named Pipes with Protocol Buffers**. The
result viewer is **WebView2**, and it integrates **Pluto.jl** reactive notebooks and **Quarto**
documents.

## Repository layout

The project lives under `src/`. The rest of the root is support material.

```
src/              Source: Core, ControlR, ControlJulia, ControlPython,
                  Common, PB, Ribbon, NEVEN-SIM, TaskPane, libreria, tests, docs
docs/             Project ontologies
android/          Android client (NEVEN Launcher)
external/         Third-party dependencies
.github/          Continuous integration
.kiro/            Specifications, ontology and development log
```

## Building

Requirements: **Visual Studio 2022** with the C++ toolset, **CMake 3.15+**, and the R, Julia and
Python runtimes for whichever engines you want. Protocol Buffers v21.12 and GoogleTest v1.14.0 are
fetched through `FetchContent`.

```powershell
cmake -S src -B src/Build -DCMAKE_BUILD_TYPE=Release
cmake --build src/Build --config Release
```

The production install directory is `C:\NEVEN\`.

## Tests

**536 automated tests across 66 suites**, 158 of which cover the execution sandbox. They run
without Excel, R or Julia present, thanks to mock headers and a test Excel bridge.

```powershell
ctest --test-dir src/Build -C Release --output-on-failure
```

## Function library

The library registers **186 names** in Excel: 117 appear in the function wizard and 69 are hidden
aliases that keep older formulas working from a cell. By engine: R 97 (57 plus 40), Julia 47 (28 plus
19) and Python 42 (32 plus 10). At the start-up of 28 December 2026 the counts were 188 and 119,
because that machine also had two `usr_*` functions of its own. `=NEVEN.Status()` reports a larger
number, 259: that is the size of the add-in registration list (indices 1000 to 1258), not the number
of names you can type in a cell. Those 259 indices are the ones of an installation where R, Julia and
Python were all discovered; an engine that is missing contributes no functions to the list, so the
figure is lower on a machine with fewer engines.

- **R:** the `R4XCL` package, with JSON descriptors that feed the Excel function wizard.
- **Julia:** the `J4XCL` modules. The precompiled system image is optional since 18 December 2026;
  without it, the first use of each package compiles once.
- **Python:** the modules under `src/libreria/PYTHON`, on top of the embedded interpreter.

NEVEN does not install R, Python or Julia packages. When a package is missing, the cell returns the
command that installs it. `R.Instalar`, `P.Instalar` and `J.Instalar` are explicit user actions run
from a cell; no installer and no agent runs them on the user's behalf.

## Documentation

| Document | Contents |
|---|---|
| `src/docs/Arquitectura/Arquitectura.md` | Detailed architecture |
| `src/docs/Contexto/Manual_de_mantenimiento.md` | Build, deployment and diagnostics |
| `src/docs/Mantenimiento/TROUBLESHOOTING.md` | Known issues |
| `src/docs/ANTES_DE_INICIAR.md` | What to check before the first run |
| `src/docs/ontologia/` | Project ontology: technical invariants per component |

## Module status

**NEVEN-SIM**, the Monte Carlo simulation module, is **frozen** and disabled in the build
(`BUILD_NEVEN_SIM=OFF`, `src/CMakeLists.txt:118`). Its code stays in `src/NEVEN-SIM`, the installer
neither offers it nor ships it, and resuming it is pending a rethink. The reason and the condition
for resuming it are recorded in `.kiro/specs/neven-sim/tasks.md`.

The Studio **"Create NEVEN function" wizard** is also frozen, behind the `TaskPane.creadorFunciones`
key of `neven-config.json` (`false` by default). What ships in its place is the agent skill
`src/skills/neven-crear-funcion`, which the user adds to the AI agent they already use. See
`src/skills/neven-crear-funcion/COMO_USAR_CON_TU_AGENTE.md`.

## Provenance

Master's thesis work by **Minor Bonilla Gómez**, Universidad de Costa Rica. The paper describing
the system is in `src/docs/Paper/`.

License: see `src/LICENSE`.

---
---

# NEVEN (Español)

**Add-in de Microsoft Excel que ejecuta R, Julia y Python desde celdas de hoja de cálculo.**

NEVEN es un add-in XLL escrito en C++17 que embebe tres motores de scripting en procesos
independientes y los expone como funciones nativas de Excel. Una celda puede llamar a un modelo de
R, a una simulación en Julia o a un script de Python, y recibir el resultado como valor, tabla o
gráfico interactivo.

```excel
=NEVEN.r("lm(mpg ~ wt, data = mtcars)")
=NEVEN.j("using Statistics; mean(rand(10_000))")
=NEVEN.P("import numpy as np; np.linalg.svd(A)")
```

## Arquitectura

Cuatro capas, con los motores aislados en procesos hijo para que un fallo en el lenguaje no derribe
Excel.

| Componente | Qué hace |
|---|---|
| `NEVEN64.xll` | Add-in principal que Excel carga. Registra las funciones y orquesta el resto |
| `ControlR.exe` | Embebe R 4.6.1 |
| `ControlJulia.exe` | Embebe Julia 1.12.6 |
| `ControlPython.exe` | Embebe Python 3.12.10 de python.org (Stable ABI) |
| `NEVENRibbon.dll` | Pestaña nativa en la cinta de Excel (COM add-in) |
| TaskPane | Interfaz web servida en local: ocho pestañas de trabajo más configuración y ayuda |

La comunicación entre el XLL y los procesos de lenguaje usa **Named Pipes de Windows con Protocol
Buffers**. El visor de resultados es **WebView2**, e integra notebooks reactivos de **Pluto.jl** y
documentos de **Quarto**.

## Estructura del repositorio

El proyecto vive bajo `src/`. El resto de la raíz es soporte.

```
src/              Código fuente: Core, ControlR, ControlJulia, ControlPython,
                  Common, PB, Ribbon, NEVEN-SIM, TaskPane, libreria, tests, docs
docs/             Ontologías del proyecto
android/          Cliente Android (NEVEN Launcher)
external/         Dependencias de terceros
.github/          Integración continua
.kiro/            Especificaciones, ontología y bitácora de desarrollo
```

## Construcción

Requisitos: **Visual Studio 2022** con herramientas de C++, **CMake 3.15+**, y los runtimes de R,
Julia y Python según los motores que se quieran. Protocol Buffers v21.12 y GoogleTest v1.14.0 se
descargan vía `FetchContent`.

```powershell
cmake -S src -B src/Build -DCMAKE_BUILD_TYPE=Release
cmake --build src/Build --config Release
```

El directorio de instalación en producción es `C:\NEVEN\`.

## Tests

**536 tests automatizados en 66 suites**, de los cuales 158 cubren el sandbox de ejecución. Se
ejecutan sin necesidad de Excel, R ni Julia gracias a cabeceras simuladas y a un puente de Excel de
prueba.

```powershell
ctest --test-dir src/Build -C Release --output-on-failure
```

## Librería de funciones

La biblioteca registra **186 nombres** en Excel: 117 figuran en el Asistente de funciones y 69 son
alias ocultos que mantienen vivas las fórmulas escritas con los nombres anteriores. Por motor: R 97
(57 más 40), Julia 47 (28 más 19) y Python 42 (32 más 10). En el arranque del 28 de diciembre de
2026 fueron 188 y 119, porque esa máquina tenía además dos funciones `usr_*` propias del usuario.
`=NEVEN.Status()` informa una cifra mayor, 259: es el tamaño de la lista de registro del add-in
(índices 1000 a 1258), no el número de nombres que se pueden escribir en una celda. Esos 259 índices
son los de una instalación con R, Julia y Python descubiertos; el motor que falta no aporta funciones a
la lista, de modo que en un equipo con menos motores la cifra es menor.

- **R:** paquete `R4XCL`, con descriptores JSON que alimentan el asistente de funciones de Excel.
- **Julia:** módulos `J4XCL`. La imagen de sistema precompilada es opcional desde el 18 de diciembre
  de 2026; sin ella, el primer uso de cada paquete compila una sola vez.
- **Python:** los módulos de `src/libreria/PYTHON` sobre el intérprete embebido.

NEVEN no instala paquetes de R, Python ni Julia. Cuando falta uno, la celda devuelve el comando que
lo instala. `R.Instalar`, `P.Instalar` y `J.Instalar` son acciones explícitas del usuario desde una
celda: ningún instalador y ningún agente las ejecuta por su cuenta.

## Documentación

| Documento | Contenido |
|---|---|
| `src/docs/Arquitectura/Arquitectura.md` | Arquitectura detallada |
| `src/docs/Contexto/Manual_de_mantenimiento.md` | Construcción, despliegue y diagnóstico |
| `src/docs/Mantenimiento/TROUBLESHOOTING.md` | Problemas conocidos |
| `src/docs/ANTES_DE_INICIAR.md` | Qué revisar antes del primer uso |
| `src/docs/ontologia/` | Ontología del proyecto: invariantes técnicas por componente |

## Estado de los módulos

**NEVEN-SIM**, el módulo de simulación Monte Carlo, está **congelado** y desactivado en la
construcción (`BUILD_NEVEN_SIM=OFF`, `src/CMakeLists.txt:118`). Su código se conserva en
`src/NEVEN-SIM`, el instalador no lo ofrece ni lo entrega, y retomarlo queda pendiente de
replantear. El motivo y la condición para retomarlo están en `.kiro/specs/neven-sim/tasks.md`.

El asistente **«Crear función NEVEN»** de Studio también está congelado, detrás de la clave
`TaskPane.creadorFunciones` de `neven-config.json` (`false` por defecto). En su lugar se entrega el
skill de agente `src/skills/neven-crear-funcion`, que el usuario agrega al agente de IA que ya
utiliza. Ver `src/skills/neven-crear-funcion/COMO_USAR_CON_TU_AGENTE.md`.

## Procedencia

Trabajo de tesis de maestría de **Minor Bonilla Gómez**, Universidad de Costa Rica. El artículo que
describe el sistema está en `src/docs/Paper/`.

Licencia: ver `src/LICENSE`.
