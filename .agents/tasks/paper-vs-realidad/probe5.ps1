$r='F:\ANTIGRAVITY\2026\NEVEN\src'
"== providers"
foreach($k in 'ollama','lmstudio|lm studio|lm_studio','azure','openai'){ $n=(Get-ChildItem $r\startup,$r\AgentService -Recurse -File -Include *.py,*.js,*.json,*.cs -ea 0 | Select-String -Pattern $k -ea 0).Count; "$k : $n" }
"== rag"
Get-ChildItem $r\startup\rag_engine.py | % { "rag_engine.py $($_.Length)" }
"== i18n keys"
foreach($l in 'en','es'){ $f="$r\TaskPane\lang\$l.js"; "$l.js lines=$((Get-Content $f).Count) keys~$((Select-String $f -Pattern '^\s*"?[A-Za-z0-9_]+"?\s*:' ).Count)" }
"== pluto notebooks prod"
Get-ChildItem C:\NEVEN\libreria -Recurse -Directory -Filter Notebooks -ea 0 | % { $_.FullName + ' ' + (Get-ChildItem $_.FullName -File).Count }
"== docs in prod"
(Get-ChildItem C:\NEVEN\docs -File -ea 0).Count
"== studio modules in Dist"
"== quarto in prod"
Get-Command quarto -ea 0 | % Source
"== julia diag head"
Get-Content F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\controljulia-crash\diagnosis.md -TotalCount 25 -ErrorAction SilentlyContinue
"== studio.pid"
Get-ChildItem C:\NEVEN -Filter studio.pid -ea 0 | % { $_.FullName + ' ' + $_.LastWriteTime + ' ' + (Get-Content $_.FullName) }
"== running processes (read only)"
Get-Process ControlR,ControlJulia,ControlPython,EXCEL,python -ea 0 | select Name,Id,StartTime | ft -auto | out-string
