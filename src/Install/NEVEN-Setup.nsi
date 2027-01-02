; ============================================================
; NEVEN Installer Script for NSIS
; Excel Add-in with R, Julia, and Python integration
; ============================================================

!include "MUI2.nsh"
!include "FileFunc.nsh"

; ============================================================
; General Configuration
; ============================================================

Name "NEVEN"
OutFile "NEVEN-Setup.exe"
InstallDir "C:\NEVEN"
InstallDirRegKey HKCU "Software\NEVEN" "InstallDir"
RequestExecutionLevel admin
Unicode True

; Version Information
!define VERSION "3.0.0"
!define PUBLISHER "Minor Bonilla Gomez"
!define WEBSITE "https://github.com/NEVEN-Project"

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "NEVEN"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "FileDescription" "NEVEN Excel Add-in Installer"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Copyright (C) 2026 ${PUBLISHER}"

; ============================================================
; Modern UI Configuration
; ============================================================

!define MUI_ICON "Dist\NEVEN_studio.ico"
!define MUI_UNICON "Dist\NEVEN_studio.ico"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_BITMAP "Dist\header.bmp"
!define MUI_HEADERIMAGE_RIGHT
!define MUI_WELCOMEFINISHPAGE_BITMAP "Dist\wizard.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "Dist\wizard.bmp"
!define MUI_ABORTWARNING

; Welcome Page
!define MUI_WELCOMEPAGE_TITLE "Bienvenido al instalador de NEVEN"
!define MUI_WELCOMEPAGE_TEXT "Este asistente instalara NEVEN ${VERSION} en su computadora.$\r$\n$\r$\nNEVEN es un add-in para Microsoft Excel que integra R, Julia y Python como motores de scripting embebidos.$\r$\n$\r$\nRequisitos:$\r$\n  - Windows 10/11 (64-bit)$\r$\n  - Microsoft Excel 2016 o superior$\r$\n$\r$\nLos tres motores son opcionales y los instala usted: NEVEN no descarga ni instala R, Julia ni Python. Al final de la instalacion se le informara cuales fueron detectados y se le daran los enlaces oficiales de descarga de los que falten.$\r$\n  - R 4.4+ (opcional)$\r$\n  - Julia 1.12+ (opcional)$\r$\n  - Python 3.10+ (opcional)$\r$\n$\r$\nHaga clic en Siguiente para continuar."

; Finish Page
!define MUI_FINISHPAGE_TITLE "Instalacion completada"
!define MUI_FINISHPAGE_TEXT "NEVEN ${VERSION} se ha instalado correctamente.$\r$\n$\r$\nPara comenzar:$\r$\n1. Abra Microsoft Excel$\r$\n2. La pestana NEVEN aparecera en el Ribbon$\r$\n3. El boton Motores le muestra que motores se detectaron y los enlaces oficiales de los que falten$\r$\n$\r$\nSi instala R, Julia o Python despues, activelos en NEVEN Studio > Settings > Motores y reinicie Excel.$\r$\n$\r$\nPara usar NEVEN Studio (TaskPane integrado):$\r$\n1. Vaya a Insertar > Complementos > Mis complementos$\r$\n2. Seleccione NEVEN Studio"
!define MUI_FINISHPAGE_RUN "$INSTDIR\NEVEN Studio.vbs"
!define MUI_FINISHPAGE_RUN_TEXT "Iniciar servidor NEVEN Studio"
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\docs\neven-docs.html"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Ver documentacion"

; ============================================================
; Pages
; ============================================================

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "license.rtf"
!insertmacro MUI_PAGE_DIRECTORY
; NEVEN-SIM esta congelado (decision del autor, 24-12): el instalador no lo ofrece, no hay pagina de componentes.
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; ============================================================
; Language
; ============================================================

!insertmacro MUI_LANGUAGE "Spanish"
!insertmacro MUI_LANGUAGE "English"

; ============================================================
; Installer Sections
; ============================================================

Section "NEVEN Core" SecCore
    SectionIn RO  ; Required section

    ; Comprobaciones de entorno antes de crear el directorio y de copiar nada. El .exe no
    ; reimplementa la logica: delega en Install-NEVEN.ps1 -PreflightOnly, que devuelve
    ; distinto de 0 SOLO si Office es de 32 bits. Ese caso es el peor para el usuario:
    ; NEVEN64.xll se registraria y Excel nunca lo cargaria, sin decir por que. Un runtime de
    ; WebView2 ausente solo afecta al visor, asi que avisa y devuelve 0.
    ; El script corre desde $PLUGINSDIR, escribible solo por este proceso (INV-INS-05).
    InitPluginsDir
    File "/oname=$PLUGINSDIR\Install-NEVEN.ps1" "Install-NEVEN.ps1"

    DetailPrint "Comprobando el entorno (Office de 64 bits, runtime de WebView2)..."
    nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\Install-NEVEN.ps1" -PreflightOnly -Silent'
    Pop $0
    DetailPrint "Comprobaciones de entorno: codigo $0"
    StrCmp $0 "0" preflight_done 0
    Abort "NEVEN no se puede instalar en este equipo: las comprobaciones de entorno no se superaron (codigo $0).$\r$\n$\r$\nLa causa habitual es que Microsoft Office sea de 32 bits. NEVEN64.xll es un complemento de 64 bits: Excel lo registraria y nunca lo cargaria, sin decirle por que, asi que la instalacion se detiene aqui y todavia no se ha copiado nada.$\r$\n$\r$\nEl motivo exacto esta en la ventana de detalles de esta instalacion. Si Office es de 32 bits, reinstalelo en su version de 64 bits."
preflight_done:

    SetOutPath "$INSTDIR"

    ; Sondeo de permisos antes de copiar el primer fichero. El directorio por
    ; defecto es C:\NEVEN, y un directorio creado bajo C:\ hereda de la raiz del
    ; disco el ACE "NT AUTHORITY\Authenticated Users:(OI)(CI)(IO)(M)": sin
    ; endurecer, cualquier usuario autenticado puede sustituir un fichero que
    ; NEVEN ejecuta. Si aqui no se puede endurecer, abortar no deja nada a medias.
    ; El script corre desde $PLUGINSDIR, escribible solo por este proceso.
    InitPluginsDir
    File "/oname=$PLUGINSDIR\Set-InstallPermissions.ps1" "Set-InstallPermissions.ps1"

    DetailPrint "Comprobando si se pueden endurecer los permisos de $INSTDIR..."
    nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\Set-InstallPermissions.ps1" -InstallDir "$INSTDIR" -Probe'
    Pop $0
    DetailPrint "Sondeo de permisos: codigo $0"
    StrCmp $0 "0" permissions_probe_done 0
    StrCpy $9 "1"  ; el riesgo queda pendiente de aceptacion explicita
    DetailPrint "Los permisos de $INSTDIR no se pueden endurecer (codigo $0)"
    IfSilent 0 permissions_probe_ask
    DetailPrint "Modo silencioso: no hay forma de pedir que acepte el riesgo, se aborta"
    Abort "Los permisos de $INSTDIR no se pueden endurecer (codigo $0) y una instalacion silenciosa no puede pedir su confirmacion. Ejecute el instalador de forma interactiva, o elija un destino en un disco NTFS, o ejecutelo como administrador."
permissions_probe_ask:
    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION "Los permisos de $INSTDIR no se pueden endurecer (codigo $0).$\r$\n$\r$\nSin ese endurecimiento, cualquier usuario autenticado de esta maquina puede sustituir un fichero que NEVEN ejecuta (startup\*.py, functions\*.R, TaskPane\*, los ejecutables de los motores) y esperar a que NEVEN lo ejecute.$\r$\n$\r$\nCausas habituales: el destino esta en un sistema de ficheros que no guarda permisos (FAT32, exFAT, una unidad de red), o este proceso no tiene permiso para cambiarlos.$\r$\n$\r$\nTodavia no se ha copiado nada: si cancela, no quedara ninguna instalacion a medias.$\r$\n$\r$\nDesea continuar sin el endurecimiento, aceptando ese riesgo?" IDOK permissions_probe_done
    Abort "Instalacion cancelada: los permisos de $INSTDIR no se pudieron endurecer."
permissions_probe_done:
    
    ; Core binaries
    File "Dist\NEVEN64.xll"
    File "Dist\NEVENRibbon.dll"
    File "Dist\ControlR.exe"
    File "Dist\ControlJulia.exe"
    File "Dist\ControlPython.exe"
    
    ; Configuration files
    ; Una reinstalacion no puede perder lo que el usuario configuro (ai_profiles,
    ; db_connections): la configuracion existente se conserva como neven-config.json.bak
    ; antes de sobrescribirla, igual que hace Install-NEVENFiles en el instalador .ps1.
    ; $8 = "1" cuando esta instalacion encontro una configuracion anterior. Se usa al final de la
    ; seccion para decirselo al usuario fuera de la ventana de detalles, que esta colapsada.
    StrCpy $8 "0"
    IfFileExists "$INSTDIR\neven-config.json" 0 config_backup_done
    Delete "$INSTDIR\neven-config.json.bak"
    Rename "$INSTDIR\neven-config.json" "$INSTDIR\neven-config.json.bak"
    DetailPrint "Configuracion anterior conservada en neven-config.json.bak"
    StrCpy $8 "1"
config_backup_done:
    File "Dist\neven-config.json"
    File "Dist\neven-languages.json"
    File "Dist\packages-manifest.json"
    ; Lista de ficheros con su SHA-256 (generada por Build-Setup.ps1) y el script que la usa.
    File "Dist\install-manifest.json"
    File "Dist\NEVEN_studio.ico"
    File "Dist\NEVEN Studio.vbs"

    ; Manifiesto unico de NEVEN Studio (copia unica del repo, via Dist).
    ; El registro por usuario lo hace la seccion "Registro Office Add-in".
    File "Dist\manifest.xml"
    
    ; El instalador .ps1 se despliega para que el usuario pueda volver a correr
    ; -ConfigureOnly (redetectar motores) o -RegisterOnly (rehacer el registro)
    ; mas adelante. El registro de esta instalacion NO usa esta copia: ver la
    ; seccion de registro al final.
    File "Install-NEVEN.ps1"

    ; El script de permisos se despliega para que el usuario pueda auditar la
    ; instalacion cuando quiera:
    ;   Set-InstallPermissions.ps1 -InstallDir C:\NEVEN -AuditOnly
    File "Set-InstallPermissions.ps1"

    ; Comando de reparacion del registro de NEVEN Studio en Office:
    ;   Repair-NEVENTaskPane.ps1 -DryRun   (muestra que cambiaria)
    ;   Repair-NEVENTaskPane.ps1 -Apply    (lo aplica, con copia de seguridad)
    File "Repair-NEVENTaskPane.ps1"
    ; Auditoria de solo lectura de la instalacion (ver LEEME-CleanInstall.md):
    ;   Test-CleanInstall.ps1 -InstallDir C:\NEVEN
    File "Test-CleanInstall.ps1"
    
    ; Directories
    SetOutPath "$INSTDIR\functions"
    File /r "Dist\functions\*.*"
    
    SetOutPath "$INSTDIR\startup"
    File /r "Dist\startup\*.*"
    
    SetOutPath "$INSTDIR\TaskPane"
    File /r "Dist\TaskPane\*.*"
    
    SetOutPath "$INSTDIR\docs"
    File /r "Dist\docs\*.*"
    
    SetOutPath "$INSTDIR\examples"
    File /r "Dist\examples\*.*"
    
    SetOutPath "$INSTDIR\ontology"
    File /r "Dist\ontology\*.*"
    
    SetOutPath "$INSTDIR\prompts"
    File /r "Dist\prompts\*.*"
    
    SetOutPath "$INSTDIR\libreria"
    File /r "Dist\libreria\*.*"
    ; SKILLS de NEVEN (formato Agent Skills). neven-crear-funcion es para el agente del usuario e incluye su guia
    ; COMO_USAR_CON_TU_AGENTE.md; los otros 5 los usan el Profesor de Economia y el Excel Consultant de Studio.
    ; Solo las carpetas de estos SKILLS: otras carpetas de $INSTDIR\skills son del usuario y ni se tocan aqui
    ; ni las retira el desinstalador.
    SetOutPath "$INSTDIR\skills\neven-crear-funcion"
    File /r /x "__pycache__" /x "*.pyc" /x "*.pyo" /x "tests" /x "test_*" /x "conftest.py" "Dist\skills\neven-crear-funcion\*.*"
    SetOutPath "$INSTDIR\skills\citation-verification"
    File /r /x "__pycache__" /x "*.pyc" /x "*.pyo" /x "tests" /x "test_*" /x "conftest.py" "Dist\skills\citation-verification\*.*"
    SetOutPath "$INSTDIR\skills\econometria"
    File /r /x "__pycache__" /x "*.pyc" /x "*.pyo" /x "tests" /x "test_*" /x "conftest.py" "Dist\skills\econometria\*.*"
    SetOutPath "$INSTDIR\skills\excel-consultant"
    File /r /x "__pycache__" /x "*.pyc" /x "*.pyo" /x "tests" /x "test_*" /x "conftest.py" "Dist\skills\excel-consultant\*.*"
    SetOutPath "$INSTDIR\skills\statistical-analysis"
    File /r /x "__pycache__" /x "*.pyc" /x "*.pyo" /x "tests" /x "test_*" /x "conftest.py" "Dist\skills\statistical-analysis\*.*"
    SetOutPath "$INSTDIR\skills\unslop-academic"
    File /r /x "__pycache__" /x "*.pyc" /x "*.pyo" /x "tests" /x "test_*" /x "conftest.py" "Dist\skills\unslop-academic\*.*"
    ; Modulos de la Galeria de graficos que importa Studio (/api/charts). Los YAML viajan dentro de docs\ontologia.
    SetOutPath "$INSTDIR\scripts\ontology"
    File /r "Dist\scripts\ontology\*.*"
    ; Catalogo de graficos de anyplot (implementaciones y specification.md de los 361 graficos): sin el,
    ; /api/charts/{id}/code no devuelve codigo. El aviso MIT va primero y por su nombre, no por comodin:
    ; la licencia exige que acompane al codigo. Los informes de calidad (plots\<id>\metadata) no viajan.
    SetOutPath "$INSTDIR\external\anyplot"
    File "Dist\external\anyplot\LICENSE"
    File /r "Dist\external\anyplot\plots"
    ; Servidor de audiolibros que Studio arranca (boton Audiobook). El instalador no instala sus paquetes de
    ; Python ni FFmpeg. Sus carpetas de trabajo (Audiobook-Outputs\uploads, Audiobook-Outputs\output, Audiobook-Outputs\models) las
    ; crea Set-InstallPermissions.ps1 (DataDirs) o el servidor; sus datos no viajan aqui.
    SetOutPath "$INSTDIR\Audiobook"
    File /r /x "__pycache__" /x "*.pyc" /x "*.pyo" /x "tests" /x "*.bat" "Dist\Audiobook\*.*"
    
    ; Create additional directories
    CreateDirectory "$INSTDIR\graphics"
    CreateDirectory "$INSTDIR\notebooks"
    CreateDirectory "$INSTDIR\Audiobook-Outputs"
    CreateDirectory "$INSTDIR\Audiobook-Outputs\uploads"
    CreateDirectory "$INSTDIR\Audiobook-Outputs\output"
    CreateDirectory "$INSTDIR\Audiobook-Outputs\models"
    CreateDirectory "$INSTDIR\logs"
    CreateDirectory "$INSTDIR\temp"
    
    ; Write uninstaller
    WriteUninstaller "$INSTDIR\Uninstall-NEVEN.exe"
    
    ; Registry entries
    WriteRegStr HKCU "Software\NEVEN" "InstallDir" "$INSTDIR"
    WriteRegStr HKCU "Software\NEVEN" "Version" "${VERSION}"
    
    ; Add/Remove Programs entry
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                     "DisplayName" "NEVEN ${VERSION}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                     "UninstallString" "$\"$INSTDIR\Uninstall-NEVEN.exe$\""
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                     "InstallLocation" "$INSTDIR"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                     "DisplayIcon" "$INSTDIR\NEVEN_studio.ico"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                     "Publisher" "${PUBLISHER}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                     "DisplayVersion" "${VERSION}"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                      "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                      "NoRepair" 1
    
    ; Calculate installed size
    ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
    IntFmt $0 "0x%08X" $0
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN" \
                      "EstimatedSize" "$0"

    ; Registro y deteccion de motores. El .exe no reimplementa la logica del instalador:
    ; delega en Install-NEVEN.ps1 -RegisterOnly, que asume los ficheros ya copiados y hace
    ; lo que a esta seccion le faltaba: detectar los motores y parchear neven-config.json,
    ; limpiar los DisabledItems de Excel, escribir el valor OPEN<n> que hace que Excel
    ; cargue el XLL, generar el certificado de localhost de NEVEN Studio y avisar de los
    ; paquetes que instala el usuario. No despliega ficheros y no duplica el registro del
    ; COM del Ribbon, la ubicacion de confianza ni el manifiesto de Studio: de eso se
    ; ocupan las secciones siguientes, y duplicarlo solo anadiria riesgo.
    ;
    ; El script se ejecuta desde $PLUGINSDIR y con la ruta absoluta de
    ; powershell.exe: este instalador corre elevado (RequestExecutionLevel
    ; admin) y $INSTDIR puede ser un directorio que ya existia con una DACL
    ; permisiva, donde la copia del script se podria sustituir entre el File y
    ; el ExecToLog. $PLUGINSDIR solo es escribible por este proceso.
    InitPluginsDir
    File "/oname=$PLUGINSDIR\Install-NEVEN.ps1" "Install-NEVEN.ps1"

    DetailPrint "Registrando NEVEN en Excel y detectando motores (R, Julia, Python)..."
    nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\Install-NEVEN.ps1" -RegisterOnly -Silent -InstallDir "$INSTDIR"'
    Pop $0
    DetailPrint "Registro en Excel y deteccion de motores: codigo $0"
    Delete "$PLUGINSDIR\Install-NEVEN.ps1"

    ; Si este paso falla, NEVEN queda copiado pero sin activar: el valor OPEN de Excel es
    ; lo que hace que el complemento se cargue, y neven-config.json se queda con los
    ; valores de la plantilla, de modo que un motor instalado puede aparecer como
    ; desactivado. No se puede anunciar la instalacion como correcta sin decirlo: el
    ; DetailPrint de arriba vive en la ventana de detalles, colapsada por defecto.
    StrCmp $0 "0" engine_detection_done 0
    DetailPrint "El registro no se completo: NEVEN puede no cargarse en Excel y neven-config.json conserva los valores de la plantilla"
    IfSilent engine_detection_done 0
    MessageBox MB_OK|MB_ICONEXCLAMATION "El registro de NEVEN en Excel no se completo (codigo $0).$\r$\n$\r$\nLos ficheros estan copiados, pero Excel puede no cargar el complemento y neven-config.json conserva los valores de la plantilla: un motor que usted tenga instalado puede aparecer como desactivado.$\r$\n$\r$\nPara rehacer el registro y la deteccion, ejecute en PowerShell:$\r$\n    $INSTDIR\Install-NEVEN.ps1 -RegisterOnly$\r$\n$\r$\nSi instalo NEVEN en una carpeta donde su usuario no puede escribir, abra PowerShell como administrador.$\r$\n$\r$\nTambien puede activar los motores en NEVEN Studio > Settings > Motores. En ambos casos reinicie Excel."
engine_detection_done:

    ; Reinstalacion sobre una instalacion existente: esta seccion sustituyo neven-config.json por
    ; el de la plantilla y -RegisterOnly acaba de recuperar del .bak lo que es del usuario (perfiles
    ; de IA, conexiones, prompts y que motores quedan activados). Es su configuracion, asi que se le
    ; dice fuera de la ventana de detalles. Solo cuando hubo respaldo ($8) y el registro termino
    ; bien ($0): si fallo, el aviso de arriba ya le dice como rehacerlo y el .bak sigue intacto.
    StrCmp $8 "1" 0 config_notice_done
    StrCmp $0 "0" 0 config_notice_done
    IfSilent config_notice_done 0
    MessageBox MB_OK|MB_ICONINFORMATION "Ya habia una configuracion de NEVEN en $INSTDIR.$\r$\n$\r$\nLa anterior se conservo en:$\r$\n    $INSTDIR\neven-config.json.bak$\r$\n$\r$\nDe ese respaldo se recuperaron sus perfiles de IA, sus conexiones a bases de datos, sus prompts y su decision sobre que motores quedan activados. Las rutas y la deteccion de motores si se actualizaron con las de esta instalacion.$\r$\n$\r$\nSi echa algo en falta, el fichero .bak sigue ahi."
config_notice_done:

    ; Aplicacion de los permisos, al final de la seccion: ya no queda nada por
    ; escribir en $INSTDIR. El script declara que rutas quedan de solo lectura y
    ; cuales conservan la escritura, y comprueba el codigo de salida de cada
    ; operacion: un endurecimiento fallido se informa, no se omite en silencio.
    DetailPrint "Endureciendo los permisos de $INSTDIR..."
    nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\Set-InstallPermissions.ps1" -InstallDir "$INSTDIR"'
    Pop $0
    DetailPrint "Endurecimiento de permisos: codigo $0"
    Delete "$PLUGINSDIR\Set-InstallPermissions.ps1"

    StrCmp $0 "0" permissions_done 0
    DetailPrint "Los permisos de $INSTDIR no quedaron endurecidos (codigo $0)"
    ; Si el riesgo ya se acepto en el sondeo, no se vuelve a preguntar.
    StrCmp $9 "1" permissions_done 0
    IfSilent 0 permissions_ask
    DetailPrint "Modo silencioso: no hay forma de pedir que acepte el riesgo, se aborta"
    Abort "Los permisos de $INSTDIR no quedaron endurecidos (codigo $0). NEVEN quedo copiado pero sin activar en Excel: ejecute $INSTDIR\Uninstall-NEVEN.exe para retirarlo, o reinstale de forma interactiva para decidir si acepta el riesgo."
permissions_ask:
    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION "Los permisos de $INSTDIR no quedaron endurecidos (codigo $0).$\r$\n$\r$\nSin ese endurecimiento, cualquier usuario autenticado de esta maquina puede sustituir un fichero que NEVEN ejecuta (startup\*.py, functions\*.R, TaskPane\*, los ejecutables de los motores) y esperar a que NEVEN lo ejecute.$\r$\n$\r$\nEl detalle de lo que se midio esta en la ventana de detalles de esta instalacion. Para volver a medirlo:$\r$\n    $INSTDIR\Set-InstallPermissions.ps1 -InstallDir $INSTDIR -AuditOnly$\r$\n$\r$\nSi cancela, los ficheros ya estan copiados pero NEVEN no quedara activado en Excel: ejecute $INSTDIR\Uninstall-NEVEN.exe para retirar lo copiado.$\r$\n$\r$\nDesea continuar sin el endurecimiento, aceptando ese riesgo?" IDOK permissions_done
    Abort "Instalacion cancelada: los permisos de $INSTDIR no quedaron endurecidos."
permissions_done:

SectionEnd

; NEVEN-SIM (simulacion Monte Carlo) esta congelado: su codigo se conserva en src\NEVEN-SIM pero no se ofrece ni se instala.
; Las lineas Delete de NEVEN-SIM.xll en la desinstalacion se conservan para limpiar instalaciones anteriores.

Section "Registro COM Ribbon" SecRibbon
    SectionIn RO
    
    ; Register NEVENRibbon.dll
    ExecWait 'regsvr32 /s "$INSTDIR\NEVENRibbon.dll"'
    
    ; Create Ribbon registry key
    WriteRegStr HKCU "Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect" \
                     "FriendlyName" "NEVEN"
    WriteRegStr HKCU "Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect" \
                     "Description" "NEVEN Ribbon Menu"
    WriteRegDWORD HKCU "Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect" \
                      "LoadBehavior" 3

SectionEnd

Section "Registro Office Add-in" SecOfficeAddin
    SectionIn RO
    
    ; Registro por usuario (sin carpetas compartidas) del manifiesto unico de NEVEN
    ; Studio, mas limpieza de registros antiguos de NEVEN. Toda la logica vive en
    ; Repair-NEVENTaskPane.ps1, el mismo script que usan Install-NEVEN.ps1 y el
    ; comando de reparacion. Corre desde $PLUGINSDIR (INV-INS-05).
    InitPluginsDir
    File "/oname=$PLUGINSDIR\Repair-NEVENTaskPane.ps1" "Repair-NEVENTaskPane.ps1"
    DetailPrint "Registrando NEVEN Studio en Office para el usuario actual..."
    nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\Repair-NEVENTaskPane.ps1" -Apply -Silent -InstallDir "$INSTDIR"'
    Pop $0
    DetailPrint "Registro del complemento NEVEN Studio: codigo $0"
    StrCmp $0 "0" taskpane_register_done 0
    IfSilent taskpane_register_done 0
    MessageBox MB_OK|MB_ICONEXCLAMATION "NEVEN Studio no quedo registrado del todo en Office (codigo $0).$\r$\n$\r$\nPuede repararlo mas tarde con:$\r$\npowershell -File $\"$INSTDIR\Repair-NEVENTaskPane.ps1$\" -Apply"
taskpane_register_done:

SectionEnd

Section "Excel Trusted Location" SecTrustedLocation
    SectionIn RO
    
    ; Add NEVEN as Excel Trusted Location
    WriteRegStr HKCU "Software\Microsoft\Office\16.0\Excel\Security\Trusted Locations\NEVEN" \
                     "Path" "$INSTDIR\"
    WriteRegDWORD HKCU "Software\Microsoft\Office\16.0\Excel\Security\Trusted Locations\NEVEN" \
                      "AllowSubFolders" 1

SectionEnd

Section "Accesos directos" SecShortcuts
    
    ; Start Menu
    CreateDirectory "$SMPROGRAMS\NEVEN"
    CreateShortcut "$SMPROGRAMS\NEVEN\NEVEN Studio.lnk" "$INSTDIR\NEVEN Studio.vbs" \
                   "" "$INSTDIR\NEVEN_studio.ico"
    CreateShortcut "$SMPROGRAMS\NEVEN\Documentacion.lnk" "$INSTDIR\docs\neven-docs.html"
    CreateShortcut "$SMPROGRAMS\NEVEN\Desinstalar NEVEN.lnk" "$INSTDIR\Uninstall-NEVEN.exe"
    
    ; Desktop (optional)
    CreateShortcut "$DESKTOP\NEVEN Studio.lnk" "$INSTDIR\NEVEN Studio.vbs" \
                   "" "$INSTDIR\NEVEN_studio.ico"

SectionEnd

; ============================================================
; Uninstaller Section
; ============================================================

Section "Uninstall"
    
    ; Close Excel if running
    ExecWait 'taskkill /f /im excel.exe' $0
    
    ; Unregister COM
    ExecWait 'regsvr32 /u /s "$INSTDIR\NEVENRibbon.dll"'
    
    ; Remove XLL from Excel (XLSTART)
    Delete "$APPDATA\Microsoft\Excel\XLSTART\NEVEN64.xll"
    ; Retirar de Excel el valor OPEN que carga NEVEN64.xll (HKCU, Options de cada version). Solo
    ; se retira el valor cuyo contenido apunta a $INSTDIR\NEVEN64.xll; los OPEN de otros
    ; complementos se conservan y, como Excel los lee en orden y se detiene en el primero que
    ; falta, los que seguian al retirado suben un hueco. No se borra la clave Options.
    DetailPrint "Retirando el valor OPEN de NEVEN en Excel..."
    nsExec::ExecToLog `"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "foreach ($$k in @(Get-Item -Path 'HKCU:\Software\Microsoft\Office\*\Excel\Options' -ErrorAction SilentlyContinue)) { $$n = @($$k.GetValueNames() | Where-Object { $$_ -match '^OPEN\d*$$' } | Sort-Object { [int]('0' + ($$_ -replace 'OPEN','')) }); $$hit = @($$n | Where-Object { ([string]$$k.GetValue($$_)).IndexOf('$INSTDIR\NEVEN64.xll', [StringComparison]::OrdinalIgnoreCase) -ge 0 }); if ($$hit.Count -eq 0) { continue }; $$j = 0; foreach ($$o in $$n) { if ($$hit -contains $$o) { Remove-ItemProperty -LiteralPath $$k.PSPath -Name $$o -ErrorAction SilentlyContinue; continue }; $$t = ('OPEN', ('OPEN' + $$j))[[int]($$j -gt 0)]; if ($$t -ne $$o) { $$v = $$k.GetValue($$o); Remove-ItemProperty -LiteralPath $$k.PSPath -Name $$o -ErrorAction SilentlyContinue; Set-ItemProperty -LiteralPath $$k.PSPath -Name $$t -Value $$v }; $$j++ } }"`
    Pop $0
    DetailPrint "Retirada del valor OPEN de Excel: codigo $0"
    
    ; Quitar el registro de NEVEN Studio en Office: solo lo que NEVEN creo
    ; (valor con el Id del manifiesto y registros antiguos). No toca catalogos de la organizacion
    ; ni otros complementos. La copia de seguridad va a %TEMP%, fuera de $INSTDIR.
    IfFileExists "$INSTDIR\Repair-NEVENTaskPane.ps1" 0 taskpane_unregister_done
    nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Repair-NEVENTaskPane.ps1" -Uninstall -Apply -Silent -InstallDir "$INSTDIR" -BackupRoot "$TEMP\NEVEN_backup_taskpane_uninstall"'
    Pop $0
    StrCmp $0 "0" taskpane_unregister_done 0
    DetailPrint "El registro de NEVEN Studio en Office no se pudo limpiar del todo (codigo $0)"
taskpane_unregister_done:

    ; Certificado de localhost de NEVEN Studio, el que genera Install-NEVEN.ps1 (FriendlyName
    ; "NEVEN Studio localhost"). Se busca por ese nombre exacto: ningun otro certificado de
    ; localhost que el usuario tenga en su almacen se toca.
    DetailPrint "Retirando el certificado de NEVEN Studio..."
    nsExec::ExecToLog `"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -Path Cert:\CurrentUser\Root,Cert:\CurrentUser\My -ErrorAction SilentlyContinue | Where-Object FriendlyName -eq 'NEVEN Studio localhost' | Remove-Item -Force -ErrorAction SilentlyContinue"`
    Pop $0
    DetailPrint "Retirada del certificado de NEVEN Studio: codigo $0"
    StrCmp $0 "0" cert_removal_done 0
    DetailPrint "El certificado 'NEVEN Studio localhost' no se pudo retirar (codigo $0); puede quitarlo usted desde certmgr.msc"
cert_removal_done:

    ; Remove registry entries
    DeleteRegKey HKCU "Software\NEVEN"
    DeleteRegKey HKCU "Software\Microsoft\Office\Excel\Addins\NEVENRibbon.Connect"
    DeleteRegKey HKCU "Software\Microsoft\Office\16.0\Excel\Security\Trusted Locations\NEVEN"
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NEVEN"
    
    ; Remove shortcuts
    Delete "$DESKTOP\NEVEN Studio.lnk"
    RMDir /r "$SMPROGRAMS\NEVEN"
    
    ; functions\ mezcla lo que entrega NEVEN (el codigo de las funciones de libreria\ y los
    ; sidecars) con las funciones que escribe el usuario, de modo que no se puede retirar con un
    ; RMDir /r ni dejar intacta: una funcion renombrada o retirada entre versiones sobreviviria en
    ; la carpeta que recorre el XLL. Se borran solo las rutas que install-manifest.json declara bajo
    ; functions\, que es la misma politica guiada por el manifiesto de los desinstaladores .ps1; lo
    ; que el usuario puso ahi no figura en el manifiesto y por eso se conserva, y la carpeta solo se
    ; quita si queda vacia. Va ANTES del Delete de install-manifest.json, que es la unica lista de
    ; lo que instalo NEVEN.
    IfFileExists "$INSTDIR\install-manifest.json" 0 functions_cleanup_done
    DetailPrint "Retirando de functions\ solo lo que instalo NEVEN..."
    nsExec::ExecToLog `"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "$$m = Get-Content -LiteralPath '$INSTDIR\install-manifest.json' -Raw | ConvertFrom-Json; foreach ($$e in @($$m.files)) { if ($$e.path -like 'functions\*') { Remove-Item -LiteralPath (Join-Path '$INSTDIR' $$e.path) -Force -ErrorAction SilentlyContinue } }; if (@(Get-ChildItem -LiteralPath '$INSTDIR\functions' -Force -ErrorAction SilentlyContinue).Count -eq 0) { Remove-Item -LiteralPath '$INSTDIR\functions' -Force -ErrorAction SilentlyContinue }"`
    Pop $0
    DetailPrint "Retirada de lo que NEVEN instalo en functions\: codigo $0"
    StrCmp $0 "0" functions_cleanup_done 0
    DetailPrint "Parte de functions\ no se pudo retirar (codigo $0); puede borrar lo que sobre en $INSTDIR\functions"
functions_cleanup_done:

    ; Remove files (careful - preserve user data)
    Delete "$INSTDIR\NEVEN64.xll"
    Delete "$INSTDIR\NEVENRibbon.dll"
    Delete "$INSTDIR\ControlR.exe"
    Delete "$INSTDIR\ControlJulia.exe"
    Delete "$INSTDIR\ControlPython.exe"
    Delete "$INSTDIR\neven-languages.json"
    Delete "$INSTDIR\packages-manifest.json"
    Delete "$INSTDIR\install-manifest.json"
    ; neven-config.json NO se borra: la configuracion es del usuario (perfiles de IA,
    ; conexiones a bases de datos) y la decision del autor la incluye entre lo que la
    ; desinstalacion conserva, igual que functions\, graphics\ y notebooks\.
    Delete "$INSTDIR\Test-CleanInstall.ps1"
    Delete "$INSTDIR\NEVEN-SIM.xll"
    Delete "$INSTDIR\neven-sim-config.json"
    Delete "$INSTDIR\NEVEN_studio.ico"
    Delete "$INSTDIR\NEVEN Studio.vbs"
    Delete "$INSTDIR\Install-NEVEN.ps1"
    Delete "$INSTDIR\Set-InstallPermissions.ps1"
    Delete "$INSTDIR\Repair-NEVENTaskPane.ps1"
    Delete "$INSTDIR\manifest.xml"
    Delete "$INSTDIR\Uninstall-NEVEN.exe"
    
    ; Remove directories (only if empty or system-created)
    RMDir /r "$INSTDIR\startup"
    RMDir /r "$INSTDIR\TaskPane"
    RMDir /r "$INSTDIR\docs"
    RMDir /r "$INSTDIR\examples"
    RMDir /r "$INSTDIR\ontology"
    ; Prompts: se retiran los que entrego NEVEN (los .txt y prompts_config.json) y la
    ; carpeta solo se quita si queda vacia, de modo que prompts\custom, que es del
    ; usuario, sobrevive a la desinstalacion.
    Delete "$INSTDIR\prompts\*.txt"
    Delete "$INSTDIR\prompts\prompts_config.json"
    RMDir "$INSTDIR\prompts"
    RMDir /r "$INSTDIR\libreria"
    ; Solo los SKILLS que instalo NEVEN; skills\ se quita unicamente si queda vacia (puede tener skills del usuario).
    RMDir /r "$INSTDIR\skills\neven-crear-funcion"
    RMDir /r "$INSTDIR\skills\citation-verification"
    RMDir /r "$INSTDIR\skills\econometria"
    RMDir /r "$INSTDIR\skills\excel-consultant"
    RMDir /r "$INSTDIR\skills\statistical-analysis"
    RMDir /r "$INSTDIR\skills\unslop-academic"
    RMDir "$INSTDIR\skills"
    RMDir /r "$INSTDIR\scripts\ontology"
    RMDir "$INSTDIR\scripts"
    ; Catalogo de anyplot: el codigo y su aviso MIT se retiran juntos. external\ se quita solo si queda vacia.
    RMDir /r "$INSTDIR\external\anyplot"
    RMDir "$INSTDIR\external"
    RMDir /r "$INSTDIR\Audiobook"
    Delete "$INSTDIR\audiobook-server.log"
    RMDir "$INSTDIR\catalog"
    RMDir /r "$INSTDIR\temp"
    RMDir /r "$INSTDIR\logs"
    
    ; Datos del Audiobook: RMDir sin /r solo quita las carpetas vacias; si hay audiolibros, subidas o modelos se conservan
    RMDir "$INSTDIR\Audiobook-Outputs\uploads"
    RMDir "$INSTDIR\Audiobook-Outputs\output"
    RMDir "$INSTDIR\Audiobook-Outputs\models"
    RMDir "$INSTDIR\Audiobook-Outputs"
    ; Keep user directories (functions, graphics, notebooks, Audiobook-Outputs, y uploads, output, models de versiones anteriores) - let user delete manually
    
    ; Try to remove install dir (will fail if user files exist - that's OK)
    RMDir "$INSTDIR"
    
SectionEnd

; Section descriptions removed - requires Components page

; ============================================================
; Callback Functions
; ============================================================

Function .onInit
    ; Check if already installed
    ReadRegStr $0 HKCU "Software\NEVEN" "InstallDir"
    StrCmp $0 "" continue
        MessageBox MB_YESNO|MB_ICONQUESTION \
            "NEVEN ya esta instalado en $0.$\r$\n$\r$\nDesea reinstalar?" \
            IDYES continue
        Abort
    continue:
FunctionEnd

Function un.onInit
    MessageBox MB_YESNO|MB_ICONQUESTION \
        "Esta seguro que desea desinstalar NEVEN?$\r$\n$\r$\nNota: no se borra lo que usted creo. Se conservan functions, graphics, notebooks, Audiobook-Outputs, prompts\custom y su configuracion (neven-config.json)." \
        IDYES +2
    Abort
FunctionEnd
