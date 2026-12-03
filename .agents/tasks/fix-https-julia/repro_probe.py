"""Diagnostic only. Mimics the XLL against a private ControlJulia:
main pipe + -CB pipe, startup.jl (wait=false), every C:\\NEVEN\\functions\\*.jl
(notify=false), then the open/close probe that neven_http_server._probe_pipe does,
and checks whether ControlJulia survives. Reads C:\\NEVEN, writes nothing there."""
import os, subprocess, sys, time, glob
sys.path.insert(0, r"C:\NEVEN\taskpane")
import variable_pb2
from pipe_client import PipeClient, _frame
import win32file, win32con, pywintypes

exe = sys.argv[1] if len(sys.argv) > 1 else r"C:\NEVEN\ControlJulia.exe"
probes = int(sys.argv[2]) if len(sys.argv) > 2 else 5
jhome = r"C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32"
pipe = "RJ2XCL2-PIPE-J-DIAG%d" % os.getpid()
env = dict(os.environ)
env["PATH"] = os.path.join(jhome, "bin") + os.pathsep + env["PATH"]
env["RJ2XCL_HOME"] = "C:\\NEVEN\\"
proc = subprocess.Popen([exe, "-p", pipe], env=env, cwd=os.path.dirname(exe))
print("launched pid", proc.pid, "pipe", pipe, flush=True)
t0 = time.time()
cli = None
for _ in range(100):
    try:
        cli = PipeClient(r"\\.\pipe\%s" % pipe, timeout_ms=90000); cli.connect(); break
    except Exception:
        cli = None; time.sleep(0.1)
print("main connected", cli is not None, flush=True)
cb = None
for _ in range(50):
    try:
        cb = win32file.CreateFile(r"\\.\pipe\%s-CB" % pipe, win32con.GENERIC_READ | win32con.GENERIC_WRITE,
                                  0, None, win32con.OPEN_EXISTING, 0, None); break
    except pywintypes.error:
        time.sleep(0.1)
print("cb connected", cb is not None, flush=True)
import threading, struct
def cb_loop():
    while True:
        try:
            hr, data = win32file.ReadFile(cb, 1024 * 256)
        except pywintypes.error as e:
            print("  cb read err", e.winerror, flush=True); return
        try:
            m = variable_pb2.CallResponse(); m.ParseFromString(bytes(data)[4:])
            print("  CB msg id", m.id, "op", m.WhichOneof("operation"), "wait", m.wait, (m.function_call.function if m.HasField("function_call") else ""), flush=True)
            if m.wait:
                r = variable_pb2.CallResponse(); r.id = m.id; r.result.nil = True
                win32file.WriteFile(cb, _frame(r))
        except Exception as e:
            print("  cb parse err", repr(e), flush=True)
threading.Thread(target=cb_loop, daemon=True).start()
lines = [l for l in open(r"C:\NEVEN\startup\startup.jl", encoding="utf-8").read().split("\n") if l.strip()]
msg = variable_pb2.CallResponse(); msg.wait = False
for l in lines: msg.code.line.append(l)
msg.code.startup = True
cli._write_all(_frame(msg))
print("startup sent", flush=True)
for f in sorted(glob.glob(r"C:\NEVEN\functions\*.jl")):
    try:
        r = cli.send_function_call("read-source-file", [variable_pb2.Variable(str=f), variable_pb2.Variable(boolean=False)],
                                   target=variable_pb2.CallTarget.Value("system"))
        print(" load", os.path.basename(f), r.boolean, "%.1fs" % (time.time() - t0), flush=True)
    except Exception as e:
        print(" load", os.path.basename(f), "EXC", repr(e), "alive", proc.poll() is None, flush=True); break
def probe():
    try:
        h = win32file.CreateFile(r"\\.\pipe\%s" % pipe, win32con.GENERIC_READ | win32con.GENERIC_WRITE, 0, None,
                                 win32con.OPEN_EXISTING, win32con.FILE_FLAG_OVERLAPPED, None)
        win32file.CloseHandle(h); return "opened+closed"
    except pywintypes.error as e:
        return "err %d" % e.winerror
for i in range(probes):
    print("probe", i, probe(), "alive", proc.poll() is None, flush=True)
    time.sleep(0.3)
time.sleep(3)
print("after probes alive:", proc.poll() is None, "rc", proc.returncode, flush=True)
try:
    r = cli.send_code(["1+1"]); print("1+1 ->", r, flush=True)
except Exception as e:
    print("1+1 EXC", repr(e), flush=True)
try:
    r = cli.send_code(["isdefined(Main, :ACP)"]); print("isdefined ACP ->", r, flush=True)
except Exception as e:
    print("isdefined EXC", repr(e), flush=True)
print("final alive:", proc.poll() is None, "rc", proc.returncode, flush=True)
if proc.poll() is None: proc.kill()

