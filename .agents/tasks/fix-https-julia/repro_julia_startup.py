"""Diagnostic only: replays the XLL's Julia start (startup.jl, then every .jl twice)
against a private ControlJulia pipe and reports whether the process survives.
Does not touch C:\\NEVEN\\ files (read only)."""
import os, subprocess, sys, time, glob
sys.path.insert(0, r"C:\NEVEN\taskpane")
sys.path.insert(0, r"f:\ANTIGRAVITY\2026\NEVEN\.worktrees\fix-https-julia\src\TaskPane")
import variable_pb2
from pipe_client import PipeClient

exe = sys.argv[1] if len(sys.argv) > 1 else r"C:\NEVEN\ControlJulia.exe"
passes = int(sys.argv[2]) if len(sys.argv) > 2 else 2
jhome = r"C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32"
pipe = "neven_diag_%d" % os.getpid()
env = dict(os.environ)
env["PATH"] = os.path.join(jhome, "bin") + os.pathsep + env["PATH"]
env["JULIA_BINDIR"] = os.path.join(jhome, "bin")
env["RJ2XCL_HOME"] = "C:\\NEVEN\\"
proc = subprocess.Popen([exe, "-p", pipe], env=env, cwd=os.path.dirname(exe))
print("launched pid", proc.pid, flush=True)
t0 = time.time()
cli = None
for _ in range(100):
    try:
        cli = PipeClient(r"\\.\pipe\%s" % pipe, timeout_ms=600000)
        cli.connect()
        break
    except Exception as e:
        cli = None
        time.sleep(0.2)
print("connected", cli is not None, "%.1fs" % (time.time() - t0), flush=True)
lines = [l for l in open(r"C:\NEVEN\startup\startup.jl", encoding="utf-8").read().split("\n") if l.strip()]
msg = variable_pb2.CallResponse()
msg.wait = False
for l in lines:
    msg.code.line.append(l)
msg.code.startup = True
from pipe_client import _frame
cli._write_all(_frame(msg))
print("startup sent (wait=false), alive:", proc.poll() is None, flush=True)
files = sorted(glob.glob(r"C:\NEVEN\functions\*.jl"))
for p in range(passes):
    for f in files:
        try:
            r = cli.send_function_call("read-source-file",
                                       [variable_pb2.Variable(str=f), variable_pb2.Variable(boolean=True)],
                                       target=variable_pb2.CallTarget.Value("system"))
            print("pass", p, os.path.basename(f), "->", r.boolean if r.HasField("boolean") else r, flush=True)
        except Exception as e:
            print("pass", p, os.path.basename(f), "EXC", repr(e), "alive:", proc.poll() is None, flush=True)
            break
for i in range(20):
    time.sleep(1)
    if proc.poll() is not None:
        print("PROCESS EXITED rc=", proc.returncode, "after %.1fs" % (time.time() - t0), flush=True)
        break
else:
    print("process alive after 20s", flush=True)
try:
    r = cli.send_code(["1+1"])
    print("1+1 ->", r)
except Exception as e:
    print("send_code EXC", repr(e))
proc.kill()
