"""Part 11 of the SHC wiki, first half: 'Armee, Strategie und Taktik' (25.12.2026). Facts: data/research/shc_wiki/army_rules.json - only
what the game confirms, each entry in plain words with the numbers behind it and the way it is known. Two tables are reckoned here, no
number of them is stored a second time: the units side by side (units.json, recruit_tables.json, unit_ranges.json, siege_values.json,
siege_rules.json) and what a workshop earns (the animations of the workshop pages, goods.json).
"""

import io
import json
import os

DATA = os.path.join("data", "research", "shc_wiki")
ARMY = os.path.join(DATA, "army_rules.json")
FOOT = ("22", "23", "24", "25", "26", "27", "28", "37", "29", "30", "5")
ARAB = ("70", "71", "72", "73", "74", "75", "76")
SIEGE = ("39", "40", "41", "58", "59", "60", "61", "77")
RAM, SLAVE = "59", "71"
DIGS = {"22", "24", "25", "26", "30", "71"}  # castle_parts.json parts[4] rows[4]: the units with the moat-digging mark
PROOF = {
    "table": ("tables of the game", "Tabellen des Spiels"),
    "code": ("read in the game's program", "im Programm des Spiels gelesen"),
    "help": ("the game's help text", "Hilfetext des Spiels"),
    "measured": ("measured in the base game", "im Grundspiel gemessen"),
    "liga": ("measured or tried on the PC in the Team-Liga", "am PC in der Team-Liga gemessen oder ausprobiert"),
    "reckoned": ("reckoned from numbers read, not tried in a match", "aus gelesenen Zahlen gerechnet, nicht in einer Partie ausprobiert"),
}
FAR = (0, 2, 5, 10)  # tiles between a workshop and its stores, for the table


def load(name):
    return json.load(io.open(os.path.join(DATA, name), encoding="utf-8"))


def hits(health, damage):
    """How many hits of so much damage a unit takes until it falls."""
    return -(-health // damage) if damage else None


def ticks_a_tile(speed, run):
    """Ticks for a tile on flat open ground (sight_terrain_rules.json sections[3]: a step of run + 1 of the 8 micro steps every
    speed + run + 1 ticks)."""
    return 8 * (speed + run + 1) / (run + 1)


def facts():
    """unit type -> its numbers, from the lexicon's own tables."""
    units, ranges = load("units.json")["units"], load("unit_ranges.json")["units"]
    siege, army = load("siege_rules.json"), load("army_rules.json")
    walls = {str(u["type"]): u for u in load("siege_values.json")["units"] + siege["extra_units"]}
    ram = next(m for m in siege["missiles"] if str(m["type"]) == RAM)
    walls[RAM] = {"building": ram["direct"], "wall": ram["direct"]}  # siege_rules.json melee_rules: a ram's blow always counts
    run, shots, found = army["run"]["units"], army["shot_ticks"], {}
    for rows in load("recruit_tables.json")["pages"].values():
        for row in rows:
            key = str(row["type"])
            v, gold = units[key]["values"], row.get("gold")
            cost = row.get("cost")
            speed = v["DAT_UNIT_MOVEMENT_SPEED_ARRAY"]
            part = 2 if key in SIEGE else 1  # a siege engine takes half of an arrow or bolt: processEntityDamageToUnit @ 00531920 lines 129-158, 311-313
            found[key] = {
                "name": row["name"], "gold": cost[4] if gold is None and cost else gold, "needs": row.get("needs") or [],
                "crew": row.get("crew"), "health": v["DAT_BASE_HP"], "arrows": hits(v["DAT_BASE_HP"], v["DAT_ARROW_DAMAGE"] // part),
                "bolts": hits(v["DAT_BASE_HP"], v["DAT_BOLT_DAMAGE"] // part), "melee": units[key]["melee_damage_to"]["22"],
                "building": walls.get(key, {}).get("building"), "wall": walls.get(key, {}).get("wall"),
                "range": ranges.get(key, {}).get("base"), "shot": sum(shots[key]) if key in shots else None, "walls_ok": bool(v["DAT_ABLE_TO_CLIMB_TOWERS"]),
                "ladders": bool(v["DAT_UNIT_CLIMB"]), "digs": key in DIGS,
                "ticks": ticks_a_tile(speed, run[key]["run"]) if key in run else None,
            }
    return found


def number(value):
    return "–" if value is None else "{:,}".format(value) if isinstance(value, int) else "%.4g" % value


def number_de(value):
    return number(value).replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def unit_table(h):
    ui, found = h["ui"], facts()
    yes = {True: ui("yes", "ja"), False: "–"}
    needs_de = {"bow": "Bogen", "crossbow": "Armbrust", "spear": "Lanze", "pike": "Pike", "mace": "Streitkolben", "sword": "Schwert",
                "leather armour": "Lederharnisch", "metal armour": "Eiserne Rüstung", "horse": "Pferd"}
    head = [ui("Unit", "Einheit"), ui("Gold", "Gold"), ui("Needs", "Braucht"), ui("Health", "Leben"), ui("Arrows", "Pfeile"),
            ui("Bolts", "Bolzen"), ui("Melee a tick", "Nahkampf je Takt"), ui("Blow on building / wall", "Schlag an Gebäude / Mauer"),
            ui("Range", "Reichweite"), ui("Ticks a shot", "Takte je Schuss"), ui("Ticks a tile", "Takte je Feld"), ui("On walls", "Auf Mauern"), ui("Ladders", "Leitern"),
            ui("Digs moats", "Gräbt Gräben")]
    rows = []
    for key in ARAB + FOOT + SIEGE:
        f = found[key]
        crew = f["crew"]
        en = ", ".join(f["needs"]) or ("%d engineers" % crew if crew and crew > 1 else "1 engineer" if crew else "–")
        de = ", ".join(needs_de[n] for n in f["needs"]) or ("%d Baumeister" % crew if crew else "–")
        blow = "–" if f["building"] is None else "%d / %d" % (f["building"], f["wall"])
        if key == SLAVE:  # siege_rules.json melee_rules: he lights what can burn, the rest takes 8 a blow; a wall he does not hurt
            blow = ui("lights it, else 8 / –", "zündet an, sonst 8 / –")
        cells = [ui(f["name"]["en"], f["name"]["de"]), number(f["gold"]), ui(en, de)]
        cells += [ui(number(f[k]), number_de(f[k])) for k in ("health", "arrows", "bolts")]
        cells += [number(f["melee"]) if key not in SIEGE else "–", blow, number(f["range"]), number(f["shot"]),
                  ui(number(f["ticks"]), number_de(f["ticks"]))]
        cells += [yes[f["walls_ok"] and key not in SIEGE], yes[f["ladders"]], yes[f["digs"]]]
        rows.append("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in cells))
    return ("<div style='overflow-x:auto'><table border='1' cellpadding='4' style='border-collapse:collapse;font-size:13px'><tr>%s</tr>%s"
            "</table></div>") % ("".join("<th>%s</th>" % c for c in head), "".join(rows))


def workshops(distances=FAR):
    """What each workshop earns: good -> making time, and for each distance the gold one worker earns in 1,000 ticks, by the sale price of
    the goods, after taking off the material at its own sale price, and after buying the material. Stockpile and armoury side by side."""
    d, found = load("army_rules.json")["workshops"], {}
    price = {g["name_en"]: (g["buy_game"] / 5, g["sell_game"] / 5) for g in load("goods.json")["goods"]}
    for m in d["makes"]:
        shop = {a["key"]: a for w in load("pages/%s.json" % m["shop"])["workers"] for a in w.get("animations") or []}
        making = sum(len(s) * shop[key]["ticks_per_step"] for key in m["animations"]
                     for i, s in enumerate(shop[key]["sequences"]) if m["steps"] is None or i in m["steps"])
        (buy, sell), sold, earns = price[m["material"]], d["pieces"] * price[m["good"]][1], {}
        for far in distances:
            # from the armoury he walks straight to the stockpile (UpdateBlacksmith @ 00557f70 lines 499-527, UpdateFletcher @ 0054d8f0 lines
            # 376-398): each load once to the workshop, back for the next one, and at the end the goods to the armoury
            a_round = making + d["wait_ticks"] + 2 * far * m["loads"] * d["ticks_a_tile"]
            earns[far] = tuple(1000 * gold / a_round for gold in (sold, sold - m["loads"] * sell, sold - m["loads"] * buy))
        found[m["good"]] = {"making": making, "earns": earns}
    return found


def workshop_table(h):
    ui, found = h["ui"], workshops()
    names = {g["name_en"]: g["name_de"] for g in load("goods.json")["goods"]}
    head = [ui("Good", "Ware"), ui("Making time in ticks", "Machzeit in Takten")]
    head += [ui("stores %d tiles away" % far if far else "stores right beside it",
                "Lager %d Felder weg" % far if far else "Lager direkt daneben") for far in FAR]
    rows = []
    for good, w in sorted(found.items(), key=lambda item: -item[1]["earns"][0][0]):
        cells = [ui(good, names[good]), ui(number(w["making"]), number_de(w["making"]))]
        cells += ["%.0f / %.0f / %.0f" % tuple(abs(x) if abs(x) < 0.5 else x for x in w["earns"][far]) for far in FAR]
        rows.append("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in cells))
    return ("<div style='overflow-x:auto'><table border='1' cellpadding='4' style='border-collapse:collapse;font-size:13px'><tr>%s</tr>%s"
            "</table></div><p class='note'>%s</p>") % ("".join("<th>%s</th>" % c for c in head), "".join(rows), ui(
                "Gold one worker earns in 1,000 ticks (25 seconds) in a skirmish: by the sale price of his goods / after taking off the material at its own "
                "sale price / with bought material. Stockpile and armoury stand side by side; the way from one to the other comes on top once a round. Reckoned: the "
                "pictures of the work, 71 ticks of waiting a round (measured at one smith in the Team-Liga, taken for all) and 24 ticks a tile of walking, at fear "
                "factor 0. Building costs and the workers who dig, cut or carry the material are not in it.",
                "Gold, das ein Arbeiter im Gefecht in 1.000 Takten (25 Sekunden) einbringt: nach dem Verkaufspreis seiner Ware / nach Abzug des Materials zu dessen "
                "eigenem Verkaufspreis / mit gekauftem Material. Vorratslager und Waffenkammer stehen nebeneinander; der Weg vom einen zum anderen kommt je Runde einmal "
                "dazu. Gerechnet aus den Bildern der Arbeit, 71 Takten Warten je Runde (an einem Schmied in der Team-Liga gemessen, für alle übernommen) und 24 Takten "
                "je Feld Laufweg, bei Angstfaktor 0. Baukosten und die Leute, die das Material abbauen, fällen oder tragen, sind nicht dabei."))


def rule(r, h):
    ui, esc = h["ui"], h["esc"]
    points = "".join("<li>%s</li>" % ui(en, de) for en, de in zip(r["points_en"], r["points_de"]))
    known = ui("; ".join(PROOF[p][0] for p in r["proof"]), "; ".join(PROOF[p][1] for p in r["proof"]))
    return "<div class='st'><div class='sthead'><b>%s</b></div><p>%s</p><ul>%s</ul>%s<p class='note'>%s %s. <span class='src'>%s</span></p></div>" % (
        ui(r["title_en"], r["title_de"]), ui(r["en"], r["de"]), points, workshop_table(h) if r["key"] == "workshops" else "",
        ui("How it is known:", "So belegt:"), known, esc(r["source"]))


def block(h):
    """The HTML of this half of part 11."""
    ui, esc, d = h["ui"], h["esc"], load("army_rules.json")
    out = ["<p>%s</p>" % ui(
        "What the game confirms about units, raids, castles, economy and team play. Only things that stand in the tables and the program of the base game, "
        "in its help texts, or that were measured are listed here; under each entry it says how it is known. 'Read' means: not tried in a match.",
        "Was das Spiel über Einheiten, Raubzüge, Burg, Wirtschaft und Teamspiel bestätigt. Hier steht nur, was in den Tabellen und im Programm des "
        "Grundspiels oder in seinen Hilfetexten steht oder was gemessen ist; unter jedem Eintrag steht, wie es belegt ist. „Gelesen“ heißt: nicht in einer "
        "Partie ausprobiert.")]
    out.append("<p>%s %s</p>" % (ui("Other names players use:", "Andere Namen, die Spieler benutzen:"), "; ".join(
        "<i class='quote' lang='de'>%s</i> = %s" % (esc(w["other"]), ui(w["en"], w["de"])) for w in d["words"])))
    out.append("<h3>%s</h3>%s<p class='note'>%s</p>" % (
        ui("The units side by side", "Die Einheiten im Vergleich"), unit_table(h),
        ui("Base game. Arrows and bolts: hits until the unit falls; siege engines take only half of each, that is reckoned in. Melee a tick: against an "
           "archer, other units can differ. All of it at fear factor 0: the attacker's fear factor turns arrows, bolts, sling stones and melee into three "
           "quarters (at -5) up to five quarters (at +5). On a wall tile only every second blow counts (the ram's always). Ticks a shot: reloading, aiming and shooting together. Ticks a tile: by the "
           "code's formula on flat open ground, on a plain walking order, for a group of one kind only (mixed groups: below); 40 ticks are a second at normal speed. A dash: none, not read, or "
           "the engine stands still; 'on walls' is not given for engines.",
           "Grundspiel. Pfeile und Bolzen: Treffer, bis die Einheit fällt; Belagerungsgeräte nehmen davon nur den halben Schaden, das ist eingerechnet. "
           "Nahkampf je Takt: gegen einen Bogenschützen, bei anderen Einheiten kann es abweichen. Alles bei Angstfaktor 0: Der Angstfaktor des Angreifers macht "
           "aus Pfeilen, Bolzen, Schleudersteinen und Nahkampf drei Viertel (bei −5) bis fünf Viertel (bei +5). Auf einem Mauerfeld zählt nur jeder zweite "
           "Schlag (beim Sturmbock jeder). Takte je Schuss: Nachladen, Zielen "
           "und Schießen zusammen. Takte je Feld: nach der Formel im Code auf ebenem freiem Boden, bei einem einfachen Laufbefehl und für eine Gruppe aus nur einer Art (gemischte Gruppen: unten); 40 Takte "
           "sind bei normalem Tempo eine Sekunde. Ein Strich: keins, nicht ausgelesen oder das Gerät steht fest; „Auf Mauern“ ist bei "
           "Geräten nicht angegeben.")))
    for s in d["sections"]:
        out.append("<h3>%s</h3>%s" % (ui(s["en"], s["de"]), "".join(rule(r, h) for r in d["rules"] if r["section"] == s["key"])))
    out.append(h["src"](ARMY))
    return "".join(out)
