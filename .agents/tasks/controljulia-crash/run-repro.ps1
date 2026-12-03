$o='F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\controljulia-crash'
$env:PYTHONPATH='F:\ANTIGRAVITY\2026\NEVEN\.worktrees\controljulia-crash\src\TaskPane'
$env:PYTHONIOENCODING='utf-8'
python -u "$o\repro_xll_sequence.py" @args 2>&1 | Out-File "$o\$($env:OUTNAME)" -Encoding utf8
