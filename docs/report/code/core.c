/* PathGuard core logic in C: grid graph, binary min-heap, Dijkstra, safe placement rules.
   Same rules as index.html: walls are impassable, a tower cell costs 1 and
   its 8 neighbours cost +3 per tower, and the Spawn and Base cells are protected.
   Test : gcc -Wall -Wextra -DTEST core.c -o t && ./t
   Web  : emcc core.c -O2 -o core.js (optional) */
#include <stdio.h>
#define W 20
#define H 12
#define INF 1000000
#define WALL 999
#define NEAR_COST 3
#define HEAP_CAP (W * H * 8)
/* placement result codes */
#define PLACE_OK 1
#define ERR_BOUNDS -1
#define ERR_PROTECTED -2
#define ERR_OCCUPIED -3
#define ERR_BLOCKS_ROUTE -4

int wall[H][W], tower[H][W], cost[H][W], dist[H][W], px[H][W], py[H][W];
typedef struct { int d, x, y; } Node;
static Node heap[HEAP_CAP];
static int hn = 0;
int heap_peak = 0;

static int in_grid(int x, int y) { return x >= 0 && y >= 0 && x < W && y < H; }

static int push(Node n) {
  if (hn >= HEAP_CAP) return 0;                 /* never write past the array */
  int i = hn++;
  while (i && heap[(i - 1) / 2].d > n.d) { heap[i] = heap[(i - 1) / 2]; i = (i - 1) / 2; }
  heap[i] = n;
  if (hn > heap_peak) heap_peak = hn;
  return 1;
}
static Node pop(void) {
  Node r = heap[0], l = heap[--hn];
  int i = 0;
  for (;;) {
    int c = 2 * i + 1;
    if (c >= hn) break;
    if (c + 1 < hn && heap[c + 1].d < heap[c].d) c++;
    if (heap[c].d >= l.d) break;
    heap[i] = heap[c]; i = c;
  }
  heap[i] = l;
  return r;
}

void rebuild_costs(void) {
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) cost[y][x] = wall[y][x] ? WALL : 1;
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    if (!tower[y][x]) continue;
    for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
      int nx = x + dx, ny = y + dy;
      if ((dx || dy) && in_grid(nx, ny) && !wall[ny][nx]) cost[ny][nx] += NEAR_COST;
    }
  }
}
void init_grid(void) {
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) wall[y][x] = tower[y][x] = 0;
  rebuild_costs();
}

/* Dijkstra from (sx,sy). Returns cost to (tx,ty), or INF if unreachable or input is invalid. */
int dijkstra(int sx, int sy, int tx, int ty) {
  if (!in_grid(sx, sy) || !in_grid(tx, ty) || cost[sy][sx] >= WALL) return INF;
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) dist[y][x] = INF;
  hn = 0; dist[sy][sx] = 0;
  push((Node){0, sx, sy});
  static const int dx[4] = {1, -1, 0, 0}, dy[4] = {0, 0, 1, -1};
  while (hn) {
    Node c = pop();
    if (c.d > dist[c.y][c.x]) continue;
    if (c.x == tx && c.y == ty) break;           /* target settled: distance is final */
    for (int i = 0; i < 4; i++) {
      int nx = c.x + dx[i], ny = c.y + dy[i];
      if (!in_grid(nx, ny) || cost[ny][nx] >= WALL) continue;
      int nd = c.d + cost[ny][nx];
      if (nd < dist[ny][nx]) {
        dist[ny][nx] = nd; px[ny][nx] = c.x; py[ny][nx] = c.y;
        if (!push((Node){nd, nx, ny})) return INF;
      }
    }
  }
  hn = 0;
  return dist[ty][tx];
}

static int check_cell(int x, int y, int sx, int sy, int bx, int by) {
  if (!in_grid(x, y) || !in_grid(sx, sy) || !in_grid(bx, by)) return ERR_BOUNDS;
  if ((x == sx && y == sy) || (x == bx && y == by)) return ERR_PROTECTED;
  if (wall[y][x] || tower[y][x]) return ERR_OCCUPIED;
  return PLACE_OK;
}
/* A wall is accepted only if Spawn can still reach Base. */
int place_wall(int x, int y, int sx, int sy, int bx, int by) {
  int r = check_cell(x, y, sx, sy, bx, by);
  if (r != PLACE_OK) return r;
  wall[y][x] = 1; rebuild_costs();
  if (dijkstra(sx, sy, bx, by) >= INF) { wall[y][x] = 0; rebuild_costs(); return ERR_BLOCKS_ROUTE; }
  return PLACE_OK;
}
/* A tower never blocks movement, so no route check is needed. */
int place_tower(int x, int y, int sx, int sy, int bx, int by) {
  int r = check_cell(x, y, sx, sy, bx, by);
  if (r != PLACE_OK) return r;
  tower[y][x] = 1; rebuild_costs();
  return PLACE_OK;
}
int remove_cell(int x, int y) {
  if (!in_grid(x, y)) return ERR_BOUNDS;
  if (!wall[y][x] && !tower[y][x]) return ERR_OCCUPIED;
  wall[y][x] = tower[y][x] = 0; rebuild_costs();
  return PLACE_OK;
}

#ifdef TEST
static int fails = 0, total = 0;
#define CHECK(name, cond) do { total++; if (cond) printf("PASS  %s\n", name); else { fails++; printf("FAIL  %s\n", name); } } while (0)
int main(void) {
  const int SX = 0, SY = 5, BX = 19, BY = 5;
  init_grid();
  CHECK("open grid cost is 19", dijkstra(SX, SY, BX, BY) == 19);
  CHECK("wall on open cell accepted", place_wall(3, 2, SX, SY, BX, BY) == PLACE_OK);
  CHECK("duplicate wall rejected", place_wall(3, 2, SX, SY, BX, BY) == ERR_OCCUPIED);
  CHECK("wall on spawn rejected", place_wall(SX, SY, SX, SY, BX, BY) == ERR_PROTECTED);
  CHECK("wall on base rejected", place_wall(BX, BY, SX, SY, BX, BY) == ERR_PROTECTED);
  CHECK("x = -1 rejected", place_wall(-1, 0, SX, SY, BX, BY) == ERR_BOUNDS);
  CHECK("x = W rejected", place_wall(W, 0, SX, SY, BX, BY) == ERR_BOUNDS);
  CHECK("y = H rejected", place_wall(0, H, SX, SY, BX, BY) == ERR_BOUNDS);
  CHECK("invalid base coords rejected", place_wall(1, 1, SX, SY, 99, 99) == ERR_BOUNDS);
  CHECK("invalid spawn coords rejected", place_wall(1, 1, -4, 0, BX, BY) == ERR_BOUNDS);
  CHECK("dijkstra invalid target gives INF", dijkstra(SX, SY, 50, 50) == INF);
  CHECK("dijkstra invalid source gives INF", dijkstra(-1, -1, BX, BY) == INF);
  init_grid();
  for (int y = 0; y < H; y++) if (y != 2) wall[y][10] = 1;
  rebuild_costs();
  CHECK("wall with gap at y=2 gives cost 25", dijkstra(SX, SY, BX, BY) == 25);
  CHECK("sealing the last gap rejected", place_wall(10, 2, SX, SY, BX, BY) == ERR_BLOCKS_ROUTE);
  CHECK("rejected wall left no trace", wall[2][10] == 0 && dijkstra(SX, SY, BX, BY) == 25);
  init_grid();
  CHECK("tower on the road accepted", place_tower(8, 5, SX, SY, BX, BY) == PLACE_OK);
  CHECK("tower cell stays traversable (cost 1)", cost[5][8] == 1 && wall[5][8] == 0);
  CHECK("neighbour of tower costs 4", cost[5][9] == 4 && cost[4][7] == 4);
  CHECK("far cell unaffected", cost[5][12] == 1);
  CHECK("route through tower still exists", dijkstra(SX, SY, BX, BY) < INF);
  CHECK("tower raised the path cost", dijkstra(SX, SY, BX, BY) > 19);
  CHECK("remove tower works", remove_cell(8, 5) == PLACE_OK && cost[5][9] == 1);
  CHECK("remove empty cell rejected", remove_cell(8, 5) == ERR_OCCUPIED);
  CHECK("remove out of bounds rejected", remove_cell(-1, 3) == ERR_BOUNDS);
  CHECK("cost back to 19 after removal", dijkstra(SX, SY, BX, BY) == 19);
  init_grid();                                   /* fully walled-in base: unreachable handled */
  wall[4][19] = wall[6][19] = wall[5][18] = 1; rebuild_costs();
  CHECK("unreachable base returns INF safely", dijkstra(SX, SY, BX, BY) == INF);
  init_grid();
  for (int i = 0; i < 50; i++) dijkstra(SX, SY, BX, BY);
  CHECK("heap never exceeded capacity", heap_peak < HEAP_CAP);
  printf("\n%d/%d tests passed\n", total - fails, total);
  return fails ? 1 : 0;
}
#endif
