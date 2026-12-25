"""Part 11 'Armee, Strategie und Taktik' (army_rules.json, army_section.py): every entry says how it is known, every number the entries
name follows from the lexicon's own tables or is reckoned here again, and the page shows the part."""

import html
import io
import json
import math
import os
import re
import struct
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "research"))
import army_section  # noqa: E402
import assassin_ways  # noqa: E402


@pytest.fixture(autouse=True)
def at_the_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def army():
    return army_section.load("army_rules.json")


def german(entry):
    r = next(r for r in army()["rules"] if r["key"] == entry)
    return " ".join([r["de"]] + r["points_de"])


def test_every_entry_is_complete_and_says_how_it_is_known():
    d = army()
    assert len({r["key"] for r in d["rules"]}) == len(d["rules"])
    assert {r["section"] for r in d["rules"]} == {s["key"] for s in d["sections"]}
    for r in d["rules"]:
        assert set(r) == {"key", "section", "title_en", "title_de", "en", "de", "points_en", "points_de", "proof", "source"}, r["key"]
        assert r["proof"] and set(r["proof"]) <= set(army_section.PROOF), r["key"]
        assert r["points_en"] and len(r["points_en"]) == len(r["points_de"]), r["key"]
        for field in ("title_en", "title_de", "en", "de", "source"):
            assert r[field].strip(), (r["key"], field)
        assert r["en"] != r["de"] and not set(r["points_en"]) & set(r["points_de"]), r["key"]


def test_what_was_only_seen_in_the_liga_or_reckoned_says_so():
    for r in army()["rules"]:
        text = " ".join([r["de"]] + r["points_de"])
        assert ("liga" in r["proof"]) == ("Team-Liga" in text) or r["key"] == "arabian_archer", r["key"]


def test_the_german_texts_use_the_games_names():
    # worker_knowledge_sheet.py stops the build at a word of our own (de.json own_words)
    d = army()
    own = {k: v for k, v in army_section.load("de.json")["own_words"].items() if not k.startswith("_")}
    texts = [r[k] for r in d["rules"] for k in ("title_de", "de")] + [p for r in d["rules"] for p in r["points_de"]]
    texts += [s["de"] for s in d["sections"]] + [w["de"] for w in d["words"]] + [de for _, de in army_section.PROOF.values()]
    for text in texts:
        for word in own:
            pattern = word[3:] if word.startswith("re:") else re.escape(word)
            assert not re.search(r"(?<![A-Za-zÄÖÜäöüß])" + pattern, text), (word, text[:80])


# entry -> (unit type, what the lexicon's tables give, how the German text names it)
NAMED = [
    ("arabian_cost", "71", "gold", 5, "Sklave 5 Gold"), ("arabian_cost", "72", "gold", 12, "Schleuderschütze 12"),
    ("arabian_cost", "73", "gold", 60, "Meuchelmörder 60"), ("arabian_cost", "70", "gold", 75, "arabischer Bogenschütze 75"),
    ("arabian_cost", "74", "gold", 80, "arabischer Schwertkämpfer 80"), ("arabian_cost", "75", "gold", 80, "arabischer Schwertkämpfer 80"),
    ("arabian_cost", "76", "gold", 100, "Feuerwerfer 100"),
    ("horse_archer", "74", "arrows", 8, "8 Pfeile"), ("horse_archer", "74", "bolts", 2, "2 Bolzen"),
    ("horse_archer", "74", "health", 10000, "10.000 Leben"), ("horse_archer", "74", "range", 54, "54 Felder"),
    ("arabian_swordsman", "75", "health", 20000, "20.000 Leben"), ("arabian_swordsman", "75", "arrows", 67, "67 Pfeile"),
    ("arabian_swordsman", "75", "bolts", 3, "3 Bolzen"), ("arabian_swordsman", "75", "ticks", 32, "32 Takte je Feld"),
    ("assassin_strength", "73", "arrows", 10, "10 Pfeile"), ("assassin_strength", "73", "bolts", 2, "2 Bolzen"),
    ("assassin_strength", "73", "building", 70, "70 je Schlag"),
    ("fire_thrower", "76", "health", 7000, "7.000 Leben"), ("fire_thrower", "76", "arrows", 6, "6 Pfeile"),
    ("fire_thrower", "76", "bolts", 1, "1 Bolzen"), ("fire_thrower", "76", "ticks", 24, "24 Takte je Feld"),
    ("fire_thrower", "76", "range", 11, "11 Felder"), ("slinger", "72", "range", 22, "22 Felder"),
    ("slinger", "72", "health", 9000, "9.000 Leben"), ("slinger", "72", "ticks", 12, "12 Takte je Feld"),
    ("arabian_archer", "70", "health", 12000, "12.000 statt 10.000 Leben"), ("arabian_archer", "70", "ticks", 12, "12 Takte je Feld"),
    ("european_archer", "22", "ticks", 12, "12 Takte je Feld"),
    ("portable_shield", "60", "arrows", 400, "400 Pfeile"), ("portable_shield", "60", "bolts", 134, "134 Bolzen"),
    ("portable_shield", "60", "gold", 5, "5 Gold"), ("portable_shield", "60", "ticks", 12, "12 Takte je Feld"),
    ("catapult", "39", "range", 75, "75 Felder"), ("catapult", "39", "gold", 150, "150 Gold"), ("catapult", "39", "crew", 2, "zwei Baumeister"),
    ("trebuchet", "40", "range", 85, "85 Felder"), ("trebuchet", "40", "health", 12000, "12.000 statt 10.000 Leben"),
    ("trebuchet", "40", "crew", 3, "drei Baumeister"), ("siege_tower", "58", "health", 240000, "240.000 Leben"),
    ("siege_tower", "58", "arrows", 160, "160 Pfeile"), ("siege_tower", "58", "bolts", 60, "60 Bolzen"), ("siege_tower", "58", "crew", 4, "vier Baumeister"),
    ("battering_ram", "59", "health", 150000, "150.000 Leben"), ("battering_ram", "59", "crew", 4, "vier Baumeister"),
    ("battering_ram", "59", "ticks", 32, "32 Takte je Feld"),
    ("fire_ballista", "77", "range", 54, "54 Felder"), ("fire_ballista", "77", "crew", 2, "zwei Baumeister"),
    ("spearman", "24", "ticks", 16, "16 statt 12 Takte"), ("spearman", "24", "arrows", 3, "3 Pfeile"),
    ("spearman", "24", "health", 10000, "10.000 Leben"), ("spearman", "24", "gold", 8, "8 Gold"),
    ("crossbowman", "75", "bolts", 3, "arabischer Schwertkämpfer 3"), ("crossbowman", "28", "bolts", 8, "Ritter 8"),
    ("crossbowman", "27", "bolts", 12, "Schwertkämpfer 12"), ("crossbowman", "25", "bolts", 17, "Pikenier 17"),
    ("crossbowman", "24", "bolts", 1, "Lanzenträger und Bogenschütze 1"), ("crossbowman", "22", "bolts", 1, "Lanzenträger und Bogenschütze 1"),
    ("crossbowman", "23", "range", 54, "54 Felder"), ("swordsman", "27", "health", 25000, "25.000 Leben"),
    ("swordsman", "27", "melee", 100, "100 je Takt"), ("swordsman", "27", "ticks", 40, "40 Takte je Feld"),
    ("swordsman", "27", "arrows", 167, "167 Pfeile"), ("swordsman", "27", "bolts", 12, "12 Bolzen"),
    ("maceman", "26", "health", 15000, "15.000 Leben"), ("maceman", "26", "melee", 75, "75 je Takt"), ("maceman", "26", "ticks", 12, "12 statt 40 Takte"),
    ("maceman", "26", "arrows", 15, "15 Pfeile"), ("maceman", "27", "arrows", 167, "sind es 167"),
    ("knight", "28", "melee", 80, "80 je Takt"), ("knight", "28", "arrows", 134, "bei Pfeilen sind es 134"),
    ("pikeman", "25", "health", 50000, "50.000 Leben"), ("pikeman", "25", "arrows", 50, "50 Pfeile"), ("pikeman", "25", "bolts", 17, "17 Bolzen"),
    ("pikeman", "25", "melee", 20, "20 je Takt"), ("pikeman", "25", "ticks", 24, "24 Takte je Feld"),
    ("pikeman", "28", "arrows", 134, "Ritter (134)"), ("pikeman", "27", "arrows", 167, "Schwertkämpfer (167)"),
    ("pikeman", "75", "arrows", 67, "arabische Schwertkämpfer (67)"),
    ("engineer_and_tunneler", "5", "arrows", 2, "2 Pfeile"), ("engineer_and_tunneler", "5", "melee", 25, "25 je Takt"),
    ("engineer_and_tunneler", "30", "gold", 30, "Baumeister: 30 Gold"),
    ("ladderman", "29", "gold", 4, "4 Gold"), ("ladderman", "29", "arrows", 5, "5 Pfeile"), ("ladderman", "29", "bolts", 2, "2 Bolzen"),
    ("ladderman", "29", "ticks", 12, "12 Takte je Feld"),
    ("european_cost", "29", "gold", 4, "Leiterträger 4"), ("european_cost", "37", "gold", 10, "Mönch 10"),
    ("european_cost", "30", "gold", 30, "Baumeister und Tunnelbauer 30"), ("european_cost", "5", "gold", 30, "Baumeister und Tunnelbauer 30"),
    ("horse_archer", "74", "shot", 78, "Ein ganzer Schuss dauert 78 Takte"), ("slinger", "72", "shot", 57, "Ein ganzer Schuss dauert 57 Takte"),
    ("slinger", "74", "shot", 78, "berittener Bogenschütze 78"), ("slinger", "70", "shot", 90, "arabischer Bogenschütze 90"),
    ("slinger", "22", "shot", 129, "Bogenschütze 129"), ("slinger", "23", "shot", 228, "Armbrustschütze 228"),
    ("crossbowman", "23", "shot", 228, "228 Takte"), ("arabian_archer", "70", "shot", 90, "90 statt 129 Takte"),
    ("european_archer", "22", "shot", 129, "129 statt 90 Takte"), ("siege_tower", "27", "arrows", 167, "Schwertkämpfer (167)"),
    ("siege_tower", "27", "arrows", 167, "Schwertkämpfer (167)"), ("siege_tower", "60", "arrows", 400, "Schild (400)"),
    ("against_the_snake", "75", "arrows", 67, "67 Pfeile"),
]


@pytest.mark.parametrize("entry, unit, what, value, words", NAMED)
def test_a_number_in_an_entry_follows_from_the_tables(entry, unit, what, value, words):
    assert army_section.facts()[unit][what] == value
    assert words in german(entry)


def test_siege_engines_take_half_of_arrows_and_bolts():
    """processEntityDamageToUnit @ 00531920 lines 129-158 and 311-313 (checker 9, P9-23); part 3 of the page says it, too."""
    f = army_section.facts()
    assert {k: (f[k]["arrows"], f[k]["bolts"]) for k in army_section.SIEGE} == {
        "39": (67, 14), "40": (120, 24), "41": (17, 14), "58": (160, 60), "59": (100, 38), "60": (400, 134), "61": (10, 7), "77": (40, 40)}
    assert {k for k in f if f[k]["arrows"] > f["58"]["arrows"]} == {"27", "60"}  # only swordsman and shield stand more arrows than the siege tower
    fear = army_section.load("fear_factor.json")["levels"]
    combat = dict(zip(fear["order"], fear["combat"]["game"]))
    assert (combat[-5], combat[0], combat[5]) == (75, 100, 125)  # three quarters up to five quarters, the note under the unit table


def test_what_the_entries_say_about_who_beats_whom_and_who_climbs():
    units, f = army_section.load("units.json")["units"], army_section.facts()
    hit = lambda by, on: units[by]["melee_damage_to"][on]  # noqa: E731
    armoured = ("27", "28")
    assert {hit("73", on) for on in armoured} == {80} and {hit("75", on) for on in armoured} == {50} and {hit("26", on) for on in armoured} == {25}
    soldiers = [k for k in f if k not in army_section.SIEGE]
    # nobody hurts knights and European swordsmen as much as an assassin; nobody hits an assassin less than he hits an archer
    assert all([by for by in soldiers if hit(by, on) >= hit("73", on)] == ["73"] for on in armoured)
    assert all(hit(by, "73") >= hit(by, "22") for by in soldiers)
    assert {k for k in soldiers if f[k]["ladders"]} == {"22", "24", "26"}
    assert not any(f[k]["walls_ok"] for k in ("28", "74", "29")) and f["73"]["walls_ok"]
    assert [hit("28", on) for on in ("39", "41", "58", "59", "60", "61", "77")] == [80] * 7 and hit("28", "40") == 30
    assert max((f[k]["health"], k) for k in soldiers)[1] == "25" and max((f[k]["health"], k) for k in f)[1] == "58"
    stones = {k: army_section.hits(units[k]["values"]["DAT_BASE_HP"], units[k]["values"]["DAT_STONE_DAMAGE"]) for k in ("13", "3", "7", "8", "19")}
    assert stones == {"13": 1, "3": 2, "7": 2, "8": 2, "19": 2}  # apple farmer; woodcutter, quarry mason and worker, smith
    speed = {k: f[k]["ticks"] for k in f if f[k]["ticks"] and k != "67"}
    assert {k for k in speed if speed[k] == min(speed.values())} == {"28", "74"}  # knight and horse archer
    assert max((k for k in soldiers if k in speed), key=speed.get) == "27"  # the slowest on foot
    assert min((f[k]["gold"], k) for k in soldiers if k != "67") == (4, "29") and f["71"]["gold"] == 5


def test_a_bolt_hits_almost_everybody_harder():
    units, f = army_section.load("units.json")["units"], army_section.facts()
    value = lambda k, what: units[k]["values"][what]  # noqa: E731
    weaker = {k for k in f if value(k, "DAT_BOLT_DAMAGE") <= max(value(k, "DAT_ARROW_DAMAGE"), value(k, "DAT_STONE_DAMAGE"))}
    assert weaker == {"71", "29", "77"}  # slave, ladderman, fire ballista


def test_the_exceptions_the_entries_name():
    units = army_section.load("units.json")["units"]
    value = lambda k, what: units[k]["values"][what]  # noqa: E731
    others = {k: v for k, v in units["73"]["melee_damage_to"].items() if v != 80}
    assert (others["71"], others["72"], others["40"]) == (250, 250, 2) and not {"27", "28", "55", "22"} & set(others)
    assert [units["75"]["melee_damage_to"][k] for k in ("22", "24", "70", "72", "71", "27", "28", "55")] == [100, 100, 100, 150, 200, 50, 50, 100]
    lasts = lambda k: value(k, "DAT_BASE_HP") / units["28"]["melee_damage_to"][k]  # noqa: E731
    assert [lasts(k) for k in ("39", "40", "59", "58")] == [125, 400, 1875, 3000]  # ticks against one knight
    assert army_section.hits(value("28", "DAT_BASE_HP"), 10000 * 2 // 3) == 4  # processEntityDamageToUnit: a fire ballista's bolt
    assert army_section.hits(value("29", "DAT_BASE_HP"), value("29", "DAT_ARROW_DAMAGE") // 4) == 20  # a ladderman at the wall
    assert army_section.hits(value("60", "DAT_BASE_HP"), 1500) == 7  # a mangonel's stone on a shield
    assert [value(k, "DAT_BASE_HP") / (100 // 2) / 40 for k in ("22", "27")] == [5, 12.5]  # seconds in a fire thrower's flame
    assert value("1", "DAT_BASE_HP") / 100 == 25  # ticks a peasant lives on a burning tile
    assert max(units[k]["values"]["DAT_BASE_HP"] for k in ("22", "24", "25", "27", "28", "75")) > 30000  # a stone kills even a pikeman: he dies at once


def test_the_snake_fields_only_what_the_entry_lists():
    lords = army_section.load("ai_lords.json")
    names = ("SortieUnit", "DefUnit", "DefDiggingUnit", "RaidUnit", "AttDiggingUnit", "AttUnit", "SiegeEngine")
    types = {row["values"][1] for row in lords["fields"] if row["code"].startswith(names) and re.fullmatch(r"[A-Za-z]+(Ranged|Melee|Unit|\d|Patrol|Backup|SiegeDef|Main\d)", row["code"])}
    assert {t for t in types if t} == {22, 24, 70, 71, 72, 39}, types  # archer, spearman, Arabian archer, slave, slinger, catapult
    # the special men of an attack wave stand in fields of their own (checker 9, P9-03): 10 laddermen, 2 engineers, no tunnelers, no assassins
    extra = {code: next(row["values"][1] for row in lords["fields"] if row["code"] == "AttMax" + code) for code in ("Laddermen", "Engineers", "Tunnelers", "Assassins")}
    assert extra == {"Laddermen": 10, "Engineers": 2, "Tunnelers": 0, "Assassins": 0}
    assert "bis zu 10 Leiterträger und 2 Baumeister" in german("against_the_snake")
    units = army_section.load("units.json")["units"]
    light = ("22", "24", "70", "71", "72")
    assert {units["75"]["melee_damage_to"][k] for k in light} == {100, 150, 200} and {units[k]["melee_damage_to"]["75"] for k in light} == {10, 20}
    health = lambda k: units[k]["values"]["DAT_BASE_HP"]  # noqa: E731
    fights = health("75") / units["24"]["melee_damage_to"]["75"] / (health("24") / 100)
    assert fights == 10 and "einer neun Lanzenträger" in german("against_the_snake")  # the tenth spearman and he fall in the same tick
    assert army_section.hits(health("75"), units["75"]["values"]["DAT_STONE_DAMAGE"]) == 100


def test_how_near_an_enemy_may_be_is_told_the_same_way_in_every_part():
    """Checker 9, P9-01 and P9-02: 5 tiles hold only for a computer player's castle plan; farms and mines keep no distance, the stores 3 tiles."""
    here = german("enemies_stop_building")
    assert all(part in here for part in ("näher als 15 Felder", "30 in der Kampagne", "auch für Mauern", "nur 3 Felder", "Computergegner setzt die Mauern"))
    ground = " ".join(row["en"] for row in army_section.load("map_rules.json")["distance"])
    assert "closer than 30 fields" in ground and "or 15 (multiplayer and skirmish)" in ground and "have no distance rule" in ground
    placing = [text for part in army_section.load("castle_parts.json")["parts"] for text in json.dumps(part, ensure_ascii=False).split('", "') if "validateWallBuildPath)" in text]
    assert len(placing) == 8 and all("15" in text and "005029d0" in text for text in placing), placing
    for text in placing:
        five = re.search(r"(nearer than 5 tiles|näher als 5 Felder)", text).start()
        assert re.search(r"(A computer player sets|Ein Computergegner setzt)", text).start() < five


def test_a_shot_is_as_long_as_its_three_animations():
    frames = json.load(io.open(os.path.join("data", "research", "worker_states", "unit_frames_by_state.json"), encoding="utf-8"))
    units, shots = army_section.load("units.json")["units"], army()["shot_ticks"]
    for key, parts in shots.items():
        if key.startswith("_"):
            continue
        rows = [a for a in frames[units[key]["code_name"]] if a.get("sequences") and a.get("ticks_per_step")]
        length = [(a["states"], len(a["sequences"][0]) * a["ticks_per_step"]) for a in rows]
        for state, part in zip(("US_RELOAD_WEAPONUnk", "US_AIM_WEAPONUnk", "US_FIRE_WEAPONUnk"), parts):
            # the horse archer runs through all three inside his reload state
            assert part in [n for states, n in length if (state if key != "74" else "US_RELOAD_WEAPONUnk") in states], (key, state, part)
    # HorseArcher_DoShooting @ 00575820 line 128: his arrow leaves at picture 0x1b of the third part
    third = next(a for a in frames["UT_A_HARCHER"] if a["key"] == "shoot_3")
    leaves = sum(shots["74"][:2]) + third["table_values"][0].index(0x1B) * third["ticks_per_step"]
    assert leaves == 54 and "rund 54 Takte" in german("horse_archer")


def test_what_a_slingers_stone_does_beside_an_arrow_counted_over_all_soldiers():
    """Checker 9, P9-26: the list of whom he hurts more was taken from examples."""
    units, f = army_section.load("units.json")["units"], army_section.facts()
    soldiers = [k for k in f if k not in army_section.SIEGE and f[k]["gold"]]
    stone, arrow = ({k: units[k]["values"][name] for k in soldiers} for name in ("DAT_STONE_DAMAGE", "DAT_ARROW_DAMAGE"))
    assert {k for k in soldiers if stone[k] == arrow[k]} == {"27", "28", "30", "5"}  # swordsman, knight, engineer, tunneler
    assert {k for k in soldiers if stone[k] > arrow[k]} == {"29"}  # the ladderman, the only one a stone hurts more
    ratio = {k: stone[k] * f["22"]["shot"] / (arrow[k] * f["72"]["shot"]) for k in soldiers}  # over time, if every shot hits
    assert {k for k in soldiers if ratio[k] < 1} == {"37", "70", "73", "74", "76"}  # monk, Arabian archer, assassin, horse archer, fire thrower
    assert min(ratio["27"], ratio["28"]) > 2
    for words in ("gegen Ritter, europäische Schwertkämpfer, Baumeister und Tunnelbauer gleich stark", "mehr als doppelt so viel",
                  "Weniger nur an Mönchen, Feuerwerfern, Meuchelmördern, arabischen und berittenen Bogenschützen"):
        assert words in german("slinger")


def test_the_pace_of_a_mixed_group_and_whom_a_bolt_hurts_most():
    """Checker 9, P9-30 and P9-32. In a mixed group the pace value of the slowest counts and nobody who asks isMatchingSpeed runs."""
    units, f, run = army_section.load("units.json")["units"], army_section.facts(), army_section.load("army_rules.json")["run"]["units"]
    value = lambda k, name: units[k]["values"][name]  # noqa: E731
    group = lambda *kinds: army_section.ticks_a_tile(max(value(k, "DAT_UNIT_MOVEMENT_SPEED_ARRAY") for k in kinds), 0)  # noqa: E731
    assert [group("26", "22"), group("28", "22"), group("74", "22"), group("26", "25"), group("26", "75"), group("26", "27")] == [16, 16, 16, 24, 32, 40]
    # everybody who runs on a plain order: ten kinds stop it in a mixed group, shield and siege tower do not ask
    assert {k for k in run if run[k]["run"]} == {"5", "22", "26", "28", "29", "39", "70", "71", "72", "74"} | {"58", "60"}
    assert f["60"]["ticks"] == f["26"]["ticks"] == f["71"]["ticks"] == 12
    for words in ("16 Takte je Feld statt 12 oder 10,7", "mit Pikenieren sind es 24", "mit arabischen Schwertkämpfern 32, mit europäischen 40", "innerhalb einer halben Sekunde"):
        assert words in german("mixed_groups")
    gain = {k: value(k, "DAT_BOLT_DAMAGE") / value(k, "DAT_ARROW_DAMAGE") for k in f}
    assert sorted(gain, key=gain.get)[-3:] == ["27", "28", "75"] and min(gain[k] for k in ("27", "28", "75")) > 14


def test_what_a_stone_takes_off_ones_own_wall():
    """Checker 9, P9-25: the damage is 0, but 20 height go off a tile above 60 while it has no damage (processDamageToBuilding @ 00516b80 lines 82-87)."""
    def after(height, stones):
        for _ in range(stones):
            height -= 20 if height > 60 else 0
        return height

    assert [after(60, 5), after(90, 1), after(90, 2), after(90, 9), after(98, 9)] == [60, 70, 50, 50, 58]
    assert "nehmen die ersten zwei Steine auf dasselbe Feld aber je 20 Höhe" in german("shots_over_walls")
    rule = next(m for m in army_section.load("siege_rules.json")["missile_rules"] if "of the own team" in m["en"])
    assert "90, 70, 50" in rule["en"] and "90, 70, 50" in rule["de"]


def test_what_never_burns_and_what_the_assassin_does_to_the_lord():
    fire = army_section.load("fire_rules.json")["flammability"]["groups"]
    burns = {t for g in fire if g["factor"] for t in g["types"]}
    grounds = next(set(g["types"]) for g in fire if g["factor"] == 4)
    kinds = {n: army_section.load("buildings_spec.json")["buildings"][n]["bt"] for n in (
        "Stockpile", "Pitch rig", "Well", "Water pot", "Round Tower", "Square Tower", "Large stone gatehouse", "Small stone gatehouse", "Granary", "Hovel")}
    assert {n for n, t in kinds.items() if t in burns} == {"Granary", "Hovel"}  # everything else named here never burns
    assert grounds == {53, 55, 56, 57, 58, 59} and "Eigene Leute verschont sie nicht" in german("fire_thrower")
    units, f = army_section.load("units.json")["units"], army_section.facts()
    lord = {k: units[k]["melee_damage_to"]["55"] for k in f if k not in army_section.SIEGE}
    assert (lord["73"], lord["28"], lord["27"], lord["75"], lord["26"], lord["37"], f["37"]["gold"]) == (80, 80, 100, 100, 75, 50, 10)
    assert "50 für nur 10 Gold" in german("assassin_strength")


def test_the_table_has_every_unit_the_page_can_recruit():
    f = army_section.facts()
    assert set(army_section.ARAB + army_section.FOOT + army_section.SIEGE) == set(f) - {"67"}  # the war dogs of a cage take no orders
    assert (f["59"]["building"], f["59"]["wall"], f["23"]["building"], f["23"]["wall"]) == (50, 50, 4, 2)
    assert (f["30"]["ticks"], f["5"]["ticks"], f["40"]["ticks"], f["41"]["ticks"], f["61"]["ticks"]) == (16, 12, None, None, None)


def test_the_slowest_blow_at_a_wall_is_the_arabian_swordsmans():
    d, f = army(), army_section.facts()
    blows = {k: t for k, t in d["wall_blow_ticks"].items() if not k.startswith("_")}
    a_tick = {k: f[k]["wall"] / t for k, t in blows.items()}
    assert min(a_tick, key=a_tick.get) == "75" and f["75"]["wall"] == max(f[k]["wall"] for k in a_tick)
    assert (blows["75"], blows["27"], blows["26"], blows["73"]) == (176, 60, 48, 93)


def test_the_stockpile_does_not_burn_and_the_stores_beside_it_do():
    burns = {t: g["factor"] for g in army_section.load("fire_rules.json")["flammability"]["groups"] for t in g["types"]}
    assert 10 not in burns and {1, 11, 19} <= set(burns)  # stockpile; hovel, armoury, granary
    assert {burns[t] for t in (12, 13, 14, 15, 16)} <= {1, 5} and burns[53] == 4  # the workshops; the campfire place


def test_market_prices_named_in_the_entries():
    price = {g["name_en"]: g for g in army_section.load("goods.json")["goods"]}
    one = {n: (g["buy_game"] / 5, g["sell_game"] / 5) for n, g in price.items()}
    dear = ("Crossbows", "Maces", "Swords", "Metal Armor")
    assert {one[n] for n in dear} == {(58, 30)} and [one[n] for n in ("Pikes", "Bows", "Leather Armor", "Spears")] == [(36, 18), (31, 15), (25, 12), (20, 10)]
    assert max(v[1] for n, v in one.items()) == 30 and one["Ale"][0] == 20 and one["Iron"][0] == 45


def test_what_the_workshops_earn():
    w = army_section.workshops()
    earn = lambda far, kind: sorted(w, key=lambda good: -w[good]["earns"][far][kind])  # noqa: E731
    assert all(earn(far, 0)[0] == "Metal Armor" for far in army_section.FAR)
    near = army_section.workshops(range(0, 21))  # counted with the material's own price the crossbow is ahead up to 7 tiles
    best = [max(near, key=lambda good: near[good]["earns"][far][1]) for far in range(0, 21)]
    assert best == ["Crossbows"] * 8 + ["Metal Armor"] * 13 and "höchstens 7 Felder" in german("workshops")
    assert (w["Swords"]["making"], w["Metal Armor"]["making"]) == (1044, 512)
    assert all(abs(w[good]["earns"][far][2]) < 1e-9 for good in ("Metal Armor", "Maces", "Swords") for far in army_section.FAR)  # bought iron: 45 = 1.5 x 30
    assert earn(0, 0)[1] == "Crossbows" and earn(5, 0)[:4] == ["Metal Armor", "Maces", "Swords", "Crossbows"]
    # from the armoury straight to the stockpile beside it: one load is one way there and one back (checker 9, P9-17)
    assert [round(w["Metal Armor"]["earns"][far][0]) for far in army_section.FAR] == [77, 66, 55, 42]
    assert [round(w["Crossbows"]["earns"][far][0]) for far in army_section.FAR] == [63, 45, 31, 21]


def test_what_the_fear_factor_makes_of_bought_iron():
    """ComputeGoodsProduced @ 00530d70 lines 13-36: 100 at least, 50 more in a skirmish, all above 100 is extra (checker 9, P9-16)."""
    f = army_section.load("fear_factor.json")["levels"]
    productivity = dict(zip(f["order"], f["productivity"]["game"]))
    pieces = {level: 1 + (max(100, p) + 50 - 100) / 100 for level, p in productivity.items()}
    assert pieces[0] == pieces[5] == army_section.load("army_rules.json")["workshops"]["pieces"] == 1.5 and pieces[-5] == 2.0
    assert [round(pieces[-level] * 30 - 45) for level in range(6)] == [0, 3, 6, 9, 12, 15]
    assert "Jeder Punkt Angstfaktor unter null bringt 3 Gold je Runde, bei −5 sind es 15" in german("workshops")


def test_what_is_lost_when_the_stockpile_is_torn_down_at_the_start():
    """One piece in all every 4 ticks, the wood first (UpdateStockpile @ 00412360 line 25, checker 9, P9-15), at 40 ticks a second."""
    start = army_section.load("game_rules.json")["start_goods"]["types"][0]["goods"]
    assert start["wood"] == 100 and 40 // 4 == 10 and start["wood"] * 4 == 10 * 40
    text = german("stockpile_place")
    assert "alle 4 Takte ein Stück, erst das Holz, dann der Stein" in text and "nach 1 Sekunde 10 Holz da, nach 10 Sekunden alle 100" in text
    for name in ("buildings_spec.json", "buildings/stockpile.json", "pages/stockpile.json", "de.json"):
        raw = io.open(os.path.join(army_section.DATA, *name.split("/")), encoding="utf-8").read()
        assert "one piece of each start good" not in raw and "one piece in all moves into a stockpile place" in raw, name


def test_the_numbers_about_people_and_ale():
    p = army_section.load("popularity_rules.json")
    clock, steps = p["arrivals"]["clock"], p["arrivals"]["skirmish"]
    way = clock["max"] - clock["start"]
    comes = lambda popularity: way / steps[popularity // 5]  # noqa: E731
    assert [comes(95), comes(100), comes(50)] == [50, 50, 200] and comes(94) > 50 and 24000 / comes(95) == 480
    assert way / -min(steps) == 250 and 24000 / 250 == 96 and clock["camp_limit"] == 24
    small, large = p["arrivals"]["scenario_small"], p["arrivals"]["scenario_large"]  # the campaign: up to 100 people, more than 100
    assert (way / max(large), way / max(small), way / -min(small), way / -min(large)) == (100, 200, 100, 100) and p["arrivals"]["large_town_above"] == 100
    a = p["ale"]
    a_barrel = a["ale_rate"] * a["flagons_per_ale"]
    assert a["per_inn"] / 100 == 30 and a_barrel == 5760 and round(8 * a["month_ticks"] / a_barrel, 1) == 1.1
    assert 3 < 4 / (8 * a["month_ticks"] / a_barrel) < 4  # months four barrels last eight inns
    assert max(row[2] for part in p["parts"] if part["key"] == "ale" for row in part["rows"]) * 4 / 100 == 8


def test_what_pits_and_ditches_cost_and_who_works_in_threes():
    building = lambda name: army_section.load("buildings/%s.json" % name)  # noqa: E731
    assert building("killing_pit")["cost"]["game"] == [6, 0, 0, 0, 0] and building("pitch_ditch")["cost"]["game"] == [0, 0, 0, 1, 0]
    assert "1 Pech für je vier Felder" in german("defence_kit")  # pitchDitchCounterTo4, processPlacementResourceLossForBuildingType @ 0041bfd0
    names = [f[:-5] for f in os.listdir(os.path.join("data", "research", "shc_wiki", "buildings")) if f.endswith(".json")]
    men = {n: (building(n).get("employees") or {}).get("game") for n in names}
    assert {n for n in men if men[n] == 3} == {"quarry", "mill", "water_pot"} and {n for n in men if men[n] == 2} == {"iron_mine"}
    assert max(v for v in men.values() if v) == 3 and "eine Eisenmine zwei, Steinbruch, Mühle und Wassertrog je drei" in german("sleeping_buildings")


KIND = {"catapult": (0x38, 7, 3, 0.08), "trebuchet": (0x82, 0, 30, 0.14)}  # start height, micro steps ahead, angle downhill, time step
WALLS = {"Low Wall": 60, "Stone Wall": 90, "Crenulated Wall": 98}


def single(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def lowest_over(kind, tiles, short=0, lift=0):
    """tile -> how low a stone flies over it on its way to a target so many tiles off on level ground (initializeProjectileVelocities @ 00403a20,
    computeVelocity @ 00402da0, moveProjectileEntity @ 004084a0; start: shootProjectile @ 00532700). `short`, `lift`: the scatter of the aim, in
    micro units short of the target and above the ground."""
    start, ahead, angle, step = KIND[kind]
    way, turn = tiles * 8 - ahead - short, angle * 3.1415926535 / 180
    speed = int(math.sqrt((9.812 * (2 * way) ** 2 / math.cos(turn) ** 2) / (math.tan(turn) * 2 * way + (start - lift) // 4)))
    x, gone, high, t, low = 4 + ahead, 0, 0, single(step), {}
    while gone < way:
        goal = int(speed * math.cos(turn) * t * 0.25)
        rise = int(2.0 * (speed * math.sin(turn) * t - 4.906 * t * t))
        a_step, height = int((rise - high) / (goal - gone)) if goal > gone else 0, high
        while gone < goal:
            gone, x, height = gone + 1, x + 1, height + a_step
            if gone <= way:
                low[x // 8] = min(low.get(x // 8, 10**6), start + height)
        high, t = rise, single(t + single(step))
    return low


def test_over_which_walls_a_stone_gets():
    parts = {p["name_en"]: p for p in army_section.load("castle_parts.json")["parts"]}
    for name, high in WALLS.items():
        assert next(r for r in parts[name]["rows"] if r["what_en"] == "height added")["en"].startswith("+%d" % high)
    clears = lambda kind, tiles, wall: {n for n in range(1, tiles) if lowest_over(kind, tiles).get(n, 0) >= WALLS[wall]}  # noqa: E731
    assert all({4, 5} <= clears("catapult", far, "Low Wall") for far in range(15, 76)) and not {4, 5} <= clears("catapult", 14, "Low Wall")
    first = {wall: min(far for far in range(6, 76) if clears("catapult", far, wall)) for wall in ("Stone Wall", "Crenulated Wall")}
    assert first == {"Stone Wall": 55, "Crenulated Wall": 65}
    nearest = {wall: min(min(clears("catapult", far, wall)) for far in range(first[wall], 76)) for wall in first}
    assert nearest == {"Stone Wall": 15, "Crenulated Wall": 20}  # so far in front of the catapult the high wall has to stand
    assert "mindestens 15 Felder weit weg steht und das Ziel mindestens 55" in german("shots_over_walls") and "erst ab 20 und 65" in german("shots_over_walls")
    assert all(1 in clears("trebuchet", far, wall) for far in range(6, 86) for wall in WALLS)


def test_how_many_stones_of_a_catapult_clear_the_low_wall_in_front_of_it():
    """setRandomShootLocation @ 005330a0 lines 54-67: 96 micro units too far to 31 too short, 48 lower to 15 higher, never below height 8 of the map
    (every fourth of these equally likely cases; the rare second stage of spread_rules.json is left out)."""

    def share(tiles, ground):
        cases = [(short, max(lift, 8 - ground)) for short in range(-95, 32, 4) for lift in range(-47, 16, 4)]
        low = {case: lowest_over("catapult", tiles, *case) for case in set(cases)}
        return sum(all(low[case].get(n, 0) >= WALLS["Low Wall"] for n in (4, 5)) for case in cases) / len(cases)

    assert all(0.7 < share(15, ground) < 0.81 for ground in (8, 60)) and all(share(far, ground) > 0.96 for far in (20, 30, 75) for ground in (8, 60))
    assert "ab 20 Feldern fast jeder Stein" in german("shots_over_walls") and "bei 15 Feldern rund drei von vier" in german("shots_over_walls")


def test_from_where_an_assassin_gets_onto_the_high_wall():
    """Checker 9, P9-07: from wall to wall 16 up at most (updatePathLinkageLayerBasedOnBuildingsUnk @ 004999c0), but onto a tower or gatehouse at any height."""
    up = {wall: high - WALLS["Low Wall"] for wall, high in WALLS.items()}
    assert up["Stone Wall"] > 16 and up["Crenulated Wall"] > 16 and up["Stone Wall"] - 20 <= 16  # the first hit takes 20 (processDamageToBuilding @ 00516b80)
    text = german("against_assassins")
    assert all(part in text for part in ("höchstens 16 hoch", "darf keinen Turm und kein Torhaus berühren", "Eckfeld eines Turms", "bündig in der hohen Mauer", "nimmt ihm 20 von der Höhe"))


def test_how_long_a_stroke_at_an_enemys_moat_lasts():
    frames = json.load(io.open(os.path.join("data", "research", "worker_states", "unit_frames_by_state.json"), encoding="utf-8"))
    stroke = {}
    for unit in ("UT_A_SLAVE", "UT_E_ARCHER", "UT_E_ENGINEER"):
        a = next(a for a in frames[unit] if a["key"].startswith("us_dig_field101"))
        stroke[unit] = len(a["sequences"][0]) * a["ticks_per_step"]
    assert stroke == {"UT_A_SLAVE": 48, "UT_E_ARCHER": 64, "UT_E_ENGINEER": 64}
    assert "nur 48 Takte" in german("moat") and "jeder 64 Takte lang" in german("moat")


def test_the_page_shows_the_part_without_anybodys_name():
    page = io.open(os.path.join("docs", "research", "Worker_Knowledge.html"), encoding="utf-8").read()
    start = page.index("<section id='s124'>")
    part = page[start : page.index("Zwei Taktiken erfahrener Spieler", start)]  # stacking and seasoning follow (tactics_section.py)
    assert "11. Armee, Strategie und Taktik" in part
    for r in army()["rules"]:
        for text in [r[f] for f in ("title_de", "de", "title_en", "en")] + r["points_de"] + r["points_en"]:
            assert html.escape(text) in part or html.escape(text, quote=False) in part, (r["key"], text[:60])
    assert "Daniel" not in part and "Daniel" not in json.dumps(army(), ensure_ascii=False)


def test_the_file_is_the_one_the_page_is_built_from():
    raw = io.open(os.path.join("data", "research", "shc_wiki", "army_rules.json"), encoding="utf-8").read()
    assert json.loads(raw)["date"] == "25.12.2026"


def shot(speed, step, tiles, high):
    """Heights of a straight shot above flat ground after each micro step (eight a tile), reckoned like the game: angle math_atan_1 @ 00402c50,
    start initializeProjectileVelocities @ 00403a20, flight moveProjectileEntity @ 004084a0. It starts `high` + 30 up and is aimed 30 up."""
    d, q = (tiles * 8 - 1) * 4.0, speed * speed
    root = q * q / (96.275344 * d * d) - 2 * q * int(-high / 2) / (d * d * 9.812) - 1.0
    angle = 45
    if root >= 0:
        flat = q / (d * 9.812)
        angle = min(int(math.degrees(math.atan(flat + side * math.sqrt(root))) + 0.4999) for side in (-1, 1))
    across, up = single(speed * math.cos(math.radians(angle))), single(speed * math.sin(math.radians(angle)))
    t, gone, last, heights = single(step), 0, 0, []
    while not heights or heights[-1] >= 0:
        way, rise = int(across * t * 0.25), int(2.0 * (up * t - 4.906 * t * t))
        for i in range(1, way - gone + 1):
            heights.append(high + 30 + last + i * int((rise - last) / (way - gone)))
        gone, last, t = way, rise, single(t + single(step))
    return heights


MAN, SHIELD = 42, 90  # processEntityDamageToUnit @ 00531920 lines 141-157: so far above the ground each is hit
WEAPONS = {"arrow": (125, 0.18, 54), "bolt": (125, 0.20, 54), "sling stone": (100, 0.20, 22)}


def way(dx, dy):
    """The tiles, seen from the heap on (dx, dy), a shot from the middle of tile (0, 0) flies over after each micro step
    (initializeProjectileVelocities @ 00403a20 lines 24-88, updateEntityMicroMovement @ 00402ae0)."""
    x, y, long, short = 4, 4, 8 * max(abs(dx), abs(dy)), 8 * min(abs(dx), abs(dy))
    sx, sy, along_x, error, tiles = (1 if dx >= 0 else -1), (1 if dy >= 0 else -1), abs(dx) >= abs(dy), 2 * short - long, []
    for _ in range(long + 12):
        aside = error > 0
        x, y = x + sx * (along_x or aside), y + sy * (aside or not along_x)
        error += 2 * short - (2 * long if aside else 0)
        tiles.append(((x >> 3) - dx, (y >> 3) - dy))
    return tiles


def first_hit(heights, tiles, shield):
    """man or shield: whom the shot hits first when men stand on the heap's tile and a shield with the largest number on `shield`. On its own
    tile the shot asks the units in the order of their numbers, then the big engines on the four diagonal neighbours
    (processEntityHitBuildingOrUnit @ 00407190 lines 142-182)."""
    for h, (x, y) in list(zip(heights, tiles))[-40:]:
        if h < 0:
            return None
        if (x, y) == (0, 0) and h <= MAN:
            return "man"
        beside = abs(x - shield[0]) == 1 and abs(y - shield[1]) == 1
        if ((x, y) == shield or beside) and h <= SHIELD:
            return "shield"
    return None


def test_a_shield_in_the_heap_catches_the_shots_that_come_at_a_slant():
    text = german("heap_and_shield")
    for weapon, (speed, step, reach) in WEAPONS.items():
        # every direction of flight (a tile ends 4 steps before and 3 behind its middle, so it matters); x and y may be exchanged, half the circle is enough
        places = sorted({(a * x, b * y) for x in range(4, reach + 1) for y in range(x + 1) if math.hypot(x, y) <= reach for a in (1, -1) for b in (1, -1)})
        ways, hits, ground = {p: way(*p) for p in places}, {"row": [], "slant": [], "between": []}, {"row": [], "slant": [], "between": []}
        for high in (0, 60, 90, 150, 200):
            heights = {tiles: shot(speed, step, tiles, high) for tiles in range(4, reach + 1)}
            for p in places:
                angle = math.degrees(math.atan2(min(map(abs, p)), max(map(abs, p))))
                hit = first_hit(heights[max(map(abs, p))], ways[p], (0, 0))
                if hit:
                    band = "row" if angle < 15 else "slant" if angle >= 22 else "between"
                    hits[band].append(hit == "shield")
                    if not high:
                        ground[band].append(hit == "shield")
        told = ground if weapon == "sling stone" else hits  # slingers mostly stand on the ground, and for their stones the height matters
        share = {k: sum(v) / len(v) for k, v in told.items()}
        of_all = sum(h for v in told.values() for h in v) / sum(len(v) for v in told.values())
        assert min(share["slant"], sum(hits["slant"]) / len(hits["slant"])) > 0.985, (weapon, share)
        if weapon == "sling stone":
            assert 0.55 < of_all < 0.6 and share["row"] < 0.03, (of_all, share)
        else:
            assert 0.73 < of_all < 0.77 and round(10 * share["row"]) == 4, (weapon, of_all, share)
    for part in ("rund drei Viertel aller Pfeile und Bolzen", "gut die Hälfte der Schleudersteine, die vom Boden kommen", "ab 22 Grad Schräge praktisch jeden", "unter 15 Grad",
                 "4 von 10 Pfeilen und Bolzen", "von Schleudersteinen vom Boden fast keinen", "bis 54, Schleudersteine bis 22"):
        assert part in text, part


def test_a_shield_one_tile_in_front_catches_the_shots_along_a_row_too():
    for weapon, (speed, step, reach) in WEAPONS.items():
        for high in (0, 64, 92, 128, 150, 180, 200, 296):
            for tiles in range(4, reach + 1):
                assert first_hit(shot(speed, step, tiles, high), way(tiles, 0), (-1, 0)) != "man", (weapon, high, tiles)
    assert "Ein Feld davor, zu den Schützen hin" in german("heap_and_shield")


def test_how_long_a_woodcutter_saws_is_told_like_measured():
    """Code: 4 x 48 calls and 3 runs of the hut animation, 96 steps of 4 building updates; measured on 25.12.2026: 1,339 to 1,358 ticks a load."""
    page = json.dumps(army_section.load("pages/woodcutter_hut.json")["building"]["production"])
    assert "sawing 4 x 48 calls + 3 runs of the hut animation (96 steps, one step every 4 building updates" in page
    assert 4 * 48 + 3 * 96 * 4 == 1344 and "1.350 das Sägen" in german("stockpile_place")


def test_the_quarry_sets_the_limit_for_stone():
    """Code: one stone per finished cycle, only with all three masons, only below 47 on the pile - so no way makes it faster. Measured on
    25.12.2026 at 25 quarries: middle gap between two stones 254 ticks, the first after 1,066 to 2,468, 604 broken and 435 fetched."""
    page = json.dumps(army_section.load("pages/quarry.json"))
    assert "+1 stone to the quarry pile per finished mason animation (anim), only with all 3 masons; new cycle only while pile stone < 47" in page
    tether = json.dumps(army_section.load("pages/ox_tether.json"))
    assert "base 8, +50 productivity outside game mode GM_SOLITARY" in tether and 8 * 150 // 100 == 12
    text = german("stockpile_place")
    assert [round(n, -1) for n in (254, 1066, 2468)] == [250, 1070, 2470] and round(100 * 435 / 604) == 72
    for part in ("rund alle 250 Takte einen Stein, schneller geht es nicht", "1.100 bis 2.500 Takte nach dem Bau", "72 % davon abgeholt", "Ochsenführer", "Aus 8 Steinen am Joch werden im Gefecht 12"):
        assert part in text, part


def test_how_far_the_stockpile_may_be_from_the_iron():
    """UpdateIronMine @ 0041cc70 gives the mine its own pace (1,695 ticks measured on the PC at 7 to 54 tiles, register L37); in the six records
    of 25.12.2026 the middle round of a mine took 1,681 ticks at 48-51 tiles, 1,910 at 58-60, 2,084 at 61-70."""
    text = german("stockpile_place")
    assert [round(x, -2) for x in (1681, 1695, 1910, 2084)] == [1700, 1700, 1900, 2100]
    for part in ("rund alle 1.700 Takte eine Ladung", "Bis etwa 50 Felder", "bei 58 bis 60 Feldern rund 1.900 Takte", "darüber rund 2.100"):
        assert part in text, part


def test_ways_over_a_low_wall_and_a_high_one():
    """Every sentence of the entry, run through the game's own search for ways."""
    text, stone, low = german("against_assassins"), assassin_ways.castle(False), assassin_ways.castle()
    assert assassin_ways.gets_in(stone) and not assassin_ways.gets_in(low) and "hält Meuchelmörder auf" in text
    assert not assassin_ways.gets_in(stone, climb=False)
    assert assassin_ways.gets_in(assassin_ways.castle(gap=(30, 9))) and "Eine Lücke genügt" in text
    for size, high in ((3, 0x128), (4, 0x94), (5, 0xB4), (6, 0xC0)):
        beside = [(27, 9), (28 + size, 9)]
        for out, moat, inside in ((0, False, False), (1, False, True), (2, False, True), (0, True, False), (1, True, False), (2, True, False)):
            m = assassin_ways.castle(False)
            m.tower(28, 10 - out, size, 1, high)
            m.wall([p for p in assassin_ways.ring(m, 19, 9, 41, 31) if not m.bld[p] and not (28 <= p[0] < 28 + size and p[1] == 9) and not (moat and p in beside)], 0x3C)
            for p in beside if moat else ():
                m.logic[p] = assassin_ways.MOAT
            assert assassin_ways.gets_in(m) == inside, (size, out, moat)
    assert "außen bündig in der hohen Mauer" in text and "Ein Feld fertiger Burggraben zwischen Wall und Turm schließt die Stelle" in text
    gate = assassin_ways.castle()
    gate.gatehouse(28, 8, 5, 1)
    assert assassin_ways.gets_in(gate) and "keinen Turm und kein Torhaus berühren" in text
    hit = assassin_ways.castle()
    hit.height[30, 10] -= 20
    hit.damage[30, 10] = 20
    assert assassin_ways.gets_in(hit) and "nimmt ihm 20 von der Höhe" in text
    merlons = assassin_ways.Map()
    for box in ((20, 10, 40, 30), (19, 9, 41, 31)):
        merlons.crenel(assassin_ways.ring(merlons, *box))
    assert assassin_ways.gets_in(merlons) and "Zwei Zinnenwälle hintereinander halten sie nicht auf" in text
    dug = assassin_ways.castle(False)
    for p in assassin_ways.ring(dug, 19, 9, 41, 31):
        dug.logic[p] = assassin_ways.MOAT
    assert not assassin_ways.gets_in(dug) and "Auch ein fertiger Burggraben direkt vor der Mauer" in text


def test_shots_upwards():
    """setRandomShootLocation (spread_rules.json): the chance to spread is the height / 300, one and a half times that from 75 up."""
    rule = army_section.load("spread_rules.json")["sections"][0]["rules"][1]["en"]
    assert "height difference / 300 (x 1.5 from 75 up" in rule
    share = {high: round(100 * high * (1.5 if high >= 75 else 1) / 300) for high in (30, 60, 100, 150)}
    assert "bei {} Höhe {} %, bei {} {} %, bei {} {} %, bei {} {} %".format(*[x for pair in share.items() for x in pair]) in german("on_the_wall")
    assert "zählt nur ein Drittel des Schadens (beim Ballistenbolzen die Hälfte)" in german("on_the_wall")


def test_what_a_stone_does_to_a_building():
    stones = {m["what"]: (m["direct"], m["around"]) for m in army_section.load("siege_rules.json")["missiles"]}
    for name in ("catapult", "trebuchet"):
        direct, around = stones[name]
        assert "{} am getroffenen Gebäude und {} auf jedem der 9 Felder".format(direct, around) in german(name)
        assert "bis {} je Stein".format(direct + 9 * around) in german(name)
    landing = army_section.load("spread_rules.json")["sections"][0]["rules"][2]["en"]
    assert "catapult 35 %, trebuchet 67 %" in landing and "landen 67 % seiner Steine höchstens 4 Felder daneben, beim Katapult 35 %" in german("trebuchet")


def test_which_buildings_need_how_much_distance_to_an_enemy():
    """checkBuildingCanBePlacedHere @ 005037b0: lines 210-223 ask for none, 224-238 and 266-283 for 3 tiles, all others for 15 (30)."""
    text = german("enemies_stop_building")
    assert "Keinen Abstand brauchen Holzfällerhütte, Ochsenjoch, Steinbruch, Farmen, Eisenmine und Pechgrube" in text
    assert "Vorratslager, Kornspeicher und Waffenkammer brauchen im Gefecht nur 3 Felder, Belagerungsgeräte ebenso" in text
    assert "15 Felder im Gefecht, 30 in der Kampagne. Das gilt auch für Mauern, Türme, Torhäuser und Gräben" in text


WORDS = {"de": {"zwei": 2, "zweier": 2, "doppelt": 2, "doppelte": 2, "zweimal": 2, "drei": 3, "dreimal": 3, "vier": 4, "viererblöcken": 4, "viererblocks": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8,
                "neun": 9, "zehn": 10, "zwölf": 12, "hundert": 100},
         "en": {"two": 2, "twice": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "hundred": 100}}


def numbers(text, language):
    """All numbers of a sentence as a sorted list; number words count, too, dates do not."""
    text, found = re.sub(r"\d\d\.\d\d\.\d{4}|\d{1,2} [A-Z][a-z]+ \d{4}", "", text), []
    for x in re.findall(r"\d[\d.,]*", text):
        x = x.rstrip(".,")
        found.append(float(x.replace(".", "").replace(",", ".") if language == "de" else x.replace(",", "")))
    return sorted(found + [float(WORDS[language][w]) for w in re.findall(r"[a-zäöüß]+", text.lower()) if w in WORDS[language]])


def test_both_languages_carry_the_same_numbers():
    differ = []
    for r in army_section.load("army_rules.json")["rules"]:
        for en, de in [(r["title_en"], r["title_de"]), (r["en"], r["de"])] + list(zip(r["points_en"], r["points_de"])):
            if numbers(en, "en") != numbers(de, "de"):
                differ.append((r["key"], en[:70], numbers(en, "en"), numbers(de, "de")))
    assert not differ, differ
