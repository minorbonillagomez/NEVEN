# NEVEN - FEAT-003: el instalador .exe deja de ser una segunda implementacion.
#
# Hasta el 31-12 habia dos instaladores con logicas distintas. El .nsi invocaba
# Install-NEVEN.ps1 -ConfigureOnly, un modo que solo detecta motores y sale sin registrar
# nada, de modo que el .exe copiaba los ficheros y nunca escribia el valor OPEN de Excel
# (sin el, el complemento no se carga) ni generaba el certificado de localhost de Studio.
# Y como cada instalador tenia su propia desinstalacion, las politicas eran opuestas: el
# .exe borraba neven-config.json y la carpeta prompts\ entera, el .ps1 borraba C:\NEVEN
# completo con un Remove-Item -Recurse y cinco reintentos.
#
# La decision del autor: el .exe delega en Install-NEVEN.ps1 -RegisterOnly, y la
# desinstalacion no borra lo que creo el usuario. Esta suite fija las dos cosas como texto
# sobre los scripts de entrega, que es donde viven.
import os
import re

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALL = os.path.join(_SRC, "Install")
_NSI = os.path.join(_INSTALL, "NEVEN-Setup.nsi")
_INSTALLER = os.path.join(_INSTALL, "Install-NEVEN.ps1")
_UNINSTALLER = os.path.join(_INSTALL, "Uninstall-NEVEN.ps1")

# Lo que la desinstalacion conserva en los dos caminos, por decision del autor.
_CARPETAS_DEL_USUARIO = ("functions", "graphics", "notebooks", "Audiobook-Outputs", "prompts\\custom")

# Invocaciones de Install-NEVEN.ps1 desde el .nsi, con los conmutadores que le pasa.
_RE_INVOCACION = re.compile(r"nsExec::ExecToLog[^\r\n]*Install-NEVEN\.ps1\"(?P<flags>[^\r\n]*)")


def _leer(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read()


@pytest.fixture(scope="module")
def nsi():
    return _leer(_NSI)


@pytest.fixture(scope="module")
def instalador():
    return _leer(_INSTALLER)


@pytest.fixture(scope="module")
def desinstalador():
    return _leer(_UNINSTALLER)


def _seccion_de_desinstalacion(nsi):
    inicio = nsi.index('Section "Uninstall"')
    return nsi[inicio:nsi.index("SectionEnd", inicio)]


def test_el_exe_invoca_registeronly_y_ya_no_configureonly(nsi):
    flags = [m.group("flags") for m in _RE_INVOCACION.finditer(nsi)]
    # Dos invocaciones: el sondeo del entorno y el registro.
    assert len(flags) == 2, flags
    assert any("-PreflightOnly" in f for f in flags), flags
    assert any("-RegisterOnly" in f for f in flags), flags
    assert not any("-ConfigureOnly" in f for f in flags), flags


def test_el_registro_recibe_el_directorio_de_instalacion(nsi):
    registro = [f for f in (m.group("flags") for m in _RE_INVOCACION.finditer(nsi)) if "-RegisterOnly" in f]
    assert len(registro) == 1
    assert "-Silent" in registro[0]
    assert '-InstallDir "$INSTDIR"' in registro[0]


def test_el_preflight_corre_antes_del_primer_fichero_de_contenido(nsi):
    preflight = nsi.index("-PreflightOnly")
    # La primera directiva que copia contenido del paquete.
    primer_fichero = nsi.index('File "Dist\\')
    assert preflight < primer_fichero
    # Y antes incluso de crear el directorio de instalacion.
    assert preflight < nsi.index('SetOutPath "$INSTDIR"')


def test_un_preflight_fallido_aborta_la_instalacion(nsi):
    inicio = nsi.index("-PreflightOnly")
    bloque = nsi[inicio:nsi.index("preflight_done:")]
    assert "Pop $0" in bloque
    assert 'StrCmp $0 "0" preflight_done 0' in bloque
    assert "Abort" in bloque
    assert "32 bits" in bloque


def test_la_reinstalacion_respalda_la_configuracion_del_usuario(nsi):
    # Una reinstalacion con el .exe perdia ai_profiles y db_connections.
    respaldo = nsi.index('Rename "$INSTDIR\\neven-config.json" "$INSTDIR\\neven-config.json.bak"')
    assert respaldo < nsi.index('File "Dist\\neven-config.json"')
    assert nsi.index('Delete "$INSTDIR\\neven-config.json.bak"') < respaldo


def test_la_documentacion_apunta_a_un_fichero_que_el_paquete_entrega(nsi):
    # docs\README.md no existe en el paquete; neven-docs.html si (Build-Setup.ps1 lo sincroniza).
    assert "docs\\README.md" not in nsi
    assert nsi.count("$INSTDIR\\docs\\neven-docs.html") == 2
    assert os.path.isfile(os.path.join(_SRC, "docs", "neven-docs.html"))


def test_el_exe_no_borra_la_configuracion_del_usuario(nsi):
    desinstalacion = _seccion_de_desinstalacion(nsi)
    assert 'Delete "$INSTDIR\\neven-config.json"' not in desinstalacion
    assert 'Delete "$INSTDIR\\neven-languages.json"' in desinstalacion


def test_el_exe_conserva_los_prompts_del_usuario(nsi):
    desinstalacion = _seccion_de_desinstalacion(nsi)
    # La carpeta entera ya no se borra: se retiran los prompts entregados y la carpeta solo
    # desaparece si queda vacia, de modo que prompts\custom sobrevive.
    assert 'RMDir /r "$INSTDIR\\prompts"' not in desinstalacion
    assert 'Delete "$INSTDIR\\prompts\\*.txt"' in desinstalacion
    assert 'Delete "$INSTDIR\\prompts\\prompts_config.json"' in desinstalacion
    assert 'RMDir "$INSTDIR\\prompts"' in desinstalacion


def test_el_exe_no_borra_ninguna_carpeta_del_usuario(nsi):
    desinstalacion = _seccion_de_desinstalacion(nsi)
    for carpeta in _CARPETAS_DEL_USUARIO:
        assert 'RMDir /r "$INSTDIR\\%s"' % carpeta not in desinstalacion


def test_el_desinstalador_ps1_ya_no_borra_la_instalacion_entera(desinstalador):
    assert "Remove-Item -Path 'C:\\NEVEN' -Recurse" not in desinstalador
    assert "-Recurse -Force -ErrorAction Stop" not in desinstalador
    assert "neven-cleanup.ps1" not in desinstalador


def test_el_desinstalador_ps1_se_guia_por_el_manifiesto(desinstalador):
    assert "install-manifest.json" in desinstalador
    assert "$manifest.files" in desinstalador
    # Sin manifiesto no se borra nada y se dice en el resumen.
    assert "$manifestMissing = $true" in desinstalador
    assert "No se retiro ningun fichero" in desinstalador
    # La carpeta de instalacion solo desaparece si queda vacia.
    assert "$installDirRemoved = -not (Test-Path -LiteralPath $NEVENHome)" in desinstalador


def test_el_desinstalador_ps1_conserva_lo_que_creo_el_usuario(desinstalador):
    assert "$preservedFiles  = @('neven-config.json')" in desinstalador
    for carpeta in _CARPETAS_DEL_USUARIO:
        assert "'%s'" % carpeta in desinstalador


def test_el_desinstalador_generado_sigue_la_misma_politica(instalador):
    # New-Uninstaller escribe el Uninstall-NEVEN.ps1 que acaba dentro de la instalacion: es
    # el que el usuario ejecuta despues de instalar con el ZIP, asi que arreglar solo la
    # plantilla no habria cambiado nada.
    inicio = instalador.index("function New-Uninstaller {")
    fin = instalador.index("\nfunction ", inicio + 1)
    generado = instalador[inicio:fin]
    assert "Remove-Item -Path ''$NEVENHome'' -Recurse" not in generado
    assert "neven-cleanup.ps1" not in generado
    assert "install-manifest.json" in generado
    assert "NEVEN Studio localhost" in generado
    for carpeta in _CARPETAS_DEL_USUARIO:
        assert carpeta in generado


def test_los_dos_desinstaladores_retiran_el_certificado_de_localhost(nsi, desinstalador):
    # El certificado lo genera el instalador con FriendlyName 'NEVEN Studio localhost': se
    # busca por ese nombre, nunca por el CN a secas, para no borrar certificados ajenos.
    desinstalacion = _seccion_de_desinstalacion(nsi)
    assert "NEVEN Studio localhost" in desinstalacion
    assert "Cert:\\CurrentUser\\Root" in desinstalacion
    assert "NEVEN Studio localhost" in desinstalador
    assert "Cert:\\CurrentUser\\Root" in desinstalador


def test_el_modo_registeronly_hace_lo_que_al_exe_le_faltaba(instalador):
    inicio = instalador.index("if ($RegisterOnly) {")
    fin = instalador.index("# Validate Dist directory")
    bloque = instalador[inicio:fin]
    assert "Register-XLL -XllPath $regXllPath" in bloque           # el valor OPEN de Excel
    assert "Install-TaskPaneCert -TargetDir $InstallDir" in bloque  # el certificado
    assert "Update-NEVENConfig -ConfigPath $regCfgPath" in bloque   # la deteccion de motores
    assert "Resiliency\\DisabledItems" in bloque
    assert "Write-RPackagesNotice" in bloque
    assert "Write-JuliaPackagesNotice" in bloque
    assert "Write-PythonPackagesNotice -PythonExePath $regPythonExe" in bloque
    assert "Write-AudiobookNotice -PythonExePath $regPythonExe" in bloque
    assert "Test-Installation -TargetDir $InstallDir" in bloque
    assert "Show-InstallationResult" in bloque


def test_el_modo_registeronly_no_duplica_lo_que_hace_el_exe(instalador):
    # Delimitacion declarada en la cabecera del modo: el .nsi ya tiene secciones propias para
    # el COM del Ribbon, la ubicacion de confianza, el manifiesto de Studio y los permisos.
    inicio = instalador.index("if ($RegisterOnly) {")
    fin = instalador.index("# Validate Dist directory")
    bloque = instalador[inicio:fin]
    for prohibido in ("Register-RibbonCOM", "Register-TrustedLocation", "Register-TaskPaneManifest",
                      "Invoke-InstallPermissions", "Install-NEVENFiles"):
        assert prohibido not in bloque, prohibido
