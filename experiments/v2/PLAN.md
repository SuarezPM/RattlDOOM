# v2: plan of analysis

Committed before any result of X1 and X2. The rules are those of `LAWS.md` in this commit. The 300 mutants of the first study served
as development material (one of them, 186, was the target of rule 1), so none of them counts here.

**Question.** How many wrong versions of a proved game do twelve plain rules stop, at what price, and do they stop real errors?

## X1: the ladder
- **Mutants.** 300 of `crates/play` at this commit, by the operators of `experiments/mutants.py` (relation, sign, constant, logic, omission), 60 of each,
  seed 20261223. Lines of contracts and `prove!` aren't mutated. A mutant that is also in the old sample is skipped, by its text, and the next is taken.
- **Judge.** The state on the 76 recorded sessions, equal to C's before the mutation. A mutant that differs *alters the game*.
- **Prover.** One run each with all contracts. Refused by *safety* if a goal fails that isn't a clause of a rule; by *rule n* if a clause of rule n fails, a
  fact stated for it (`prove!`), or a precondition of it at a caller. A mutant may be refused by several. If only a proof written by hand breaks,
  with no goal printed, it counts as *shape*, apart: a harmless change could do the same.
- **Baseline.** The same mutant with every clause of a rule removed, for the mutants that the full version refuses.
- **Reported.** Of the mutants that alter the game: refused by safety, and by safety or rules, with Wilson 95 % intervals and an exact McNemar test. The same for
  mutants inside functions that carry a clause. Of those that don't alter it: refused (the price in false alarms). The ladder: mean share refused with k rules,
  over all orders of the rules.
- **Predicted.** Safety alone about 5 %. With rules about 12 % of the whole program, about 50 % inside the functions that carry a clause. These are guesses, written down so that they can be wrong.

## X2: agents write the rule
- **Task.** The plain sentence of a rule, the types and the signature of the function. The answer is the clause. No code, no other rule's text.
- **Models.** Claude Opus 5.6 and Sonnet 5.6 through Claude Code with every tool denied; DeepSeek V4.1 Flash and Muse Ember 1.1 through OpenCode, the same. Two repetitions.
- **Rules asked.** Those whose clause speaks of one function with values (3, 4, 6, 8, 9, 10, 11 and the key test of 1), so that a clause can be computed.
- **Judge.** The clause has to compile, to be proved for our code (or for a corrected proof with the same code, within 8 rounds), and to refuse the planted defects of `tools/laws/plants.py`.
  Accepted by the prover and refusing no defect: *empty*. A pilot of 8 runs may correct the request; its runs don't count.
- **Predicted.** At most one in ten accepted clauses is empty.

**Settled before any run of X2 (2026-12-23, 11:55).** Rules 1, 4 and 9 speak of the whole game in `crates/play`; here each is a function of a few values with the same
decision (`experiments/v2/x2.py`). Each has four wrong versions, and a reference contract that the right code meets and that refuses the four. The agent
sees the signature and what the arguments mean, not the code, so it can't mend a proof: only the default tactic is used. Pilot: rules 6 and 10, all four models.
A contract is *whole* if it refuses the four wrong versions, *partial* if some, *empty* if none.

## X3 and X4: real errors and upkeep, while the rest of the game is ported
- `data/v2/errors.jsonl`: each behavioural or safety error of new code when it is found, with what found it, and whether a rule was in force that should have. Described, not generalised.
- `data/v2/upkeep.jsonl`: each goal of a rule that new code reopens.

**Not claimed.** That mutants are like the errors that agents make; that twelve other rules would do the same; that the rules were chosen without knowing the code.
