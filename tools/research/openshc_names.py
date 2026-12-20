"""Name list: every placeholder name the lexicon uses (Ghidra export) -> the name OpenSHC gives the same thing.

Placeholders are Ghidra names such as field65_0x7634, someCount04, ...Unk, unknown1. Struct fields are matched by
structure name and byte offset (Ghidra types.json vs the '// 0x... length' comments in OpenSHC's .hpp files),
functions by address ('// FUNCTION: STRONGHOLDCRUSADER 0x...'), enum values by numeric value.

usage: py -3 tools/research/openshc_names.py <OpenSHC checkout>      (needs SELFAWARE_GHIDRA_EXPORT)
writes data/research/openshc_names.json
"""
import collections
import glob
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLACEHOLDER = re.compile(r"\b(field\d+_0x[0-9a-f]+|field\d+|some[A-Z]\w*|unknown\w*|\w+Unk|\w*_OR_\w*|DAT_Some\w*|unk[A-Z]\w*)\b")
VAGUE = re.compile(r"^(field_?0x|field\d|padding|unk|Unk|some|Some|unknown|undefined)|Unk$|Unk\d*$|UNNAMED")


def ghidra_structs(export):
    """struct name -> {field name: (offset, length)}; also field name -> [(struct, offset)]."""
    fields = collections.defaultdict(list)
    for t in json.load(io.open(os.path.join(export, "types.json"), encoding="utf-8")):
        d = t.get("definition", "")
        if not d.startswith("pack") and "Structure " not in d[:80]:
            continue
        name = t["path"].rsplit("/", 1)[-1]
        for m in re.finditer(r"^\s+(\d+)\s+.+?\s+(\d+)\s+(\S+)\s+\"", d, re.M):
            fields[m.group(3)].append((name, int(m.group(1))))
    return fields


def openshc_structs(openshc):
    """struct name -> {offset: (field name, file, comment on the line before)}."""
    out = collections.defaultdict(dict)
    for f in glob.glob(os.path.join(openshc, "src", "**", "*.hpp"), recursive=True):
        lines = io.open(f, encoding="utf-8", errors="replace").read().splitlines()
        current = None
        for i, line in enumerate(lines):
            m = re.match(r"\s*(?:typedef\s+)?(?:struct|class|union)\s+(\w+)\s*(?::[^{]*)?\{?\s*$", line)
            if m:
                current = m.group(1)
            m = re.search(r"([A-Za-z_]\w*)\s*(?:\[[^\]]*\])*\s*;\s*//\s*0x([0-9A-Fa-f]+)\s+length", line)
            if m and current:
                note = lines[i - 1].strip() if i and lines[i - 1].strip().startswith("//") else ""
                out[current][int(m.group(2), 16)] = (m.group(1), os.path.relpath(f, openshc).replace("\\", "/"), note)
    return out


def openshc_functions(openshc):
    out = {}
    for f in glob.glob(os.path.join(openshc, "src", "**", "*.cpp"), recursive=True):
        text = io.open(f, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"//\s*FUNCTION:\s*STRONGHOLDCRUSADER\s+0x([0-9A-Fa-f]{8})[^\n]*\n(?:\s*//[^\n]*\n)*\s*[\w:<>\*\s&]*?(\w+)::(\w+)\s*\(", text):
            out[int(m.group(1), 16)] = (m.group(3), os.path.relpath(f, openshc).replace("\\", "/"))
    return out


def ghidra_enums(export):
    """enum value name -> [(enum name, value), ...] (Ghidra keeps some enums twice, e.g. Logic1 and Logic1Int)."""
    out = {}
    for t in json.load(io.open(os.path.join(export, "types.json"), encoding="utf-8")):
        d = t.get("definition", "")
        if "\nValues:" not in d[:300]:
            continue
        enum = t["path"].rsplit("/", 1)[-1]
        for m in re.finditer(r"\n\t(\w+): (-?\d+)", d):
            out.setdefault(m.group(1), []).append((enum, int(m.group(2))))
    return out


def openshc_enums(openshc):
    """(enum name, value) -> (value name, file)."""
    out = {}
    for f in glob.glob(os.path.join(openshc, "src", "**", "*.hpp"), recursive=True):
        current = None
        for line in io.open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"\s*(?:typedef\s+)?enum\s+(?:class\s+)?(\w+)", line)
            if m:
                current = m.group(1)
            m = re.match(r"\s*(\w+)\s*=\s*(-?\d+)\s*,?", line)
            if m and current:
                out.setdefault((current, int(m.group(2))), (m.group(1), os.path.relpath(f, openshc).replace("\\", "/")))
    return out


def main(openshc):
    export = os.environ["SELFAWARE_GHIDRA_EXPORT"]
    used = collections.defaultdict(set)
    for f in glob.glob(os.path.join(ROOT, "data", "research", "shc_wiki", "*.json")):
        if os.path.basename(f).startswith("de"):
            continue
        for m in PLACEHOLDER.finditer(io.open(f, encoding="utf-8").read()):
            used[m.group(1)].add(os.path.basename(f))
    gf = ghidra_structs(export)
    os_s = openshc_structs(openshc)
    os_f = openshc_functions(openshc)
    ge = ghidra_enums(export)
    oe = openshc_enums(openshc)
    names = {}
    for f in glob.glob(os.path.join(export, "functions", "*.json")):
        d = json.load(io.open(f, encoding="utf-8"))
        names[d["name"].split("::")[-1]] = int(os.path.basename(f)[:-5], 16)
    rows = []
    for name in sorted(used):
        row = {"lexicon_name": name, "lexicon_files": sorted(used[name]), "openshc": []}
        hits = gf.get(name, [])
        if not hits and re.fullmatch(r"field\d+", name):
            # the lexicon often writes field419 for field419_0xa73c, and the short form exists in many structures: take the
            # full name from the functions the same lexicon file cites ('@ 00xxxxxx'), never guess
            full = set()
            for lf in used[name]:
                text = io.open(os.path.join(ROOT, "data", "research", "shc_wiki", lf), encoding="utf-8").read()
                for addr in set(re.findall(r"@ ?(?:0x)?(00[4-5][0-9a-f]{5})\b", text, re.I)):
                    p = os.path.join(export, "functions", addr.lower() + ".json")
                    if os.path.exists(p):
                        full |= set(re.findall(r"\b(%s_0x[0-9a-f]+)\b" % name, json.load(io.open(p, encoding="utf-8"))["pseudocode"]))
            hits = [h for k in sorted(full) for h in gf.get(k, [])]
            row["resolved_from"] = sorted(full)
        for struct, off in hits:
            hit = os_s.get(struct, {}).get(off)
            if hit:
                row["openshc"].append({"kind": "field", "struct": struct, "offset": "0x%x" % off, "name": hit[0], "file": hit[1], "note": hit[2]})
        if name in names and names[name] in os_f:
            fn = os_f[names[name]]
            row["openshc"].append({"kind": "function", "address": "%08x" % names[name], "name": fn[0], "file": fn[1]})
        for key in ge.get(name, []):
            if key in oe:
                hit = oe[key]
                row["openshc"].append({"kind": "enum", "enum": key[0], "value": key[1], "name": hit[0], "file": hit[1]})
                break
        real = [h["name"] for h in row["openshc"] if not VAGUE.search(h["name"])]
        base = re.sub(r"Unk$", "", name)
        if not real:
            row["kind"] = "unnamed"
        elif all(r in (name, base, base.replace("DAT_", "")) for r in real):
            row["kind"] = "same_name"
        else:
            row["kind"] = "new_name"
        row["named"] = row["kind"] == "new_name"
        rows.append(row)
    head = subprocess.run(["git", "-C", openshc, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    out = {"_about": "Placeholder names in data/research/shc_wiki/*.json (Ghidra export) and what OpenSHC calls the same "
                     "field (same structure, same byte offset) or function (same address). named = OpenSHC gives a real "
                     "name, not another placeholder. kind: new_name = OpenSHC has a different, real name; same_name = both sources use the same real name; unnamed = OpenSHC has no real name either. Short forms such as field419 are matched to the export's field419_0x... . A name is a hint, not a proof of meaning; meanings that the lexicon "
                     "takes over are checked in the code and written into the rule files.",
           "openshc_commit": head, "functions": None, "names": rows}
    out.pop("functions")
    io.open(os.path.join(ROOT, "data", "research", "openshc_names.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    c = collections.Counter(r["kind"] if r["openshc"] else "not found" for r in rows)
    print(len(rows), dict(c), "OpenSHC", head)


if __name__ == "__main__":
    main(sys.argv[1])
