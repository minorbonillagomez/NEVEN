# Review A-06 (/guard:cf)

Verdict: APPROVED. No blockers.

Evidence checked (read-only):
- Diff 7de83ed..74d5f08: `add_link_options(/DYNAMICBASE /NXCOMPAT /CETCOMPAT /guard:cf)`. Only addition; no flag removed, /MT untouched. A new PE-header test was added, and it is skipped if the XLL is missing. Existing flag-presence tests (INV-TEST-01) are unchanged.
- The commit message and informe.md agree: 0x0160 -> 0x4160, CET compatible (0x1) kept, 2111 identical exports, 11 identical dependents, 474/474 ctest. The informe states honestly that the baseline failures did not reproduce, that the binary was never run inside Excel, and that the old binary comes from an older source state.
- Deploy package: manifest sha256_source equals the SHA-256 of files\NEVEN64.xll (1b664de6...). I read DllCharacteristics 0x4160 from it. C:\NEVEN\NEVEN64.xll still has SHA-256 3419923f... and 0x0160, so it was not touched and matches sha256_dest_before.
- Deploy-NEVEN.ps1: requires -Aprobado, refuses when EXCEL.EXE runs, backs up to C:\NEVEN_backup_* with SHA256SUMS, uses [System.IO.File]::Copy (no Copy-Item), checks hash and GUARD_CF afterwards, and supports -DryRun and -Rollback.

Non-blocking residual risk (already in informe): loading with CFG inside Excel is untested. Test after deploying.
