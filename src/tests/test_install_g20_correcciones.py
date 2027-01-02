# NEVEN - G20, correcciones de los hallazgos 1 y 2 del paso docs.
#
# Hallazgo 1: el desinstalador .exe (NEVEN-Setup.nsi) no retiraba el valor OPEN de Excel que
# carga NEVEN64.xll; tras desinstalar, Excel intentaba cargar un XLL que ya no existe. La
# desinstalacion debe retirar SOLO el valor OPEN que apunta al XLL de NEVEN, sin tocar los
# de otros complementos del usuario.
#
# Hallazgo 2: "NEVEN Studio.vbs" sondeaba http://localhost:5555 y el servidor de Studio
# atiende por https. El sondeo debe usar https y tolerar el certificado local del instalador
# sin desactivar la verificacion de forma global.
import os
import re
import shutil
import subprocess
import uuid

import pytest

_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_NSI = os.path.join(_SRC, "Install", "NEVEN-Setup.nsi")
_VBS = os.path.join(_SRC, "Install", "assets", "NEVEN Studio.vbs")
_SERVER = os.path.join(_SRC, "startup", "neven_http_server.py")

_POWERSHELL = shutil.which("powershell.exe")


def _leer(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read()


def _seccion_de_desinstalacion():
    nsi = _leer(_NSI)
    inicio = nsi.index('Section "Uninstall"')
    return nsi[inicio:nsi.index("SectionEnd", inicio)]


def _comando_open():
    """Devuelve el script PowerShell que la desinstalacion usa para el valor OPEN."""
    for linea in _seccion_de_desinstalacion().splitlines():
        if "nsExec::ExecToLog" in linea and "Excel\\Options" in linea:
            m = re.search(r'-Command "(?P<cmd>.*)"`\s*$', linea)
            assert m, linea
            return m.group("cmd")
    return None


# ---------------------------------------------------------------- hallazgo 1

def test_la_desinstalacion_del_exe_retira_el_valor_open_de_excel():
    assert _comando_open() is not None, "el .nsi no toca Excel\\Options en la desinstalacion"


def test_el_valor_open_se_retira_solo_si_apunta_al_xll_de_neven():
    cmd = _comando_open()
    assert cmd is not None
    assert "$INSTDIR\\NEVEN64.xll" in cmd          # el criterio es la ruta del XLL
    assert "Remove-ItemProperty" in cmd
    # Nunca se borra la clave Options ni se retiran valores sin comprobar su contenido.
    desinstalacion = _seccion_de_desinstalacion()
    assert not re.search(r'DeleteRegKey\s+HKCU\s+"[^"]*Excel\\Options"', desinstalacion)
    assert not re.search(r"Remove-Item(?!Property)", cmd)


@pytest.mark.skipif(_POWERSHELL is None, reason="requiere powershell.exe")
def test_el_comando_open_retira_solo_el_de_neven_y_deja_los_demas_consecutivos():
    cmd = _comando_open()
    assert cmd is not None
    instdir = r"C:\NEVEN_prueba_g20"
    raiz = r"Software\NEVEN_prueba_g20_" + uuid.uuid4().hex[:8]
    opciones = raiz + r"\16.0\Excel\Options"
    # Sustituye $$ (escape de NSIS), $INSTDIR y la ruta real del registro por una de prueba.
    script = cmd.replace("$$", "$").replace("$INSTDIR", instdir)
    origen = r"HKCU:\Software\Microsoft\Office\*\Excel\Options"
    assert origen in script
    script = script.replace(origen, "HKCU:\\" + opciones)
    preparar = (
        "New-Item -Path 'HKCU:\\%s' -Force | Out-Null; $p='HKCU:\\%s'; "
        "Set-ItemProperty $p -Name OPEN -Value '/R \"D:\\otro\\a.xll\"'; "
        "Set-ItemProperty $p -Name OPEN1 -Value '/R \"%s\\NEVEN64.xll\"'; "
        "Set-ItemProperty $p -Name OPEN2 -Value '/R \"D:\\otro\\b.xll\"'; "
        "Set-ItemProperty $p -Name Otro -Value 'conservar'"
    ) % (opciones, opciones, instdir)
    leer = (
        "$k = Get-Item 'HKCU:\\%s'; "
        "($k.GetValueNames() | Sort-Object | ForEach-Object { $_ + '=' + $k.GetValue($_) }) -join '|'"
    ) % opciones
    limpiar = "Remove-Item 'HKCU:\\%s' -Recurse -Force" % raiz
    base = [_POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command"]
    try:
        subprocess.run(base + [preparar], check=True, capture_output=True, timeout=60)
        subprocess.run(base + [script], check=True, capture_output=True, timeout=60)
        salida = subprocess.run(base + [leer], check=True, capture_output=True,
                                text=True, timeout=60).stdout.strip()
    finally:
        subprocess.run(base + [limpiar], capture_output=True, timeout=60)
    assert "NEVEN64" not in salida
    assert 'OPEN=/R "D:\\otro\\a.xll"' in salida
    # El valor de otro complemento que seguia al de NEVEN sube un hueco: Excel lee los OPEN
    # en orden y se detiene en el primero que falta.
    assert 'OPEN1=/R "D:\\otro\\b.xll"' in salida
    assert "OPEN2" not in salida
    assert "Otro=conservar" in salida


# ---------------------------------------------------------------- hallazgo 2

def test_el_servidor_de_studio_atiende_por_https():
    servidor = _leer(_SERVER)
    assert "ssl_context.wrap_socket(server.socket, server_side=True" in servidor


def test_el_acceso_directo_sondea_y_abre_por_https():
    vbs = _leer(_VBS)
    assert re.search(r'Const HEALTH_URL\s*=\s*"https://localhost:5555/health"', vbs)
    assert re.search(r'Const STUDIO_URL\s*=\s*"https://localhost:5555/', vbs)
    assert "http://" not in vbs


def test_el_sondeo_tolera_el_certificado_local_sin_desactivar_la_verificacion_global():
    vbs = _leer(_VBS)
    # Un objeto que admite opciones de certificado por peticion (MSXML2.XMLHTTP no las tiene).
    assert "MSXML2.ServerXMLHTTP" in vbs
    assert "setOption 2, 13056" in vbs
    # Solo el sondeo a localhost: nada que cambie la configuracion del equipo o del usuario.
    assert "RegWrite" not in vbs
    assert "Internet Settings" not in vbs
    assert "SslProtocols" not in vbs
