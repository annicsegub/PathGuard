# PathGuard
**Play online:** https://annicsegub.github.io/PathGuard/

**A tower defense game where the enemies find their way with Dijkstra's shortest path algorithm.**

PathGuard is a browser game made for the **Algorithm Lab** course (Department of CSE, Green University of Bangladesh). The map is a weighted graph. You build walls and towers, which change the edge costs, and every enemy recalculates the cheapest route to your base. By playing, you can *see* how weights change a shortest path.

![Gameplay](screenshots/ss_gameplay.png)

## Features

- 20 x 12 grid treated as a graph (240 nodes, 4-neighbour edges)
- **Dijkstra's algorithm with a binary min-heap**, recalculated after every map change
- **Algorithm View**: animation of the cells Dijkstra explores before it finds the path
- Walls (blocked cells) and towers (shoot enemies, raise the cost of the 8 neighbouring cells)
- 8 waves with three enemy types: normal, runner (fast) and tank (tough)
- The player can never seal the route or trap an enemy, so a wave can never get stuck
- Speed (1x/2x), pause, sound on/off, keyboard shortcuts, best score saved in the browser
- Responsive layout with touch support (desktop, tablet, mobile)
- Core logic also written in **C** (`core.c`) with its own tests

## How to play

1. Pick a tool: **Wall** ($5), **Tower** ($20) or **Remove** (free).
2. Click (or tap) a cell. A green outline means you can build there, red means you cannot.
3. The glowing cyan line is the cheapest path. Build to make it longer and keep it inside tower range.
4. Press **Start wave**. Kills give +$3, a cleared wave gives +$10.
5. Survive all 8 waves. You start with $60 and 10 base HP.

Shortcuts: `1` `2` `3` tools, `A` Algorithm View, `Space` start wave, `P` pause.

| Tower preview | Algorithm View |
|---|---|
| ![Tower preview](screenshots/ss_tower_preview.png) | ![Algorithm View](screenshots/ss_algorithm_view.png) |

## How it works

| Cell | Movement cost |
|---|---|
| Normal cell | 1 |
| Wall | blocked |
| Tower cell | 1 (enemies can walk over it) |
| Each of the 8 cells around a tower | +3 per tower |

All weights are positive, so Dijkstra always gives the minimum-cost route. The time complexity is O((V+E) log V). BFS is not used for paths because the graph is weighted.

Before a wall is accepted, the game checks that Spawn can still reach Base **and** that every active enemy can still reach Base. Otherwise the wall is cancelled.

## Project structure

```
index.html        the complete game (HTML, CSS, JavaScript, Canvas)
core.c            C version of the graph, min-heap, Dijkstra and placement rules (with test mode)
tests/            browser tests (Playwright) and saved test results
docs/             test report, project report (PDF) and its LaTeX source
screenshots/      images used in this README
```

## Run locally

No installation is needed. Open `index.html` in any modern browser.

## Run the tests

C core (27 tests):

```bash
gcc -Wall -Wextra -fsanitize=address,undefined -DTEST core.c -o t && ./t
```

Browser tests (42 tests, Python + Playwright):

```bash
pip install playwright
playwright install chromium
python3 tests/test_game.py
```

Last saved results: `tests/results_browser.txt` (42/42 passed) and `tests/results_c.txt` (27/27 passed). See `docs/TEST_REPORT.md` for the bugs found, the fixes and the limitations.

## Deploy

The game is a single static file, so it works on GitHub Pages, InfinityFree or any static host. On InfinityFree, upload `index.html` to the `htdocs` folder.

## Limitations

- The playable game runs the JavaScript version of the logic. `core.c` follows the same rules but is not compiled to WebAssembly yet.
- Tests ran in headless Chromium, not on real phones or on Safari/Firefox.
- One map only; difficulty has not been tuned with many human players.

## Author

Most Anni Akther, ID 223002124, Department of CSE, Green University of Bangladesh (final semester).

## License

MIT, see [LICENSE](LICENSE).
