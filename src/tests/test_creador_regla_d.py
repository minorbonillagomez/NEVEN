# NEVEN - Creador de funciones: Regla D (sin tildes ni enie en lo que genera el creador; enie = nh).
# La regla debe estar en todos los caminos del prompt y "Convertir a ASCII" debe escribir nh para la enie.
import os
import creador_funciones as C

SRC = os.path.join(os.path.dirname(__file__), "..")
PROMPT = os.path.join(SRC, "Install", "prompts", "creador_funciones.txt")
SKILL_MD = os.path.join(SRC, "skills", "neven-crear-funcion", "SKILL.md")


def _leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def _tiene_regla(texto):
    return "sin tildes" in texto and "nh" in texto and "NH" in texto


def test_regla_d_en_archivo_preambulo_anexo_y_skill():
    assert _tiene_regla(_leer(PROMPT))
    assert _tiene_regla(C.PREAMBULO_RESPALDO)
    assert _tiene_regla(C.ANEXO_MODO_PANEL)
    assert _tiene_regla(_leer(SKILL_MD))


def test_prompt_compuesto_lleva_la_regla_por_camino_de_archivo_y_de_respaldo(tmp_path):
    C.reiniciar_sesiones()
    s = C.iniciar(False, None)
    por_archivo = C.componer_prompt_creacion(s, os.path.join(SRC, "Install", "prompts"), "", {})
    de_respaldo = C.componer_prompt_creacion(s, str(tmp_path / "no_existe"), "", {})
    C.reiniciar_sesiones()
    assert not por_archivo.startswith(C.PREAMBULO_RESPALDO)
    assert de_respaldo.startswith(C.PREAMBULO_RESPALDO)
    for t in (por_archivo, de_respaldo):
        assert _tiene_regla(t)
        assert t.count("Regla D") >= 2          # preambulo o archivo, SKILL y anexo


def test_ningun_texto_del_prompt_permite_utf8_directo_en_los_archivos():
    for t in (_leer(PROMPT), C.PREAMBULO_RESPALDO, C.ANEXO_MODO_PANEL):
        assert "puede ir en UTF-8" not in t and "puede llevar UTF-8" not in t
        assert "\"Estimaci\\u00f3n\"" not in t


def test_convertir_a_ascii_escribe_nh_para_la_enie_en_comentarios():
    nuevo, pend = C.convertir_r_a_ascii("# anio: a\u00f1o, dise\u00f1o, SE\u00d1AL\nx <- 1  # ni\u00f1o\n")
    assert nuevo == "# anio: anho, disenho, SENHAL\nx <- 1  # ninho\n" and pend == []


def test_convertir_a_ascii_mantiene_el_escape_en_cadenas():
    nuevo, _ = C.convertir_r_a_ascii('x <- "a\u00f1o"\n')
    assert nuevo == 'x <- "a\\u00f1o"\n'
