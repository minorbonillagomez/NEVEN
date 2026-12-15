"""listar_funciones_excel.py: reglas leidas del header C++, estados y conteos por motor."""
import os
import sys

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.dirname(SRC)
sys.path.insert(0, os.path.join(SRC, "scripts"))
import listar_funciones_excel as lf  # noqa: E402
import neven_lint  # noqa: E402

HEADER = os.path.join(REPO, lf.HEADER_REL)


def _registry():
    return lf.build_registry(REPO)


def _estado(reg, excel):
    return next(r["estado"] for r in reg["funciones"] if r["excel"] == excel)


def test_reglas_del_header_coinciden_con_el_lint():
    rules = lf.parse_header_rules(HEADER)
    assert rules is not None
    muestras = [("R", "Foo.Studio"), ("R", "Foo_Studio"), ("R", "r_object_to_slots"), ("R", "AD_prueba"),
                ("R", "NEVEN.pluto_x"), ("R", "UT_INSTALACION_Julia"), ("R", "UC_Ejemplo1"),
                ("P", "render_plot"), ("P", "check_package"), ("P", "get_available_packages"),
                ("P", "quarto_render"), ("P", "ai_chat"), ("R", "quarto_render"), ("R", "ai_chat"),
                ("R", "render_plot"), ("R", "RegresionLineal"), ("P", "KMedias"), ("J", "Cholesky"),
                ("R", "GraficoInteractivo"), ("R", "GR_GraficoInteractivo"), ("J", "JML_Clasificacion"), ("J", "Clasificacion")]
    for motor, name in muestras:
        assert lf.is_hidden(rules, motor, name) == neven_lint.is_hidden_from_excel(motor, name), (motor, name)


def test_filtros_previos_y_guion_bajo():
    rules = lf.parse_header_rules(HEADER)
    for name in ("R4XCL_INT_X", ".neven_x", "_neven_x", "_privada", "Extraer_outputs",
                 "AD_plot_rolcor_estim_heatmap", "BERT.graphics.device", "NEVEN.last.plot"):
        assert lf.is_hidden(rules, "R", name), name


def test_header_ausente_usa_filtros_previos(tmp_path):
    assert lf.parse_header_rules(str(tmp_path / "no_existe.h")) is None
    assert lf.is_hidden(lf.LEGACY_RULES, "R", "R4XCL_INT_X")
    assert not lf.is_hidden(lf.LEGACY_RULES, "R", "Foo.Studio")


def test_choque_de_mayusculas_registra_la_de_inicial_mayuscula():
    assert lf.case_collisions(["instalar", "Instalar", "KMedias"]) == {"instalar"}
    assert lf.case_collisions(["a", "A", "A"]) == {"a"}
    assert lf.case_collisions(["x", "y"]) == set()


def test_decodifica_escapes_unicode_de_categorias():
    assert lf._decode_u("Regresi\\u00f3n") == "Regresión"


def test_estados_en_el_repositorio():
    reg = _registry()
    assert reg["reglas_ocultacion"] == "excel_visibility.h"
    assert _estado(reg, "R.RegresionLineal") == "nuevo"
    assert _estado(reg, "R.MR_Lineal") == "viejo"
    assert _estado(reg, "R.Instalar") == "nuevo"
    assert _estado(reg, "R.instalar") == "oculto"
    assert _estado(reg, "J.KMedias") == "nuevo"
    assert _estado(reg, "J.JML_Clustering") == "viejo"
    assert _estado(reg, "P.KMedias") == "nuevo"
    assert _estado(reg, "P.KMeans") == "viejo"
    assert _estado(reg, "P.instalar") == "viejo-no-registrado"
    assert not any(r["estado"] in ("nuevo", "viejo") and r["nombre"].endswith(".Studio") for r in reg["funciones"])


def test_categorias_de_los_tres_motores():
    reg = _registry()
    cat = {r["excel"]: r["categoria"] for r in reg["funciones"]}
    assert cat["R.RegresionLineal"] == "Regresión"
    assert cat["R.MR_Lineal"] == "Regresión"  # el alias hereda la categoria
    assert cat["J.KMedias"] == "Análisis de datos"
    assert cat["P.Cholesky"] == "Álgebra lineal"


def test_conteos_consistentes():
    reg = _registry()
    total = 0
    for m in ("R", "J", "P"):
        c = reg["conteo"][m]
        assert c["registradas_en_excel"] == c.get("nuevo", 0) + c.get("viejo", 0)
        assert c["registradas_en_excel"] == sum(1 for r in reg["funciones"]
                                                if r["motor"] == m and r["estado"] in ("nuevo", "viejo"))
        total += c["registradas_en_excel"]
    assert reg["conteo"]["total_registradas_en_excel"] == total > 0


def test_main_escribe_md_y_json(tmp_path):
    assert lf.main(["--repo-root", REPO, "--out", str(tmp_path)]) == 0
    md = (tmp_path / "registro_final.md").read_text(encoding="utf-8")
    assert "Total registradas en Excel" in md and "R.RegresionLineal" in md
    assert (tmp_path / "registro_final.json").is_file()
def test_alias_julia_de_una_linea_apuntan_a_su_nombre_nuevo():
    reg = _registry()
    destino = {r["excel"]: r["alias_de"] for r in reg["funciones"] if r["motor"] == "J" and r["tipo"] == "alias"}
    assert destino["J.JML_KNN"] == "KNN"
    assert destino["J.Clustering"] == "KMedias"
    assert destino["J.JM_Cholesky"] == "Cholesky"
    assert destino["J.JML_Regresion"] == "RegresionLineal"
    assert destino and all(destino.values()), [k for k, v in destino.items() if not v]


def test_jl_alias_targets_lee_alias_de_una_linea(tmp_path):
    (tmp_path / "a.jl").write_text("Viejo(a...) = Nuevo(a...)\nOtro(x, y) = Nuevo(x)\n", encoding="utf-8")
    assert lf.jl_alias_targets(str(tmp_path)) == {"Viejo": "Nuevo"}