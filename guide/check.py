#!/usr/bin/env python3
"""Builds every version of the function that docs/from-c-to-rattle.md shows, and compares each verdict with the guide's.

    guide/check.py          # all versions, then the table against C
    guide/check.py 5        # only the versions whose name starts so; prints all that Rattle said

Each version is guide/door with a few lines changed, in guide/steps/ (not in git). It needs what README.md's "Build and check" needs, and cc.
"""
import pathlib
import re
import shutil
import subprocess
import sys

GUIDE = pathlib.Path(__file__).resolve().parent
ROOT = GUIDE.parent
CODE = (GUIDE / "door/src/lib.rt").read_text()
BOUNDS = "    if line >= game.lines.len() {\n        return false;\n    }\n"
RED = "game.cards[2] || game.cards[5]"
RULE = """    ensures red {
        (l : types.Line) → get_elem? game.old.lines line ≡ Some l → (l.special ≡ 134) ⊎ (l.special ≡ 135)
          → get_elem? game.old.cards 2 ≡ Some false → get_elem? game.old.cards 5 ≡ Some false → game.new ≡ game.old
    }
"""
NO_PROOF = ("from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
            "pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic\n")


def edit(code, *changes):
    for old, new in changes:
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    return code


FULL = "".join(re.findall(r"    ensures .*\n", CODE))
SAFE, RULED = edit(CODE, (FULL, "")), edit(CODE, (FULL, RULE))
WRONG_KEY = (RED, "game.cards[1] || game.cards[4]")
SHUT = ("    if ok {\n        game.doors.push(l.sector);\n    }\n    ok\n", "    let _ = ok;\n    false\n")
SMALL = '#![targets("x86_64-linux")]\n\n#[total]\npub fn f(%s) -> %s\n{\n    %s\n}\n'

SAME_MISTAKE = "10-same-mistake-twice"

# Name: the code, whether Rattle has to accept it, and whether it keeps the hand proof of the full contract.
VERSIONS = {
    "1-as-in-c": (edit(SAFE, (BOUNDS, "")), False, False),
    "2-safe": (SAFE, True, False),
    "3-safe-wrong-key": (edit(SAFE, WRONG_KEY), True, False),
    "4-rule": (RULED, True, False),
    "5-rule-wrong-key": (edit(RULED, WRONG_KEY), False, False),
    "6-rule-never-opens": (edit(RULED, SHUT), True, False),
    "7-full": (CODE, True, True),
    "8-full-wrong-key": (edit(CODE, WRONG_KEY), False, True),
    "9-full-never-opens": (edit(CODE, SHUT), False, True),
    SAME_MISTAKE: (edit(CODE, WRONG_KEY), True, True),
    "a-add": (SMALL % ("a: i32, b: i32", "i32", "a + b"), False, False),
    "a-add-wrapping": (SMALL % ("a: i32, b: i32", "i32", "a.wrapping_add(b)"), True, False),
    "b-divide": (SMALL % ("a: i32, b: i32", "i32", "a / b"), False, False),
    "b-divide-guarded": (SMALL % ("a: i32, b: i32", "i32", "if b == 0 { 0 } else { a.wrapping_div(b) }"), True, False),
    "c-narrow": (SMALL % ("a: i64", "i32", "a as i32"), False, False),
    "c-narrow-fixed": (SMALL % ("a: i64", "i32", "let low = a.rem_euclid(4294967296);\n    if low >= 2147483648 { (low - 4294967296) as i32 } else { low as i32 }"), True, False),
    "d-shift": (SMALL % ("a: u32, n: u32", "u32", "a << n"), False, False),
    "d-shift-masked": (SMALL % ("a: u32, n: u32", "u32", "a << (n & 31)"), True, False),
    "e-abs": (SMALL % ("a: i32", "i32", "a.abs()"), False, False),
    "e-abs-wrapping": (SMALL % ("a: i32", "i32", "a.wrapping_abs()"), True, False),
}


def write(name, code, proved_by_hand):
    folder = GUIDE / "steps" / name
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(GUIDE / "door", folder)
    (folder / "src/lib.rt").write_text(code)
    if not proved_by_hand:
        (folder / "proofs/Lib.antt").write_text(NO_PROOF)
    if "Game" not in code:
        shutil.rmtree(folder / "specs")
    if name == SAME_MISTAKE:
        specs = folder / "specs/Lib.antt"
        specs.write_text(edit(specs.read_text(), ("(holds 2 cards)", "(holds 1 cards)")))


def bazel(*targets):
    """What a build of all targets says, and those that failed. A refusal has to be Rattle's own: a goal that it leaves open."""
    done = subprocess.run(["bazel", "build", "-k", "--show_result=1000", *targets], cwd=ROOT, capture_output=True, text=True)
    failed = set(re.findall(r"^Target (\S+) failed to build", done.stderr, re.M))
    built = set(re.findall(r"^Target (\S+) up-to-date", done.stderr, re.M))
    if failed | built != set(targets):
        sys.exit(done.stderr)
    said = {}
    for part in re.split(r"^(?=ERROR: )", done.stderr, flags=re.M):
        at = re.search(r"(//\S+:door)[ .]", part.split("\n")[0])
        if at:
            said[at[1]] = said.get(at[1], "") + part
    return failed, said


def verdicts(chosen, loud):
    label = "//guide/steps/%s:door"
    failed, said = bazel(*(label % name for name in chosen))
    right = True
    for name, (_, accepted, _) in chosen.items():
        text = said.get(label % name, "")
        goals = list(dict.fromkeys(re.findall(r"^ +goal ([^,\n]+), line \d+ : (.*)$", text, re.M)))
        refused = label % name in failed
        if refused and not goals:
            sys.exit(text or "no reason for " + name)
        as_said = refused != accepted
        right = right and as_said
        print("%-20s %-8s %s" % (name, "refused" if refused else "accepted", "" if as_said else "NOT WHAT THE GUIDE SAYS"))
        if loud:
            print(text)
        for goal in goals:
            print("    %s : %s" % goal)
    return right


def tables():
    """The answers of C against those of the right version, and of the one whose specification has the same mistake as the code."""
    folder = GUIDE / "steps/table"
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(GUIDE / "table", folder)
    build = folder / "BUILD.bazel"
    build.write_text(edit(build.read_text(), ("//guide/door", "//guide/steps/%s:door" % SAME_MISTAKE)))
    failed, _ = bazel("//guide/table:table", "//guide/steps/table:table")
    if failed:
        sys.exit("not built: %s" % failed)
    program = GUIDE / "steps/table_c"
    subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-o", program, GUIDE / "c/table.c"], check=True)
    c, right, wrong = (subprocess.run([path], capture_output=True, check=True).stdout for path in
                       (program, ROOT / "bazel-bin/guide/table/table", ROOT / "bazel-bin/guide/steps/table/table"))
    assert len(c) == len(right) == len(wrong) == 256 * 65
    differ = [sum(a != b for a, b in zip(c, ours)) for ours in (right, wrong)]
    print("of %d answers of C, the full version differs in %d, and the one with the same mistake twice in %d" % (256 * 64, *differ))
    return differ == [0, 48]


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    chosen = {name: version for name, version in VERSIONS.items() if name.startswith(only)}
    if not chosen:
        sys.exit("no such version")
    for name, (code, _, by_hand) in chosen.items():
        write(name, code, by_hand)
    right = verdicts(chosen, bool(only))
    return 0 if right and (only or tables()) else 1


if __name__ == "__main__":
    sys.exit(main())
