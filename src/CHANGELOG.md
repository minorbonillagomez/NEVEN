# Changelog

All notable changes to NEVEN (formerly RJ2XCL) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]
### Changed (congelar-creador-skill-dist)
- **Asistente «Crear funcion NEVEN» de Studio congelado** con el interruptor `TaskPane.creadorFunciones` de
  `neven-config.json` (default `false`; la plantilla lo trae). Congelado: `/api/creador/*` y el chat con
  `creador_sesion` responden 403 `creador_deshabilitado`, el panel y las tarjetas no se crean, y los prompts
  (chat general, catalogo de funciones, consultor Excel) dejan de ofrecer crear funciones. Ontologias, RAG y chat
  general no cambian. Con `true` (y Studio reiniciado) todo funciona como antes; el codigo y las pruebas se conservan.
- **SKILL para el agente del usuario**: los instaladores (`Sync-Dist.ps1`, `Build-Setup.ps1`, `NEVEN-Setup.nsi`,
  `Install-NEVEN.ps1`) copian `skills/neven-crear-funcion` a `<NEVEN home>\skills\neven-crear-funcion`, con la guia
  `COMO_USAR_CON_TU_AGENTE.md`. El desinstalador retira solo esa carpeta.
### Added (agente de Studio: crear funciones con el SKILL neven-crear-funcion)
- **Modo creacion** en la pestana Data IA («Crear funcion NEVEN»): ocho pasos, cada uno aprobado por el usuario con un
  clic; el estado vive en el servidor (`creador_funciones.py`, `/api/creador/*`). El SKILL entra completo y por paso
  (`skill_loader`: descripcion siempre, SKILL.md y referencias bajo demanda, sin truncar). Aviso explicito antes de enviar
  nada a un perfil de IA en la nube.
- **Instalacion y rollback** (`/api/creador/install/preview`, `install`, `rollback`): confirmacion con lista exacta de
  archivos, respaldo con manifiesto SHA-256 en `backup\`, Excel cerrado, sin sobrescribir; el `.R` se copia en bytes
  (ASCII sin BOM) antes que el sidecar (INV-SB-10).
- **`sandbox_guard.py`** (A-10): puerto de `SandboxVerifier.cc` aplicado a `/api/r|python|julia` y a Data Lab, que ahora
  valida y escapa `function_id`, columnas, parametros y `filter_clause`. `scripts/medir_sandbox.py` mide el corpus legitimo.
- Contenido no confiable: celdas y fragmentos RAG van delimitados en el prompt; la `key` del bridge y el `prompt_id` se validan.
### Changed
- **Chart Gallery**: el codigo R, Python y Julia ya no se ejecuta desde la galeria (se ve, copia e inserta en Run Script);
  se corrigio «Insertar en el editor» (apuntaba a un elemento inexistente) y se quito la ruta fija de un usuario.
### Fixed
- `_markdownToHtml` (datalab.js): el respaldo de KaTeX insertaba el LaTeX del asistente sin escapar.
- `/api/save_script`: al sobrescribir un archivo de `functions\` guarda antes una copia con SHA-256 en `backup\guardar-*`
  (accion manual del editor; no cambia nada mas). INV-SB-10 y el docstring de `creador_funciones.py` ahora dicen que
  `install` es el unico camino para funciones propuestas por el agente.
- Rollback del creador: el `proc` del manifiesto debe ser valido e igual al del identificador (antes un `proc` vacio
  hacia coincidir cualquier `UC_*`).
- Verificador: el simulador tiene su propio limite (100 s) y, al agotarse el tiempo, se mata todo el arbol de procesos
  (tambien en el runner del creador).
- Ejemplos de `libreria\EJEMPLOS` (6 de 7 que la sandbox de Run Script bloqueaba por texto en comentarios o docstrings):
  se reescribio el texto; `Python\quarto_functions.py` (subprocess real) sigue bloqueado y no se toco.
### Removed
- `/api/functions/create` y el bloque `neven-create-function` (escribian directo en `functions` con el contrato antiguo).

### Removed
- **Console/ (Electron REPL) eliminated** — The Electron 1.8.2 REPL application has been
  completely removed from the repository. It carried 50+ CVEs, 5 XSS vulnerabilities,
  and was fully replaced by the WebView2-based REPL (REPLManager + REPLBridge) which
  runs in-process without a separate Electron child process. This closes audit findings
  SEC-CRI-007, SEC-CRI-008, SEC-ALT-001 through SEC-ALT-003, SEC-ALT-006, SEC-MED-004,
  SEC-MED-005, and SEC-INF-002.

### Added
- **Security remediation** — Comprehensive security hardening addressing 36 audit findings:
  - InputSanitizer: character allowlist validation for all CreateProcess paths
  - SandboxVerifier: extended R/Julia blocklists, REPL + AutoLoader enforcement
  - MessageValidator: Protobuf frame validation before deserialization
  - SafePipeHandle: RAII wrapper with atomic read/write (TOCTOU prevention)
  - MSVC security flags: /GS, /guard:cf, /sdl, /DYNAMICBASE, /NXCOMPAT, /CETCOMPAT
  - GitHub Actions: permissions restricted to contents: read
  - .gitignore: comprehensive exclusion patterns for sensitive files
  - GetNevenEnvVar: NEVEN_ > RJ2XCL_ > BERT_ priority lookup
  - eval(parse()) eliminated from all R library files
  - Dead code removed (julia-0.7.ts, __pycache__, duplicate .neven_webview_dir)
  - Common/ reorganized into Security/ and IPC/ subdirectories
  - Doxygen documentation added to all public headers
  - docs/NAMING.md documenting NEVEN/RJ2XCL/BERT relationship

### Changed
- **Project renamed from RJ2XCL to NEVEN** -- All user-visible names, binaries, config files,
  environment variables, and documentation now use the NEVEN identity.
  Internal C++ symbols (RJ_ prefix) remain unchanged for ABI compatibility.
  - Excel functions: `RJ2XCL.VIEW(...)` -> `NEVEN.v(...)`, `RJ2XCL.R(...)` -> `NEVEN.r(...)`, etc.
  - Binaries: `RJ2XCL64.xll` -> `NEVEN64.xll`, `RJ2XCLRibbon.dll` -> `NEVENRibbon.dll`
  - Config: `rj2xcl-config.json` -> `neven-config.json`, `rj2xcl-languages.json` -> `neven-languages.json`
  - Log: `rj2xcl.log` -> `neven.log`
  - Environment variable: `RJ2XCL_HOME` -> `NEVEN_HOME`
  - Registry key: `RJ2XCL.DevOptions` -> `NEVEN.DevOptions`
  - COM ProgID: `RJ2XCLRibbon.Connect` -> `NEVENRibbon.Connect`
  - Deploy directory: `C:\RJ2XCL\` -> `C:\NEVEN\`
  - Ribbon tab label: "RJ2XCL" -> "NEVEN"
  - R startup environment: `RJ2XCL` -> `NEVEN`
  - Julia module: `module RJ2XCL` -> `module NEVEN` (alias `RJ` kept)
  - Function category in Excel Function Wizard: "RJ2XCL" -> "NEVEN"

### Added
- `CONTRIBUTING.md` -- Contributor guide for open-source collaboration
- `CODE_OF_CONDUCT.md` -- Contributor Covenant v2.1
- `CHANGELOG.md` -- This file
- GitHub Actions CI/CD pipeline (build + test on every push)
- Issue and Pull Request templates
- `Doxyfile` -- API documentation generation via Doxygen
- `docs/sops/architecture-overview.md` -- Consolidated English architecture reference
- `docs/sops/testing-guide.md` -- How to write and run tests
- `docs/UAT_Report.md` -- User Acceptance Testing protocol and results template
- `scripts/build-ribbon.ps1` -- Standalone MSBuild script for Ribbon COM DLL
- `scripts/generate-docs.ps1` -- Doxygen documentation generator
- `scripts/add-license-headers.ps1` -- GPL v3 header injection tool
- `Addin/CMakeLists.txt` -- XLL packaging integrated into CMake build

### Changed
- **GoogleTest pinned** to v1.14.0 (was `heads/main` -- non-reproducible)
- **`build.ps1`** -- Added `-Test` and `-Package` flags, improved error reporting
- **`README.md`** -- Bilingual (EN/ES), removed dead wiki links, added project status
- **`UserGuide.md`** -- Expanded from 47 to ~300 lines with full installation guide
- **`error-handling.md`** -- Status changed from "Propuesto" to "Vigente"
- **`Install/README.md`** -- Documented the installer pipeline and payload contents
- **`rj2xcl.h`** -- Removed legacy commented-out code blocks
- Standardized file extensions: `.cpp` -> `.cc` in `Common/` module

### Fixed
- Dead links in README.md pointing to non-existent wiki pages
- Inconsistent naming conventions between documented standards and actual code

---

## [2.0.0] -- 2026-03

### Added
- **Julia integration** -- Full support for Julia 1.x as a second scripting engine
- **RAII memory management** -- `RaiiXlOper` class for deterministic XLOPER12 lifecycle
- **Result\<T,E\> pattern** -- Deterministic error handling replacing exceptions
- **CMake build system** -- Migrated from MSBuild/VS solutions to CMake 3.15+
- **Protocol Buffers v21.12** -- Upgraded from v3.5.0, auto-fetched via FetchContent
- **Mock headers** -- R, Julia, and Excel SDK mocks for compilation without runtime deps
- **ConfigService** -- JSON-based configuration with graceful fallback
- **DiscoveryService** -- Automatic detection of R/Julia installations via Registry
- **SecurityService** -- SHA-256 script integrity verification
- **LogService** -- Structured logging to file and console
- **LanguageManager** -- Dynamic registry for R/Julia engine services
- **CallbackDispatcher** -- Centralized Command Dispatcher for cross-language callbacks
- **RibbonService** -- COM-based Excel Ribbon management
- **FileWatchService** -- Hot-reload of user scripts on file change
- **AutoLoader** -- Automatic sourcing of `.R` and `.jl` scripts from user directory
- **GCMonitor** -- Coordinated garbage collection across R/Julia/COM
- **SandboxVerifier** -- Malicious script pattern detection
- **Google Test suite** -- 7 test files covering RAII, security, discovery, callbacks
- **One-click installer** -- C# WinForms installer with optional R/Julia download
- **Excel Ribbon** -- Custom tab with Console, Reload, Install, Settings buttons

### Changed
- Renamed from "BERT Toolkit" to "RJ2XCL" (later renamed to "NEVEN")
- R support updated from 3.4.x to 4.x+
- C++ standard updated from C++11 to C++17
- Function prefixes changed to `NEVEN.r.*` and `NEVEN.j.*`
- COM type libraries pre-generated and embedded (`OfficeTypes/`)

---

## [1.0.0] -- 2018

### Added
- Original BERT Toolkit by Structured Data, LLC
- R integration for Excel via XLL add-in
- Basic Julia support (Julia 0.6.2)
- Console REPL (Electron-based)
- COM automation from R
- MSBuild-based build system

---

[Unreleased]: https://github.com/mboni/RJ2XCL/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/mboni/RJ2XCL/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/mboni/RJ2XCL/releases/tag/v1.0.0
