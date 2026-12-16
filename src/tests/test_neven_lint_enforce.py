"""Lint obligatorio (Fase 1, C5): neven_lint.py --enforce falla solo para violaciones nuevas.

La linea base se congela en scripts/neven_lint_allowlist.json. Una funcion, sidecar, alias o
fichero nuevo que incumpla CF-01..CF-10, CF-12, CF-16 o CF-17 y no este en la lista blanca hace fallar el test.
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
    # J.Clasificacion y J.JML_Clasificacion se registran con macro type 0 (IsLegacyAlias), no se omiten
    assert not h("J", "Clasificacion") and not h("J", "JML_Clasificacion")
    assert neven_lint.is_legacy_alias("J", "JML_Clasificacion") and neven_lint.is_legacy_alias("R", "MR_Lineal")
    assert not neven_lint.is_legacy_alias("R", "RegresionLineal") and not neven_lint.is_legacy_alias("R", "PM_Cholesky")


def test_cf16_no_mide_alias_ocultos():
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    medidas = set(res["reglas"]["CF-16"]["lista_cumplen"]) | set(res["reglas"]["CF-16"]["lista_no_cumplen"])
    assert "J:JML_Clasificacion" not in medidas


def test_cf01_enforce_falla_si_un_nombre_final_queda_en_la_lista_de_alias(tmp_path, monkeypatch):
    import listar_funciones_excel as lfe
    texto = open(os.path.join(neven_lint.REPO, neven_lint.VISIBILITY_HEADER_REL), encoding="utf-8").read()
    texto = texto.replace("kLegacyR = {", 'kLegacyR = {\n      "RegresionLineal",', 1)
    hdr = tmp_path / "excel_visibility.h"
    hdr.write_text(texto, encoding="utf-8")
    monkeypatch.setattr(neven_lint, "VISIBILITY_HEADER_REL", str(hdr))
    monkeypatch.setattr(lfe, "HEADER_REL", str(hdr))
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    assert "R:RegresionLineal" in res["reglas"]["CF-01"]["lista_no_cumplen"]
    assert "R:RegresionLineal" in res["reglas"]["CF-01"]["detalle"]["alias_macro_type"]
    nuevas, _ = neven_lint.enforce(res, _allowlist())
    assert "R:RegresionLineal" in nuevas.get("CF-01", [])

# ---------------------------------------------------------------------------
# CF-17: ayuda de las funciones visibles
# ---------------------------------------------------------------------------
def _fn17(nombre, formales="SetDatosX, SetDatosY = NULL, Escala = 0, TipoOutput = 0", etiquetas=None, detalle="Calcula una funcion de prueba"):
    nombres = [p.split("=")[0].strip() for p in formales.split(",")]
    et = nombres if etiquetas is None else etiquetas
    items = ['Detalle = "' + detalle + '"'] + [e + ' = "Ayuda de ' + e + '"' for e in et]
    return (nombre + " <- function(" + formales + ") {\n  SetDatosX\n}\n"
            "attr(" + nombre + ', "description") <- list(' + ", ".join(items) + ")\n"
            "attr(" + nombre + ', "category") <- "Pruebas"\n'
            "attr(" + nombre + ', "tipo_outputs") <- c("Ayuda")\n')
def _cf17(tmp_path, r_text=None, **archivos):
    root = _repo_con(tmp_path, r_text)
    for ruta, cuerpo in archivos.items():
        sub, nombre = ruta.split("__", 1)
        with open(os.path.join(root, "src", "libreria", sub, nombre), "w", encoding="utf-8", newline="\n") as f:
            f.write(cuerpo)
    return _analyze(root)["reglas"]["CF-17"]
def test_cf17_esta_en_enforced_y_admite_lista_blanca():
    assert "CF-17" in neven_lint.ENFORCED and "CF-17" not in neven_lint.SIN_LISTA_BLANCA
    assert "CF-17" in _allowlist()["reglas"]
def test_cf17_repo_lista_blanca_solo_encoge():
    res = neven_lint.analyze("repo", None, neven_lint.REPO, with_docs=False)
    assert set(res["reglas"]["CF-17"]["lista_no_cumplen"]) <= set(_allowlist()["reglas"]["CF-17"])
def test_cf17_funcion_r_completa_cumple(tmp_path):
    r = _cf17(tmp_path, _fn17("Buena"))
    assert "R:Buena" not in r["lista_no_cumplen"] and "R:Buena" in r["lista_cumplen"]
def test_cf17_nombres_genericos_fallan_y_no_entran_a_lista_blanca_nueva(tmp_path):
    for i, formales in enumerate(("x, y = 1", "SetDatosX, x1 = 1", "SetDatosX, args", "SetDatosX, ...", "SetDatosX, Parametro2 = 1", "a, b")):
        res = _analyze(_repo_con(tmp_path / str(i), _fn17("Mala", formales)))
        assert "R:Mala" in res["reglas"]["CF-17"]["lista_no_cumplen"], formales
        assert "parametro_generico" in res["reglas"]["CF-17"]["detalle"]["motivos"]["R:Mala"], formales
        assert "R:Mala" in neven_lint.enforce(res, {"reglas": {}})[0].get("CF-17", [])
def test_cf17_descripcion_de_funcion_3_a_30_palabras_y_no_generica(tmp_path):
    casos = {"Corta": "Hace algo", "Larga": " ".join(["palabra"] * 31), "Generica": "Exported Function", "Vacia": ""}
    for i, (nombre, detalle) in enumerate(casos.items()):
        r = _analyze(_repo_con(tmp_path / str(i), _fn17(nombre, detalle=detalle)))["reglas"]["CF-17"]
        assert "R:" + nombre in r["lista_no_cumplen"], nombre
    ok = _analyze(_repo_con(tmp_path / "ok", _fn17("Justa", detalle=" ".join(["palabra"] * 30))))["reglas"]["CF-17"]
    assert "R:Justa" not in ok["lista_no_cumplen"]
def test_cf17_ayuda_de_argumento_vacia_o_mayor_de_255_falla(tmp_path):
    src = _fn17("Hueca").replace('Escala = "Ayuda de Escala"', 'Escala = ""').replace('TipoOutput = "Ayuda de TipoOutput"', 'TipoOutput = "' + "x" * 256 + '"')
    r = _cf17(tmp_path, src)
    m = r["detalle"]["motivos"]["R:Hueca"]
    assert m["ayuda_vacia_o_generica"] == ["Escala"] and m["ayuda_mayor_255"] == ["TipoOutput"]
def test_cf17_etiquetas_de_r_deben_coincidir_con_los_formales(tmp_path):
    r = _cf17(tmp_path, _fn17("Cruzada", etiquetas=["SetDatosX", "Escala", "SetDatosY", "TipoOutput"]))
    assert "etiquetas_distintas_de_formals" in r["detalle"]["motivos"]["R:Cruzada"]
    r = _cf17(tmp_path / "b", _fn17("Corta2", etiquetas=["SetDatosX", "SetDatosY", "Escala"]))
    assert "etiquetas_distintas_de_formals" in r["detalle"]["motivos"]["R:Corta2"]
def test_cf17_r_resuelve_dialogosxcl(tmp_path):
    root = _repo_con(tmp_path)
    lib = os.path.join(root, "src", "libreria", "R")
    with open(os.path.join(lib, "R4XCL-0-Interno-2.R"), "w", encoding="ascii", newline="\n") as f:
        f.write('R4XCL_INT_DIALOGOS <- function()\n{\n  DialogosXCL <- list(\n    SetDatosX = "Variables numericas",\n'
                '    Detalle.Prueba = "Estima un modelo de prueba",\n    Escala = ""\n  )\n  return(DialogosXCL)\n}\n')
    with open(os.path.join(lib, "R4XCL-ZZ-Dialogos.R"), "w", encoding="ascii", newline="\n") as f:
        f.write('Dlg <- function(SetDatosX, Escala = 0) {\n  SetDatosX\n}\n'
                'attr(Dlg, "description") <- list(Detalle = DialogosXCL$Detalle.Prueba, SetDatosX = DialogosXCL$SetDatosX,\n'
                '                                 Escala = DialogosXCL$Escala)\n'
                'attr(Dlg, "category") <- "Pruebas"\nattr(Dlg, "tipo_outputs") <- c("Ayuda")\n')
    m = _analyze(root)["reglas"]["CF-17"]["detalle"]["motivos"]["R:Dlg"]
    assert m == {"ayuda_vacia_o_generica": ["Escala"]}
def test_cf17_alias_r_hereda_solo_si_va_despues_del_attr(tmp_path):
    despues = _fn17("Nueva") + "Vieja <- Nueva\n"
    antes = "Vieja <- Nueva\n"
    src_antes = _fn17("Nueva").replace("Nueva <- function", "Nueva <- function", 1)
    k = src_antes.index("attr(Nueva")
    src_antes = src_antes[:k] + antes + src_antes[k:]
    assert "R:Vieja" not in _cf17(tmp_path / "d", despues)["lista_no_cumplen"]
    r = _cf17(tmp_path / "a", src_antes)
    assert "R:Vieja" in r["lista_no_cumplen"] and "alias_antes_del_attr" in r["detalle"]["motivos"]["R:Vieja"]
def test_cf17_julia_exige_docstring_con_bloque_arguments(tmp_path):
    bueno = ('"""\n    Buena(datos, k=2)\nCalcula grupos de una matriz con encabezado.\n# Arguments\n'
             '- `datos`: Rango con encabezado en la fila 1\n- `k`: Numero de grupos (2:Default)\n"""\n'
             'Buena(datos, k=2) = datos\n')
    malo = 'Mala(x, k=2) = x\n'
    sin_args = '"""\nSin bloque de argumentos pero con descripcion suficiente.\n"""\nSinArgs(datos, k=2) = datos\n'
    r = _cf17(tmp_path, **{"JULIA__ZZ-cf17.jl": bueno + malo + sin_args})
    assert "J:Buena" not in r["lista_no_cumplen"]
    assert {"parametro_generico", "descripcion_ausente"} <= set(r["detalle"]["motivos"]["J:Mala"])
    assert r["detalle"]["motivos"]["J:SinArgs"] == {"ayuda_vacia_o_generica": ["datos", "k"]}
def test_cf17_julia_alias_no_se_mide(tmp_path):
    src = ('"""\nNuevaJ(datos)\nCalcula algo con una matriz.\n# Arguments\n- `datos`: Rango con encabezado\n"""\n'
           'NuevaJ(datos) = datos\nVieja(a...) = NuevaJ(a...)\n@neven_alias OtraVieja NuevaJ\n')
    r = _cf17(tmp_path, **{"JULIA__ZZ-alias.jl": src})
    assert "J:Vieja" not in r["lista_no_cumplen"] and "J:OtraVieja" not in r["lista_no_cumplen"]
def test_cf17_python_exige_argumentos_registrados_con_ayuda(tmp_path):
    buena = ('def buena(datos, k=2):\n    return datos\n'
             'register_function("buena", "Calcula grupos de una matriz", "Pruebas",\n'
             '    [{"name": "datos", "description": "Rango con encabezado"}, {"name": "k", "description": "Numero de grupos"}])\n')
    mala = ('def mala(x, k=2):\n    return x\n'
            'register_function("mala", "Hace", "Pruebas", [{"name": "x", "description": ""}])\n')
    r = _cf17(tmp_path, **{"PYTHON__zz_cf17.py": buena + mala})
    assert "P:buena" not in r["lista_no_cumplen"]
    m = r["detalle"]["motivos"]["P:mala"]
    assert m["parametro_generico"] == ["x"] and m["argumentos_sin_registrar"] == ["k"]
    assert m["ayuda_vacia_o_generica"] == ["x"] and "descripcion_palabras" in m
def test_cf17_funciones_ocultas_no_se_miden(tmp_path):
    r = _cf17(tmp_path, _fn17("Dashboard.Studio", "x, y = 1") + _fn17("UC_EjemploX", "a, b"))
    assert "R:UC_EjemploX" not in r["lista_no_cumplen"] and "R:Dashboard.Studio" not in r["lista_no_cumplen"]
