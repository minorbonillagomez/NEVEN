Set-Location 'F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1'
$names = 'Clustering|Correlacion|Cor|Histograma|Hist|BoxPlot|Box|Scatter|Dispersion|Correlaciones|CorrPlot|Barras|BarChart'
$pat = "[`"'](" + $names + ")[`"']"
$paths = 'src/TaskPane','src/startup','src/tests','src/Install','src/Core','src/Common','src/ControlR','src/ControlJulia','src/ControlPython','src/libreria/R','src/libreria/PYTHON','src/libreria/JULIA','src/NEVEN-SIM','src/AgentService','src/Ribbon','src/scripts','src/tools'
Write-Output "--- comillas con nombre de alias (codigo, sin json/xlsx)"
git grep -n -E $pat -- $paths ':!*.xlsx' ':!*.json' | ForEach-Object { if ($_.Length -gt 220) { $_.Substring(0,220) } else { $_ } }
Write-Output "--- json que contienen los nombres entre comillas"
git grep -n -E $pat -- src/Install src/TaskPane src/ontology src/startup '*.json' | ForEach-Object { if ($_.Length -gt 200) { $_.Substring(0,200) } else { $_ } } | Select-Object -First 40
Write-Output "--- consumidores de aliases"
git grep -n -E 'aliases\.json|\.neven_aliases|function_to_aliases|alias_to_function' -- src ':!src/docs/ontologia' ':!*.md' | ForEach-Object { if ($_.Length -gt 200) { $_.Substring(0,200) } else { $_ } } | Select-Object -First 30
Write-Output "--- documentacion: llamadas con alias a borrar"
git grep -n -i -E "(NevenX|NEVEN)\.R\(\s*[`"'](Clustering|Correlacion|Cor|Histograma|Hist|BoxPlot|Box|Scatter|Dispersion|Correlaciones|CorrPlot|Barras|BarChart)[`"']" -- . | ForEach-Object { if ($_.Length -gt 200) { $_.Substring(0,200) } else { $_ } } | Select-Object -First 30
