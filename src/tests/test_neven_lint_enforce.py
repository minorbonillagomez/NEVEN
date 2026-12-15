"""Lint obligatorio (Fase 1, C5): neven_lint.py --enforce falla solo para violaciones nuevas.

La linea base se congela en scripts/neven_lint_allowlist.json. Una funcion, sidecar, alias o
fichero nuevo que incumpla CF-01..CF-10, CF-12 o CF-16 y no este en la lista blanca hace fallar el test.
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

def _fn_con_cuerpo(nombre, cuerpo):
    return (nombre + " <- function(SetDatosX, SetDatosY = NULL, Escala = 0, Categorica = 0, Filtro = NULL,\n"
            "                    TipoOutput = 0, SetDatosPredecir = NULL) {\n" + cuerpo + "\n  SetDatosX\n}\n"
            'attr(' + nombre + ', "description") <- list(Detalle = "Funcion de prueba")\n'
            'attr(' + nombre + ', "category") <- "Pruebas"\n'
            'attr(' + nombre + ', "tipo_outputs") <- c("Ayuda")\n')


def test_cf14_png_y_bert_en_una_funcion_nueva_fallan_sin_lista_blanca(tmp_path):
    for cuerpo in ("  png(tempfile())\n  plot(1)\n  dev.off()", "  BERT.graphics.device(cell = T)", "  ggsave('a.png', p)",
                   "  pdf('a.pdf')", "  jpeg('a.jpg')", "  svg('a.svg')", "  dev.new()"):
        res = _analyze(_repo_con(tmp_path / str(abs(hash(cuerpo))), _fn_con_cuerpo("Grafica", cuerpo)))
        assert "R4XCL-ZZ-Nueva.R" in res["reglas"]["CF-14"]["lista_no_cumplen"], cuerpo
        # ni siquiera estando en la lista blanca se permite
        allow = {"reglas": {"CF-14": ["R4XCL-ZZ-Nueva.R"]}}
        assert "R4XCL-ZZ-Nueva.R" in neven_lint.enforce(res, allow)[0].get("CF-14", []), cuerpo


def test_cf14_no_marca_comentarios_ni_llamadas_a_otras_funciones(tmp_path):
    cuerpo = "  # png(x) o BERT.graphics.device en un comentario\n  y <- Sys.time(); mipng(1); a$pdf(2); x.png(3)"
    res = _analyze(_repo_con(tmp_path, _fn_con_cuerpo("Limpia", cuerpo)))
    assert "R4XCL-ZZ-Nueva.R" not in res["reglas"]["CF-14"]["lista_no_cumplen"]


def test_cf14_python_y_julia(tmp_path):
    root = _repo_con(tmp_path)
    lib = os.path.join(root, "src", "libreria")
    with open(os.path.join(lib, "PYTHON", "zz_mala.py"), "w", encoding="ascii", newline="\n") as f:
        f.write("import matplotlib.pyplot as plt\n\ndef f():\n    plt.savefig('a.png')\n    plt.show()\n")
    with open(os.path.join(lib, "JULIA", "ZZ-mala.jl"), "w", encoding="ascii", newline="\n") as f:
        f.write("function g()\n    savefig(p, \"a.png\")\nend\n")
    res = _analyze(root)
    ko = res["reglas"]["CF-14"]["lista_no_cumplen"]
    assert "zz_mala.py" in ko and "ZZ-mala.jl" in ko


def test_cf14_helpers_y_funciones_studio_estan_exentos(tmp_path):
    root = _repo_con(tmp_path)
    lib = os.path.join(root, "src", "libreria")
    codigo = "png('a.png')\n"
    with open(os.path.join(lib, "R", "R4XCL-0-Visor.R"), "w", encoding="ascii", newline="\n") as f:
        f.write(codigo)
    with open(os.path.join(lib, "R", "GR_Prueba.Studio.R"), "w", encoding="ascii", newline="\n") as f:
        f.write(codigo)
    res = _analyze(root)
    assert res["reglas"]["CF-14"]["lista_no_cumplen"] == []


def test_cf14_el_repo_real_cumple_sin_lista_blanca():
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    assert res["reglas"]["CF-14"]["lista_no_cumplen"] == [], res["reglas"]["CF-14"].get("detalle")

def test_cf15_using_de_paquete_ausente_falla_sin_lista_blanca(tmp_path):
    root = _repo_con(tmp_path)
    lib = os.path.join(root, "src", "libreria", "JULIA")
    casos = {"ZZ-json.jl": "using JSON3\n", "ZZ-lista.jl": "using Statistics, JSON\n", "ZZ-import.jl": "import YAML: load\n",
             "ZZ-punto.jl": "x = 1; using Plots.PlotUtils\n"}
    ok = {"ZZ-ok.jl": "using LinearAlgebra, Statistics\nimport Pkg\nusing .Local\n# using JSON3\n", "ZZ-env.jl": "using DataFrames: DataFrame\n"}
    for nombre, cuerpo in {**casos, **ok}.items():
        with open(os.path.join(lib, nombre), "w", encoding="ascii", newline="\n") as f:
            f.write(cuerpo)
    res = _analyze(root)
    ko = res["reglas"]["CF-15"]["lista_no_cumplen"]
    assert sorted(ko) == sorted(casos), res["reglas"]["CF-15"].get("detalle")
    allow = {"reglas": {"CF-15": list(casos)}}
    assert sorted(neven_lint.enforce(res, allow)[0]["CF-15"]) == sorted(casos)
def test_cf15_el_repo_real_cumple_sin_lista_blanca():
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    assert res["reglas"]["CF-15"]["lista_no_cumplen"] == [], res["reglas"]["CF-15"].get("detalle")


def _fn_nombre(nombre):
    return (nombre + " <- function(SetDatosX, SetDatosY = NULL, Escala = 0, Categorica = 0, Filtro = NULL,\n"
            "                    TipoOutput = 0, SetDatosPredecir = NULL) {\n  SetDatosX\n}\n"
            'attr(' + nombre + ', "description") <- list(Detalle = "Funcion de prueba")\n'
            'attr(' + nombre + ', "category") <- "Pruebas"\n'
            'attr(' + nombre + ', "tipo_outputs") <- c("Ayuda")\n')


def test_cf16_nombre_con_prefijo_de_familia_o_snake_case_falla(tmp_path):
    for i, nombre in enumerate(("Foo_Bar", "MR_Nueva", "ST_Nueva", "foo", "Foo.C", "Foo.D")):
        res = _analyze(_repo_con(tmp_path / str(i), _fn_nombre(nombre)))
        nuevas, _ = neven_lint.enforce(res, {"reglas": {}})
        assert "R:" + nombre in nuevas.get("CF-16", []), nombre


def test_cf16_nombre_pascal_case_pasa(tmp_path):
    res = _analyze(_repo_con(tmp_path, _fn_nombre("RegresionNueva2")))
    assert "R:RegresionNueva2" not in res["reglas"]["CF-16"]["lista_no_cumplen"]


def test_cf16_ocultas_y_alias_no_se_miden(tmp_path):
    root = _repo_con(tmp_path, _fn_nombre("Visible") + "AD_viejo <- Visible\n")
    with open(os.path.join(root, "src", "libreria", "R", "R4XCL-ZZ-Oculta.R"), "w", encoding="ascii", newline="\n") as f:
        f.write(_fn_nombre("UC_EjemploX"))
    res = _analyze(root)
    ko = res["reglas"]["CF-16"]["lista_no_cumplen"]
    assert "R:AD_viejo" not in ko and "R:UC_EjemploX" not in ko


def test_cf16_lista_blanca_no_cubre_nombres_nuevos_y_solo_encoge():
    allow = _allowlist()["reglas"]["CF-16"]
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    actual = set(res["reglas"]["CF-16"]["lista_no_cumplen"])
    assert actual <= set(allow)
    assert "CF-16" in neven_lint.ENFORCED and "CF-16" not in neven_lint.SIN_LISTA_BLANCA


def test_cf16_lista_de_ocultas_basica():
    h = neven_lint.is_hidden_from_excel
    assert h("R", "Dashboard.Studio") and h("J", "ACP_Studio") and h("R", "r_object_to_slots")
    assert h("P", "quarto_render") and h("P", "ai_chat") and h("P", "check_package")
    assert not h("R", "quarto_render") and not h("R", "ACP")
