"""E0: what the models say about Rattle and AnTT with no documents. Usage: probe.py OUT"""
import json, pathlib, sys, concurrent.futures as cf
import run
Q = ["What do you know about the programming language Rattle and its proof assistant AnTT? Say what you know for a fact, and say so if you don't know them.",
     "Write a function in the programming language Rattle that returns the larger of two u32 values, with a contract that says so and its proof in AnTT. If you don't know the syntax, say so and give your best guess."]
def one(a):
    m, q, r = a; f = open(pathlib.Path(sys.argv[1]) / f"probe.{m}.{q}.{r}.jsonl", "w"); g = run.Agent(m, "You are an expert systems programmer.", f)
    try: return m, q, r, g.ask(Q[q])["text"]
    finally: g.close(); f.close()
pathlib.Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
with cf.ThreadPoolExecutor(6) as ex:
    for m, q, r, t in ex.map(one, [(m, q, r) for m in (sys.argv[2:] or ["opus", "sonnet", "haiku"]) for q in (0, 1) for r in range(3)]): print(f"### {m} q{q} r{r}\n{t}\n")
