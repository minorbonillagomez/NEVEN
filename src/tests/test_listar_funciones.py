"""listar_funciones_excel.py: reglas leidas del header C++, estados y conteos por motor."""
import os
import sys

import pytest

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


def _macro(reg, excel):
    return next(r["macro_type"] for r in reg["funciones"] if r["excel"] == excel)


def test_lista_de_alias_ocultos_se_lee_del_header_y_coincide_con_el_lint():
    legacy = lf.parse_legacy_aliases(HEADER)
    assert legacy is not None and all(legacy[m] for m in ("R", "J", "P"))
    assert "MR_Lineal" in legacy["R"] and "JML_Regresion" in legacy["J"] and "LogisticRegression" in legacy["P"]
    reg = _registry()
    for r in reg["funciones"]:
        assert neven_lint.is_legacy_alias(r["motor"], r["nombre"]) == (r["nombre"] in legacy[r["motor"]]), r["excel"]
    assert lf.parse_legacy_aliases(str(HEADER) + ".no_existe") is None


def test_alias_registrados_tienen_macro_0_y_los_nombres_finales_macro_1():
    reg = _registry()
    assert lf.verificar_alias(reg) == []
    for r in reg["funciones"]:
        if r["tipo"] == "alias" and r["estado"] == "viejo":
            assert r["macro_type"] == 0, r["excel"]
        if r["estado"] == "nuevo":
            assert r["macro_type"] == 1, r["excel"]
        if r["estado"] not in ("nuevo", "viejo"):
            assert r["macro_type"] is None, r["excel"]
    assert _macro(reg, "R.MR_Lineal") == 0 and _macro(reg, "R.RegresionLineal") == 1
    assert _macro(reg, "P.PM_Cholesky") == 0 and _macro(reg, "P.Cholesky") == 1
    c = reg["conteo"]
    for m in ("R", "J", "P"):
        assert c[m]["visibles_en_asistente"] + c[m]["alias_ocultos_macro0"] == c[m]["registradas_en_excel"]
        assert c[m]["visibles_en_asistente"] == c[m].get("nuevo", 0)


def test_clasificacion_se_registra_oculta_y_ya_no_es_oculta_por_regla():
    reg = _registry()
    for excel in ("J.Clasificacion", "J.JML_Clasificacion"):
        assert _estado(reg, excel) == "viejo" and _macro(reg, excel) == 0, excel
    assert not neven_lint.is_hidden_from_excel("J", "Clasificacion")
    assert not neven_lint.is_hidden_from_excel("J", "JML_Clasificacion")


def test_referencias_se_lista_como_funcion_y_ut_referencias_como_alias_oculto():
    # R4XCL-0-UT-Ayuda.R es un archivo "0", pero el XLL registra R.Referencias en Excel (neven_lint.R_REGISTERED_ZERO_FILE)
    reg = _registry()
    r = next(r for r in reg["funciones"] if r["excel"] == "R.Referencias")
    assert (r["origen"], r["estado"], r["macro_type"], r["tipo"]) == ("biblioteca", "nuevo", 1, "excel")
    v = next(r for r in reg["funciones"] if r["excel"] == "R.UT_Referencias")
    assert (v["estado"], v["macro_type"], v["tipo"], v["alias_de"]) == ("viejo", 0, "alias", "Referencias")
    assert v["categoria"] == r["categoria"] == "Sistema y utilidades"
    assert lf.verificar_nombres_visibles(reg) == [] and lf.verificar_alias(reg) == []


def _usr_dir(tmp_path):
    d = tmp_path / "NEVEN-funciones" / "Demo"
    d.mkdir(parents=True)
    (d / "usr_Demo.R").write_text(
        '.demo_aux <- function(x) x\nDemoUsuario <- function(Datos = NULL)\n{\n  Datos\n}\n'
        'attr(DemoUsuario, "category") <- "Demo"\nRegresionLineal <- function(Datos = NULL) Datos\n',
        encoding="utf-8")
    (d / "probar_Demo.R").write_text("ProbarDemo <- function() 1\n", encoding="utf-8")
    (tmp_path / "usr_Otro.jl").write_text("function OtroUsuario(Datos=nothing)\n    Datos\nend\n", encoding="utf-8")
    return tmp_path


def test_funciones_de_usuario_se_marcan_y_no_cambian_los_conteos_de_la_biblioteca(tmp_path):
    base = lf.build_registry(REPO)
    reg = lf.build_registry(REPO, [str(_usr_dir(tmp_path))])
    usuario = {r["excel"] for r in reg["funciones"] if r["origen"] == "usuario"}
    assert usuario == {"R.DemoUsuario", "J.OtroUsuario"}  # sin auxiliares, sin probar_*, sin nombres de la biblioteca
    for m in ("R", "J", "P"):
        for k in ("nuevo", "viejo", "registradas_en_excel", "visibles_en_asistente", "alias_ocultos_macro0"):
            assert reg["conteo"][m][k] == base["conteo"][m][k], (m, k)
    assert reg["conteo"]["total_visibles_en_asistente"] == base["conteo"]["total_visibles_en_asistente"]
    assert reg["conteo"]["total_usuario_visibles"] == 2
    assert reg["conteo"]["total_visibles_con_usuario"] == base["conteo"]["total_visibles_en_asistente"] + 2
    assert base["conteo"]["total_usuario_visibles"] == 0
    assert next(r for r in reg["funciones"] if r["excel"] == "R.RegresionLineal")["origen"] == "biblioteca"
    assert "| R.DemoUsuario | usuario |" in lf.render_md(reg)


def test_la_misma_funcion_de_usuario_en_dos_directorios_se_cuenta_una_vez(tmp_path):
    d = _usr_dir(tmp_path)
    reg = lf.build_registry(REPO, [str(d), str(d / "NEVEN-funciones")])
    assert reg["conteo"]["total_usuario_visibles"] == 2

def test_referencias_tiene_categoria():
    # ControlR la registra: sin categoria caeria en "Exported R Functions"
    assert lf.r_categories(os.path.join(SRC, "libreria", "R"))["Referencias"] == "Sistema y utilidades"


def _header_con(tmp_path, quitar=(), agregar=()):
    texto = open(HEADER, encoding="utf-8").read()
    for motor, name in quitar:
        texto = texto.replace(f'      "{name}",\n', "").replace(f'      "{name}",\r\n', "")
    for motor, name in agregar:
        texto = texto.replace(f"kLegacy{motor} = {{", f'kLegacy{motor} = {{\n      "{name}",', 1)
    p = tmp_path / "excel_visibility.h"
    p.write_text(texto, encoding="utf-8")
    return str(p)


def test_verificar_alias_falla_si_un_nombre_final_queda_en_la_lista(tmp_path, monkeypatch):
    monkeypatch.setattr(lf, "HEADER_REL", _header_con(tmp_path, agregar=[("R", "RegresionLineal"), ("P", "KMedias")]))
    reg = lf.build_registry(REPO)
    ids = {e["id"]: e["motivo"] for e in lf.verificar_alias(reg)}
    assert ids.get("R:RegresionLineal", "").startswith("nombre_final_en_lista")
    assert ids.get("P:KMedias", "").startswith("nombre_final_en_lista")
    assert _macro(reg, "R.RegresionLineal") == 0  # quedaria fuera del Asistente


def test_verificar_alias_falla_si_un_alias_queda_con_macro_1(tmp_path, monkeypatch):
    monkeypatch.setattr(lf, "HEADER_REL", _header_con(tmp_path, quitar=[("R", "MR_Lineal"), ("J", "JML_KNN")]))
    reg = lf.build_registry(REPO)
    ids = {e["id"]: e["motivo"] for e in lf.verificar_alias(reg)}
    assert ids.get("R:MR_Lineal") == "alias_con_macro_1" and ids.get("J:JML_KNN") == "alias_con_macro_1"
    assert lf.main(["--repo-root", REPO]) == 1


def test_verificar_alias_falla_si_la_lista_tiene_un_nombre_que_no_existe(tmp_path, monkeypatch):
    monkeypatch.setattr(lf, "HEADER_REL", _header_con(tmp_path, agregar=[("J", "NoExisteZZ")]))
    ids = {e["id"]: e["motivo"] for e in lf.verificar_alias(lf.build_registry(REPO))}
    assert ids.get("J:NoExisteZZ", "").startswith("en_lista_sin_alias")


def test_jl_alias_targets_lee_alias_de_una_linea(tmp_path):
    (tmp_path / "a.jl").write_text("Viejo(a...) = Nuevo(a...)\nOtro(x, y) = Nuevo(x)\n", encoding="utf-8")
    assert lf.jl_alias_targets(str(tmp_path)) == {"Viejo": "Nuevo"}
def test_ningun_nombre_visible_en_el_asistente_tiene_prefijo_sufijo_o_minuscula_inicial():
    # CF-16 aplicada al registro: lo que figura con macro type 1 es solo <Motor>.<Procedimiento> en PascalCase
    reg = _registry()
    assert lf.verificar_nombres_visibles(reg) == []
    visibles = [r for r in reg["funciones"] if r["macro_type"] == 1]
    assert len(visibles) == reg["conteo"]["total_visibles_en_asistente"] > 100
    for r in visibles:
        if (r["motor"], r["nombre"]) not in lf.INTERNAS_REGISTRADAS:  # vacio: ver el generador
            assert neven_lint.cf16_ok(r["nombre"]), r["excel"]
        assert not r["nombre"].endswith((".C", ".D", ".Studio")), r["excel"]
    assert lf.main(["--repo-root", REPO]) == 0


def test_nombres_viejos_cerrados_estan_registrados_ocultos_y_los_nuevos_visibles():
    reg = _registry()
    for excel in ("J.JC_Archivos", "J.JC_Utilidades", "J.JM_Algebra", "J.JM_Calculo", "R.MM_Algebra.C"):
        assert _estado(reg, excel) == "viejo" and _macro(reg, excel) == 0, excel
    for excel in ("J.Archivos", "J.Utilidades", "J.Descomposicion", "J.Derivada", "R.Descomposicion"):
        assert _estado(reg, excel) == "nuevo" and _macro(reg, excel) == 1, excel
    destinos = {r["excel"]: r["alias_de"] for r in reg["funciones"] if r["tipo"] == "alias"}
    assert destinos["J.JC_Archivos"] == "Archivos" and destinos["J.JC_Utilidades"] == "Utilidades"
    # J.Utilidades ya no es alias de JC_Utilidades: es la funcion real, una sola con ese nombre
    assert "J.Utilidades" not in destinos
    assert sum(1 for r in reg["funciones"] if r["excel"] == "J.Utilidades") == 1


@pytest.mark.parametrize("quitar", [("J", "JC_Archivos"), ("J", "JC_Utilidades"), ("J", "JM_Algebra"), ("J", "JM_Calculo"),
                                    ("R", "MM_Algebra.C"), ("J", "JML_Regresion")])
def test_un_nombre_viejo_que_sale_de_la_lista_deja_el_registro_fallando(tmp_path, monkeypatch, quitar):
    monkeypatch.setattr(lf, "HEADER_REL", _header_con(tmp_path, quitar=[quitar]))
    reg = lf.build_registry(REPO)
    assert _macro(reg, f"{quitar[0]}.{quitar[1]}") == 1
    ids = {e["id"]: e["motivo"] for e in lf.verificar_nombres_visibles(reg)}
    assert f"{quitar[0]}:{quitar[1]}" in ids
    assert lf.main(["--repo-root", REPO]) == 1


def test_verificar_nombres_visibles_detecta_prefijo_sufijo_y_minuscula():
    reg = dict(funciones=[
        dict(motor="R", nombre="MR_Lineal", excel="R.MR_Lineal", macro_type=1),
        dict(motor="R", nombre="Foo.C", excel="R.Foo.C", macro_type=1),
        dict(motor="R", nombre="Foo.Studio", excel="R.Foo.Studio", macro_type=1),
        dict(motor="J", nombre="calculo", excel="J.calculo", macro_type=1),
        dict(motor="J", nombre="JC_Archivos", excel="J.JC_Archivos", macro_type=0),
        dict(motor="P", nombre="KMedias", excel="P.KMedias", macro_type=1)])
    assert {e["id"]: e["motivo"] for e in lf.verificar_nombres_visibles(reg)} == {
        "R:MR_Lineal": "prefijo_de_familia", "R:Foo.C": "sufijo", "R:Foo.Studio": "sufijo", "J:calculo": "inicial_en_minuscula"}
