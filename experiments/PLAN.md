# Experiments: plan of analysis

Written and committed on 2026-12-22, after a pilot (one repetition of 6 tasks, kept in the lab as `pilot0`, not used in the results) and before
the main runs. The pilot showed that single functions are nearly always ported correctly, so E1 to E3 may meet a ceiling; that is why the condition
with all sixteen functions in one request was added. It also showed a defect in our request for specifications (it didn't give the order of the
arguments), which was corrected before any run that counts.

**Question.** Rattle was published on 2026-12-17, after the training cutoff that the models' documentation gives. What does an agent get right and wrong
in it, and what does the proof add?

**Tasks.** Sixteen functions of Chocolate Doom 3.1.1, verbatim (`tasks/`). In eight of them ("trap") the C computes something other than what it
seems to mean; `naive.py` counts the test inputs that show it. Judge: 4000 inputs per function against the C compiled with gcc -O2 -fwrapv.

**Agents.** Claude Opus 5.6, Sonnet 5.6 and Haiku 5.5 with no tools, memory or settings. A program compiles and proves each answer and returns the
messages, for at most 8 rounds. The agent never learns the judge's result.

| Id | Compares | Measures |
|---|---|---|
| E0 | what each model says about Rattle and AnTT with no documents | knowledge before the task |
| E1 | `rust` with `rattle` (manual in the prompt), one function and all sixteen | accepted; rounds; tokens; accepted but different from C |
| E2 | `rattle` with `blind` (no manual) | the same |
| E3 | rounds of one run, before and after the proof is closed | changes of the judge's result between rounds: repaired, broken |
| E4 | `contract` (code, full contract and proof) with `spec` (specification alone) | specifications that differ from C on 40 to 60 inputs, computed by AnTT's kernel |
| E5 | 300 mutants of the proved `crates/play` | refused by the prover; seen by demos, random play, pilot |
| E5b | (added before its runs) mutants of the crates that agents wrote for the same function with safety alone and with a full contract | refused by the prover, among those that differ from C |
| E6 | (added on 2026-12-22 at 18:35, after one repetition of E1 to E3 had shown almost no errors, and before any run of E6) a first version for one recorded game, then the whole game with three more functions; `plain` says only that, `review` also asks to complete what was left out | stale simplifications: a function of the first version that still differs from C at the end, in an accepted crate |
| E7 | (added on 2026-12-22 at 22:10, before its runs, at the author's suggestion) E0, E1, E2 and E4 with models of two other makers, DeepSeek V4.1 Flash and Muse Ember 1.1, through OpenCode with every tool denied | whether the results hold outside the company that made both Rattle and the first three models |

Repetitions: 2 for one function, 3 for all sixteen, 2 for E6 (two languages, two variants) with 2 more if the usage allows, and for E7 what the usage allows, at least 1. `contract` and `spec` leave out the three tasks whose result is a slice.

**Analysis.** Proportions with Wilson 95 % intervals; differences between conditions by a paired comparison over task, model and repetition
(exact McNemar test). Runs that end for a reason outside the agent (a failed API call) are repeated and counted. Everything else counts, also
runs that are never accepted. If a proportion is at its floor or ceiling, we say that the experiment can't separate the conditions.

**Not claimed.** That the models have never seen Rattle: Anthropic makes both, and we can't inspect the training data.
