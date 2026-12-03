# Review controljulia-crash (c29b351...2b2ad4a)

Verdict: APPROVED. No blockers.

- Root cause: `ResolveFunction` called `jl_get_global` on a NULL module when `RJ2XCL` was missing. This happened on `install-application-pointer`, outside `JL_TRY`, and the process exited. The cause is documented with a repro: it died 0.14 s after the call, and a control run with the alias defined stayed alive. The fix addresses the cause, not a reconnect.
- Fix: `julia_resolve.h` `ResolveDottedName` returns `jl_nothing` for a NULL or non-module intermediate and for a NULL result. All five callers (lines 589, 634, 871, 1008, 1053) check `jl_is_nothing`, and `ReportJuliaException` was updated too. Simple names behave as before. The XLL (`rj2xcl.cc`), the sysimage and the function name are untouched.
- Test: 4 `JuliaResolveTests` use a fake Julia model that throws on a null module. The commit message records that 3 of 4 fail with the old logic and 4/4 pass with the fix. ctest 442/442 (>=438).
- Ontology INV-CJ-01/02 (sysimage and build): not touched.
- Python: no .py changes. The commit message records that no failures appeared outside the baseline except the expected `test_start_studio_4_4`. The full runner did not finish because of hangs that also occur on the base checkout. This is acceptable given there are no Python changes.
- Scope: the diff has 4 files (ControlJulia, tests). It does not touch CHAT.md or the paper.
- Main checkout `git status`: no changes under `src/`. Modified CHAT*.md files under `.kiro/contexto` and untracked `.agents` and `CHAT.md` files are not from this diff (the worktree diff does not include them).
- Note, not a blocker: deployment of ControlJulia.exe to C:\NEVEN is pending in the main session.
