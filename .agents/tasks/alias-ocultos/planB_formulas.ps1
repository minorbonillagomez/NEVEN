# Solo lectura. Genera planB_formulas.tsv (formulas de los libros escaneados que usan un alias oculto) y alias_vs_nombres_depuracion.txt.
# Entrada: nombres-depuracion\deploy\scan_libros.tsv (ya generado, no se abren libros) y final\lf\registro_final.json. No toca libros ni C:\NEVEN.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$tasks = Split-Path $here -Parent
$utf8 = New-Object System.Text.UTF8Encoding($false)
$reg = [IO.File]::ReadAllText("$here\final\lf\registro_final.json", $utf8) | ConvertFrom-Json
$alias = @{}      # 'R.MR_Lineal' -> nombre nuevo sugerido (o '(sin destino: ...)')
foreach ($e in $reg.funciones) {
  if ($e.macro_type -eq 0) {
    $dest = if ($e.alias_de) { "$($e.motor).$($e.alias_de)" } else { '(sin alias_de; funcion propia oculta)' }
    $alias["$($e.motor).$($e.nombre)"] = $dest
  }
}
# 1. Formulas afectadas
$rows = Get-Content -LiteralPath "$tasks\nombres-depuracion\deploy\scan_libros.tsv" -Encoding UTF8 | Select-Object -Skip 2
$out = New-Object System.Collections.Generic.List[string]
$out.Add("libro`thoja`tcelda`tformula`tnombre_oculto`tnombre_nuevo_sugerido")
$n = 0
foreach ($r in $rows) {
  $c = $r -split "`t", 4
  if ($c.Count -lt 4) { continue }
  $seen = @{}
  foreach ($mt in [regex]::Matches($c[3], '_xll\.([RJP])\.([A-Za-z0-9_.]+?)(?:\.C)?\(')) { }
  foreach ($mt in [regex]::Matches($c[3], '_xll\.([RJP]\.[^(]+)\(')) {
    $nm = $mt.Groups[1].Value
    $key = $nm; if (-not $alias.ContainsKey($key) -and $nm -match '\.C$') { $key = $nm -replace '\.C$', '' }
    if ($alias.ContainsKey($nm)) { $key = $nm }
    if ($alias.ContainsKey($key) -and -not $seen.ContainsKey($key)) {
      $seen[$key] = 1; $n++
      $out.Add(($c[0], $c[1], $c[2], $c[3], $key, $alias[$key]) -join "`t")
    }
  }
}
[IO.File]::WriteAllLines("$here\planB_formulas.tsv", $out, $utf8)
"planB_formulas.tsv: $n filas"
# 2. Diferencia con nombres-depuracion\informe.md sec. 2 (tablas, estado viejo)
$prev = @{}; $motor = ''
foreach ($l in Get-Content -LiteralPath "$tasks\nombres-depuracion\informe.md" -Encoding UTF8) {
  if ($l -match '^### Motor ([RJP])') { $motor = $Matches[1]; continue }
  if ($l -match '^## ' -and $l -notmatch 'Motor') { if ($motor) { } }
  if ($motor -and $l -match '^\|[^|]*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*viejo\s*\|') { $prev["$motor.$($Matches[1])"] = $Matches[2] }
}
$now = $alias.Keys | Sort-Object
$lines = @()
$lines += "alias en el informe de nombres (estado viejo): $($prev.Count); alias ocultos hoy (macro 0): $($now.Count)"
$lines += 'Estan hoy y no en el informe de nombres:'
foreach ($k in $now) { if (-not $prev.ContainsKey($k)) { $lines += "  + $k -> $($alias[$k])" } }
$lines += 'Estaban en el informe de nombres y no estan hoy:'
foreach ($k in ($prev.Keys | Sort-Object)) { if (-not $alias.ContainsKey($k)) { $lines += "  - $k -> $($prev[$k])" } }
[IO.File]::WriteAllLines("$here\alias_vs_nombres_depuracion.txt", $lines, $utf8)
$lines
# 3. Totales por nombre para el informe
$tot = $out | Select-Object -Skip 1 | ForEach-Object { $c = $_ -split "`t"; [pscustomobject]@{ nombre = $c[4]; ex = ($c[0] -like 'C:\NEVEN\examples\*') } }
"--- totales por nombre (todas las copias | solo C:\NEVEN\examples)"
$tot | Group-Object nombre | Sort-Object Count -Descending | ForEach-Object { '{0,-28} {1,4} | {2,4}' -f $_.Name, $_.Count, @($_.Group | Where-Object ex).Count }
'total filas: {0}; en C:\NEVEN\examples: {1}' -f $tot.Count, @($tot | Where-Object ex).Count
