# Review r-named-args (8f48b56...HEAD, commit d6d2d91)

Verdict: APPROVED. No blockers.

## Evidence
- Cambio 1: `neven-languages.json` (R entry) gets `"named_arguments": true`. Julia and Python have no flag, and `git diff --stat` shows no change under Core, Common, ControlJulia, ControlPython or startup.
- `RJ_FunctionCall` (basic_functions.cc:100-107) names argument i with `arguments_[i]` only when the flag is set. Those names come from `formals()` in `NEVEN$list.functions` (startup.r:51), in the same order, so (a) holds. `...` is sent as an empty name, and dotted names pass through unchanged (test `DotsDottedAndExtraArguments`).
- `RCallSEXP` now uses `rcall::PlanCallArguments`. It omits `kMissing` by name, so a hole takes the function default. Tests: `NamedArgsPlan.*` and `test_named_args_r.R`. The latter checks that `MR_Lineal(Y,X,,,Filtro,,,12)` equals the call with the defaults written out, and that the old compacted call fails.
- (b) `RJ_Call_Dispatch`, used by NevenX.R and NEVEN.R.Call, does not name arguments. Its behaviour is unchanged and the `.nevenx_dispatch` exceptions stay. R-side tests cover Cholesky (a1 scalar, a0 named), AUC with 2, and Cholesky with 0. `INV-NX-03` has a note saying NevenX naming is Fase 2. This meets "igual o mejor".
- Cambio 2: `RCall` returns `#NEVEN! R.<fn>: <msg>` from `R_curErrorBuf`. It strips the "Error in" prefix, collapses to one line and truncates at 300 characters. For NevenX the label is the procedure name. Tests: `RCallError.*` (7 cases). `R_curErrorBuf()` is called without a null check, but the existing `RExec` path does the same. No consumer compares the "parse error" text for R. The remaining hits are `language_service.cc` (0x10, unrelated), "R parse error" in RExec/ReadSourceFile (unchanged) and test files.
- Julia and Python formats are unchanged (Fase 2).
- Ontology: P1 has `argumentos_nombrados` and `errores_r`, and P2 has a note in INV-NX-03. The commit message records `yaml.safe_load` OK.

## Verification recorded
- Red/green: without the flag `NamedArgsConfig` fails, and without the header the test file does not compile. With the fix, 12/12 pass.
- ctest: 465/466 (>= 454). The one failure, `RLibraryTests.NoEvalParseInRLibraryFiles`, is documented as pre-existing, since it also fails on the main checkout's binary.
- Rscript testthat: 89 pass, 0 fail.
- Python suite: no new failures outside the baseline. The four `test_start_studio_4_4` failures are known and happen when the production server is running.

## Residual notes (not blockers)
- No smoke test against a live ControlR over the pipe, and none in Excel. This belongs to the deploy step.
- Tests ran on R 4.6.1, not 4.4.1.
