"""Minimal DEHACKED reader for the subset Freedoom 0.13 uses (RL-D: the port must apply the IWAD's DEHACKED lump).

Frame blocks: "Duration" → tics, "Sprite subnumber" → frame, "Sprite number" → sprite, "Next frame" → nextstate,
"Unknown 1/2" → misc1/misc2. [STRINGS] (BEX) entries are returned as a dict. Other sections are ignored.
"""
import re

FRAME_FIELDS = {"Sprite number": 0, "Sprite subnumber": 1, "Duration": 2, "Next frame": 3, "Unknown 1": 4, "Unknown 2": 5}


def parse(text: str) -> tuple[dict[int, dict[int, int]], dict[str, str]]:
    frames, strings, cur, section = {}, {}, None, None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        m = re.match(r"^Frame (\d+)\s*$", line)
        if m:
            cur, section = frames.setdefault(int(m.group(1)), {}), "frame"
            continue
        if re.match(r"^\[STRINGS\]", line):
            section, cur = "strings", None
            continue
        if re.match(r"^(Thing|Weapon|Pointer|Sound|Ammo|Sprite)\s+\d+(\s|$)|^Text\s+\d+\s+\d+|^(Misc|Cheat)\s*$|^Patch File|^Doom version|^\[", line):
            section, cur = None, None
            continue
        if section == "frame" and "=" in line:
            k, v = (x.strip() for x in line.split("=", 1))
            if k in FRAME_FIELDS:
                cur[FRAME_FIELDS[k]] = int(v)
        elif section == "strings" and "=" in line:
            k, v = (x.strip() for x in line.split("=", 1))
            strings[k] = v
    return frames, strings


def apply(states: list[list[int]], frames: dict[int, dict[int, int]]) -> list[list[int]]:
    out = [list(s) for s in states]
    for n, fields in frames.items():
        for idx, v in fields.items():
            out[n][idx] = v
    return out
