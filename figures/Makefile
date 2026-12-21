# Every figure/number used by the paper is generated here from ledger data; never hand-typed.
all: perf.tex

perf.tex: ../data/perf.jsonl ../tools/fig_perf.py
	cd .. && python3 tools/fig_perf.py
