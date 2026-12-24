# NEVEN v2.0 -- Guia de Solucion de Problemas

**Universidad de Costa Rica -- Tesis de Maestria**

------------------------------------------------------------------------

## 1. Excel se atascó al abrir

**Sintoma:** Excel no responde al iniciar, se queda en pantalla blanca.

**Causa:** Procesos zombie de una sesion anterior bloquean los Named Pipes.

**Solucion:**
```powershell
# Matar todos los procesos
Stop-Process -Name "EXCEL","ControlR","ControlJulia","julia" -Force -ErrorAction SilentlyContinue
taskkill /F /IM msedgewebview2.exe 2>$null

# Esperar 5 segundos y abrir Excel
Start-Sleep -Seconds 5
```

**Prevencion:** Siempre cerrar Excel normalmente (no forzar cierre). Si Excel se congela, usar el Task Manager para matar EXCEL.EXE primero.

------------------------------------------------------------------------

## 2. El Ribbon NEVEN no aparece

**Sintoma:** La pestana NEVEN no se muestra en la cinta de Excel.

**Causa:** Excel deshabilito el COM Add-in despues de un crash.

**Solucion:**
```powershell
# Limpiar la lista de add-ins deshabilitados
Remove-Item "HKCU:\Software\Microsoft\Office\16.0\Excel\Resiliency\DisabledItems" -Force -ErrorAction SilentlyContinue
Remove-Item "HKCU:\Software\Microsoft\Office\16.0\Excel\Resiliency\CrashingAddinList" -Force -ErrorAction SilentlyContinue

# Verificar que el Ribbon esta habilitado
Set-ItemProperty -Path "HKCU:\Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect" -Name "LoadBehavior" -Value 3 -Type DWord

# Re-registrar si es necesario
regsvr32 "C:\NEVEN\NEVENRibbon.dll"
```

------------------------------------------------------------------------

## 3. Funciones retornan #NOMBRE?

**Sintoma:** `=NEVEN.r("1+1")` o `=J.Algebra(...)` retornan #NOMBRE?.

**Causas posibles:**

**3a. El XLL no esta cargado:**
- Verificar en Archivo --> Opciones --> Complementos que NEVEN64.xll esta activo
- Si no aparece, cargar manualmente: Examinar --> `C:\NEVEN\NEVEN64.xll`

**3b. R o Julia no conectaron:**
- Revisar `C:\NEVEN\neven.log` buscando "Connected 0 language service(s)"
- Verificar que ControlR.exe y ControlJulia.exe existen en `C:\NEVEN\`
- Verificar que R 4.4 o superior (medido con 4.6.1) y Julia 1.12.6+ estan instalados

**3c. Las funciones de usuario no se cargaron:**
- Ejecutar en VBA: `Application.Run "RJ_UpdateFunctions"`
- Verificar que los archivos .R y .jl estan en `Documents\NEVEN\functions\`

------------------------------------------------------------------------

## 4. Julia retorna "read error"

**Sintoma:** `=NEVEN.j("1+1")` retorna "read error" en lugar del resultado.

**Causa:** Julia no termino de procesar el startup script antes de recibir la llamada.

**Solucion:** Esperar 15 segundos despues de abrir Excel (el timer de recarga diferida necesita tiempo). Si persiste:
- Julia no necesita imagen: sin `C:\NEVEN\neven_julia.dll` arranca con `jl_init()` (~0,3 s hasta responder, ~3 s hasta poder usar las funciones)
- Si el primer uso de un paquete de Julia esta compilando (hasta ~10 min en un depot nuevo, una sola vez), esperar a que termine

------------------------------------------------------------------------

## 5. Julia funciones J.Algebra etc. no disponibles

**Sintoma:** `=NEVEN.j("1+1")` funciona pero `=J.Algebra(...)` retorna #NOMBRE?.

**Causa:** El archivo `functions.jl` no se cargo correctamente.

**Solucion:**
1. Verificar que `Documents\NEVEN\functions\functions.jl` existe
2. Verificar que el archivo usa `NEVEN.ListFunctions()` (no `RJ2XCL.ListFunctions()`)
3. Esperar 15 segundos y ejecutar `Application.Run "RJ_UpdateFunctions"`

------------------------------------------------------------------------

## 6. Regenerar la imagen opcional de Julia

**Cuando:** solo si decidio usar la imagen opcional (no es requisito, no se distribuye y no tiene mantenimiento): despues de actualizar Julia, modificar startup.jl, o si se corrompe. Alternativa: borrarla; ControlJulia arranca con `jl_init()`.

```powershell
# Cerrar Excel primero
Stop-Process -Name "EXCEL","ControlR","ControlJulia","julia" -Force -ErrorAction SilentlyContinue

# Generar la imagen (tarda 5-10 minutos)
$env:NEVEN_HOME = "C:\NEVEN\"
julia "scripts\build-julia-sysimage.jl"
```

**Resultado:** `C:\NEVEN\neven_julia.dll` (la imagen medida pesa ~1 GiB). Julia arranca ~0,7-0,9 s mas lento que sin imagen, con `using` de paquetes y primer grafico mas rapidos.

------------------------------------------------------------------------

## 7. WebView2 no muestra contenido

**Sintoma:** `=NEVEN.v(...)` retorna "WebView2 not available".

**Causa:** El runtime de WebView2 (Edge Chromium) no esta instalado.

**Solucion:** WebView2 viene preinstalado en Windows 10/11. Si falta:
- Descargar de https://developer.microsoft.com/en-us/microsoft-edge/webview2/

------------------------------------------------------------------------

## 8. R.Pivot o R.D3 no generan visualizacion

**Sintoma:** La formula retorna un path pero el viewer no abre.

**Causa:** Falta envolver con `NEVEN.v()`.

**Correcto:** `=NEVEN.v(R.Pivot(A1:E11, 1))`
**Incorrecto:** `=R.Pivot(A1:E11, 1)` (solo retorna el path del HTML)

------------------------------------------------------------------------

## 9. Paquetes R no instalados

**Sintoma:** R.Pivot retorna error sobre rpivotTable no encontrado.

**Solucion:**
```
=NEVEN.r("install.packages('rpivotTable', repos='https://cran.r-project.org', quiet=TRUE)")
```

Paquetes requeridos por las funciones de visualizacion:
- `rpivotTable` -- para R.Pivot y R.Dashboard
- `plotly` -- para R.GR_PlotlyView
- `htmlwidgets` -- para guardar widgets como HTML
- `jsonlite` -- para R.Esquisse, R.D3, R.Map
- `ggplot2` -- para R.GR_QuickPlot tipos 7-9

------------------------------------------------------------------------

## 10. Despliegue a C:\NEVEN\

**Procedimiento completo:**
```powershell
# 1. Matar procesos
Stop-Process -Name "EXCEL","ControlR","ControlJulia","julia" -Force -ErrorAction SilentlyContinue

# 2. Copiar binarios
Copy-Item "Build\Dist\NEVEN64.xll" "C:\NEVEN\NEVEN64.xll" -Force
Copy-Item "Build\Dist\NEVENRibbon.dll" "C:\NEVEN\NEVENRibbon.dll" -Force
Copy-Item "Build\Dist\ControlR.exe" "C:\NEVEN\ControlR.exe" -Force
Copy-Item "Build\Dist\ControlJulia.exe" "C:\NEVEN\ControlJulia.exe" -Force

# 3. Copiar startup scripts
Copy-Item "startup\startup.r" "C:\NEVEN\startup\startup.r" -Force
Copy-Item "startup\startup.jl" "C:\NEVEN\startup\startup.jl" -Force

# 4. Registrar Ribbon
regsvr32 "C:\NEVEN\NEVENRibbon.dll"

# 5. Abrir Excel
```

------------------------------------------------------------------------

## 11. Archivos de log

| Archivo | Ubicacion | Contenido |
|:---|:---|:---|
| neven.log | C:\NEVEN\ | Log principal del XLL |
| controlcontrolr.log | %TEMP%\ | Log de ControlR.exe |
| controlcontroljulia.log | %TEMP%\ | Log de ControlJulia.exe |

Para ver el log en tiempo real:
```powershell
Get-Content "C:\NEVEN\neven.log" -Wait -Tail 20
```

------------------------------------------------------------------------

*NEVEN v2.0 -- Universidad de Costa Rica -- Tesis de Maestria*


------------------------------------------------------------------------

## NUEVOS (Mayo 2026)

------------------------------------------------------------------------

## N1. Excel se atasca al cargar el XLL (Office WebView2 PreWarm)

**Síntoma:** Excel se congela al cargar NEVEN64.xll. El log muestra que R conecta pero el proceso no avanza.

**Causa:** El Windows Update KB5087051 (13/05/2026) introdujo procesos `msedgewebview2.exe` de Office ("PreWarm Empty Addin", "Storage Service", "Network Service") que consumen CPU y bloquean la inicialización.

**Solución:**
```powershell
# Deshabilitar Office WebView2 PreWarm
Set-ItemProperty -Path "HKCU:\Software\Microsoft\Office\16.0\Common" -Name "StartupBoost" -Value 0 -Type DWord
New-Item -Path "HKCU:\Software\Microsoft\Office\16.0\Wef" -Force
Set-ItemProperty -Path "HKCU:\Software\Microsoft\Office\16.0\Wef" -Name "EnablePreWarm" -Value 0 -Type DWord

# Matar procesos existentes
taskkill /F /IM msedgewebview2.exe
```

------------------------------------------------------------------------

## N2. Julia: funciones J.* muestran error #¡NOMBRE!

**Síntoma:** `=J.JM_Algebra(...)` retorna error de NOMBRE, pero `=NEVEN.j("1+1")` funciona.

**Causa:** Julia usa carga bajo demanda (lazyLoad). Las funciones J.* no se registran hasta que el usuario las activa.

**Solución:**
1. Haga clic en el botón **"Actualizar"** en la pestaña NEVEN del Ribbon (grupo Motores)
2. Espere ~30-60 segundos mientras Julia compila las funciones
3. Las funciones `=J.*` quedarán disponibles

------------------------------------------------------------------------

## N3. R.MR_Binario.C retorna PARSE ERROR con datos categóricos

**Síntoma:** Al usar datos con variables de texto (ej: German Credit), la función retorna PARSE ERROR.

**Causa:** Versiones anteriores requerían `Categorica=1` para datos con texto. La auto-detección resuelve esto automáticamente.

**Solución:**
- Use `Categorica=0` (default) — NEVEN detecta automáticamente las variables categóricas
- Si tiene variables numéricas que representan categorías (ej: 1=Soltero, 2=Casado), use `Categorica=1` para activar el diálogo de selección manual

------------------------------------------------------------------------

## N4. Excel ignora el XLL al cargarlo manualmente

**Síntoma:** Al seleccionar NEVEN64.xll desde Complementos, Excel no lo carga (no aparece error ni funciones).

**Causa:** Excel cachea información del add-in y rechaza silenciosamente un XLL que cambió de tamaño/hash.

**Solución:**
1. Copie el XLL con un nombre diferente: `NEVEN64_v2.xll`
2. Cargue la copia desde Complementos → Examinar
3. O limpie el registro:
```powershell
Remove-Item -Path "HKCU:\Software\Microsoft\Office\16.0\Excel\Resiliency" -Recurse -Force
```

------------------------------------------------------------------------

## N5. Procesos zombie impiden reiniciar Excel

**Síntoma:** Al cerrar y reabrir Excel, se atasca porque procesos de la sesión anterior siguen activos.

**Solución:**
```powershell
taskkill /F /IM EXCEL.EXE
taskkill /F /IM ControlR.exe
taskkill /F /IM ControlJulia.exe
taskkill /F /IM ControlPython.exe
taskkill /F /IM msedgewebview2.exe
Remove-Item -Path "HKCU:\Software\Microsoft\Office\16.0\Excel\Resiliency" -Recurse -ErrorAction SilentlyContinue
```
Espere 3 segundos y abra Excel.

------------------------------------------------------------------------

## NUEVOS (Julio 2026) — NEVEN Studio / DataLab

------------------------------------------------------------------------

## J1. DataLab muestra `raw={"columns":...}` en lugar del gráfico

**Síntoma:** El panel de resultados muestra texto crudo: `raw={"columns": ["name","label","type","value","tier"], "rows": [...]}`.

**Causa:** El servidor no puede parsear la respuesta de ControlR — la función R retorna un data.frame en formato directo pero el parser lo esperaba en formato transpuesto.

**Solución:** Verificar que `C:\NEVEN\startup\datalab_handler.py` es la versión del 31/07/2026 o posterior. La versión correcta contiene la función `_parse_slots_from_variable` con detección de `has_required_cols`. Reiniciar el servidor NEVEN Studio.

------------------------------------------------------------------------

## J2. DataLab retorna "unused arguments (Param = value)" en funciones GR

**Síntoma:** Error: `R: Error in GR_Funcion.Studio(...): unused arguments (Modo = "1", Ordenar = "1")`

**Causas posibles:**

**J2a. ControlR tiene cacheada la versión anterior de la función:**
- ControlR cachea funciones en el environment `NEVEN`, no en `globalenv()`
- El `source()` solo actualiza `globalenv()` — la versión vieja en NEVEN persiste
- **Solución:** Reiniciar ControlR.exe (desde el Task Manager o reiniciando NEVEN Studio)

**J2b. Parámetros de otra función contaminan la llamada:**
- Si `_dlState.parameters` tiene parámetros de una función anterior (ej: `MostrarPuntos` de BoxPlot)
- **Solución:** Hacer clic en una función diferente y volver a la función deseada (selectFunction resetea el estado)

**J2c. El archivo .R en producción es la versión antigua:**
- Verificar: `Select-String -Path "C:\NEVEN\functions\GR_Barras.Studio.R" -Pattern "Modo"`
- Si no aparece "Modo", el archivo es la versión antigua — copiar la nueva versión

------------------------------------------------------------------------

## J3. NEVEN Studio no arranca (puerto 5555 no disponible)

**Síntoma:** El browser muestra "No se puede acceder a este sitio" en localhost:5555.

**Diagnóstico:**
```powershell
netstat -ano | findstr :5555 | findstr LISTENING
```

Si no hay resultado, el servidor no está corriendo. Si hay resultado, hay un proceso colgado.

**Solución — proceso colgado:**
```powershell
# Obtener PID
netstat -ano | findstr :5555 | findstr LISTENING
# Matar proceso (reemplazar XXXXX con el PID)
taskkill /PID XXXXX /F
# Reiniciar con el .vbs
```

**Solución — servidor no arranca:**
- Verificar que Python 3.12+ está instalado
- Verificar que `C:\NEVEN\taskpane\start_studio.py` existe
- Limpiar pycache: `Remove-Item "C:\NEVEN\startup\__pycache__\*" -Force`

------------------------------------------------------------------------

## J4. Gráfico de Burbujas renderiza sin puntos visibles

**Síntoma:** El eje del gráfico aparece pero no se ven las burbujas.

**Causa:** El rol Color recibe una columna numérica de alta cardinalidad (ej: salarios). Versiones anteriores creaban un trace por valor único → 20+ traces de 1 punto cada uno, prácticamente invisibles.

**Solución:** La versión del 31/07/2026 detecta automáticamente si Color es numérico y usa colorscale continua de Plotly. Verificar versión del archivo `C:\NEVEN\functions\GR_EjemploAvanzado.Studio.R` — debe contener `color_is_num`.

------------------------------------------------------------------------

## J5. DataLab — el motor R no está disponible

**Síntoma:** Al ejecutar cualquier función en DataLab: "El motor R no está disponible. Verifique que ControlR.exe esté activo."

**Diagnóstico:**
```powershell
Invoke-WebRequest -Uri "http://localhost:5555/api/engines" -UseBasicParsing | Select-Object -ExpandProperty Content
```

Si `"r": false`, ControlR no conectó al pipe. El servidor arranca inmediatamente pero conecta los motores en background.

**Solución:**
1. Esperar 15-30 segundos después de iniciar el servidor
2. Verificar que ControlR.exe está corriendo: `Get-Process | Where-Object {$_.Name -like "*ControlR*"}`
3. Si no está corriendo, el `.vbs` de arranque no lo inició — revisar `neven-config.json` sección `Standalone.controlDir`

------------------------------------------------------------------------

## J6. NEVEN Studio no aparece en Insertar > Complementos (sin pestaña NEVEN)

**Síntoma:** En Excel, `Insertar > Complementos` no lista NEVEN Studio, o la lista cambia entre un arranque y otro. No existe la pestaña NEVEN ni el botón NEVEN Studio de Office.js. El panel no se puede abrir desde la cinta COM porque Office no cargó el complemento.

**Causa:** El Id `a1b2c3d4-e5f6-7890-abcd-ef1234567890` estaba registrado por varias vías con manifiestos distintos (valor y subclave de `WEF\Developer`, catálogos de carpeta compartida), o por ninguna. Un manifiesto sin `VersionOverrides` no crea la pestaña ni el botón, y uno con `http://localhost:5555` carga el panel en negro porque Studio sirve por https.

**Solución:** Cerrar Excel y ejecutar la reparación. Primero en modo simulación, que no cambia nada:

```powershell
powershell -NoProfile -File C:\NEVEN\Repair-NEVENTaskPane.ps1 -DryRun
```

Si el plan solo toca entradas de NEVEN, aplicarlo:

```powershell
powershell -NoProfile -File C:\NEVEN\Repair-NEVENTaskPane.ps1 -Apply
```

El script exporta las claves afectadas y copia los ficheros que cambia a `C:\NEVEN_backup_taskpane_<fecha>`, deja un valor con nombre igual al Id del manifiesto (`a1b2c3d4-e5f6-7890-abcd-ef1234567890`) en `HKCU\Software\Microsoft\Office\16.0\WEF\Developer` apuntando a `C:\NEVEN\manifest.xml`, sustituye el valor anterior `NEVENStudio` y verifica el manifiesto (Id, `https://localhost:5555/`, `VersionOverrides`). Después abrir Excel. No toca catálogos de la organización, catálogos creados por el usuario ni otros complementos; si un catálogo de usuario apunta dentro de `C:\NEVEN`, lo avisa y se quita desde el Centro de confianza. No editar el registro a mano.


---

## P1. Creador de Presentaciones — contenido embebido se recorta al escalar

**Síntoma:** Al aumentar el Zoom del contenido (> 1.0), la tabla o gráfico se ve cortado por los bordes.

**Causa:** Versiones anteriores usaban `overflow:hidden` en el contenedor del slide. `transform:scale` no afecta el layout — el elemento escala visualmente pero el contenedor sigue cortando.

**Solución (v2.2):** El contenedor usa `display:flex` sin `overflow:hidden`. El transform es `translate(Xvw, Yvh) scale(zoom)` sobre el elemento interno. Si persiste el problema, verificar que la versión de `script.js` en producción (`C:\NEVEN\taskpane\presentaciones\script.js`) sea >= 2026-08-02.

---

## P2. Creador de Presentaciones — cambiar una propiedad modifica todos los slides

**Síntoma:** Al cambiar el zoom o posición de un slide, los demás slides también se modifican.

**Causa:** La función `_updateFromPanel()` leía todos los campos del DOM simultáneamente. Si el DOM tenía valores residuales de un slide anterior, los sobreescribía en el slide activo.

**Solución (v2.2):** Cada campo del panel tiene su propia función de escritura que modifica únicamente su propiedad. Verificar versión de `script.js` >= 2026-08-02.

---

## P3. Creador de Presentaciones — panel de propiedades siempre vuelve al Slide 1

**Síntoma:** Al editar propiedades de cualquier slide distinto al primero, la lista de slides se resetea y vuelve a mostrar el Slide 1 como activo.

**Causa:** Los handlers de propiedades llamaban `_renderList()` en cada evento `input`, reconstruyendo todo el DOM de la lista y destruyendo la selección visual.

**Solución (v2.2):** `_renderList()` ahora solo se llama al agregar/eliminar/reordenar slides. Al editar propiedades se usa `_updateCurrentSlideLabel()` que actualiza solo el label del card activo. Verificar versión de `script.js` >= 2026-08-02.
