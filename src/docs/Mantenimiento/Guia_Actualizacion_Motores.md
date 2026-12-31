# Guía de Actualización de Motores — NEVEN

> **Versión:** 2026-08-07
> **Aplica a:** NEVEN v2.3.2+
> **Audiencia:** Usuario final, investigador, administrador de NEVEN

---

## Resumen rápido

NEVEN integra tres motores de lenguaje (R, Julia, Python). Cada uno puede actualizarse de forma **independiente** sin necesidad de recompilar el sistema, con los matices indicados en este documento.

| Motor | Gestor recomendado | Comando de actualización | Requiere acción post-actualización |
|:---|:---|:---|:---|
| R | winget | `winget upgrade --id RProject.R` | Ninguna — automático |
| Julia | juliaup | `juliaup update` | Nada (la imagen opcional, si la usa, se reconstruye) |
| Python | instalador de python.org | Descargar e instalar `python-3.12.10-amd64.exe` | Ninguna — automático |

---

## 1. Actualizar R

### Procedimiento

```powershell
winget upgrade --id RProject.R
```

### Cómo verificar en Excel

```excel
=NEVEN.R("R.version.string")
```
Retorna algo como: `"R version 4.6.1 (2025-09-12)"`

### Notas técnicas

- NEVEN detecta automáticamente la versión de R instalada mediante el registro de Windows.
- ControlR.exe utiliza carga dinámica de `R.dll` — funciona con cualquier versión R 3.5+.
- No se requiere recompilar ni cambiar ningún archivo de configuración.
- Si `R.home` en `neven-config.json` está en blanco (`""`), NEVEN usa la versión más reciente detectada.

### Configuración manual (opcional)

Si se tienen varias versiones de R instaladas y se quiere forzar una específica, editar `C:\NEVEN\neven-config.json`:

```json
"R": {
  "home": "C:\\Program Files\\R\\R-4.6.1",
  ...
}
```

Dejar `"home": ""` para detección automática.

---

## 2. Actualizar Julia

### Procedimiento

```powershell
# Con juliaup (recomendado):
juliaup update

# Sin juliaup — instalador manual desde:
# https://julialang.org/downloads/
```

### Cómo verificar en Excel

```excel
=NEVEN.J("string(VERSION)")
```
Retorna algo como: `"1.12.6"`

### Notas técnicas

- Si usa la imagen opcional (`neven_julia.dll`) y actualiza Julia, NEVEN detecta que fue compilada con otra versión y usa **init estándar** (`jl_init()`). No ocurre ningún crash. Sin imagen siempre arranca así.
- La primera llamada a una función `J.*` tarda 5-6 s en cada sesión (compila el código de NEVEN), con o sin imagen. Las siguientes tardan milisegundos.
- Los paquetes de usuario (DataFrames, Distributions, CairoMakie) se compilan la primera vez que se usan en un depot nuevo: hasta ~10 minutos, una sola vez.

### 2.1 Reconstruir la imagen opcional después de actualizar Julia

La imagen es **opcional, avanzada y sin mantenimiento**. Ahorra compilar los paquetes de usuario en cada sesión (`using CairoMakie` ~0,002 s frente a ~3,5 s; primer gráfico ~0,8 s frente a ~11-14 s) y cuesta ~1 GiB, ~770 MB de memoria en reposo y ~0,7-0,9 s de arranque. No ayuda a las funciones `J.*` de NEVEN.

**Opción A — Botón del Ribbon (más fácil):**
1. Ribbon NEVEN → grupo **Notebooks** → botón **Sysimage** (genera la imagen opcional)
2. Confirmar el diálogo → esperar 5-10 minutos → reiniciar Excel

**Opción B — Línea de comandos:**
```powershell
$env:NEVEN_HOME = "C:\NEVEN\"
julia "C:\NEVEN\scripts\build-julia-sysimage.jl"
# Al terminar, reiniciar Excel
```

La imagen nueva quedará en `C:\NEVEN\neven_julia.dll` y se activará automáticamente la próxima vez que abra Excel.

---

## 3. Actualizar Python

### Procedimiento

La versión medida y configurada es 3.12.10 de python.org. Descargue el instalador
`python-3.12.10-amd64.exe` de https://www.python.org/downloads/release/python-31210/ y ejecútelo con
Excel cerrado.

### Cómo verificar en Excel

```excel
=NEVEN.P("sys.version")
```
Retorna algo como: `"3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, ...) [MSC ...]"`

### Notas técnicas

- NEVEN usa la **Stable ABI** de Python (`python3.dll`). La versión medida y configurada es 3.12.10 de python.org, en la clave `NEVEN.Python.home` de `neven-config.json`.
- ControlPython.exe no requiere recompilación al actualizar Python.
- Si Python está en una ruta no estándar, configurar en `neven-config.json`:

```json
"Python": {
  "home": "C:\\Users\\Usuario\\AppData\\Local\\Programs\\Python\\Python312",
  ...
}
```

Dejar `"home": ""` para detección automática.

---

## 4. Instalar paquetes R

Para instalar paquetes R adicionales que sus funciones requieran:

```excel
=NEVEN.R("install.packages('nombre_paquete')")
```

O desde la consola R del Ribbon: **Motores → Consola → tab R**.

Los paquetes que NEVEN usa internamente (plm, AER, sandwich, vars, etc.) están preinstalados en la librería de NEVEN.

---

## 5. Instalar paquetes Julia

```excel
=NEVEN.J("import Pkg; Pkg.add(\"NombrePaquete\")")
```

O en la consola Julia del Ribbon.

**Nota:** Si instala paquetes nuevos y usa la imagen opcional, esta no los incluye: se compilan la primera vez que se usan (una vez por depot).

---

## 6. Instalar paquetes Python

```excel
=NEVEN.P("import subprocess; subprocess.run(['pip', 'install', 'nombre_paquete'])")
```

O desde la consola del sistema:

```powershell
pip install nombre_paquete
```

---

## 7. Verificar estado de todos los motores

```excel
=NEVEN.status()
```

Retorna un resumen de conexión, versión y funciones registradas de los 3 motores.

---

## 8. Solución de problemas comunes

### Excel se congela al cargar NEVEN

1. Cerrar Excel completamente
2. En PowerShell:
   ```powershell
   taskkill /F /IM ControlR.exe /T
   taskkill /F /IM ControlJulia.exe /T
   taskkill /F /IM ControlPython.exe /T
   ```
3. Limpiar el registro de add-ins problemáticos:
   ```powershell
   Remove-Item "HKCU:\Software\Microsoft\Office\16.0\Excel\Resiliency\StartupItems" -Force -ErrorAction SilentlyContinue
   ```
4. Abrir Excel de nuevo

### Julia muy lenta en el primer cálculo

Normal si es la primera vez que usa un paquete de Julia en un depot nuevo: se compila (hasta ~10 minutos, una sola vez). La primera llamada a una función `J.*` tarda 5-6 s en cada sesión.

### Julia crashea al cargar

La imagen opcional es incompatible con la versión de Julia instalada. NEVEN lo detecta y usa init estándar automáticamente. Si el crash persiste:

```powershell
# Desactivar la imagen manualmente:
Rename-Item "C:\NEVEN\neven_julia.dll" "C:\NEVEN\neven_julia.dll.bak"
```

Luego, si la quiere, reconstruirla con el botón del Ribbon.

### Error "motor no disponible" en Excel

El proceso hijo (ControlR/Julia/Python) no inició correctamente. Verificar:

```powershell
# Ver logs:
Get-Content "$env:TEMP\controlcontrolr.log" -Tail 20
Get-Content "$env:TEMP\controlcontroljulia.log" -Tail 20
```

---

## 9. Respaldar la instalación antes de actualizar

Si prefiere tener un punto de retorno antes de actualizar:

```powershell
# Respaldar los ejecutables actuales
Copy-Item "C:\NEVEN\ControlR.exe" "C:\NEVEN\ControlR.exe.bak"
Copy-Item "C:\NEVEN\ControlJulia.exe" "C:\NEVEN\ControlJulia.exe.bak"
Copy-Item "C:\NEVEN\NEVEN64.xll" "C:\NEVEN\NEVEN64.xll.bak"
```

Para restaurar, simplemente revertir los nombres.

---

*NEVEN — Universidad de Costa Rica · Maestría en Matemática Aplicada · Minor Bonilla Gómez*
