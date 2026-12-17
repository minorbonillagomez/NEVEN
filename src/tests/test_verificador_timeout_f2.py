# NEVEN - Limite de tiempo propio y muerte del arbol de procesos del verificador y del runner
# (hallazgo 4 de la revision final). Procesos reales de Python, sin R, Julia ni Excel.
import os
import subprocess
import sys
import time

import pytest

_AQUI = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.dirname(_AQUI)
_SCRIPTS = os.path.join(_SRC, "skills", "neven-crear-funcion", "scripts")
sys.path.insert(0, _SCRIPTS)
sys.path.insert(0, os.path.join(_SCRIPTS, "vendor"))

import verificar_funcion as vf  # noqa: E402
import creador_funciones as C  # noqa: E402

# Padre que lanza un nieto de larga vida, anota su PID y se queda esperando.
_PADRE = (
    "import subprocess, sys, time\n"
    "n = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)'])\n"
    "open(sys.argv[1], 'w').write(str(n.pid))\n"
    "time.sleep(300)\n"
)


def _vivo(pid):
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/FO", "CSV", "/NH"],
                             capture_output=True, text=True).stdout
        return ('"%d"' % pid) in out
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _esperar_muerte(pid, segundos=15):
    t0 = time.time()
    while time.time() - t0 < segundos:
        if not _vivo(pid):
            return True
        time.sleep(0.3)
    return not _vivo(pid)


def _leer_pid(archivo):
    t0 = time.time()
    while time.time() - t0 < 15:
        if os.path.isfile(archivo) and open(archivo).read().strip():
            return int(open(archivo).read())
        time.sleep(0.2)
    raise AssertionError("el padre no anoto el PID del nieto")


def test_correr_simulador_agota_el_tiempo_y_mata_a_los_nietos(tmp_path):
    src = tmp_path / "src"
    (src / "scripts").mkdir(parents=True)
    pidfile = tmp_path / "nieto.pid"
    # el simulador falso ignora los argumentos del verificador y usa un archivo fijo
    (src / "scripts" / "simular_registro.py").write_text(
        _PADRE.replace("sys.argv[1]", repr(str(pidfile))), encoding="utf-8")
    t0 = time.time()
    sim, rc, texto = vf.correr_simulador(str(src), ["P"], {}, None, str(tmp_path), timeout=3)
    assert time.time() - t0 < 30
    assert sim is None and rc == -1
    assert "tiempo limite agotado" in texto
    nieto = _leer_pid(str(pidfile))
    assert _esperar_muerte(nieto), "el nieto del simulador sigue vivo"


def test_correr_simulador_dentro_del_limite_devuelve_el_resultado(tmp_path):
    src = tmp_path / "src"
    (src / "scripts").mkdir(parents=True)
    (src / "scripts" / "simular_registro.py").write_text(
        "import sys, os, json\n"
        "out = sys.argv[sys.argv.index('--out') + 1]\n"
        "os.makedirs(out)\n"
        "json.dump({'motores': {}}, open(os.path.join(out, 'simulacion_registro.json'), 'w'))\n",
        encoding="utf-8")
    sim, rc, _ = vf.correr_simulador(str(src), ["P"], {}, None, str(tmp_path), timeout=30)
    assert rc == 0 and sim == {"motores": {}}


def test_el_limite_del_simulador_es_menor_que_el_de_studio():
    assert vf.TIMEOUT_SIMULADOR_S < C.TIMEOUT_VERIFICADOR_S


def test_runner_real_agotado_mata_tambien_a_los_nietos(tmp_path):
    pidfile = tmp_path / "nieto.pid"
    script = tmp_path / "padre.py"
    script.write_text(_PADRE, encoding="utf-8")
    t0 = time.time()
    r = C._runner_real([sys.executable, str(script), str(pidfile)], cwd=str(tmp_path), timeout=3)
    assert time.time() - t0 < 30
    assert r["agotado"] is True and r["rc"] == -1
    nieto = _leer_pid(str(pidfile))
    assert _esperar_muerte(nieto), "el nieto del proceso sigue vivo"


def test_runner_real_normal_conserva_rc_y_salida(tmp_path):
    r = C._runner_real([sys.executable, "-c", "print('hola'); raise SystemExit(3)"], cwd=str(tmp_path), timeout=30)
    assert r["rc"] == 3 and "hola" in r["salida"] and r["agotado"] is False
