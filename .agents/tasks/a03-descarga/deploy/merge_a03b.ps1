$ErrorActionPreference = 'Continue'
$repo = 'F:\ANTIGRAVITY\2026\NEVEN'
Set-Location $repo
$files = @(git diff --name-only HEAD..a03-descarga | Where-Object { $_ -like '.agents/*' })
$bk = Join-Path $env:TEMP "a03-artefactos-$(Get-Date -Format 'HHmmss')"
foreach ($f in $files) {
  if ((git hash-object -- $f) -ne (git rev-parse "a03-descarga:$f")) { "ABORTA: $f ya no es identico"; return }
  $dest = Join-Path $bk $f; [IO.Directory]::CreateDirectory((Split-Path $dest)) | Out-Null
  Move-Item -LiteralPath $f -Destination $dest
}
"apartados $($files.Count) ficheros identicos en $bk"
# el resto de cambios locales no debe cruzarse con la rama
$branch = @(git diff --name-only HEAD..a03-descarga)
$cruce = @(git status --porcelain --untracked-files=all | ForEach-Object { $_.Substring(3).Trim('"') } | Where-Object { $branch -contains $_ })
if ($cruce.Count -gt 0) { "CONFLICTO restante: $($cruce -join ', ')"; return }
git fetch -q origin 2>&1 | Out-Null
if ((git rev-parse origin/master) -ne (git rev-parse HEAD)) { "ABORTA: master y origin difieren"; return }
git merge --ff-only a03-descarga 2>&1 | Select-Object -Last 1
"MASTER=$(git rev-parse --short HEAD)"
$back = 0; foreach ($f in $files) { if ((Test-Path -LiteralPath $f) -and ((git hash-object -- $f) -eq (git rev-parse "HEAD:$f"))) { $back++ } }
"artefactos de vuelta en su sitio e identicos: $back de $($files.Count)"
git push -q origin master 2>&1 | Out-Null
git fetch -q origin 2>&1 | Out-Null
"ORIGIN=$(git rev-parse --short origin/master) | POR_DELANTE=$(git rev-list --count origin/master..master)"
Set-Location 'C:\'
git -C $repo worktree remove .worktrees/a03-descarga --force 2>&1 | Out-Null
git -C $repo branch -D a03-descarga 2>&1 | Out-Null
git -C $repo worktree prune 2>&1 | Out-Null
"WORKTREES:"; git -C $repo worktree list
"RAMAS:"; git -C $repo branch
