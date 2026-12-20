"""Cross-reference: every game function the lexicon cites -> its OpenSHC re-implementation.

OpenSHC (github.com/sourcehold/OpenSHC) re-implements Stronghold Crusader.exe (sha256 3bb0a8c1...) in C++ and
compares each function byte by byte with the original (status/addresses-SHC-3BB0A8C1.txt). A function at
100.0% is the same machine code, so it is a second, readable copy of what the lexicon read in Ghidra.

usage: py -3 tools/research/openshc_crossref.py <OpenSHC checkout>
writes data/research/openshc_crossref.json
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


def main(openshc):
    src = {}
    for f in glob.glob(os.path.join(openshc, "src", "**", "*.cpp"), recursive=True):
        text = io.open(f, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"//\s*FUNCTION:\s*STRONGHOLDCRUSADER\s+0x([0-9A-Fa-f]{8})", text):
            src.setdefault(int(m.group(1), 16), []).append(os.path.relpath(f, openshc).replace("\\", "/"))
    status = {}
    for line in io.open(os.path.join(openshc, "status", "addresses-SHC-3BB0A8C1.txt"), encoding="utf-8"):
        parts = [x.strip() for x in line.split(" | ")]
        if len(parts) >= 3 and parts[0].startswith("SHC_"):
            status[int(parts[0].split("_0x")[1], 16)] = (parts[1], parts[2])
    cites = collections.defaultdict(set)
    for f in glob.glob(os.path.join(ROOT, "data", "research", "shc_wiki", "*.json")):
        for m in re.finditer(r"@ ?(?:0x)?(00[4-5][0-9A-Fa-f]{5})\b", io.open(f, encoding="utf-8").read()):
            cites[int(m.group(1), 16)].add(os.path.basename(f))
    rows = []
    for addr in sorted(cites):
        match, state = status.get(addr, ("-", "not listed"))
        files = src.get(addr, [])
        is_function = os.path.exists(os.path.join(os.environ.get("SELFAWARE_GHIDRA_EXPORT", ""), "functions", "%08x.json" % addr))
        if not is_function:
            kind = "data"
        elif files and match.startswith("100") and state == "Reimplemented":
            kind = "identical"
        elif files and match.startswith("100"):
            kind = "identical_with_note"
        else:
            kind = "near" if files else "missing"
        rows.append({"address": "%08x" % addr, "lexicon_files": sorted(cites[addr]), "openshc_match": match,
                     "openshc_status": state, "openshc_source": files, "kind": kind})
    head = subprocess.run(["git", "-C", openshc, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    count = collections.Counter(r["kind"] for r in rows)
    out = {"_about": "Functions cited in data/research/shc_wiki/*.json (pattern '@ 00xxxxxx') and their OpenSHC "
                     "re-implementation, taken from OpenSHC's own status file (nothing is built here). identical = status "
                     "'Reimplemented' at 100.0%; identical_with_note = 100.0% but the status carries a note (Pending, "
                     "'counted: only ...', or a build switch); near = source exists, compiler output still differs (mostly "
                     "register choice); missing = a function without OpenSHC source; data = the address is no function "
                     "in the Ghidra export (a data table). Not counted: addresses cited in other forms ('0x00412360', "
                     "'export 00444410', '\"address\": \"004c6d60\"', 'name' fields) - at least 39 more.",
           "openshc_commit": head, "counts": dict(count), "functions": rows}
    io.open(os.path.join(ROOT, "data", "research", "openshc_crossref.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(len(rows), dict(count), "OpenSHC", head)


if __name__ == "__main__":
    main(sys.argv[1])
