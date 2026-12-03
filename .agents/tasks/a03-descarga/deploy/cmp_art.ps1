Set-Location 'F:\ANTIGRAVITY\2026\NEVEN'
$same = 0; $diff = @()
foreach ($f in (git diff --name-only HEAD..a03-descarga | Where-Object { $_ -like '.agents/*' })) {
  $b = git rev-parse "a03-descarga:$f"
  $l = git hash-object -- $f
  if ($b -eq $l) { $same++ } else { $diff += $f }
}
"identicos: $same | distintos: $($diff.Count)"
$diff | ForEach-Object { "  DISTINTO: $_" }
