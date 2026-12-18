"""CF-10 no se aplica a las funciones de usuario (usr_*): viven solo en produccion por diseno (SKILL neven-crear-funcion).
La regla de nombre es la misma que usa listar_funciones_excel.py --usuario (neven_lint.USER_FUNCTION_PREFIX)."""
import os
import sys
SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SRC, "scripts"))
import listar_funciones_excel as lf  # noqa: E402
import neven_lint  # noqa: E402
def _repo(tmp_path):
    lib = tmp_path / "repo" / "src" / "libreria"
    for sub in ("R", "JULIA", "PYTHON"):
        (lib / sub).mkdir(parents=True)
    (tmp_path / "repo" / "src" / "Install" / "functions").mkdir(parents=True)
    (lib / "R" / "R4XCL-ZZ-Versionada.R").write_text("Versionada <- function(Datos = NULL)\n{\n  Datos\n}\n", encoding="ascii")
    return str(tmp_path / "repo")
def _prod(tmp_path, nombres):
    d = tmp_path / "prod"
    d.mkdir()
    for n in nombres:
        (d / n).write_text("# contenido\n", encoding="ascii")
    return str(d)
def _cf10(tmp_path, nombres):
    return neven_lint.analyze("repo", _prod(tmp_path, nombres), _repo(tmp_path), with_docs=False)["reglas"]["CF-10"]
def test_prefijo_de_usuario_es_el_de_listar_funciones():
    assert neven_lint.USER_FUNCTION_PREFIX == "usr_"
    assert lf.neven_lint.USER_FUNCTION_PREFIX == neven_lint.USER_FUNCTION_PREFIX
def test_cf10_ignora_las_funciones_de_usuario(tmp_path):
    r = _cf10(tmp_path, ["usr_RegresionBoxCoxMV.R", "usr_TrayectoriaEDO.jl", "usr_Otra.py"])
    assert (r["aplicables"], r["no_cumplen"]) == (0, 0)
    assert sorted(r["detalle"]["excluidos_funciones_de_usuario_usr_"]) == ["usr_Otra.py", "usr_RegresionBoxCoxMV.R", "usr_TrayectoriaEDO.jl"]
def test_cf10_sigue_exigiendo_la_version_de_las_funciones_de_la_biblioteca(tmp_path):
    r = _cf10(tmp_path, ["usr_Demo.R", "R4XCL-ZZ-Versionada.R", "R4XCL-ZZ-SinVersionar.R", "usuario_no_usr.R"])
    assert r["lista_cumplen"] == ["R4XCL-ZZ-Versionada.R"]
    assert r["lista_no_cumplen"] == ["R4XCL-ZZ-SinVersionar.R", "usuario_no_usr.R"]
    assert r["detalle"]["excluidos_funciones_de_usuario_usr_"] == ["usr_Demo.R"]