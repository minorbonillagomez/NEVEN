# pdfs-referencias: informe

Rama `pdfs-referencias` (worktree NEVEN_wt\pdfs-referencias), base master 480da01. Commit de codigo: 40751d2.

## Cambios
- 21 PDFs copiados con [System.IO.File]::Copy a `src/libreria/DOCUMENTACION/R/` (5,158,331 bytes). Hashes SHA256 identicos a C:\NEVEN\libreria\DOCUMENTACION\R.
- `src/.gitignore`: `src/.gitignore` tenia `*.pdf`; se agrego `!libreria/DOCUMENTACION/R/*.pdf`. La regla `ontologia-fuentes/LIBROS*/**/*.pdf` de la raiz no aplica. `git check-ignore` no los ignora.
- `src/.gitattributes` (nuevo): `libreria/DOCUMENTACION/R/*.pdf binary`.
- `src/Install/Build-Setup.ps1`: Sync-Dir de `libreria\DOCUMENTACION\R` a Dist.
- `src/Install/Install-NEVEN.ps1`: copia los PDFs a `<InstallDir>\libreria\DOCUMENTACION\R` (los scripts de libreria van a functions/, los PDFs necesitan la ruta libreria/ que usa R.Referencias).
- `src/docs/CONTRATO_FUNCIONES.md`: una frase sobre el empaquetado.

## Verificacion
- Parser PowerShell: 0 errores en ambos .ps1 (BOM y CRLF conservados).
- `py -3.12 -m pytest tests/test_install_permissions.py`: 10 passed.
- INV-INS-01 (P4): sin credenciales ni cambios a neven-config. No se tocaron C:\NEVEN, CHAT.md ni .tex.
- No se ejecuto el instalador ni Build-Setup (solo parse).