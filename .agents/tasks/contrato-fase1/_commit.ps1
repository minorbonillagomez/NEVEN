Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1'
$m = 'F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-fase1'
git reset -q
git add -- src/libreria src/Install/functions/*.json src/ControlPython/startup/functions_catalog.json src/tests/test_contrato_envoltorios.R
git commit -q -F "$m\_msg1.txt"
git rm -q --cached -- src/Install/functions/DS_Wooldridge_Benchmark.Studio.R src/Install/functions/RG_2SLS.Studio.R src/Install/functions/RG_Davidson_MacKinnon.Studio.R src/Install/functions/RG_FGLS.Studio.R src/Install/functions/RG_HECKIT.Studio.R src/Install/functions/RG_Newey_West.Studio.R src/Install/functions/RG_RESET.Studio.R src/Install/functions/ST_ECM.Studio.R src/Install/functions/ST_VAR.Studio.R src/Install/functions/TM_TextAnalysis.Studio.py
git add -- src/Install/Build-Setup.ps1
git commit -q -F "$m\_msg2.txt"
git add -A -- src/docs .kiro/steering src/Install/functions/COMO_AGREGAR_FUNCIONES.md
git commit -q -F "$m\_msg3.txt"
git status --short
git log --oneline -4
