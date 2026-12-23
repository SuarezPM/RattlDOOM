"""paper/runs.jsonl: the record of every run that a tracked file names, without the environment and the paths of the machine. Needs the lab's ledger."""
import json, pathlib, re, subprocess
RL = pathlib.Path(__file__).resolve().parents[1]; ws = RL.parent; root, home, out = str(ws.parent), str(pathlib.Path.home()), RL / "paper/runs.jsonl"
named = set(re.findall(r"01MA[0-9A-Z]{22}", subprocess.run(["git", "grep", "-ohE", "01MA[0-9A-Z]{22}", "--", ".", ":!paper/runs.jsonl"], cwd=RL, capture_output=True, text=True, check=True).stdout))
R = {r["run_id"]: r for f in (ws / "lab/ledger").glob("*.jsonl") for r in map(json.loads, f.open())}
t = "".join(json.dumps({k: v for k, v in R[i].items() if k != "env"}, ensure_ascii=False) + "\n" for i in sorted(named & set(R)))
out.write_text(t.replace(root + "/", "").replace(root, ".").replace(home, "~")); print(len(named & set(R)), "records; named and not in the ledger:", sorted(named - set(R)))
