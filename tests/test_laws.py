import pathlib, subprocess, sys
def test_laws_page_matches_the_sources():
    R = pathlib.Path(__file__).resolve().parents[1]
    p = subprocess.run([sys.executable, R / "tools/laws/laws.py", "check"], capture_output=True, text=True); assert p.returncode == 0, p.stderr
