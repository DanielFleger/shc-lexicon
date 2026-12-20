# shc-lexicon

Game knowledge about Stronghold Crusader, read from the game code and the game files, each rule with its source
(function, address, lines). It is the knowledge base that AIs such as SamurAI (repo `Selfaware-AI`) read from; it does not
depend on any AI code.

Split off from `Selfaware-AI` on 20.12.2026 with its full git history (owner's words: "die Selfaware zieht nur davon ihr
wissen").

## Contents

- `docs/research/Worker_Knowledge.html` - the lexicon page (English and German)
- `data/research/shc_wiki/` - the lexicon data, one JSON file per topic
- `data/research/worker_states/` - code and data read from the game (decompiled worker code, exe tables)
- `data/research/funktionswissen/` - knowledge per game function
- `tools/research/` - the tools that read the game and build the page; `wiki_server.py` serves it on 127.0.0.1:8771
- `docs/plans/` - the plans the lexicon was built after

## Not in git

Pictures, sounds and videos pulled from the game install (`docs/research/shc_wiki/`, `worker_frames/`, `unit_frames/`,
`building_videos/`) belong to the game and stay out of git (owner's decision 02.12.2026); the tools in `tools/research`
regenerate them.

## Building the page

    py -3 tools/research/worker_knowledge_sheet.py <work.json> 2026-12-02
    py -3 tools/research/worker_knowledge_sheet.py page <work.json> docs/research/Worker_Knowledge.html

Part 15 shows SamurAI's formulas as code (`worker_model.rs`); the lexicon keeps a snapshot of it in
`data/research/worker_states/worker_model.rs` (copied 20.12.2026 - it was never committed in Selfaware-AI).

`data/research/enum_*.txt` are the OpenSHC enums the tools read (moved here from Selfaware-AI on 20.12.2026).
`data/research/auge_plan/lauf_s_20261103/code_abgleich.json` and `daten_abgleich.txt` are snapshots of a
Selfaware-AI run (03.11.2026, Team-Liga game against the base game); their generators stay in Selfaware-AI.
