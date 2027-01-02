' NEVEN Studio - Launcher de un solo clic
' Doble clic para abrir NEVEN Studio en el browser.
' No muestra ventana de terminal.

Option Explicit

Const NEVEN_HOME   = "C:\NEVEN\"
Const STUDIO_URL   = "https://localhost:5555/taskpane.html?v=20260819c"
Const HEALTH_URL   = "https://localhost:5555/health"
Const WAIT_MS      = 500
Const MAX_WAIT_SEC = 45

Dim oShell, oHTTP, oFSO
Set oShell = CreateObject("WScript.Shell")
Set oFSO   = CreateObject("Scripting.FileSystemObject")

' -- 1. Verificar que Python y start_studio.py existen --
Dim pythonExe, launcherScript
pythonExe      = NEVEN_HOME & "python\python.exe"
launcherScript = NEVEN_HOME & "taskpane\start_studio.py"

If Not oFSO.FileExists(pythonExe) Then
    pythonExe = "python"
End If

If Not oFSO.FileExists(launcherScript) Then
    MsgBox "No se encontro start_studio.py en " & launcherScript, vbCritical, "NEVEN Studio"
    WScript.Quit 1
End If

' -- 2. Si el servidor ya esta corriendo, solo abrir el browser --
If ServerRunning() Then
    oShell.Run STUDIO_URL, 1, False
    WScript.Quit 0
End If

' -- 3. Limpiar procesos huerfanos antes de arrancar --
' Esto evita que el mutex de instancia unica bloquee el nuevo arranque
oShell.Run "cmd /c taskkill /F /IM ControlR.exe /T >nul 2>&1", 0, True
oShell.Run "cmd /c taskkill /F /IM ControlJulia.exe /T >nul 2>&1", 0, True
oShell.Run "cmd /c taskkill /F /IM ControlPython.exe /T >nul 2>&1", 0, True

' Pausa breve para que los procesos terminen y el mutex se libere
WScript.Sleep 2000

' -- 4. Lanzar el servidor en background (sin ventana) --
Dim cmd
cmd = """" & pythonExe & """ """ & launcherScript & """ --no-browser"
oShell.Run cmd, 0, False

' -- 5. Esperar a que el servidor este listo --
Dim elapsed, ready
elapsed = 0
ready   = False

Do While elapsed < MAX_WAIT_SEC * 1000
    WScript.Sleep WAIT_MS
    elapsed = elapsed + WAIT_MS
    If ServerRunning() Then
        ready = True
        Exit Do
    End If
Loop

' -- 6. Abrir el browser --
If ready Then
    oShell.Run STUDIO_URL, 1, False
Else
    MsgBox "El servidor NEVEN Studio tardo mas de " & MAX_WAIT_SEC & " segundos en arrancar." & _
           Chr(13) & Chr(10) & Chr(13) & Chr(10) & _
           "Verifique que R, Python y/o Julia estan instalados.", _
           vbExclamation, "NEVEN Studio"
End If

WScript.Quit 0

' -- Helper: probar si el servidor responde --
Function ServerRunning()
    On Error Resume Next
    ' El servidor atiende por https con el certificado local que genera el instalador.
    ' ServerXMLHTTP admite ignorar errores de certificado solo para esta peticion a localhost
    ' (2 = SXH_OPTION_IGNORE_SERVER_SSL_CERT_ERROR_FLAGS); no cambia ninguna configuracion global.
    Set oHTTP = CreateObject("MSXML2.ServerXMLHTTP")
    oHTTP.setTimeouts 2000, 2000, 3000, 3000
    oHTTP.setOption 2, 13056
    oHTTP.open "GET", HEALTH_URL, False
    oHTTP.send
    ServerRunning = (oHTTP.status = 200)
    Set oHTTP = Nothing
    On Error GoTo 0
End Function
