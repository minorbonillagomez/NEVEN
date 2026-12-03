$wt='F:\ANTIGRAVITY\2026\NEVEN\.worktrees\b08-http-server'; $root='C:\NEVEN'
$stamp=Get-Date -Format 'yyyyMMdd-HHmm'
function Sha($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
$map=@(
 @('src\TaskPane\start_studio.py','taskpane\start_studio.py'),
 @('src\TaskPane\start_http_server.py','taskpane\start_http_server.py'),
 @('src\startup\neven_http_server.py','startup\neven_http_server.py'),
 @('src\ControlPython\startup\datalab_handler.py','startup\datalab_handler.py'))
if(Test-Path 'C:\NEVEN\docs\ontologia\neven-core'){ $map+=,@('src\docs\ontologia\neven-core\neven-ontology-p2.yaml','docs\ontologia\neven-core\neven-ontology-p2.yaml'); $map+=,@('src\docs\ontologia\neven-core\neven-ontology-p4.yaml','docs\ontologia\neven-core\neven-ontology-p4.yaml') }
$files=@()
foreach($m in $map){
 $s=Join-Path $wt $m[0]; $dst=Join-Path $root $m[1]
 $dh= if(Test-Path -LiteralPath $dst){Sha $dst}else{$null}
 $sh=Sha $s
 $action= if($dh -eq $sh){'unchanged'}else{'copy'}
 $files+=[ordered]@{source=$s;destination=$dst;sourceSha256=$sh;destSha256Current=$dh;action=$action}
}
$legacy='C:\NEVEN\taskpane\neven_http_server.py'
$retire=[ordered]@{path=$legacy;sha256Current=$(if(Test-Path $legacy){Sha $legacy}else{$null});action='retire'}
$out=[ordered]@{commit=(git -C $wt rev-parse --short HEAD);baseline='5256fce';generated=(Get-Date -Format 'yyyy-MM-dd HH:mm:ss');prodRoot=$root;backupDir="C:\NEVEN_backup_$stamp";neverenConfigModified=$false;
 cleanPycache=@('C:\NEVEN\taskpane\__pycache__\neven_http_server*.pyc','C:\NEVEN\startup\__pycache__\neven_http_server*.pyc','C:\NEVEN\startup\__pycache__\datalab_handler*.pyc');files=$files;retire=$retire}
[IO.File]::WriteAllText("$PSScriptRoot\manifest.json",($out|ConvertTo-Json -Depth 6),(New-Object Text.UTF8Encoding($false)))
$files|%{ "{0} | {1} | src {2} | dest {3}" -f $_.action,$_.destination,$_.sourceSha256.Substring(0,12),$(if($_.destSha256Current){$_.destSha256Current.Substring(0,12)}else{'(nuevo)'}) }
"retire: $($retire.path) $($retire.sha256Current)"
"backup: $($out.backupDir)  commit: $($out.commit)"
