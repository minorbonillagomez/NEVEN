param([string]$Pipe='neven_julia_test',[int]$Watch=40,[switch]$Callback,[string]$Out)
# Lanza C:\NEVEN\ControlJulia.exe (solo lectura) con pipe de prueba y un cliente minimo.
$psi=New-Object Diagnostics.ProcessStartInfo
$psi.FileName='C:\NEVEN\ControlJulia.exe'; $psi.Arguments="-p $Pipe"
$psi.UseShellExecute=$false; $psi.RedirectStandardError=$true; $psi.RedirectStandardOutput=$true
$psi.WorkingDirectory='C:\NEVEN'
$psi.EnvironmentVariables['RJ2XCL_HOME']='C:\NEVEN\'
$jb='C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin'
$psi.EnvironmentVariables['PATH']="$jb;"+$psi.EnvironmentVariables['PATH']
$sw=[Diagnostics.Stopwatch]::StartNew()
$p=[Diagnostics.Process]::Start($psi)
"start pid=$($p.Id)"
$errT=$p.StandardError.ReadToEndAsync(); $outT=$p.StandardOutput.ReadToEndAsync()
# cliente principal
$c=New-Object IO.Pipes.NamedPipeClientStream('.',$Pipe,[IO.Pipes.PipeDirection]::InOut,[IO.Pipes.PipeOptions]::Asynchronous)
try{ $c.Connect(5000); "t=$($sw.Elapsed.TotalSeconds) main pipe connected" }catch{ "main connect failed: $_" }
if($Callback){ $cb=New-Object IO.Pipes.NamedPipeClientStream('.',"$Pipe-CB",[IO.Pipes.PipeDirection]::InOut,[IO.Pipes.PipeOptions]::Asynchronous)
 try{ $cb.Connect(5000); "t=$($sw.Elapsed.TotalSeconds) callback pipe connected" }catch{ "cb connect failed: $_" } }
$done=$p.WaitForExit($Watch*1000)
if($done){ "EXITED t=$($sw.Elapsed.TotalSeconds) code=$($p.ExitCode) (0x$('{0:X}' -f $p.ExitCode))" } else { "ALIVE after ${Watch}s; killing"; $p.Kill() }
"stderr: $($errT.Result)"; "stdout: $($outT.Result)"
"--- controlcontroljulia.log"; Get-Content "$env:TEMP\controlcontroljulia.log"

