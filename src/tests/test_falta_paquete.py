"""Un paquete faltante debe devolver un mensaje claro con el nombre y el comando (R.Instalar / P.Instalar)."""
import sys
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC / "libreria" / "PYTHON"))
import neven_contrato as c
def test_python_modulo_faltante_nombra_paquete_y_comando():
    def f():
        import zzz_paquete_que_no_existe  # noqa: F401
    out = c._ejecutar("P", "X", f)
    assert out.startswith("#NEVEN! P.X:")
    assert "zzz_paquete_que_no_existe" in out
    assert '=P.Instalar("zzz_paquete_que_no_existe")' in out
def test_python_modulo_con_nombre_distinto_usa_el_nombre_de_pip():
    def f():
        raise ModuleNotFoundError("No module named 'sklearn'", name="sklearn")
    assert '=P.Instalar("scikit-learn")' in c._ejecutar("P", "X", f)
def test_python_otro_error_no_cambia():
    def f():
        raise ValueError("otro")
    assert "error interno: otro" in c._ejecutar("P", "X", f)
def test_dispatcher_r_traduce_paquete_faltante_y_sigue_ascii():
    p = SRC / "libreria" / "R" / "R4XCL-0-NevenX.R"
    raw = p.read_bytes()
    assert all(b < 128 for b in raw), "INV-NX-01: ASCII"
    assert not raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("ascii")
    assert ".nevenx_msg_paquete <- function" in text
    assert text.count(".nevenx_msg_paquete(conditionMessage(e))") == 2
    assert '=R.Instalar(' in text