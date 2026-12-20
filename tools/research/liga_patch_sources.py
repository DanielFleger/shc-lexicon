"""Which Team-Liga module wrote each changed instruction in the units' Update functions.

code_abgleich.json (run lauf_s_20261103) lists every instruction whose bytes differ in the running Liga game. This tool reads the
Lua code of the Liga's UCP modules straight from their zip files and works out where each module writes in the base game's exe:

- rebalancer 1.1.3 init.lua: every `local NAME = locate_aob("PATTERN"[, START]) [+ N]` is replayed like core.scanForAOB does it
  (the first hit at or after START, START being another NAME plus a number), so two names with the same pattern get different
  hits. The melee-damage writes go to NAME + offset as unit_melee_damage_offset_map (init.lua lines 79-96) says: building,
  fortification and wall; the crossbowman's code is rewritten at NAME - 12 (init.lua lines 356-364).
- running-units 1.0.2 and ucp2-legacy 2.15.1: core.AOBScan takes the first hit.

An instruction counts as written by a NAME when one of NAME's write addresses lies inside the instruction's bytes; otherwise the
nearest pattern within NEAR bytes decides, by the NAME's kind (range, rally running, ...).
Writes data/research/worker_states/liga_patch_sources.json; unit_frames_spec.liga_note() reads it.
Usage: py -3 tools/research/liga_patch_sources.py [path to StrongholdCrusader.exe]
"""
import io
import json
import os
import re
import sys
import zipfile

MODULES = r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Extreme Team-Liga\ucp\modules"
REBAL, RUNNING, LEGACY = "rebalancer-1.1.3.zip", "running-units-1.0.2.zip", "ucp2-legacy-2.15.1.zip"  # load order ucp-config.yml
EXE = r"C:\Users\danie\shc-ref\StrongholdCrusader.exe"
IMAGE_BASE = 0x400000  # source: measured 20.12.2026 - the PE section table maps file offset 0x17953b to VA 0x57953b
NEAR = 0x80  # source: own choice 20.12.2026 - fallback window; every fallback hit was read by hand in the module code
CODE_ABGLEICH = os.path.join("data", "research", "auge_plan", "lauf_s_20261103", "code_abgleich.json")
OUT = os.path.join("data", "research", "worker_states", "liga_patch_sources.json")

# kind of a rebalancer NAME -> (EN, DE), read in init.lua 20.12.2026
KIND = [
    (r"_building_melee_addr$", None, None),  # resolved by write address (building / fortification / wall)
    (r"^ram_damage_addr$", "battering ram damage to buildings", "Rammbock-Schaden an Gebäuden"),
    (r"^(scan_range_addr|range_split_addr)", "attack and scan range", "Angriffs- und Suchreichweite"),
    (r"_rally_running_addr$", "running to the rally point is switched off (writes to stateBasedSpeed removed)",
     "Rennen zum Sammelpunkt abgeschaltet (Schreibbefehle auf stateBasedSpeed entfernt)"),
]
MELEE = {"building": ("melee damage per hit to buildings (buildingDamage)", "Nahkampfschaden je Schlag an Gebäuden (buildingDamage)"),
         "fortification": ("melee damage per hit to fortifications (fortificationDamage)",
                           "Nahkampfschaden je Schlag an Befestigungen (fortificationDamage)"),
         "wall": ("melee damage per hit to walls (wallDamage)", "Nahkampfschaden je Schlag an Mauern (wallDamage)"),
         "rewrite": ("fixed rewrite of the crossbowman's damage to buildings (init.lua lines 356-364)",
                     "fester Umbau des Schadens des Armbrustschützen an Gebäuden (init.lua Zeilen 356-364)")}
# module files outside the rebalancer -> (EN, DE), read 20.12.2026
FILES = [
    (RUNNING, "units/", "running: jumps straight to the running sheet 0x81 (module running-units)",
     "Rennen: springt direkt zum Renn-Blatt 0x81 (Modul running-units)"),
    (LEGACY, "port/u_spearmen_run.lua", "running of spearmen (u_spearmen_run)", "Rennen der Lanzenträger (u_spearmen_run)"),
    (LEGACY, "port/ai_fix_crusader_archers_pitch.lua", "AI fix for archers and pitch (ai_fix_crusader_archers_pitch)",
     "KI-Fix für Bogenschützen und Pech (ai_fix_crusader_archers_pitch)"),
    (LEGACY, "port/u_fix_lord_animation_stuck_movement.lua", "fix for a lord stuck in an animation (u_fix_lord_animation_stuck_movement)",
     "Fix für einen Burgherrn, der in einer Animation hängt (u_fix_lord_animation_stuck_movement)"),
    (LEGACY, "port/o_healer.lua", "the apothecary's healer seeks out wounded units (o_healer)",
     "der Heiler der Apotheke sucht Verwundete auf (o_healer)"),
]
# an instruction no write lies in and no pattern lies near: these compare the same unit field as the range compares; the
# rebalancer writes them at larger offsets from its range patterns (init.lua lines 1581, 1582, 1597), read 20.12.2026
RANGE_FIELD = "+ 0x13887f2]"


def regex(pat):
    return b"".join(b"." if t.startswith("?") else re.escape(bytes([int(t, 16)])) for t in pat.split())


def first_hit(exe, pat, start=0):
    m = re.compile(regex(pat), re.S).search(exe, max(0, start - IMAGE_BASE))
    return m.start() + IMAGE_BASE if m else None


def rebalancer_names(exe):
    """NAME -> (address, line), replaying locate_aob with its start argument."""
    src = zipfile.ZipFile(os.path.join(MODULES, REBAL)).read("init.lua").decode("utf-8", "replace")
    names = {}
    rx = re.compile(r'^local (\w+)\s*=\s*locate_aob\("([0-9A-Fa-f? ]+)"(?:,\s*([\w ]+?)\s*(?:\+\s*(\d+))?)?\)\s*(?:([+-])\s*(\d+))?',
                    re.M)
    for m in rx.finditer(src):
        name, pat, svar, sadd, sign, add = m.groups()
        start = 0
        if svar:
            start = names[svar.strip()][0] + int(sadd or 0)
        a = first_hit(exe, pat, start)
        if a is None:
            continue
        if add:
            a += int(add) if sign == "+" else -int(add)
        names[name] = (a, src.count("\n", 0, m.start()) + 1)
    offs = {}
    for m in re.finditer(r'unit_melee_damage_offset_map\["[^"]+"\]\s*=\s*\{([^}]*)\}', src):
        for kind, var, sign, n in re.findall(r"(building|fortification|wall)\s*=\s*(\w+)\s*([+-])\s*(\d+)", m.group(1)):
            offs.setdefault(var, []).append((kind, int(n) if sign == "+" else -int(n)))
    return names, offs


def module_hits(exe):
    """(address, zip, file, line) for every AOBScan in running-units and ucp2-legacy (first hit, as core.AOBScan)."""
    out = []
    for z in (RUNNING, LEGACY):
        zf = zipfile.ZipFile(os.path.join(MODULES, z))
        for name in zf.namelist():
            if not name.endswith(".lua"):
                continue
            src = zf.read(name).decode("utf-8", "replace")
            for m in re.finditer(r'(?:AOBScan|AOBExtract)\(\s*"([0-9A-Fa-f? I()]+)"', src):
                a = first_hit(exe, m.group(1).replace("I(", "").replace(")", ""))
                if a is not None:
                    out.append((a, z, name, src.count("\n", 0, m.start()) + 1))
    return out


def classify(addr, size, befehl, names, offs, hits):
    end = addr + size
    for var, writes in offs.items():
        if var not in names:
            continue
        base, line = names[var]
        found = [(kind, d) for kind, d in writes if addr <= base + d < end]
        # the crossbowman's code rewritten from NAME - 12: 18 bytes (init.lua lines 356-364: 7 + 2 + 2 + 2 + 2 + 2 + 1); the
        # Liga sets no building or fortification damage for him (liga_ai.json), so inside the rewrite only the rewrite counts
        if var.startswith("crossbow") and addr < base + 6 and end > base - 12:
            found = [("rewrite", -12)]
        if found:
            return ("rebalancer-1.1.3 init.lua:%s %s" % ("356-364" if found[0][0] == "rewrite" else line,
                                                         ", ".join("%s%+d" % (var, d) for _, d in found)),
                    ("; ".join(MELEE[k][0] for k, _ in found), "; ".join(MELEE[k][1] for k, _ in found)))
    near = []
    for var, (base, line) in names.items():
        if base - NEAR <= addr <= base + NEAR:
            for rx, en, de in KIND:
                if en and re.search(rx, var):
                    near.append((abs(base - addr), "rebalancer-1.1.3 init.lua:%d %s" % (line, var), (en, de)))
    for a, z, f, line in hits:
        if a - NEAR <= addr <= a + NEAR:
            for fz, ff, en, de in FILES:
                if fz == z and f.startswith(ff):
                    near.append((abs(a - addr), "%s %s:%d" % (z[:-4], f, line), (en, de)))
    if near:
        return min(near)[1:]
    if RANGE_FIELD in befehl:
        return "rebalancer-1.1.3 init.lua:1581-1597 (write at an offset)", ("attack and scan range", "Angriffs- und Suchreichweite")
    return None, (None, None)


def main(exe_path=EXE):
    exe = open(exe_path, "rb").read()
    names, offs = rebalancer_names(exe)
    hits = module_hits(exe)
    out = {}
    for f in json.load(io.open(CODE_ABGLEICH, encoding="utf-8")):
        if not f["funktion"].startswith("Update") or f["funktion"] == "UpdateJester":
            continue
        rows = []
        for zl in f["zeilen"]:
            mod, (en, de) = classify(int(zl["adresse"], 16), len(zl["export"]) // 2, zl["befehl"], names, offs, hits)
            rows.append({"addr": zl["adresse"], "module": mod, "en": en, "de": de})
        out[f["funktion"]] = rows
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    missing = [(fn, r["addr"]) for fn, rs in out.items() for r in rs if not r["module"]]
    print(OUT, len(out), "functions,", sum(len(r) for r in out.values()), "instructions,", len(names), "rebalancer names,",
          "without module:", len(missing))


if __name__ == "__main__":
    main(*sys.argv[1:])
