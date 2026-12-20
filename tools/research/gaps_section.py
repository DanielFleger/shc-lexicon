"""Part 13 of the SHC wiki: the gaps closed on 20.12.2026 for the new SamurAI (Daniel 20.12.2026: "sichtlinie fehlen komplette die
muessen noch rein vor allem auch Terrain und Bewegung darueber ... und sicht auch im sinne von wo koennen sich dann einheiten
verstecken"; "mach mit der gebaeudeseite weiter ... alles andere machen wir jetzt weiter alle luecken").

Facts: data/research/shc_wiki/sight_terrain_rules.json, melee_rules.json, tunnel_rules.json, observations_rules.json,
eye_catalog.json - each rule with its function, address and lines. Nothing is typed here twice; the text comes from the files.
"""

import io
import json
import os

DATA = os.path.join("data", "research", "shc_wiki")
FILES = {k: os.path.join(DATA, k + ".json") for k in ("sight_terrain_rules", "melee_rules", "tunnel_rules", "observations_rules",
                                                      "eye_catalog", "spread_rules")}


def load(key):
    return json.load(io.open(FILES[key], encoding="utf-8"))


def rule_list(rules, h):
    return "<ul>%s</ul>" % "".join("<li>%s%s</li>" % (h["ui"](r["en"], r["de"]), h["src"](r["source"])) for r in rules)


def open_list(items, h):
    if not items:
        return ""
    return "<p>%s</p><ul>%s</ul>" % (h["ui"]("Not read yet:", "Noch nicht gelesen:"),
                                    "".join("<li>%s</li>" % h["ui"](x["en"], x["de"]) for x in items))


def points(h):
    """Six points, all in part 13."""
    ui = h["ui"]
    sight = load("sight_terrain_rules")
    body = "".join("<h3>%s</h3>%s" % (ui(s["title_en"], s["title_de"]), rule_list(s["rules"], h)) for s in sight["sections"])
    out = [{"titel": "13. Sight, hiding and moving over terrain",
            "hint": "sight_terrain_rules.json (read 20.12.2026; tools/research/gaps_section.py)",
            "html": "<p>%s</p>%s%s%s" % (ui("Distances in micro units: 8 per tile.", "Abstände in Mikroeinheiten: 8 je Feld."), body,
                                         open_list(sight.get("open"), h), h["src"](FILES["sight_terrain_rules"])),
            "rat": ""}]
    melee = load("melee_rules")
    out.append({"titel": "13. Melee: damage every tick",
                "hint": "melee_rules.json (read 20.12.2026; tools/research/gaps_section.py)",
                "html": rule_list(melee["rules"], h) + open_list(melee.get("open"), h) + h["src"](FILES["melee_rules"]),
                "rat": ""})
    tunnel = load("tunnel_rules")
    out.append({"titel": "13. Tunnels: target, digging, collapse",
                "hint": "tunnel_rules.json (read 20.12.2026; tools/research/gaps_section.py)",
                "html": rule_list(tunnel["rules"], h) + open_list(tunnel.get("open"), h) + h["src"](FILES["tunnel_rules"]),
                "rat": ""})
    spread = load("spread_rules")
    body = "".join("<h3>%s</h3>%s" % (ui(x["title_en"], x["title_de"]), rule_list(x["rules"], h)) for x in spread["sections"])
    out.append({"titel": "13. Shots: where they land, whom they hit",
                "hint": "spread_rules.json (decoded 04.11.2026 in Selfaware-AI, checked for the base game 20.12.2026; tools/research/gaps_section.py)",
                "html": "<p>%s</p>%s%s%s" % (
                    ui("Decoded on 04.11.2026 with the Team-Liga active; the Liga does not change aim, spread, flight or the "
                       "random table, so these hold for the base game - damage numbers, ranges and target scoring differ (fire: base game values below).",
                       "Entziffert am 04.11.2026 mit aktiver Team-Liga; die Liga ändert weder Zielpunkt noch Streuung, Flug oder "
                       "Zufallstabelle, darum gilt das auch fürs Grundspiel - Schadenszahlen, Reichweiten und Zielbewertung weichen ab (Feuer: Grundspiel-Werte unten)."),
                    body, open_list(spread.get("open"), h), h["src"](FILES["spread_rules"])),
                "rat": ""})
    obs = load("observations_rules")
    rows = "".join("<li><b>%s</b> %s<br>%s%s</li>" % (
        ui("Daniel (his words, in German):", "Daniel:"), ui("\u201e%s\u201c" % r["daniel"], "\u201e%s\u201c (Originalwortlaut)" % r["daniel"]), ui(r["verdict_en"] + " " + r["en"], r["verdict_de"] + " " + r["de"]),
        h["src"](r["source"])) for r in obs["rules"])
    out.append({"titel": "13. Observations from playing, checked in the code",
                "hint": "observations_rules.json (read 20.12.2026; tools/research/gaps_section.py)",
                "html": "<ul>%s</ul>%s" % (rows, h["src"](FILES["observations_rules"])), "rat": ""})
    eye = load("eye_catalog")
    layers = "".join("<li><code>%s</code>: %s</li>" % (h["esc"](x["name"]), ui(x["en"], x["de"])) for x in eye["layers"])
    bits = ", ".join("%s = %s" % (hex(v), n) for v, n in eye["logic1_bits"])
    kinds = ", ".join("%d = %s" % (v, n) for v, n in eye["logic2_kinds"])
    out.append({"titel": "13. What the eye reads: map layers and enemies",
                "hint": "eye_catalog.json (read 20.12.2026; tools/research/gaps_section.py)",
                "html": "<p>%s</p><h3>%s</h3><ul>%s</ul><h3>%s</h3><p><code>%s</code></p><p>%s</p><h3>%s</h3><p><code>%s</code></p>"
                        "<h3>%s</h3><p>%s%s</p>%s%s" % (
                            ui(eye["map_size"], eye["map_size_de"]), ui("Layers per tile", "Ebenen je Feld"), layers,
                            ui("LogicLayer flags (enum Logic1)", "LogicLayer-Kennzeichen (Aufzählung Logic1)"), h["esc"](bits),
                            ui(eye["logic1_bits_unnamed"], eye["logic1_bits_unnamed_de"]), ui("Logic2Layer ground kinds (enum Logic2)", "Logic2Layer-Bodenarten (Aufzählung Logic2)"),
                            h["esc"](kinds), ui("Who counts as an enemy", "Wer als Feind zählt"),
                            ui(eye["enemies"]["en"], eye["enemies"]["de"]), h["src"](eye["enemies"]["source"])
                            + "<p>%s%s</p>" % (ui(eye["owners"]["en"], eye["owners"]["de"]), h["src"](eye["owners"]["source"])),
                            open_list(eye.get("open"), h), h["src"](FILES["eye_catalog"])),
                "rat": ""})
    return out
