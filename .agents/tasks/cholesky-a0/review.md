# Review cholesky-a0 (ffb23f7...b1b043b)

Verdict: APPROVED. No blockers.

## Requirements
- MT_Cholesky_R.json: matrix moved to nevenx_positions.a0 (SetDatosX), as AD_ACP.C. function_name_xll, file and id are unchanged. Description documents the call.
- causa.md shows that a0 alone is not enough. ControlR drops omitted arguments, so `=NevenX.R("Cholesky",A1:C4,,1)` reaches the dispatcher as a0=range, a1=1, and a1 overwrites the matrix. The dispatcher exception in R4XCL-0-NevenX.R (lines ~388-400) fixes this. Its guards: sidecar declares a0 and not a1, a2 is empty, and a1 is a non-NA numeric scalar. Calls that pass a2, or a1 as a data.frame, are unaffected. The only other R sidecars that match (AD_ACP, clustering, KMedias, ST_ECM, ST_VAR) take only data frames in a1, so I found no reachable regression.
- MR_ROC: its sidecar declares a0 and a1, so the exception cannot fire. A dispatcher test covers it.
- JM_Cholesky and PM_Cholesky: the dispatchers are consistent, so only the descriptions were updated. aliases.json already maps Cholesky and Choleski to MM_Cholesky, so it needs no change. The P2 ontology has the new exception.
- Tests (src/tests/test_mr_roc_cholesky.R): a0=data.frame with a2=1 checking L, the compressed form (a0, a1=1/2/4/0), a call with no TipoOutput, and a sidecar check. The failure reproduction uses a legacy a1 sidecar with a0=matrix and a1=1, which gives "SetDatosX es requerido". It also shows that a0 NULL with the matrix in a1 works. This deviates from the brief's literal test (a0 NULL, matrix in a1). The deviation is justified, because the real failure is a0=matrix, a1=1.
- Evidence recorded in the commit message: 0 failures with the fix and 7 failures with HEAD's dispatcher and sidecar. pytest 11 passed. YAML valid. NevenX.R is ASCII without BOM, with braces balanced 51/51. I did not re-run the suites.

## Deploy kit
- The sha256 values in manifest.json match the files in deploy\files and the worktree files. The current C:\NEVEN hashes match sha256_destino_actual.
- Deploy-NEVEN.ps1 does these things:
  - It refuses to run if Excel is open.
  - It checks origin and destination hashes, and checks that the .R file has no BOM and no non-ASCII bytes.
  - It makes a uniquely named backup and writes restore.json.
  - It copies the .R file with ReadAllText/WriteAllText as UTF-8 without BOM, and the JSON files with File.Copy.
  - It verifies hashes afterward.
- Rollback-NEVEN.ps1 restores from restore.json. Postcheck-NEVEN.ps1 compares hashes only and makes no API call.
- The kit was prepared and not run. CHAT.md was not touched, and nothing was pushed.
