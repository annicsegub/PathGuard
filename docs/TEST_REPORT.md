# PathGuard Test Report

All results below were produced by running the tests in this project (`tests/test_game.py` in headless Chromium, and `core.c` compiled with gcc). Raw output is saved in `tests/results_browser.txt` and `tests/results_c.txt`.

**Result: 42/42 browser tests passed, 27/27 C tests passed** (the C tests also pass under AddressSanitizer and UndefinedBehaviorSanitizer with no reports).

## 1. Bugs identified and fixes

| # | Bug | Root cause | Fix |
|---|---|---|---|
| 1 | A Tower blocked the road | Placing a tower set its cell to `WALL` in the same `cost` grid used by Dijkstra | Walls now live in a separate `walls` grid. `cost` is rebuilt from `walls` and `tower` by `rebuild()`. A tower cell costs 1, its 8 neighbours get +3 per tower. Towers can no longer block a route. |
| 2 | Wall could be placed on an enemy | No enemy position check | Each enemy stores the cell it last reached (`cx,cy`) and the cell it is moving to (`nx,ny`). A wall on either cell is rejected with a message. |
| 3 | Route validation only covered Spawn to Base | Only `dijkstra(spawn, base)` was checked | `routesProblem()` also checks every active enemy (from its pending destination, or its current cell). Any failure restores the old grid and shows "That wall would trap an enemy." |
| 4 | Reset left the wrong tool button highlighted | `reset()` changed `tool` but not the button classes | `reset()` calls `pick(1)`, which syncs the variable, the CSS class and `aria-pressed`. |
| 5 | Game Over and Restart were fragile | The result text overwrote the tutorial overlay, the same overlay button served two purposes, the game-over and wave-clear checks could both fire in one frame | Separate result overlay with its own Play again button. `end()` is guarded against duplicate calls. HP is checked before the wave-clear check. `reset()` clears enemies, towers, walls, beams, floats, queue, pause, speed, overlay and tool. |
| 6 | `core.c` had no input validation | `place_wall()` indexed the grid with unchecked coordinates | Bounds checks on every coordinate, protected Spawn/Base, duplicate detection, heap capacity guard, safe INF for invalid or unreachable input, return codes, plus `place_tower()` and `remove_cell()`. |

Additional changes: Dijkstra now stops once the target is settled, so Algorithm view shows the cells actually explored (the distance result is unchanged). The game loop is wrapped in `try/catch` so one error cannot stop `requestAnimationFrame`. Keyboard shortcuts are ignored while an overlay is open or when Ctrl/Alt/Meta is held. A stuck enemy (no route for 3 seconds) is counted as a leak so a wave can never hang. Messages are colour coded, invalid placements flash red, health bars are larger, tower range (dashed circle) and cost area (shaded cells) are drawn separately, the layout is responsive with touch-friendly buttons, and `AudioContext` is resumed after a user gesture.

## 2. Test cases and results

| Test | Result |
|---|---|
| Place a Wall | PASS |
| Place a Tower (cost 1, not a wall, neighbours +3, route still exists) | PASS |
| Remove a Tower / Wall; remove on an empty cell rejected | PASS |
| Wall or Tower on Spawn, Wall on Base rejected | PASS |
| Duplicate placement, not enough coins rejected | PASS |
| Wall on an enemy cell or its next cell rejected | PASS |
| Block the entire route rejected (grid restored) | PASS |
| Block an active enemy's route rejected | PASS |
| Dijkstra equals an independent Bellman-Ford on 300 random grids; paths valid and sum to the cost | PASS |
| JS and C give the same results on shared fixtures (19 open, 25 with a gap) | PASS |
| Algorithm view records explored cells that include the whole path | PASS |
| Reset restores all state and the tool buttons | PASS |
| Lose all Base HP shows Game Over once | PASS |
| Restart after Game Over starts a clean game | PASS |
| Duplicate wave start prevented | PASS |
| Complete a wave, reward granted once | PASS |
| Complete all 8 waves shows Victory, best score saved, no duplicate end | PASS |
| Keys ignored while an overlay is open; shortcuts work otherwise; pause works | PASS |
| No enemy gets stuck during a wave | PASS |
| localStorage blocked: game still runs and ends cleanly | PASS |
| Sound and speed toggles; animation loop keeps running | PASS |
| Touch tap places a wall at 375x667, 768x1024 and 320x568, with no horizontal overflow | PASS |
| No JavaScript runtime errors | PASS |
| C: compile with `-Wall -Wextra`, 27 tests including out-of-bounds, invalid Spawn/Base, unreachable base, heap capacity | PASS |

## 3. Limitations (honest notes)

- Tests ran in headless Chromium on a simulated clock (`update(dt)` called directly) plus real clicks and taps. They were not run on a physical phone or in Safari or Firefox.
- The victory test uses a strong tower layout (16 towers placed by clicks with extra coins). Normal balance with the starting $60 was not play-tested by a human, so difficulty may need tuning.
- The "enemy route" test builds a dead-end pocket by writing to the grid directly, because a normal game rarely creates that situation.
- The browser game runs JavaScript. `core.c` holds the same rules in C, but it is not compiled to WebAssembly in this project, so the two are kept consistent by shared fixtures rather than by sharing code.
- Sound output was checked only for errors, not by listening.
