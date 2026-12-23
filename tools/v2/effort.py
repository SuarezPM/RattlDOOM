"""Tokens and minutes of the agent's own work between two times, from its session transcript (kept locally). Usage: effort.py TRANSCRIPT.jsonl FROM TO  (local ISO times)"""
import datetime, json, sys
a, b = (datetime.datetime.fromisoformat(x).astimezone() for x in sys.argv[2:4]); seen = {}
for l in open(sys.argv[1]):
    try: d = json.loads(l)
    except ValueError: continue
    t = d.get("timestamp"); m = d.get("message") or {}
    if not t or d.get("type") != "assistant" or "usage" not in m: continue
    t = datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))
    if a <= t <= b: seen[m.get("id")] = m["usage"]
u = list(seen.values()); g = lambda k: sum(x.get(k) or 0 for x in u)
print(json.dumps(dict(minutes=round((b - a).total_seconds() / 60), requests=len(u), output=g("output_tokens"), new_input=g("input_tokens") + g("cache_creation_input_tokens"), cached_input=g("cache_read_input_tokens"))))
