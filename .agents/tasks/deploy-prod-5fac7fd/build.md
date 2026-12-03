# Build (5fac7fd)

Configuracion (sin -DSKIP_LANGUAGE_TARGETS; se ejecuto $w\build-deploy.ps1):
`cmake -S f:\ANTIGRAVITY\2026\NEVEN\.worktrees\deploy-5fac7fd\src -B f:\ANTIGRAVITY\2026\NEVEN\.worktrees\deploy-5fac7fd\build-deploy -A x64`
Resultado: exit 0 (R, Julia y Python SDK presentes; ControlPython usa Python313).

Compilacion: `cmake --build f:\ANTIGRAVITY\2026\NEVEN\.worktrees\deploy-5fac7fd\build-deploy --config Release --target NEVEN_Core NEVENRibbon --parallel` -> exit 0.
Solo se construyeron NEVEN_Core y NEVENRibbon (no ControlR/Julia/Python, no NEVEN-SIM, no NEVEN_XLL).

Nota: el target Addin (NEVEN_XLL) solo copia NEVEN_Core -> NEVEN64.xll; NEVEN_XLL tambien depende de ControlR/ControlJulia/ControlPython, que decisions.md manda no recompilar. Se produjo NEVEN64.xll copiando byte a byte NEVEN64.dll (salida de NEVEN_Core), lo mismo que hace Addin.

| Binario | Ruta | SHA256 |
|---|---|---|
| NEVEN64.xll | f:\ANTIGRAVITY\2026\NEVEN\.worktrees\deploy-5fac7fd\build-deploy\Core\Release\NEVEN64.xll | 7F85254399CD8C72BB5D7396391370E0B2712A6CC309497B6FF6101BA08028BF |
| (NEVEN64.dll, identico) | f:\ANTIGRAVITY\2026\NEVEN\.worktrees\deploy-5fac7fd\build-deploy\Core\Release\NEVEN64.dll | 7F85254399CD8C72BB5D7396391370E0B2712A6CC309497B6FF6101BA08028BF |
| NEVENRibbon.dll | f:\ANTIGRAVITY\2026\NEVEN\.worktrees\deploy-5fac7fd\build-deploy\Ribbon\Release\NEVENRibbon.dll | BB75C9CA53324DDEA6CE2AD8F716F019C062D1AC7B9FE686CA6067F6146C682B |

Fallos: ninguno. Decisiones abiertas por SDK: ninguna.

