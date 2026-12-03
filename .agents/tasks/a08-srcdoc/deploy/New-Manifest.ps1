$wt='F:\ANTIGRAVITY\2026\NEVEN\.worktrees\a08-srcdoc'; $main='F:\ANTIGRAVITY\2026\NEVEN'; $root='C:\NEVEN'
$stamp=Get-Date -Format 'yyyyMMdd-HHmm'
function Sha($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
function NormSha($p){ $b=[IO.File]::ReadAllBytes($p); $o=New-Object Collections.Generic.List[byte]; foreach($x in $b){ if($x -ne 13){$o.Add($x)} }; $sha=[Security.Cryptography.SHA256]::Create(); ([BitConverter]::ToString($sha.ComputeHash($o.ToArray()))).Replace('-','') }
function BlobSha($repo,$rev,$path){ $tmp=[IO.Path]::GetTempFileName(); $psi=New-Object Diagnostics.ProcessStartInfo 'git',"-C `"$repo`" show ${rev}:$path"; $psi.RedirectStandardOutput=$true;$psi.UseShellExecute=$false
  $p=[Diagnostics.Process]::Start($psi); $fs=[IO.File]::Create($tmp); $p.StandardOutput.BaseStream.CopyTo($fs); $fs.Close(); $p.WaitForExit(); $h=NormSha $tmp; $script:blobRaw=Sha $tmp; Remove-Item $tmp -Force; $h }
$tp='chart-gallery.js','datalab.js','html-sandbox.js','taskpane.html','taskpane.js'
$map=@(); foreach($n in $tp){ $map+=,@($wt,"src\TaskPane\$n","taskpane\$n",'HEAD') }
$map+=,@($main,'src\startup\neven_http_server.py','startup\neven_http_server.py','f23ef76')
$files=@()
foreach($m in $map){
 $s=Join-Path $m[0] $m[1]; $dst=Join-Path $root $m[2]
 $git=$m[1].Replace('\','/'); $bh=BlobSha $m[0] $m[3] $git
 $sh=Sha $s
 if((NormSha $s) -ne $bh){ throw "Origen no coincide con el commit $($m[3]): $s" }
 $bs=$null; $dn=$null; $drift=$null; if(Test-Path -LiteralPath $dst){$dn=NormSha $dst}; $baseBlob= if($m[3] -eq 'HEAD'){ BlobSha $m[0] 'f23ef76' $git } else { $null }; $dh= if(Test-Path -LiteralPath $dst){Sha $dst}else{$null}
 $files+=[ordered]@{source=$s;destination=$dst;sourceSha256=$sh;destSha256Current=$dh;sourceCommit=$m[3];destMatchesBaseContent=$(if($baseBlob){$dn -eq $baseBlob}else{$null})}
}
$stamp2=$stamp
$out=[ordered]@{a08Commit=(git -C $wt rev-parse --short HEAD);masterCommit=(git -C $main rev-parse --short f23ef76);generated=(Get-Date -Format 'yyyy-MM-dd HH:mm:ss');prodRoot=$root;backupDir="C:\NEVEN_backup_$stamp2";
 neverenConfigModified=$false;cleanPycache=@('C:\NEVEN\taskpane\__pycache__','C:\NEVEN\startup\__pycache__');files=$files}
[IO.File]::WriteAllText("$PSScriptRoot\manifest.json",($out|ConvertTo-Json -Depth 5),(New-Object Text.UTF8Encoding($false)))
$files|%{ "{0} | src {1} | dest {2} | destIgualBaseF23ef76 {3}" -f $_.destination.Substring(8),$_.sourceSha256,$(if($_.destSha256Current){$_.destSha256Current}else{'(nuevo, no existe)'}),$_.destMatchesBaseContent }
"backup: $($out.backupDir)  a08: $($out.a08Commit)  master: $($out.masterCommit)"

