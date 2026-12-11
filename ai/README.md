# Reproducing the browser-game AI playtest

The primary dataset is `ratings.csv`. It contains 40 ratings from 40 fresh model conversations, with five trials each for A and B in four games. Every participant was OpenAI GPT-6.2-sol, reported by the runtime as `gpt-6.2-sol`, using ChatGPT authentication in Codex CLI 0.174.0-alpha.17. Each played in a new Chrome 158.0.8127.108 session. The five players per version were independent conversations using the same model. Their scores describe this model’s brief play sessions.

## How a session worked

Each conversation started in an empty directory with memory, plugins and the shell disabled. The runner rejected any unexpected instruction source or tool invocation. It supplied the current 960 × 960 PNG screenshot, the neutral English task and the player’s own running count or elapsed time. It never sent the A/B assignment, other players’ results, source code, hidden board state or a description of what the developers changed. Each player selected its own mouse or keyboard inputs. Chrome delivered those inputs, and the next model turn received a new screenshot. Fresh browser storage isolated participants. The game’s normal random starting state could vary between trials.

The player answered the same three English questions after play. Each rating is an integer from 1 to 10 for engagement, functionality and willingness to continue. The total is their sum out of 30. The researcher-operated runner copied the model’s recorded ratings. The full prompts, response format, version assignments and stopping rules are recorded in `protocol.json`, `help-amendment.json`, and the two diagnostic manifests.

| Primary game | Protocol and observed exposure |
|---|---|
| Water Sort | Five intentional pour attempts or a level end. All ten completed five attempts. Each participant issued source and destination clicks together before receiving the next screenshot. The gold selection outline appeared in zero primary screenshots. |
| Gem Match | One complete round or 12 minutes of play including observation and thinking. All ten reached the visible end of the round. Image-based counter checks verified 30 to zero for all five A sessions and 20 to zero for all five B sessions. Play lasted 104–237 seconds. |
| 2048 | Eight directional attempts or a natural end. All ten used eight directional keys. No session scrolled down. Pixel checks found the full rules paragraph in zero primary screenshots. |
| Retroban | View the in-game Help before the first move, then attempt eight movement steps or complete level one. All ten saw and described Help before the first movement and completed eight attempts. |

The primary interaction records contain 433 action-selection turns, 845 mouse or keyboard inputs and 473 screenshots supplied to the model, including the ten-per-game final rating screenshots. All 40 completed on the first attempt. The results are descriptive. The game-generated layouts varied, each cell contains five sessions, and the participants all share one model.

## Two separate exposure diagnostics

Each diagnostic assigned new model conversations to the same sealed game versions. Each has its own manifest, participant IDs, screenshots, event files and `ratings.csv`. Report each separately from the primary forty.

| Diagnostic | Verified exposure | A / B mean total out of 30 |
|---|---|---:|
| `supplement-2048/` | All ten scrolled to the game’s built-in rules and saw the full version-specific paragraph before their first gameplay input, then performed eight directional moves. `paragraph-evidence.json` identifies and locates the paragraph in each participant’s actual screenshot. | 25.6 / 25.4 |
| `supplement-water/` | Ten sessions, five pours each. The runner delivered one click per screenshot. Each model inspected its selected source before deciding the destination. The visible liquid moved up by 10 pixels in all 25 selections per side. B’s gold outline appeared in 25/25 selected-source frames and A’s in 0/25. | 24.8 / 25.0 |

During the 2048 diagnostic, a font license text file was added to both static directories. Twelve startup checks across four trial slots stopped before any browser session, model thread or rating was created. Their interruption records were retained. Recomputing the complete original 42-file tree after excluding that single added legal text exactly reproduced each version’s original hash. The three completed diagnostic sessions were preserved, and the remaining slots were run using the same gameplay files. All 60 completed sessions across the three datasets have distinct thread IDs. The separate target-click practice session in `practice/` was excluded.

## Verify the existing evidence

Run these commands from the repository root. Install the Python dependencies with `python -m pip install playwright Pillow numpy`. The verification commands use saved data and require no model requests or browser launch.

```powershell
python -B ai/run_batch.py collect
python -B ai/check_exposure.py
python -B ai/supplement-2048/confirm_paragraph.py
python -B ai/supplement-water/check_tube_motion.py
```

The primary `verified-summary.json` gives per-version counts and mean scores. `exposure.csv` gives operation counts, elapsed time, stop reason and exposure checks by trial. In each dataset, `trials/<trial_id>/attempt-*/events.jsonl` contains the English prompt, screenshot hash, action or rating response, thread and turn identifiers, and each delivered input. The PNGs sit next to the event file. An individual’s `verified-rating.json` contains their three scores and short experience statement. The primary batch verifier checks the PNG hashes, model responses, input deliveries, stopping rules, score arithmetic and uniqueness of conversation IDs. The Water diagnostic also includes `selected-frames.json` and `tube-motion.json`. The complete files and rendered text sections used in the 2048 check are identified in its manifest and `confirm_paragraph.py`.

## Repeat the procedure with new participants

Use a separate copy of this repository. Copy the scripts, design files and static assets, and leave all existing trial data in the original. Start with empty `trials/` directories in the new copy. The runner requires a local ChatGPT-authenticated Codex executable, Chrome, Python and Playwright. It uses the model named above when available. These commands start new model conversations on the existing ChatGPT account. Different initial boards and model choices may produce different scores.

```powershell
python -B ai/run_batch.py run --games 2048 water-sort gem-match retroban --workers 5
python -B ai/supplement-2048/run_supplement.py
python -B ai/supplement-water/run_water.py
```

Preserve the registered instructions and static file seals when comparing a replication. The primary A/B mapping is intentionally absent from the player prompt. All interaction evidence was collected locally and the models used ChatGPT subscription access.
