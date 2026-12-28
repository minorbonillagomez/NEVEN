"""Connect() de language_service.cc: cada reintento fallido de CreateFileA sobre el pipe del hijo es una
espera normal (nivel DEBUG); solo agotar los reintentos es un ERROR. No se cambia el limite ni la espera."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "Core" / "src" / "language_service.cc"


def retry_loop():
    text = SRC.read_text(encoding="utf-8")
    m = re.search(r"DWORD err = GetLastError\(\);(.*?)Sleep\(100\);", text, re.S)
    assert m, "bucle de reintento del pipe [2] no encontrado"
    return m.group(1)


def test_cada_reintento_es_debug():
    body = retry_loop()
    first = re.search(r'RJ2XCL_LOG_(\w+)\("err opening pipe \[2\]', body)
    assert first and first.group(1) == "DEBUG"


def test_agotar_reintentos_es_un_solo_error():
    body = retry_loop()
    m = re.search(r"if \(errs\+\+ > 30\) \{(.*?)break;", body, re.S)
    assert m, "rama de reintentos agotados no encontrada"
    assert len(re.findall(r"RJ2XCL_LOG_ERR\(", m.group(1))) == 1
    assert "HealthStatus::Unavailable" in m.group(1)


def test_limite_y_espera_sin_cambios():
    body = retry_loop()
    assert "errs++ > 30" in body
    assert "Sleep(100);" in SRC.read_text(encoding="utf-8")
