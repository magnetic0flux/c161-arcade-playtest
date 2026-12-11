# Game builds and functional verification

This directory belongs to the developer. The site serves each game at `games/<slug>/<letter>/`. The experiment key below belongs with the study records. The game pages themselves use neutral paths. Each game preserves its upstream title and attribution.

## Eight playable builds

| Game | A | B | Change between versions | How to exercise it |
| --- | --- | --- | --- | --- |
| Water Sort | Original | Modified | An active tube gains a solid 4 px gold outline and a matching border. | Select Start, click a filled tube, then click an empty tube or one with the same top color and space available. Undo reverses a pour. |
| Gem Match | Modified | Original | The starting allowance and reset allowance change together from 20 to 30 moves. | Click a gem and an adjacent gem to match three or more. A successful swap consumes one move. A rejected swap leaves the counter unchanged. New Board resets the counter. |
| 2048 | Modified | Original | The single How to play paragraph explains that all tiles slide together, gives the example of two 2 tiles becoming 4, and states the goal. | Read How to play below the board. Use arrow keys or swipe to move tiles. |
| Retroban | Original | Modified | The first two paragraphs in the Help dialog explain pushing, pulling, the space behind and ahead of a box, and the one-box limit. | Click **Click to start**, press **H** or **?**, then click **OK**. Use arrow keys to push a box. **U** or **Z** undoes the last step. The default collection opens at Novoban level 1. |

The public games are under [the project site](https://magnetic0flux.github.io/c161-arcade-playtest/). A local server uses the same relative links. 

| Game | Public A | Public B |
| --- | --- | --- |
| Water Sort | [A](https://magnetic0flux.github.io/c161-arcade-playtest/games/water-sort/A/) | [B](https://magnetic0flux.github.io/c161-arcade-playtest/games/water-sort/B/) |
| Gem Match | [A](https://magnetic0flux.github.io/c161-arcade-playtest/games/gem-match/A/) | [B](https://magnetic0flux.github.io/c161-arcade-playtest/games/gem-match/B/) |
| 2048 | [A](https://magnetic0flux.github.io/c161-arcade-playtest/games/2048/A/) | [B](https://magnetic0flux.github.io/c161-arcade-playtest/games/2048/B/) |
| Retroban | [A](https://magnetic0flux.github.io/c161-arcade-playtest/games/retroban/A/) | [B](https://magnetic0flux.github.io/c161-arcade-playtest/games/retroban/B/) |

## Source and licenses

| Local pristine clone under `development/upstream/` | Commit | Runtime inputs |
| --- | --- | --- |
| `water/` | [mashukui/web-games at b718ed3c](https://github.com/mashukui/web-games/tree/b718ed3c2b92aea243023a7cd07668481584027f) | Water Sort HTML, the shared translation script and repository license |
| `gems/` | [gamelabz/html5-game-match-3 at 54013e77](https://github.com/gamelabz/html5-game-match-3/tree/54013e77223fa7a2f426a1c08253382899630f0d) | Game HTML, JavaScript, CSS and repository license |
| `tiles/` | [Hanazar-Games/2048-Original at d5623620](https://github.com/Hanazar-Games/2048-Original/tree/d5623620faa81a7f11dc92fa1dca235a64e96063) | HTML, JavaScript, styles and fonts, icons, manifest, service worker and repository license |
| `retro/` | [607011/Retroban at 4769498c](https://github.com/607011/Retroban/tree/4769498c5a939304983255149391743d5e8b68db) | HTML, JavaScript, themes, sprites, fonts, audio, 319 level collections, manifest and repository license |

The four repository licenses are MIT. Their original texts ship in each version, together with upstream attribution in the games. Clear Sans in 2048 credits Intel Corporation and contains an Apache 2.0 notice in the font metadata. A full license copy is included at `style/fonts/LICENSE-Apache-2.0.txt`. Retroban's C64 Pro Mono font credits Style and carries its own terms for web embedding and inclusion in freely distributed software. Its original files and embedded notices accompany the freely distributed game. [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0.txt) · [Style font license](https://style64.org/c64-truetype/license)

## Rebuild from unmodified source

A copy of `site/` runs directly on a static HTTP server. Rebuilding requires Git, Python 3 and the four pinned checkouts. From the **development** directory, create the checkouts once:

```powershell
git clone https://github.com/mashukui/web-games.git upstream/water
git -C upstream/water checkout --detach b718ed3c2b92aea243023a7cd07668481584027f
git clone https://github.com/gamelabz/html5-game-match-3.git upstream/gems
git -C upstream/gems checkout --detach 54013e77223fa7a2f426a1c08253382899630f0d
git clone https://github.com/Hanazar-Games/2048-Original.git upstream/tiles
git -C upstream/tiles checkout --detach d5623620faa81a7f11dc92fa1dca235a64e96063
git clone https://github.com/607011/Retroban.git upstream/retro
git -C upstream/retro checkout --detach 4769498c5a939304983255149391743d5e8b68db
python build_games.py
python -m http.server 8000 --bind 127.0.0.1 --directory ../site
```

Open [local Water Sort A](http://127.0.0.1:8000/games/water-sort/A/), or substitute another game and letter. All assets needed for play reside under that game's version directory. Use a new output directory for a clean rebuild. The build verifies each commit and rejects modified tracked upstream files. It copies the necessary runtime files, applies the common mount adjustments, applies the treatment to one side of each pair, checks the two sides have identical file lists and derives byte-level differences.

## Treatment patches and common adjustments

[Water Sort](water-sort.diff), [Gem Match](gem-match.diff), [2048](2048.diff) and [Retroban](retroban.diff) are original-to-modified unified patches. The [build manifest](provenance.json) lists each patch's SHA-256 hash. Water Sort, 2048 and Retroban differ only in `index.html` between their A and B builds. Gem Match updates the initial HTML counter and its runtime/reset logic in `game.js`. Both versions of each game use the same common adjustments:

- All games use a session-storage adapter scoped to the game's mounted path. An openerless new tab gives participants a fresh game session without clearing storage for other games. A 2048 board resumes on reload within that tab.
- Water Sort loads its shared translation script locally. Its Home link points to the upstream games page. Its external analytics are disabled.
- 2048 gives each mounted version its own service-worker cache prefix, uses that prefix for cleanup, and caches the local storage adapter. The Apache text is a supplementary asset in both builds.
- Retroban scopes its manifest and service worker to the mounted game, caches local resources, and uses a valid source declaration for its bundled font. Its completion-sound preload points at the existing filename. The runtime collection directory is included in full.

The participant freeze and the public browser audit used 42 files per 2048 version. The later local source distribution contains 43, including the supplementary license text. The [tree comparison](qa/notice-manifest-comparison.json) gives both digests for every version and proves that all original file bytes matched their sealed fingerprints. The supplementary file is outside the game's precache and requested assets. Reproduce the comparison with `python check_notice_addition.py` alongside the original technical manifest at `../ai/stimulus-hashes.json`.

## Browser evidence

For local verification, [verify_games.py](verify_games.py) starts its own server restricted to game paths and opens a fresh Chromium context for each version. For public verification, [verify_public.py](verify_public.py) opens the public project root and direct game URLs, compares served and local HTML, and checks URL scopes and A/B cache coexistence for 2048 and Retroban. From this directory:

```powershell
python -m pip install playwright
python verify_games.py --browser "C:\Program Files\Google\Chrome\Application\chrome.exe"
python verify_public.py --browser "C:\Program Files\Google\Chrome\Application\chrome.exe"
```

Results include [eight local runs](qa/functional-checks.json), [eight public runs](qa/public-checks.json) and [public screenshots](qa/public/). Both sets used real mouse and keyboard inputs. Both Gem Match versions reached zero moves and restarted at their intended limits. 2048 produced a merge, resumed on refresh and started at zero in another tab. Both Retroban versions displayed Help, moved a box and reversed that move on the default level. In the tested paths all eight public pages loaded their requested assets inside their own game mount, with no JavaScript exceptions or HTTP errors. These are developer functional checks. This directory contains no participant ratings.
