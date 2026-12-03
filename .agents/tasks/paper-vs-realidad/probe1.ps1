$r='F:\ANTIGRAVITY\2026\NEVEN\src'
function g($label,$pat,$paths,$n=4){
  "== $label"
  Get-ChildItem -Path $paths -Recurse -File -ea 0 | Select-String -Pattern $pat -ea 0 | select -first $n | % {
    $t=$_.Line.Trim(); if($t.Length -gt 130){$t=$t.Substring(0,130)}
    "$($_.Path.Replace('F:\ANTIGRAVITY\2026\NEVEN\',''))`:$($_.LineNumber): $t" }
}
$core=@("$r\Core\src","$r\Common")
g 'pipe name' 'RJ2XCL2-PIPE' $core 3
g 'health 5s' 'GetExitCodeProcess' $core 4
g 'pipe buffer' '65536|64 \* 1024' $core 4
g 'chunk 100000' '100000' $core 4
g 'python resilience' 'PyErr_Clear|__try|__except' @("$r\ControlPython") 6
g 'xll names' 'NEVEN\.(v|q|r|j|p|pluto)' @("$r\Core\src") 12
g 'zombie' 'taskkill|ZombieProcess|Zombie' $core 6
g 'config traversal' '\.\.' @("$r\Common\Config","$r\Core\src\config_service.cc") 4
g 'viewer max' 'maxViewers|max_viewers|kMaxViewers' $core 4
g 'STA' 'COINIT_APARTMENTTHREADED|STA' @("$r\Common") 3
g 'SetWindowPos snap' 'SetWindowPos' $core 3
g 'MessageValidator' 'MessageValidator' $core 3
g 'SafePipeHandle' 'SafePipeHandle' $core 2
g 'InputSanitizer' 'InputSanitizer' $core 2
