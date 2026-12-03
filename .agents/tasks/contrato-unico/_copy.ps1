$wt='F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase0'
Set-Location $wt
$prod='C:\NEVEN\functions'
$map=@{'.py'='src\libreria\PYTHON';'.jl'='src\libreria\JULIA';'.r'='src\libreria\R'}
$out=@()
foreach($f in Get-ChildItem $prod -File | Sort-Object Name){
  $e=$f.Extension.ToLower(); if(-not $map.ContainsKey($e)){continue}
  $dir=$map[$e]
  if(Test-Path "$wt\$dir\$($f.Name)"){ continue }
  $dst="$wt\$dir\$($f.Name)"
  [System.IO.File]::Copy($f.FullName,$dst,$false)
  $a=(Get-FileHash $f.FullName -Algorithm SHA256).Hash.ToLower(); $b=(Get-FileHash $dst -Algorithm SHA256).Hash.ToLower()
  $bytes=[IO.File]::ReadAllBytes($dst)
  $bom=($bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191)
  $na=@($bytes | Where-Object { $_ -gt 127 }).Count
  $txt=[Text.Encoding]::UTF8.GetString($bytes)
  $bal=''
  if($e -eq '.r'){ $o=($txt.ToCharArray()|Where-Object{$_ -eq '{'}).Count; $c=($txt.ToCharArray()|Where-Object{$_ -eq '}'}).Count; $bal="llaves {=$o }=$c" }
  $out += "{0}|{1}|{2}|hash_ok={3}|bom={4}|nonascii={5}|{6}" -f $f.Name,$dir,$a,($a -eq $b),$bom,$na,$bal
}
$out
'--- diffs de ficheros ya versionados que difieren de produccion'
foreach($p in @(@('functions.jl','src\libreria\JULIA'),@('R4XCL-0-UT-InstalaPaqueterias.R','src\libreria\R'),@('R4XCL-AD-ACP.R','src\libreria\R'),@('R4XCL-FX-Aleatorios.R','src\libreria\R'),@('R4XCL-RG-Binaria.R','src\libreria\R'))){
  $x=Get-Content "$prod\$($p[0])"; $y=Get-Content "$wt\$($p[1])\$($p[0])"
  $d=Compare-Object $x $y
  "{0}: lineas prod={1} repo={2} diferentes={3}" -f $p[0],$x.Count,$y.Count,@($d).Count
}
