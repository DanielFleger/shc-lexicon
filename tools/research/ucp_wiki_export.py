"""English Markdown pages for the UCP-Wiki (github.com/UnofficialCrusaderPatch/UCP-Wiki, docs/Stronghold-Crusader-Wiki/) made from
the data of our SHC wiki - Daniel 17.12.2026 17:52/18:02: plain English Markdown without pictures, delivered as a pull request,
"Erst kleiner PR, dann Rest (Empfohlen)". First page: fire (Game-Mechanics/Fire.md). Nothing here is typed twice: the text comes
from data/research/shc_wiki/*.json, building names from cr.tex through fire_section.building_names.

    py -3 tools/research/ucp_wiki_export.py <UCP-Wiki checkout>
"""

import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DATA = os.path.join("data", "research", "shc_wiki")


def names_helper():
    from wiki_nav import cr_tex

    tx = json.load(io.open(os.path.join(DATA, "texts.json"), encoding="utf-8"))
    return {"cr_en": cr_tex(tx["en"], tx["text_start_byte"]), "cr_de": cr_tex(tx["de"], tx["text_start_byte"])}


def md_rules(rules):
    return "\n".join("* %s  \n  <sub>Source: %s</sub>" % (r["en"], r["code"]) for r in rules)


def fire_page():
    from fire_section import building_names

    r = json.load(io.open(os.path.join(DATA, "fire_rules.json"), encoding="utf-8"))
    h = names_helper()
    rows = []
    for g in r["flammability"]["groups"]:
        names = ", ".join(building_names(g["types"], h)[0]) if g["types"] else "-"
        rows.append("| %d | %s | %s |" % (g["factor"], names, g["en"]))
    return "\n".join([
        "# Fire",
        "",
        "Which buildings can burn, what sets them on fire, what a burning building suffers and how a fire is put out - read from "
        "the decompiled code of the vanilla game (Stronghold Crusader.exe of the Steam release, not the Extreme exe). Each rule names the function, its address "
        "and the lines it was read from. Building names are the game's own texts.",
        "",
        "## Which buildings burn",
        "",
        "| Factor | Buildings | What it means |",
        "|---|---|---|",
        *rows,
        "",
        "<sub>Source: %s. Building type 59 (the fifth parade ground) has only a placeholder name in the game's texts.</sub>"
        % r["flammability"]["source"],
        "",
        "## What starts a fire",
        "",
        md_rules(r["starts"]),
        "",
        "## A burning building",
        "",
        md_rules(r["buildings"]["rules"] + r["spread"]["rules"]),
        "",
        "## Putting it out",
        "",
        md_rules(r["extinguish"]["rules"]),
        "",
        "---",
        "",
        "*Read from the game code by the SamurAI project; the same rules with the Team-Liga values are on its wiki page.*",
        "",
    ])


def base_game(text):
    """Keep only the base-game sentences: the UCP-Wiki page shows vanilla values (Daniel 20.12.2026: "zu 2. grundspiel")."""
    import re

    keep = [x for x in re.split(r"(?<=[.)])\s+(?=[A-Z])", text) if "Liga" not in x and "rebalancer" not in x]
    return " ".join(keep).replace(" (below)", "").replace("(table below)", "(table above)")


def base_source(text):
    """Source lists are split by ';' - drop the parts that cite the Team-Liga rebalancer."""
    return "; ".join(x for x in text.split("; ") if "Liga" not in x and "rebalancer" not in x)


def code_ref(text, files):
    """The lexicon cites dump files by letter (F:124-180); name the file so a reader can open it in shc-lexicon."""
    import re

    return re.sub(r"\b([A-Z]):(\d+(?:-\d+)?)", lambda m: "%s lines %s" % (files[m.group(1)], m.group(2))
                  if m.group(1) in files else m.group(0), text)


def game_name(text):
    return text.strip().strip('"')


def signed(v):
    return "%+d" % v if v else "0"


def monthly(weekly):
    """The game's popularity report shows a part per month: weekly hundredths x 4 / 100, rounded toward 0."""
    return int(weekly * 4 / 100)


def popularity_page():
    """Popularity-System.md - base game values only (Daniel 20.12.2026: "zu 2. grundspiel")."""
    d = json.load(io.open(os.path.join(DATA, "popularity_rules.json"), encoding="utf-8"))
    ff = json.load(io.open(os.path.join(DATA, "fear_factor.json"), encoding="utf-8"))
    cr = names_helper()["cr_en"]
    fn = d["function"]
    # the letters as fear_factor.json _about defines them; the files lie in shc-lexicon/data/research/worker_states
    files = {k: "worker_states/" + v for k, v in (("F", "decompiled_fear.c"), ("B", "decompiled_fearbuildings.c"),
                                                 ("P", "decompiled_popularity.c"), ("T", "decompiled_tick.c"),
                                                 ("R", "decompiled_render.c"))}
    assert all(v.split("/")[1] in ff["_about"] for v in files.values()), "fear_factor.json _about changed"
    parts = {p["key"]: p for p in d["parts"]}

    def part_rows(key, label_first=True):
        p = parts[key]
        name = game_name(cr(p["name"][0])[p["name"][1]])
        rows = []
        for i, r in enumerate(p["rows"]):
            if r[2] is None:
                continue
            rows.append("| %s | %s | %s | %s |" % (name if i == 0 else "", r[0], signed(r[2]), signed(monthly(r[2]))))
        return rows

    # taxes: weekly gold for 100 people, then the month change divides by 10 (updateTaxing)
    tax_rows = []
    for level, r in enumerate(parts["tax"]["rows"]):
        name = game_name(cr(d["taxes"]["names"]["group"])[d["taxes"]["names"]["first_entry"] + level])
        if level < d["taxes"]["neutral"]:
            gold = -((5 - level) * 100 // 2) * 4 // 10
        elif level > d["taxes"]["neutral"]:
            gold = ((level - 1) * 100 // 2) * 4 // 10
        else:
            gold = 0
        tax_rows.append("| %d | %s | %s | %s |" % (level, name, signed(gold), signed(monthly(r[2]))))

    # rations: clock speed for 100 people, one unit eaten when the clock passes the unit clock
    fd = d["food"]
    ration_rows = []
    food_by_level = parts["food"]["rows"][2:7]
    for rr, pop_row in zip(fd["rations"], food_by_level):
        name = game_name(cr(fd["names"]["group"])[rr["entry"]])
        speed = 100 * fd["per_person"] * rr["num"] // rr["den"]
        if speed:
            ticks = fd["unit_clock"] // speed + 1
            eaten = "%.1f" % (fd["month_ticks"] / ticks)
        else:
            eaten = "0"
        ration_rows.append("| %s | %s | %s |" % (name, eaten, signed(monthly(pop_row[2]))))

    ale = d["ale"]
    ale_rows = [
        "| %d | %d | %d %% |" % (pop, -(-pop * 100 // ale["per_inn"]), min(100, ale["per_inn"] // pop))
        for pop in ale["populations"]
    ]

    lv = ff["levels"]
    fear_rows = [
        "| %+d | %s | %d %% | %d %% |" % (lvl, signed(monthly(p)), w, c)
        for lvl, p, w, c in zip(
            lv["order"], lv["popularity"]["game"], lv["productivity"]["game"], lv["combat"]["game"]
        )
    ]

    arr = d["arrivals"]
    clock = arr["clock"]
    peasant_rows = []
    for i, step in enumerate(arr["skirmish"]):
        lo = i * arr["index_divisor"] // 100
        hi = min(100, lo + arr["index_divisor"] // 100 - 1)
        span = "%d-%d" % (lo, hi) if lo < 100 else "100"
        way = "a peasant leaves" if step < 0 else "a peasant arrives"
        span_ticks = (clock["max"] - clock["start"]) if step > 0 else (clock["start"] - clock["min"])
        peasant_rows.append(
            "| %s | %+d | %d ticks, %s | %+d / %+d |"
            % (span, step, -(-span_ticks // abs(step)), way, arr["scenario_small"][i], arr["scenario_large"][i])
        )

    event_rows = []
    for e in d["events"]:
        name = game_name(cr(e["name"][0])[e["name"][1]]) or e.get("key", "")
        event_rows.append("| %s | %d | %s |" % (name, e["weeks"], e["effect"]))

    return "\n".join([
        "# Popularity & Tax System",
        "",
        "How the vanilla game computes popularity, taxes, food, ale, religion, the fear factor and the arrival of peasants - "
        "read from the decompiled code of the base game (Stronghold Crusader.exe of the Steam release, not the Extreme exe). Every table names the function, "
        "its address and the lines it was read from; names are the game's own texts. The values are those of the base game; "
        "balance mods (for example the Team-Liga rebalancer) change some of them.",
        "",
        "## How popularity works",
        "",
        "* Popularity is kept in hundredths from %d to %d (shown as 0-100). There is no target value: once per game week "
        "(%d ticks; %d weeks are a month) the game adds the sum of all parts below to it.  \n  <sub>Source: %s lines %s, %s</sub>"
        % (d["limits"]["min"], d["limits"]["max"], d["calendar"]["week_ticks"], d["calendar"]["month_weeks"], fn,
           d["when"]["lines"], d["limits"]["source"]),
        "* The popularity report shows each part per month: weekly value x 4 / 100, rounded toward 0 - for example +175 per "
        "week shows as +7.  \n  <sub>Source: RenderStatusMenu_Popularity @ 0043e6c0 passes each part to "
        "TransformAndRenderPercentage @ 00433c20, line 16: (value * 4) / 100</sub>",
        "* A player with fewer than %d people and a popularity under %d (shown %d) is set to %d (shown %d) at once; in that "
        "week no part is added.  \n  <sub>Source: %s</sub>"
        % (d["reset"]["population_below"], d["reset"]["popularity_below"], d["reset"]["popularity_below"] // 100,
           d["reset"]["set_to"], d["reset"]["set_to"] // 100, d["reset"]["source"]),
        "* " + base_game(d["start"]["en"]),
        "",
        "## Factors Affecting Popularity",
        "",
        "| Part | Condition | Per week (hundredths) | Report per month |",
        "|---|---|---|---|",
        *part_rows("food"),
        *part_rows("crowding"),
        *part_rows("fair"),
        *part_rows("religion"),
        *part_rows("ale"),
        "",
        "<sub>Source: %s, food lines %s, crowding %s, fair %s, religion %s, ale %s. Crowding value = population x 100 / housing "
        "limit while the population is above the limit (150 without any housing). Taxes and the fear factor: tables "
        "below.</sub>"
        % (fn, parts["food"]["lines"], parts["crowding"]["lines"], parts["fair"]["lines"], parts["religion"]["lines"],
           parts["ale"]["lines"]),
        "",
        "## Taxation",
        "",
        "| Level | Name in the game | Gold per month, 100 people | Popularity per month |",
        "|---|---|---|---|",
        *tax_rows,
        "",
        "* %s  \n* %s" % (d["taxes"]["weekly"]["en"], d["taxes"]["monthly"]["en"]),
        "* " + d["taxes"]["advantage"]["en"].split(" Team-Liga")[0],
        "* A bribe level without gold in the treasury counts like level 3 for popularity (+25 per week).  \n  "
        "<sub>Source: %s lines %s</sub>" % (fn, parts["tax"]["lines"]),
        "",
        "## Food",
        "",
        "| Rations | Food eaten per month, 100 people | Popularity per month |",
        "|---|---|---|",
        *ration_rows,
        "",
        *["* " + r[0] for r in fd["rules"][:4]],
        "  <sub>Source: %s, %s</sub>" % (fd["function"], fd["every"]),
        "",
        "## Ale",
        "",
        "| Population | Working inns for 100 % | Coverage with 1 inn |",
        "|---|---|---|",
        *ale_rows,
        "",
        *["* " + r[0] for r in ale["rules"][:3]],
        "",
        "## Religion",
        "",
        *["* " + r[0] for r in d["religion"]["rules"][:4]],
        "",
        "## Fear Factor",
        "",
        "| Level | Popularity per month | Worker productivity | Damage of own troops |",
        "|---|---|---|---|",
        *fear_rows,
        "",
        "<sub>Popularity: %s. Productivity: %s. Damage: %s.</sub>"
        % tuple(code_ref(base_source(lv[k]["source"]), files) for k in ("popularity", "productivity", "combat")),
        "",
        *["* %s  \n  <sub>Source: %s</sub>" % (code_ref(base_game(r["en"]), files), code_ref(base_source(r["source"]), files))
          for r in ff["rules"][:4]],
        "",
        "## Peasants arriving and leaving",
        "",
        "Every tick each player's peasant clock (%d to %d, starting at %d) moves by a step taken from the popularity. At %d a "
        "peasant arrives (if the housing has room and fewer than %d wait at the campfire), at %d one leaves (if more than %d "
        "peasants and workers live there); both set the clock back to %d. Skirmish and multiplayer use the first table; "
        "campaign and single scenarios (GM_SOLITARY) use their own two, split at a population of %d."
        % (clock["min"], clock["max"], clock["start"], clock["max"], clock["camp_limit"], clock["min"], clock["leave_above"],
           clock["start"], arr["large_town_above"]),
        "",
        "| Popularity | Clock step per tick | Time for one peasant | Campaign: step up to %d / more people |"
        % arr["large_town_above"],
        "|---|---|---|---|",
        *peasant_rows,
        "",
        "* " + base_game(arr["full_clock"]["en"]),
        "",
        "<sub>Source: %s; tables: %s</sub>" % (arr["source"].split(" - ")[0], arr["tables_source"].split(": ", 1)[1]),
        "",
        "## Scenario events",
        "",
        "Events of the map editor (single player only) change popularity for a number of weeks:",
        "",
        "| Event | Weeks | Effect |",
        "|---|---|---|",
        *event_rows,
        "",
        "<sub>Source: %s</sub>" % d["events_source"],
        "",
        "---",
        "",
        "*Read from the game code by the SamurAI project; every rule with its code lines and the Team-Liga values is in the "
        "SHC lexicon: https://github.com/DanielFleger/shc-lexicon*",
        "",
    ])


# Build-menu tab groups (build_menu.json "groups", the mapper of the tab that opens them) -> the sections the UCP-Wiki page
# already has. 49 is the granary's own group; 15/33 are the good and bad things of the town tab.
BUILDING_SECTIONS = [
    ("Castle Buildings", ["13", "10", "18", "19", "11", "12", "14"]),
    ("Industry Buildings", ["20"]),
    ("Food Buildings", ["40", "49", "25"]),
    ("Town Buildings", ["30", "15", "33"]),
    ("Weapon Buildings", ["28"]),
]
COST_NAMES = ("wood", "stone", "iron", "pitch", "gold")


def building_page():
    """Buildings.md - base game values from the exe tables (data_dump.txt, checked byte for byte against
    Stronghold Crusader.exe on 20.12.2026: 94 int tables equal)."""
    import glob
    import re

    from fire_section import building_names

    h = names_helper()
    spec = json.load(io.open(os.path.join(DATA, "buildings_spec.json"), encoding="utf-8"))
    props = json.load(io.open(os.path.join(DATA, "building_properties.json"), encoding="utf-8"))
    maps = json.load(io.open(os.path.join(DATA, "map_rules.json"), encoding="utf-8"))
    rec = {}
    for f in glob.glob(os.path.join(DATA, "buildings", "*.json")):
        r = json.load(io.open(f, encoding="utf-8"))
        rec[r["name"]] = r

    def per_trip(r):
        calls = [p for p in r.get("production") or [] if p["what"].startswith("goods per trip")]
        if len(calls) != 1:
            return "-"
        m = re.fullmatch(r"base (\d+), (\+50 productivity outside game mode GM_SOLITARY|no boost)", calls[0]["value"])
        if not m:
            return "-"
        base = int(m.group(1))
        # ComputeGoodsProduced returns goodsCount + goodsCount x (productivity - 100) / 100, productivity at least 100,
        # +50 outside GM_SOLITARY when the call boosts (decompiled_helpers.c:4688-4718); the half goods carry over
        return str(base) if m.group(2) == "no boost" else "%d / %s" % (base, ("%.1f" % (base * 1.5)).rstrip("0").rstrip("."))

    seen, sections = set(), []
    for title, groups in BUILDING_SECTIONS:
        rows = []
        for name in spec["order"]:
            r = rec[name]
            if (r.get("menu_button") or {}).get("tab_group") not in groups:
                continue
            seen.add(name)
            bt = r["code"]["building_type"]
            game = building_names([bt], h)[0]
            shown = game[0] if game else name
            cost = ", ".join("%d %s" % (v, n) for v, n in zip(r["cost"]["game"], COST_NAMES) if v) or "free"
            hp = str(r["health"]["game"]) if r["health"]["has_health"] else "cannot be damaged"
            p = props["buildings"].get(name) or {}
            blocks = "yes" if p.get("enemy_building") else "no"
            rows.append("| %s | %s | %s | %s | %s | %s | %s%s |" % (
                # barracks and mercenary post: table value 1, but no worker kind - updateNeededEmployeeCount skips them
                shown, cost, hp, r["employees"]["game"] if (r.get("workers") or {}).get("unit_type") else "-",
                r["population_provided"]["game"] or "-", per_trip(r),
                blocks, " (may stand on marsh)" if p.get("on_marsh") else ""))
        sections += ["## " + title, "",
                     "| Building | Cost | Hitpoints | Workers | Housing | Goods per trip (campaign / skirmish) | Counts as enemy building |",
                     "|---|---|---|---|---|---|---|", *rows, ""]
    missing = [n for n in spec["order"] if n not in seen]
    assert not missing, "buildings without a section: %s" % missing

    return "\n".join([
        "# Building Statistics",
        "",
        "Cost, hitpoints, workers, housing and goods per trip of every building in the build menu - read from the data tables of "
        "the base game (Stronghold Crusader.exe of the Steam release, not the Extreme exe). Building names are the game's own "
        "texts. Balance mods change some of these values.",
        "",
        "## How to read the tables",
        "",
        "* **Cost** comes from the table DAT_BUILDING_COST (wood, stone, iron, pitch, gold per building type). Demolishing a "
        "building gives back %d %% of it (building_properties.json; giveBackResourceForDestroyedBuilding @ 00421d70)."
        % props["refund_percent"],
        "* **Hitpoints**: DAT_BUILDING_HP; buildings with DAT_BuildingTypeHasHealth = 0 (keeps, stockpile, drawbridge, traps) "
        "cannot be damaged.",
        "* **Workers**: DAT_EmployeeCountPerBuildingType - the quarry takes 3 masons, the iron mine a miner and an iron fetcher, "
        "mill and water pot 3 each. **Housing**: DAT_BUILDING_NumberOfPopulationProvided.",
        "* **Goods per trip**: the number a worker brings from one production run. Outside the campaign (skirmish, multiplayer) "
        "most buildings get +50 productivity, so on average 1.5 times as much; the half goods carry over to the next trip "
        "(ComputeGoodsProduced @ 0x00530d70, decompiled_helpers.c lines 4688-4718 in the SHC lexicon). Bad things of the fear "
        "factor raise it further, good things never lower it. A single number = no boost (the same everywhere); \"-\" = the "
        "worker has more than one production call, see the lexicon. These numbers are computed from the base values, not read "
        "as a table.",
        "* **Counts as enemy building** = DAT_BuildingTypeOwnable: only these buildings of another team count in the "
        "7-tile rule for towers, gatehouses and moats below (isOpponentBuildingInRange @ 004a9200 lines 49-62).",
        "* Cost, hitpoints, workers, housing and 'counts as enemy building' come from data tables that were compared byte for "
        "byte with Stronghold Crusader.exe (94 tables, no difference). The worker table says 1 for the barracks and the mercenary post, but they have no worker kind and "
        "updateNeededEmployeeCount @ 0040f620 lines 21-25 skips them, so no worker ever comes; the 1 only shows the 'no "
        "peasants' hint when one is placed (placeBarracks @ 005076a0 lines 146-154).",
        "",
        *sections,
        "## Where a building may stand near the enemy",
        "",
        *["* %s  \n  <sub>Source: %s</sub>" % (x["en"], x["code"]) for x in maps["distance"]],
        "",
        "---",
        "",
        "*Read from the game code by the SamurAI project; workers' paths, production times and the Team-Liga values are in the "
        "SHC lexicon: https://github.com/DanielFleger/shc-lexicon*",
        "",
    ])


PAGES = {
    "fire": ("Game-Mechanics/Fire.md", fire_page),
    "popularity": ("Game-Mechanics/Popularity-System.md", popularity_page),
    "buildings": ("Buildings.md", building_page),
}


def main(checkout, page="fire"):
    name, make = PAGES[page]
    out = os.path.join(checkout, "docs", "Stronghold-Crusader-Wiki", *name.split("/"))
    io.open(out, "w", encoding="utf-8", newline="\n").write(make())
    print(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
