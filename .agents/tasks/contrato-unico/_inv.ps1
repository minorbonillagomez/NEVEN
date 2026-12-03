$ErrorActionPreference='Continue'
$wt='F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase0'
Set-Location $wt
$prod='C:\NEVEN\functions'; $dist='F:\ANTIGRAVITY\2026\NEVEN\src\Install\Dist\functions'
$items=@()
$tracked = @(git ls-files src | Where-Object { $_ -notmatch 'EJEMPLOS' })
function Sha($p){ (Get-FileHash $p -Algorithm SHA256).Hash.ToLower() }
function Norm($p){ $b=[IO.File]::ReadAllBytes($p); $s=[Text.Encoding]::UTF8.GetString($b); if($s.Length -gt 0 -and $s[0] -eq [char]0xFEFF){$s=$s.Substring(1)}; $s.Replace("`r`n","`n") }
foreach($f in Get-ChildItem $prod -File | Where-Object { $_.Name -ne '.Rhistory' } | Sort-Object Name){
  $n=$f.Name; $ph=Sha $f.FullName
  $dh=$null; if(Test-Path "$dist\$n"){$dh=Sha "$dist\$n"}
  $rp=@($tracked | Where-Object { (Split-Path $_ -Leaf) -eq $n -and $_ -match '^src/(libreria|Install/functions|functions|NEVEN-SIM/libreria|docs)/' })
  $repo=@(); foreach($r in $rp){ $h=Sha "$wt\$r"; $same=($h -eq $ph); $eolOnly=$false; if(-not $same){ $eolOnly=((Norm "$wt\$r") -eq (Norm $f.FullName)) }; $repo += [pscustomobject]@{path=$r;sha256=$h;identical=$same;differs_only_eol_bom=$eolOnly} }
  $ext=$f.Extension.ToLower()
  $bytes=[IO.File]::ReadAllBytes($f.FullName)
  $bom = ($bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191)
  $nonascii = @($bytes | Where-Object { $_ -gt 127 }).Count
  $items += [pscustomobject]@{name=$n;ext=$ext;size=$f.Length;prod_sha256=$ph;dist_sha256=$dh;dist_status=$(if($null -eq $dh){'ausente'}elseif($dh -eq $ph){'igual'}else{'DIFIERE'});repo=$repo;bom=$bom;nonascii_bytes=$nonascii}
}
$items | ConvertTo-Json -Depth 5 | Set-Content "$env:TEMP\inv.json" -Encoding UTF8
"items: $($items.Count)"
$items | Where-Object { $_.repo.Count -gt 0 -and -not ($_.repo | Where-Object identical) } | ForEach-Object { "{0} eolOnly={1} -> {2}" -f $_.name, ($_.repo | ForEach-Object differs_only_eol_bom) , (($_.repo|ForEach-Object path) -join ';') }
