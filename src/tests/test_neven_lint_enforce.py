"""Lint obligatorio (Fase 1, C5): neven_lint.py --enforce falla solo para violaciones nuevas.

La linea base se congela en scripts/neven_lint_allowlist.json. Una funcion, sidecar, alias o
fichero nuevo que incumpla CF-01..CF-10 o CF-12 y no este en la lista blanca hace fallar el test.
Las plantillas de libreria/PLANTILLAS cumplen las reglas sin lista blanca.
"""
import json
import os
import shutil
import sys

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SRC, "scripts"))
import neven_lint  # noqa: E402

PLANTILLAS = os.path.join(SRC, "libreria", "PLANTILLAS")


def _allowlist():
    with open(neven_lint.DEFAULT_ALLOWLIST, encoding="utf-8") as f:
        return json.load(f)


def test_enforce_repo_sin_violaciones_nuevas(capsys):
    assert neven_lint.main(["--enforce"]) == 0, capsys.readouterr().err


def test_allowlist_cubre_las_reglas_exigidas():
    allow = _allowlist()
    assert sorted(allow["reglas"]) == sorted(neven_lint.ENFORCED)
    assert "CF-11" not in allow["reglas"]


def _repo_con(tmp_path, extra_r=None):
    lib = tmp_path / "src" / "libreria"
    for sub in ("R", "JULIA", "PYTHON"):
        (lib / sub).mkdir(parents=True)
    (tmp_path / "src" / "Install" / "functions").mkdir(parents=True)
    for name in os.listdir(PLANTILLAS):
        ext = os.path.splitext(name)[1]
        dest = {".R": "R", ".jl": "JULIA", ".py": "PYTHON"}.get(ext)
        if dest:
            shutil.copy(os.path.join(PLANTILLAS, name), lib / dest / name)
        elif ext == ".json":
            shutil.copy(os.path.join(PLANTILLAS, name), tmp_path / "src" / "Install" / "functions" / name)
    if extra_r:
        (lib / "R" / "R4XCL-ZZ-Nueva.R").write_text(extra_r, encoding="ascii", newline="\n")
    return str(tmp_path)


def _analyze(root):
    return neven_lint.analyze("repo", None, root, with_docs=False)


def test_plantillas_pasan_enforce_con_lista_vacia(tmp_path):
    res = _analyze(_repo_con(tmp_path))
    assert res["conteo_funciones"]["R"]["excel"] == 1
    assert res["conteo_funciones"]["J"]["excel"] == 1
    assert res["conteo_funciones"]["P"]["excel"] == 1
    nuevas, _ = neven_lint.enforce(res, {"reglas": {}})
    assert nuevas == {}


def test_funcion_nueva_que_incumple_falla(tmp_path):
    mala = "Mala <- function(Datos, CentrarDatos = 0, TipoOutput = 1) {\n  Datos\n}\n"
    res = _analyze(_repo_con(tmp_path, mala))
    nuevas, _ = neven_lint.enforce(res, {"reglas": {}})
    assert "R:Mala" in nuevas.get("CF-02", [])
    assert "R:Mala" in nuevas.get("CF-04", [])
    # con la funcion en la lista blanca ya no falla
    allow = {"reglas": {k: v for k, v in nuevas.items()}}
    assert neven_lint.enforce(res, allow)[0] == {}

def _fn_con_ayuda(n):
    return ("Ayuda13 <- function(SetDatosX, SetDatosY = NULL, Escala = 0, Categorica = 0, Filtro = NULL,\n"
            "                    TipoOutput = 0, SetDatosPredecir = NULL) {\n  SetDatosX\n}\n"
            'attr(Ayuda13, "description") <- list(Detalle = "Funcion de prueba",\n'
            '                                     TipoOutput = "' + "x" * n + '")\n'
            'attr(Ayuda13, "category") <- "Pruebas"\n'
            'attr(Ayuda13, "tipo_outputs") <- c("Ayuda")\n')


def test_cf13_ayuda_de_256_caracteres_falla_sin_lista_blanca(tmp_path):
    res = _analyze(_repo_con(tmp_path, _fn_con_ayuda(256)))
    assert "R:Ayuda13:TipoOutput" in res["reglas"]["CF-13"]["lista_no_cumplen"]
    # ni siquiera estando en la lista blanca se permite
    allow = {"reglas": {"CF-13": ["R:Ayuda13:TipoOutput"]}}
    assert "R:Ayuda13:TipoOutput" in neven_lint.enforce(res, allow)[0].get("CF-13", [])


def test_cf13_ayuda_de_255_caracteres_pasa(tmp_path):
    res = _analyze(_repo_con(tmp_path, _fn_con_ayuda(255)))
    assert res["reglas"]["CF-13"]["no_cumplen"] == 0
    assert "CF-13" not in neven_lint.enforce(res, {"reglas": {}})[0]


def test_cf13_repo_sin_ayudas_sobre_255():
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    r = res["reglas"]["CF-13"]
    assert r["aplicables"] > 0
    assert r["lista_no_cumplen"] == [], r["detalle"]