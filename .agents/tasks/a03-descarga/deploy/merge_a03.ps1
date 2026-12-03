$ErrorActionPreference = 'Continue'
$repo = 'F:\ANTIGRAVITY\2026\NEVEN'
$wt = "$repo\.worktrees\a03-descarga"
"--- rama ---"
"HEAD=$(git -C $wt rev-parse --short HEAD) | sin commitear=$((git -C $wt status --porcelain | Where-Object { $_ -notmatch 'build' } | Measure-Object -Line).Lines)"
git -C $wt log --oneline 12aa43d..HEAD | Select-Object -First 3
"--- verificacion propia: tests de audiolibros (prod01 + a03) ---"
Set-Location "$wt\src"
python -m pytest tests/test_audiobook_server_prod01.py tests/test_audiobook_download_a03.py -q -p no:cacheprovider --tb=line *> "$env:TEMP\a03tests.log"
"PYTEST_EXIT=$LASTEXITCODE"
Get-Content "$env:TEMP\a03tests.log" | Select-Object -Last 2

if ($LASTEXITCODE -ne 0) { "NO SE MERGEA"; return }
"--- merge ---"
Set-Location $repo
if ((git rev-parse --abbrev-ref HEAD) -ne 'master') { "ABORTA: no estoy en master"; return }
git fetch -q origin 2>&1 | Out-Null
if ((git rev-parse origin/master) -ne (git rev-parse HEAD)) { "ABORTA: master y origin difieren"; return }
if ((git merge-base HEAD a03-descarga) -ne (git rev-parse HEAD)) { "ABORTA: la rama no cuelga de master"; return }
$branch = @(git diff --name-only HEAD..a03-descarga)
$local  = @(git status --porcelain | ForEach-Object { $_.Substring(3).Trim('"').TrimEnd('/') })
$cruce  = @($local | Where-Object { $p = $_; $branch | Where-Object { $_ -eq $p -or $_.StartsWith("$p/") } })
if ($cruce.Count -gt 0) { "CONFLICTO: $($cruce -join ', ')"; return }
"FICHEROS_RAMA=$($branch.Count) | CRUCE=ninguno"
git merge --ff-only a03-descarga 2>&1 | Select-Object -Last 1
git push -q origin master 2>&1 | Out-Null
git fetch -q origin 2>&1 | Out-Null
"MASTER=$(git rev-parse --short HEAD) | ORIGIN=$(git rev-parse --short origin/master) | POR_DELANTE=$(git rev-list --count origin/master..master)"
Set-Location 'C:\'
git -C $repo worktree remove .worktrees/a03-descarga --force 2>&1 | Out-Null
git -C $repo branch -D a03-descarga 2>&1 | Out-Null
git -C $repo worktree prune 2>&1 | Out-Null
"WORKTREES:"; git -C $repo worktree list
"RAMAS:"; git -C $repo branch
