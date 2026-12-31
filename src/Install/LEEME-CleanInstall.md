# Instalación limpia de NEVEN: cómo comprobarla

`Test-CleanInstall.ps1` audita una instalación de NEVEN sin cambiar nada en el equipo. Compara lo que hay en la carpeta de instalación con `install-manifest.json` (lista de ficheros con su SHA-256, generada por `Build-Setup.ps1` y entregada por el instalador) y revisa el registro, los motores y los permisos.

**Aviso:** el agente que preparó este instalador no ejecutó ninguna máquina virtual ni una instalación limpia real. Lo que se probó fue el script sobre un árbol temporal construido desde `Dist\` (resultado PASS, y FAIL al borrar un fichero). El procedimiento de abajo es para que usted lo haga.

## Qué comprueba

| Comprobación | Resultado FAIL cuando |
|--------------|-----------------------|
| Ficheros presentes | falta algún fichero de `install-manifest.json` (los opcionales, como NEVEN-SIM, pueden faltar) |
| SHA-256 de los ficheros | un fichero tiene otro contenido que el generado en la compilación (`neven-config.json` solo se comprueba que exista: el instalador le escribe los motores detectados) |
| `HKCU\Software\NEVEN` | no existe `InstallDir` o apunta a otra carpeta |
| Excel `WEF\Developer` | no hay un valor con el `<Id>` de `manifest.xml`, o no apunta a `<InstallDir>\manifest.xml` |
| `NEVENRibbon.Connect` | no está registrado como COM con `NEVENRibbon.dll` de la carpeta de instalación, o `LoadBehavior` no es 3 |
| Motores | R, Julia o Python están con `enabled=true` en `neven-config.json` y no hay motor en el disco. Un motor presente y desactivado sale como `WARN` y no cuenta como fallo |
| Permisos | `Set-InstallPermissions.ps1 -AuditOnly` devuelve un código distinto de 0 |

El código de salida es el número de fallos (0 = todo bien). Con `-ReportPath` el informe se guarda también en un fichero de texto.

## Opción A: usuario local nuevo en su propio equipo

1. Cree un usuario local de Windows sin privilegios de administrador (Configuración > Cuentas > Otros usuarios). El instalador pide elevación (RequestExecutionLevel admin): acepte el aviso con las credenciales de un administrador. Inicie sesión con el usuario nuevo.
2. Cierre Excel y NEVEN Studio en la sesión que vaya a usar.
3. Ejecute `NEVEN-Setup.exe` y acepte la carpeta por defecto `C:\NEVEN`. Si instaló antes en esta máquina, el instalador avisa de que NEVEN ya existe: elija una máquina o un usuario sin instalación previa para que la prueba sea limpia.
4. Abra PowerShell y ejecute:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File C:\NEVEN\Test-CleanInstall.ps1 -ReportPath "$env:USERPROFILE\neven-informe.txt"
   ```

5. Abra NEVEN Studio > Audiobook > Iniciar. En una instalación limpia, sin los paquetes de Python del Audiobook, debe aparecer el mensaje con la lista de paquetes que faltan y el comando para instalarlos (NEVEN no los instala). Instálelos y repita: el servidor debe pasar a "running". Sin FFmpeg el M4B no se genera: `winget install Gyan.FFmpeg`.
6. Abra Excel y compruebe a mano que aparece la pestaña NEVEN y que una fórmula `=NEVEN.r()` de la carpeta de ejemplos devuelve resultado (si R está instalado).
7. Guarde el informe. Cada línea `FAIL` indica qué falta; las líneas `WARN` son avisos.

Galería de gráficos: tras la instalación deben existir `scripts\ontology` (4 archivos .py) y `docs\ontologia\graficos` (363 YAML). Además necesita PyYAML, que NEVEN no instala: `=P.Instalar("pyyaml")`. Los skills `citation-verification`, `econometria`, `excel-consultant`, `statistical-analysis` y `unslop-academic` quedan junto a `neven-crear-funcion` en `skills\`.

## Opción B: máquina virtual

1. Cree una máquina virtual con Windows 10 u 11 (64 bits) y Microsoft Excel 2016 o superior. Tome una instantánea del sistema recién instalado.
2. Copie `NEVEN-Setup.exe` a la máquina virtual y ejecútelo con la carpeta por defecto.
3. Ejecute `Test-CleanInstall.ps1` como en el paso 4 de la opción A.
4. Instale R, Julia o Python después y ejecute la auditoría otra vez: `WARN` pasa a `PASS` cuando se activa el motor en NEVEN Studio > Settings > Motores y se reinicia Excel.
5. Vuelva a la instantánea para repetir la prueba desde cero.

## Probar solo los ficheros (sin instalar)

Para revisar un árbol copiado de `Dist\` a una carpeta temporal, sin registro ni permisos:

```powershell
powershell -NoProfile -File Test-CleanInstall.ps1 -InstallDir "$env:TEMP\neven-prueba" -SkipRegistry -SkipAcl
```

## Qué hacer con un FAIL

- Ficheros faltantes o con otro SHA-256: reinstale con el mismo `NEVEN-Setup.exe`. Si persiste, el instalador no corresponde al `install-manifest.json` que lleva dentro: reconstruya con `Build-Setup.ps1`.
- Registro de NEVEN Studio: `powershell -File C:\NEVEN\Repair-NEVENTaskPane.ps1 -Apply`.
- Permisos: `powershell -File C:\NEVEN\Set-InstallPermissions.ps1 -InstallDir C:\NEVEN -AuditOnly` muestra el detalle; aplique el endurecimiento ejecutando el instalador como administrador.
- Motor `enabled=true` sin motor en disco: instale el motor o desactívelo en NEVEN Studio > Settings > Motores.
