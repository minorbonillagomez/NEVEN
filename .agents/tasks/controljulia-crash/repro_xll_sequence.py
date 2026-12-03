"""Reproduccion: lanza C:\\NEVEN\\ControlJulia.exe con un pipe de prueba y emula la secuencia del XLL
(Connect, hilo callback, startup.jl con wait=false, read-source-file de functions\\*.jl, list-functions).
Solo lectura sobre C:\\NEVEN. Uso: python repro_xll_sequence.py [--no-functions] [--no-callback] [--watch 40]"""
import sys, os, time, subprocess, threading, argparse, struct, glob
sys.path.insert(0, r"C:\NEVEN\taskpane")
import variable_pb2
import pipe_client as pc   # src/TaskPane/pipe_client.py del worktree (PYTHONPATH)
def sysfn(cli, fn, args):
    m = variable_pb2.CallResponse(); m.wait = True; m.function_call.function = fn
    m.function_call.arguments.extend(args); m.function_call.target = variable_pb2.CallTarget.Value('system')
    cli._write_all(pc._frame(m)); return cli._read_response()
ap = argparse.ArgumentParser()
ap.add_argument("--pipe", default="neven_julia_test")
ap.add_argument("--no-functions", action="store_true")
ap.add_argument("--no-callback", action="store_true")
ap.add_argument("--no-startup", action="store_true")
ap.add_argument("--alias", action="store_true", help="control: definir const RJ2XCL = NEVEN antes del puntero")
ap.add_argument("--app-pointer", action="store_true", help="como SetPointers del Ribbon: system install-application-pointer")
ap.add_argument("--watch", type=int, default=40)
ap.add_argument("--notify", action="store_true", help="como el XLL: read-source-file(path, true)")
a = ap.parse_args()
t0 = time.time()
def log(m): print(f"t={time.time()-t0:6.2f} {m}", flush=True)
env = dict(os.environ)
jb = r"C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin"
env["PATH"] = jb + ";" + env["PATH"]; env["RJ2XCL_HOME"] = "C:\\NEVEN\\"
p = subprocess.Popen([r"C:\NEVEN\ControlJulia.exe", "-p", a.pipe], cwd=r"C:\NEVEN", env=env,
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
log(f"spawn pid={p.pid}")
def drain(s, tag):
    for line in iter(s.readline, b""): log(f"{tag}: {line.decode('utf8','replace').rstrip()}")
for s, tg in ((p.stdout, "stdout"), (p.stderr, "stderr")): threading.Thread(target=drain, args=(s, tg), daemon=True).start()
def watcher():
    rc = p.wait(); log(f"*** ControlJulia EXITED code={rc} (0x{rc & 0xffffffff:X})")
threading.Thread(target=watcher, daemon=True).start()
cli = pc.PipeClient("\\\\.\\pipe\\" + a.pipe, timeout_ms=120000)
for i in range(100):
    try: cli.connect(); break
    except Exception as e: err = e; time.sleep(0.1)
else: log(f"main connect FAILED: {err}"); p.kill(); sys.exit(1)
log("main pipe connected")
def stdtap(suffix):
    for i in range(50):
        try: f = open(r"\\.\pipe\%s-%s" % (a.pipe, suffix), "rb", buffering=0); break
        except OSError: time.sleep(0.1)
    else: log(f"{suffix} tap FAILED"); return
    log(f"{suffix} tap connected")
    try:
        while True:
            d = f.read(65536)
            if not d: break
            for ln in d.decode("utf8", "replace").splitlines(): log(f"[julia {suffix}] {ln}")
    except Exception as e: log(f"{suffix} tap ended: {e}")
for sfx in ("STDOUT", "STDERR"): threading.Thread(target=stdtap, args=(sfx,), daemon=True).start()
if not a.no_callback:
    cbf = None
    for i in range(50):
        try: cbf = open(r"\\.\pipe\%s-CB" % a.pipe, "r+b", buffering=0); break
        except OSError: time.sleep(0.1)
    log(f"callback pipe {'connected' if cbf else 'FAILED'}")
    def cbdrain():
        try:
            while True:
                d = cbf.read(8192)
                if not d: break
                log(f"callback request from Julia, {len(d)} bytes")
        except Exception as e: log(f"callback read ended: {e}")
    if cbf: threading.Thread(target=cbdrain, daemon=True).start()
if not a.no_startup:
    lines = [l.rstrip("\r") for l in open(r"C:\NEVEN\startup\startup.jl", encoding="utf8").read().split("\n") if l.strip()]
    msg = variable_pb2.CallResponse(); msg.wait = False; msg.code.line.extend(lines); msg.code.startup = True
    cli._write_all(pc._frame(msg)); log(f"startup.jl sent ({len(lines)} lines, wait=false)")
if not a.no_functions:
    for f in sorted(glob.glob(r"C:\NEVEN\functions\*.jl")):
        if p.poll() is not None: break
        v = variable_pb2.Variable(); v.str = f; nb = variable_pb2.Variable(); nb.boolean = a.notify
        try:
            t = time.time(); r = sysfn(cli, "read-source-file", [v, nb])
            log(f"read-source-file {os.path.basename(f)} ok in {time.time()-t:.1f}s")
        except Exception as e: log(f"read-source-file {os.path.basename(f)} FAILED: {type(e).__name__}: {e}"); break
    if p.poll() is None:
        try: r = sysfn(cli, "list-functions", []); log("list-functions ok")
        except Exception as e: log(f"list-functions FAILED: {type(e).__name__}: {e}")
if a.alias and p.poll() is None:
    m = variable_pb2.CallResponse(); m.wait = True; m.code.line.append("const RJ2XCL = NEVEN")
    cli._write_all(pc._frame(m)); cli._read_response(); log("alias RJ2XCL = NEVEN defined")
if a.app_pointer and p.poll() is None:
    v = variable_pb2.Variable(); v.integer = 0  # el valor no importa: ControlJulia falla antes de convertir argumentos
    try: r = sysfn(cli, "install-application-pointer", [v]); log(f"install-application-pointer returned: {r}")
    except Exception as e: log(f"install-application-pointer FAILED: {type(e).__name__}: {e}")
end = time.time() + a.watch
while time.time() < end and p.poll() is None: time.sleep(0.2)
if p.poll() is None: log(f"ALIVE at end of {a.watch}s watch; killing test process"); p.kill()
print("--- %TEMP%\\controlcontroljulia.log"); print(open(os.path.expandvars(r"%TEMP%\controlcontroljulia.log"), encoding="utf8", errors="replace").read())






