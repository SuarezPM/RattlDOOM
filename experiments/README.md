# Agents in a language they had never seen

Plan of analysis: [`PLAN.md`](PLAN.md). Results: [`results/summary.json`](results/summary.json). Every run, with all its messages: `results/runs.tar.xz`.

```bash
tar xJf results/runs.tar.xz -C /tmp && python3 analyse.py /tmp/runs /tmp/runs/mut    # the paper's tables and numbers from the runs
python3 oracle.py WORK && python3 naive.py WORK                                      # C's answers, and how visible each trap is
```

| File | What it does |
|---|---|
| `tasks/`, `tasks.py` | the C functions, verbatim from Chocolate Doom 3.1.1, their interface and inputs |
| `run.py` | one agent on one task: ask, compile, prove, send the messages back, compare with C |
| `batch.sh`, `scope_batch.sh`, `probe.py` | the grids of runs (E1 to E4 and E7, E6, E0) |
| `mutants.py`, `mutfun.py` | mutants of the game and of the agents' crates (E5) |
| `certify.py` | the full verdict of every accepted crate |
| `results/origins.json` | where the port's nine errors came from |

New runs need `claude` or `opencode` with an account, and a Rattle checkout as in the main README. `RL_EXP` names the work folder.
