# NEVEN - sandbox_guard (A-10): paridad con SandboxVerifier.cc / InputSanitizer.cc.
import pytest

import sandbox_guard as SG


def _con_espacios(codigo):
    """Intercala un espacio dentro de la primera palabra para probar la version sin espacios."""
    i = min([k for k in (codigo.find("("), codigo.find("[")) if k >= 0] or [len(codigo) // 2 + 1])
    return codigo[:i // 2] + " " + codigo[i // 2:]


# (lenguaje, patron_bloqueado, ejemplo_permitido_parecido)
R_CASOS = [
    ("system('ls')", "systemic <- 1"), ("system2('a')", "sys2 <- 1"), ("shell('dir')", "shelly <- 1"),
    ("shell.exec('x')", "x <- 1"), ("pipe('ls')", "x <- 1"), ("file.remove('a')", "x <- file.exists('a')"),
    ("unlink('a')", "x <- 1"), ("file.rename('a','b')", "x <- 1"), ("file.copy('a','b')", "x <- 1"),
    ("file.create('a')", "x <- 1"), ("download.file('u','d')", "x <- 1"), ("url('http://x')", "x <- 1"),
    ("socketConnection('h')", "x <- 1"), ("eval(parse(text='1'))", "x <- eval(quote(1))"),
    ("do.call('f', list())", "x <- 1"), ("match.fun('f')", "x <- 1"), ("open(con)", "x <- 1"),
    ("Sys.getenv('A')", "x <- 1"), ("Sys.setenv(A='1')", "x <- 1"), ("setwd('c:/')", "x <- 1"),
    (".Internal(f())", "x <- 1"), ("dyn.load('a.dll')", "x <- 1"), (".C('f')", "x <- 1"),
    (".Call('f')", "x <- 1"), (".Fortran('f')", "x <- 1"), (".External('f')", "x <- 1"),
]
JULIA_CASOS = [
    ("run(`ls`)", "x = 1"), ("run(cmd)", "x = 1"), ("pipeline(a, b)", "x = 1"), ("x = `ls`", "x = 1"),
    ('rm("a")', "x = 1"), ('rm( "a")', "x = 1"), ("Base.Filesystem.rm(p)", "x = 1"), ('mv("a","b")', "x = 1"),
    ('cp("a","b")', "x = 1"), ("mkpath(p)", "x = 1"), ("download(u)", "x = 1"), ("Sockets.connect(h)", "x = 1"),
    ("ccall(:f, Int, ())", "x = 1"), ("@ccall f()", "x = 1"), ("cglobal(:f)", "x = 1"), ("eval(ex)", "x = 1"),
    ("Meta.parse(s)", "x = 1"), ("include(f)", "x = 1"), ("unsafe_load(p)", "x = 1"), ("unsafe_store!(p, 1)", "x = 1"),
    ("unsafe_pointer_to_objref(p)", "x = 1"), ("unsafe_wrap(Array, p, 1)", "x = 1"),
    ("unsafe_pointer_to_string(p)", "x = 1"), ("ENV[\"A\"]", "x = 1"),
]
PY_CASOS = [
    ("os.system('ls')", "x = 1"), ("os.popen('ls')", "x = 1"), ("subprocess.call(a)", "x = 1"),
    ("subprocess.run(a)", "x = 1"), ("subprocess.Popen(a)", "x = 1"), ("subprocess.check_output(a)", "x = 1"),
    ("subprocess.check_call(a)", "x = 1"), ("os.remove(p)", "x = 1"), ("os.unlink(p)", "x = 1"),
    ("os.rmdir(p)", "x = 1"), ("os.rename(a, b)", "x = 1"), ("shutil.rmtree(p)", "x = 1"),
    ("shutil.move(a, b)", "x = 1"), ("shutil.copy(a, b)", "x = 1"), ("exec(s)", "x = 1"), ("eval(s)", "x = 1"),
    ("compile(s, 'f', 'exec')", "x = 1"), ("__import__('os')", "x = 1"), ("importlib.import_module('os')", "x = 1"),
    ("ctypes.cdll.LoadLibrary(p)", "x = 1"), ("ctypes.windll.kernel32.Beep(1)", "x = 1"),
    ("urllib.request.urlopen(u)", "x = 1"), ("socket.socket()", "x = 1"),
    ("http.client.HTTPConnection(h)", "x = 1"), ("os.environ['A']", "x = 1"), ("os.putenv('A', '1')", "x = 1"),
    ("os.chdir(p)", "x = 1"),
]


@pytest.mark.parametrize("bloq,ok", R_CASOS)
def test_r_patrones(bloq, ok):
    assert SG.check_code(bloq, "r")[0] is False
    assert SG.check_code(bloq.upper(), "r")[0] is False                 # mayusculas
    assert SG.check_code(_con_espacios(bloq), "r")[0] is False          # 'sys tem('
    assert SG.check_code(ok, "r") == (True, "")


@pytest.mark.parametrize("bloq,ok", JULIA_CASOS)
def test_julia_patrones(bloq, ok):
    assert SG.check_code(bloq, "julia")[0] is False
    assert SG.check_code(bloq.lower(), "julia")[0] is False
    assert SG.check_code(_con_espacios(bloq), "julia")[0] is False if "(" in bloq and "`" not in bloq \
        and "@" not in bloq else True
    assert SG.check_code(ok, "julia") == (True, "")


@pytest.mark.parametrize("bloq,ok", PY_CASOS)
def test_python_patrones(bloq, ok):
    assert SG.check_code(bloq, "python")[0] is False
    assert SG.check_code(bloq.upper(), "python")[0] is False
    assert SG.check_code(_con_espacios(bloq), "python")[0] is False
    assert SG.check_code(ok, "python") == (True, "")


def test_source_y_library():
    assert SG.check_code("source('x.R')", "r")[0] is False
    assert SG.check_code("source('C:/NEVEN/functions/a.R')", "r") == (True, "")
    assert SG.check_code("source('c:\\\\neven\\\\a.R')", "r") == (True, "")
    assert SG.check_code("source('~/Documents/NEVEN/a.R')", "r") == (True, "")
    assert SG.check_code("library(ggplot2)", "r")[0] is False
    assert SG.check_code("# NEVEN interno\nlibrary(ggplot2)", "r") == (True, "")
    assert SG.check_code("library(x); r4xcl()", "r") == (True, "")
    assert SG.check_code("x <- 1", "r") == (True, "")


def test_get_suelto_frente_a_widget():
    assert SG.check_code("get('x')", "r")[0] is False
    assert SG.check_code("y <- get ('x')", "r")[0] is False
    assert SG.check_code("widget(1)", "r") == (True, "")
    assert SG.check_code("target(1); budget(2); obj.get(3); a_get(4)", "r") == (True, "")


def test_readlines():
    assert SG.check_code("readLines(pipe('ls'))", "r")[0] is False
    assert SG.check_code("readLines( url('h'))", "r")[0] is False
    assert SG.check_code("readLines(socketConnection('h'))", "r")[0] is False
    assert SG.check_code("readLines('archivo.txt')", "r") == (True, "")


@pytest.mark.parametrize("lang,codigo", [
    ("r", "f <- paste0('sys','tem')"), ("r", "paste('shell', 'x')"), ("r", "paste('unlink', 'x')"),
    ("r", "assign('a', 1, envir = e)"), ("julia", "x = \"$(cmd)\"; run(c)"), ("julia", "x = \"$(1)\"; ccall(f)"),
    ("julia", "open(`ls`)"), ("julia", "open(Cmd(['ls']))"), ("julia", "ENV"), ("julia", "x = ENV\n"),
    ("python", "getattr(__import__('os'), 'system')"), ("python", "getattr(x, 'os')"),
    ("python", 'f = "os" + ".system"'),
])
def test_heuristicas_bloqueadas(lang, codigo):
    assert SG.check_code(codigo, lang)[0] is False


@pytest.mark.parametrize("lang,codigo", [
    ("r", "x <- paste('a', 'b')"), ("r", "assign('a', 1)"), ("julia", "x = \"$(1)\""), ("julia", "open(f)"),
    ("julia", "ENVIRON = 1; x_ENV = 2; env_a = 3"), ("python", "getattr(x, 'a')"),
    ("python", 'f = "os" + "x"'), ("python", "import math; math.sqrt(4)"), ("julia", "sum([1,2,3])"),
    ("r", "x <- c(1,2,3); mean(x)"),
])
def test_heuristicas_permitidas(lang, codigo):
    assert SG.check_code(codigo, lang) == (True, "")


def test_lenguaje_acota_la_lista():
    # eval( es peligroso en Julia y Python pero es un nombre normal en R (eval sin parse)
    assert SG.check_code("x <- eval(quote(1+1))", "r") == (True, "")
    assert SG.check_code("eval(ex)", "julia")[0] is False
    assert SG.check_code("eval(s)", "python")[0] is False
    # sin lenguaje se aplica todo, como el C++ (paridad)
    assert SG.check_code("x <- eval(quote(1+1))", None)[0] is False
    assert SG.check_code("os.system('x')", None)[0] is False
    assert SG.check_code("system('x')", None)[0] is False
    assert SG.check_code("run(`x`)", None)[0] is False


def test_idempotente_y_puro():
    for codigo, lang in (("system('x')", "r"), ("x <- 1", "r"), ("eval(s)", "python"), ("ENV", "julia")):
        assert SG.check_code(codigo, lang) == SG.check_code(codigo, lang)
        assert list(SG.razones(codigo, lang)) == list(SG.razones(codigo, lang))


def test_entradas_invalidas():
    assert SG.check_code(None, "r")[0] is False
    assert SG.check_code(5, "r")[0] is False
    assert SG.check_code("1", "perl")[0] is False
    assert SG.check_code("", "r") == (True, "")


def test_las_excepciones_vienen_vacias():
    assert SG.EXCEPCIONES == [] or all(e.get("nombre") and e.get("motivo") for e in SG.EXCEPCIONES)


# ── InputSanitizer ────────────────────────────────────────────────────────────

def test_validar_ruta():
    assert SG.validar_ruta("C:\\NEVEN\\functions\\a-b_c.R") == (True, "")
    assert SG.validar_ruta("C:/Archivos de programa/x.txt") == (True, "")
    assert SG.validar_ruta("")[0] is False
    assert SG.validar_ruta(None)[0] is False
    assert SG.validar_ruta("a" * 260) == (True, "")
    assert SG.validar_ruta("a" * 261)[0] is False
    for c in '&|;<>"%$!\'`*?(){}[]~^#@+=,':
        assert SG.validar_ruta("C:\\x" + c + "y")[0] is False, c
    assert SG.validar_ruta("C:\\a\u00f1o")[0] is False                  # unicode no esta en la lista blanca
    assert SG.validar_ruta("a\nb")[0] is False


def test_validar_argumento():
    assert SG.validar_argumento("--clave=valor de prueba.1") == (True, "")
    assert SG.validar_argumento("C:\\x\\y")[0] is True
    assert SG.validar_argumento("")[0] is False
    assert SG.validar_argumento("a" * 5000)[0] is True                  # sin tope de longitud, como el C++
    for c in '&|;<>"%$!\'`*?(){}[]~^#@+,':
        assert SG.validar_argumento("a" + c)[0] is False, c
    assert SG.validar_argumento("\u00e9")[0] is False
