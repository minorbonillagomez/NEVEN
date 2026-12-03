$r='F:\ANTIGRAVITY\2026\NEVEN\src'
function g($label,$pat,$paths,$n=4){
  "== $label"
  Get-ChildItem -Path $paths -Recurse -File -ea 0 | ?{ $_.Extension -in '.cc','.h','.cpp','.py','.ps1','.json','.xml' } | Select-String -Pattern $pat -ea 0 | select -first $n | % {
    $t=$_.Line.Trim(); if($t.Length -gt 140){$t=$t.Substring(0,140)}
    "$($_.Path.Replace('F:\ANTIGRAVITY\2026\NEVEN\','').Replace('src\',''))`:$($_.LineNumber): $t" }
}
$core=@("$r\Core","$r\Common")
g 'health monitor' 'HealthMonitor|health_monitor|StartHealth|monitor thread|every 5' $core 6
g 'CreateNamedPipe buffer' 'CreateNamedPipe' $core 4
g 'chunk cells' 'chunk|Chunk' $core 5
g 'xll register names' 'NEVEN\.q|NEVEN\.p"|"NEVEN\.p|NEVEN\.python|RJ_Exec_Generic|RJ_FunctionCall' @("$r\Core\src") 8
g 'ConfigService path validation' 'metacharacter|traversal|\.\.' @("$r\Common\ConfigService.h","$r\Common\ConfigService.cc","$r\Common\InputSanitizer.cc","$r\Common\Security") 6
g 'Julia sysimage use' 'neven_julia|sysimage' @("$r\ControlJulia","$r\Core\src") 6
g 'quarto' 'quarto' @("$r\Core\src\basic_functions.cc") 3
g 'pluto data' 'pluto\.data|pluto_data' @("$r\Core\src","$r\Common") 3
