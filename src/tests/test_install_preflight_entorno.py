# NEVEN - FEAT-003: las comprobaciones de entorno de la fase 1 del instalador.
#
# Hasta el 31-12 el instalador no miraba nada del entorno de Office: cero coincidencias de
# "Bitness" y del runtime de WebView2 en todos los *.ps1, *.nsi y *.cmd de src\Install. Eso
# dejaba el peor escenario posible para el usuario con Excel de 32 bits: NEVEN64.xll es un
# complemento de 64 bits, Excel lo registra y nunca lo carga, sin decir por que.
#
# La decision del autor separa los dos casos: un Office de 32 bits DETIENE la instalacion;
# un runtime de WebView2 ausente solo AVISA, porque afecta unicamente al visor.
#
# Lo que se afirma aqui no depende de que R, Julia o Python esten en el equipo (INV-TEST-03).
# La unica prueba que ejecuta algo corre -PreflightOnly, que solo lee el registro: no
# despliega, no registra y no escribe nada.
import os
import shutil
import subprocess

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INSTALLER = os.path.join(_SRC, "Install", "Install-NEVEN.ps1")
_POWERSHELL = shutil.which("powershell.exe")
_SIN_POWERSHELL = pytest.mark.skipif(_POWERSHELL is None, reason="powershell.exe no esta disponible")


def _leer(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read()


def _cuerpo_de(texto, nombre):
    """Texto de una funcion de PowerShell, de su cabecera a la siguiente 'function '."""
    inicio = texto.index("function %s {" % nombre)
    fin = texto.index("\nfunction ", inicio + 1)
    return texto[inicio:fin]


def _bloque_de_decision_del_bitness(texto):
    """Las lineas del flujo principal que deciden que hacer con el bitness medido."""
    inicio = texto.index("$excelBitness = Test-ExcelBitness")
    fin = texto.index("Test-WebView2Runtime | Out-Null")
    return texto[inicio:fin]


@pytest.fixture(scope="module")
def instalador():
    return _leer(_INSTALLER)


def test_la_deteccion_del_bitness_usa_las_tres_vias(instalador):
    # Ninguna via sola cubre todas las instalaciones de Office: Click-to-Run declara la
    # plataforma de la suite, las instalaciones MSI escriben Bitness bajo Outlook, y un
    # Office de 32 bits sobre Windows de 64 solo aparece bajo WOW6432Node.
    cuerpo = _cuerpo_de(instalador, "Test-ExcelBitness")
    assert "Office\\ClickToRun\\Configuration" in cuerpo
    assert "'Platform'" in cuerpo
    assert "\\Outlook" in cuerpo
    assert "'Bitness'" in cuerpo
    assert "WOW6432Node\\Microsoft\\Office\\$ver\\Excel\\InstallRoot" in cuerpo


def test_la_deteccion_no_decide_por_su_cuenta(instalador):
    # La funcion mide y devuelve; detener la instalacion es decision del flujo principal.
    cuerpo = _cuerpo_de(instalador, "Test-ExcelBitness")
    assert "Exit-Installer" not in cuerpo
    assert "Bitness = 'unknown'" in cuerpo


def test_solo_un_hallazgo_positivo_de_32_bits_detiene_la_instalacion(instalador):
    bloque = _bloque_de_decision_del_bitness(instalador)
    # Una sola salida en todo el bloque, y esta en la rama de los 32 bits.
    assert bloque.count("Exit-Installer") == 1
    rama_x86 = bloque.index("-eq 'x86'")
    assert rama_x86 < bloque.index("Exit-Installer")
    assert bloque.index("-eq 'x64'") > bloque.index("Exit-Installer")


def test_un_bitness_no_determinado_continua(instalador):
    # Hoy no se comprobaba nada y no hay regla del autor para este caso: se informa y sigue.
    bloque = _bloque_de_decision_del_bitness(instalador)
    assert "No se pudo determinar si Office es de 32 o de 64 bits" in bloque
    assert "la instalacion continua" in bloque


def test_el_mensaje_de_32_bits_dice_por_que_se_detiene(instalador):
    bloque = _bloque_de_decision_del_bitness(instalador)
    assert "registraria y nunca lo" in bloque
    assert "64 bits" in bloque


def test_webview2_solo_avisa(instalador):
    # Si falta el runtime, NEVEN se instala igual: el visor devuelve 'WebView2 not available'
    # en tiempo de uso (Common/REPLManager.cc), que no es motivo para no instalar.
    cuerpo = _cuerpo_de(instalador, "Test-WebView2Runtime")
    assert "Exit-Installer" not in cuerpo
    assert "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" in cuerpo
    assert "'pv'" in cuerpo
    assert "EdgeUpdate\\Clients" in cuerpo
    assert "developer.microsoft.com/microsoft-edge/webview2/" in cuerpo
    assert "$script:HasWarnings = $true" in cuerpo
    # En el flujo principal su resultado se descarta: no hay rama que aborte por esto.
    assert "Test-WebView2Runtime | Out-Null" in instalador


def test_webview2_busca_en_las_tres_ubicaciones(instalador):
    cuerpo = _cuerpo_de(instalador, "Test-WebView2Runtime")
    for base in (
        "HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\EdgeUpdate\\Clients",
        "HKLM:\\SOFTWARE\\Microsoft\\EdgeUpdate\\Clients",
        "HKCU:\\SOFTWARE\\Microsoft\\EdgeUpdate\\Clients",
    ):
        assert base in cuerpo


def test_las_dos_comprobaciones_corren_en_la_fase_1(instalador):
    # Junto a Test-WindowsVersion y Test-PowerShellVersion, antes de cualquier eleccion del
    # usuario y antes de desplegar.
    fase1 = instalador.index("Phase 1: Pre-flight checks")
    fase2 = instalador.index("Phase 2: Configuration")
    for llamada in ("$excelBitness = Test-ExcelBitness", "Test-WebView2Runtime | Out-Null"):
        assert fase1 < instalador.index(llamada) < fase2


def test_preflight_only_termina_antes_de_desplegar(instalador):
    # Sirve para que el .nsi pueda detenerse antes de copiar el primer fichero: el modo
    # tiene que salir antes de la validacion de Dist y del despliegue.
    inicio = instalador.index("if ($PreflightOnly) {")
    assert inicio < instalador.index("# Validate Dist directory")
    assert inicio < instalador.index("Install-NEVENFiles -TargetDir")
    bloque = instalador[inicio:instalador.index("# --- Configure-only mode:")]
    assert "Exit-Installer 0" in bloque


@_SIN_POWERSHELL
def test_el_preflight_aprueba_esta_maquina(tmp_path):
    # En este equipo Office es x64 (HKLM\...\ClickToRun\Configuration Platform=x64), asi que
    # el modo tiene que terminar en 0 y decir que lo es.
    proc = subprocess.run(
        [
            _POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", _INSTALLER,
            "-PreflightOnly", "-Silent", "-InstallDir", str(tmp_path),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    salida = proc.stdout + proc.stderr
    assert proc.returncode == 0, salida
    assert "64 bits" in salida
    assert "PreflightOnly" in salida


@_SIN_POWERSHELL
def test_el_preflight_no_escribe_nada_en_el_directorio(tmp_path):
    # Ni install.log ni ningun fichero: si escribiese, el .nsi no podria usarlo como sondeo
    # previo a crear $INSTDIR.
    destino = tmp_path / "NEVEN"
    destino.mkdir()
    proc = subprocess.run(
        [
            _POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", _INSTALLER,
            "-PreflightOnly", "-Silent", "-InstallDir", str(destino),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert list(destino.iterdir()) == []
