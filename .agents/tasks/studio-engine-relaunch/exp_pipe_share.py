"""Experimento local: servidor de pipe falso (sin ControlR, sin tocar produccion).
Replica el patron de controlr.cc:698-707 (CB + 3 instancias del pipe principal,
nMaxInstances=4, mensaje, duplex) y un 'XLL' falso que ocupa la 1a instancia.
Luego ejecuta _discover_pipe/_probe_pipe y PipeClient.connect de src/ del worktree.
Nombre falso RJ2XCL2-PIPE-R-999991 (pid inexistente). Uso: python exp_pipe_share.py [max_instances] [n_main]
"""
import os, sys, threading, time
import win32pipe, win32file, pywintypes

WT = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\studio-engine-relaunch\src"
sys.path.insert(0, os.path.join(WT, "startup"))
sys.path.insert(0, os.path.join(WT, "TaskPane"))
max_inst = int(sys.argv[1]) if len(sys.argv) > 1 else 4
n_main = int(sys.argv[2]) if len(sys.argv) > 2 else 3
NAME = "RJ2XCL2-PIPE-R-999991"
FULL = "\\\\.\\pipe\\" + NAME

def mk(name, maxi):
    return win32pipe.CreateNamedPipe(
        name, win32pipe.PIPE_ACCESS_DUPLEX,
        win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT,
        maxi, 8192, 8192, 100, None)

def serve(h, reset):
    """Instancia bloqueante: Connect -> Read hasta que el cliente cierra -> Disconnect (= Pipe::Reset de controlr.cc:238)."""
    while True:
        try:
            win32pipe.ConnectNamedPipe(h, None)
        except pywintypes.error as e:
            if e.winerror != 535: return   # 535 = ya conectado
        try:
            while True: win32file.ReadFile(h, 8192)
        except pywintypes.error:
            pass
        if not reset: return
        try: win32pipe.DisconnectNamedPipe(h)
        except pywintypes.error: return

RESET = (len(sys.argv) <= 3 or sys.argv[3] != "noreset")
cb = mk(FULL + "-CB", 4)
mains = [mk(FULL, max_inst) for _ in range(n_main)]
for h in [cb] + mains:
    threading.Thread(target=serve, args=(h, RESET), daemon=True).start()
time.sleep(0.3)
print(f"servidor falso: max_instances={max_inst} instancias_principales={n_main}")
# 'XLL' falso: ocupa una instancia (language_service.cc:414)
xll = win32file.CreateFile(FULL, win32file.GENERIC_READ | win32file.GENERIC_WRITE, 0, None,
                           win32file.OPEN_EXISTING, win32file.FILE_ATTRIBUTE_NORMAL | win32file.FILE_FLAG_OVERLAPPED, None)
print("XLL falso conectado a la instancia primaria")

# Estado sin conectar: WaitNamedPipe no conecta
try:
    win32pipe.WaitNamedPipe(FULL, 1); print("WaitNamedPipe: hay instancia libre")
except pywintypes.error as e:
    print("WaitNamedPipe ->", e.winerror, e.strerror)

import neven_http_server as s
print("_probe_pipe:", s._probe_pipe(FULL))
s._discovered_pipes.clear()
_orig = s._probe_pipe
s._probe_pipe = lambda p: False if p.endswith('neven_r') else _orig(p)  # aisla prod neven_r
# _discover_pipe: neven_r puede existir en prod; aislamos solo el patron
found = s._discover_pipe("r")
print("_discover_pipe('r') ->", found)
from pipe_client import PipeClient
c = PipeClient(FULL)
try:
    c.connect(); print("PipeClient.connect: OK")
    c.close()
except Exception as e:
    print("PipeClient.connect: FALLA", repr(e))


