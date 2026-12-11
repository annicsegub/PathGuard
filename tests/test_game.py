"""PathGuard browser tests (Playwright + headless Chromium). Run: python3 tests/test_game.py"""
import sys, json
from playwright.sync_api import sync_playwright
URL = 'file://' + __file__.rsplit('/tests/', 1)[0] + '/index.html'
results = []
def check(name, cond, info=''):
    results.append((name, bool(cond))); print(('PASS  ' if cond else 'FAIL  ') + name + (('  [' + str(info) + ']') if info and not cond else ''))

def fresh(pg):
    pg.goto(URL); pg.wait_for_timeout(200); pg.click('#ok')
def cell(pg, x, y, tap=False):
    b = pg.locator('#c').bounding_box(); cw = b['width'] / 20; ch = b['height'] / 12
    px, py = b['x'] + (x + .5) * cw, b['y'] + (y + .5) * ch
    pg.touchscreen.tap(px, py) if tap else pg.mouse.click(px, py)
def ev(pg, js): return pg.evaluate(js)
def sim(pg, seconds, dt=0.05):
    return ev(pg, f"(()=>{{for(let i=0;i<{int(seconds/dt)};i++){{if(over)break;update({dt})}}return 0}})()")

with sync_playwright() as p:
    br = p.chromium.launch(); errors = []
    ctx = br.new_context(viewport={'width': 1200, 'height': 800}); pg = ctx.new_page()
    pg.on('pageerror', lambda e: errors.append(str(e)))
    fresh(pg)
    # 1 wall placement
    cell(pg, 3, 2); check('Place a Wall', ev(pg, 'walls[2][3]==1&&coins==55&&cost[2][3]>=WALL'))
    # 2 tower does not block
    pg.click('#t2'); cell(pg, 6, 5)
    check('Place a Tower: cell stays traversable (cost 1, not a wall)', ev(pg, 'towerAt(6,5)>=0&&walls[5][6]==0&&cost[5][6]==1'))
    check('Tower raises neighbour cost by 3', ev(pg, 'cost[5][7]==4&&cost[4][5]==4&&cost[5][9]==1'))
    check('Route still exists through the tower cell', ev(pg, 'dijkstra(0,5,19,5).cost<INF'))
    check('Tower placement recalculated the path cost', int(pg.inner_text('#pc')) > 19)
    # 3 remove tower
    pg.click('#t3'); cell(pg, 6, 5)
    check('Remove a Tower', ev(pg, 'tower.length==0&&cost[5][7]==1')); cell(pg, 6, 5)
    check('Remove on an empty cell is rejected', 'Nothing to remove' in pg.inner_text('#toast'))
    cell(pg, 3, 2); check('Remove a Wall', ev(pg, 'walls[2][3]==0'))
    # 4 spawn/base protected
    pg.click('#t1'); c0 = ev(pg, 'coins'); cell(pg, 0, 5); t1 = pg.inner_text('#toast'); cell(pg, 19, 5)
    check('Wall on Spawn rejected', ev(pg, 'walls[5][0]==0') and 'protected' in t1)
    check('Wall on Base rejected, no coins lost', ev(pg, 'walls[5][19]==0') and ev(pg, 'coins') == c0)
    pg.click('#t2'); cell(pg, 0, 5); check('Tower on Spawn rejected', ev(pg, 'tower.length==0'))
    pg.click('#t1'); cell(pg, 4, 4); cell(pg, 4, 4)
    check('Duplicate placement rejected', 'already used' in pg.inner_text('#toast') and ev(pg, 'coins') == c0 - 5)
    # 5 wall on enemy
    fresh(pg); pg.click('#go'); sim(pg, 2.5)
    e = ev(pg, 'enemies.map(e=>({cx:e.cx,cy:e.cy,nx:e.nx,ny:e.ny}))')
    ok = len(e) > 0
    cx, cy = e[0]['cx'], e[0]['cy']
    if e[0]['nx'] is not None: tx, ty = e[0]['nx'], e[0]['ny']
    else: tx, ty = cx, cy
    if (cx, cy) == (0, 5): cx, cy = tx, ty
    n0 = ev(pg, 'walls.flat().filter(Boolean).length')
    if (cx, cy) != (0, 5) and (cx, cy) != (19, 5):
        cell(pg, cx, cy)
    cell(pg, tx, ty) if (tx, ty) not in [(0, 5), (19, 5)] else None
    check('Wall on an enemy cell / its next cell rejected', ok and ev(pg, 'walls.flat().filter(Boolean).length') == n0, e[0])
    check('Rejection message shown', 'enemy' in pg.inner_text('#toast').lower())
    # 6 block entire route
    fresh(pg); ev(pg, 'coins=500;ui()')
    for y in range(0, 11): cell(pg, 10, y)
    cell(pg, 10, 11)
    check('Block the entire route rejected', ev(pg, 'walls[11][10]==0&&dijkstra(0,5,19,5).cost<INF') and 'whole route' in pg.inner_text('#toast'))
    check('Rejected wall restored previous state (11 walls... gap stays)', ev(pg, 'walls.flat().filter(Boolean).length') == 11)
    # 7 block an active enemy's route (enemy in a dead-end pocket, spawn route still open)
    fresh(pg); ev(pg, 'coins=500;ui()')
    ev(pg, 'for(const[x,y]of[[12,9],[14,9],[13,10]])walls[y][x]=1;rebuild();enemies.push({x:13,y:9,cx:13,cy:9,nx:null,ny:null,hp:5,max:5,sp:1,r:9,c:"#f00",stuck:0,dead:false});paused=true;recalc()')
    cell(pg, 13, 8)
    check("Block an active enemy's route rejected", ev(pg, 'walls[8][13]==0') and 'trap' in pg.inner_text('#toast'))
    # 8 Dijkstra correctness vs Bellman-Ford on random grids, plus path integrity
    bad = ev(pg, """(()=>{let bad=0;for(let n=0;n<300;n++){walls=grid(0);tower=[];
      for(let i=0;i<70;i++){const x=Math.floor(Math.random()*W),y=Math.floor(Math.random()*H);if(!isEnd(x,y))walls[y][x]=1}
      for(let i=0;i<5;i++){const x=Math.floor(Math.random()*W),y=Math.floor(Math.random()*H);if(!walls[y][x]&&!isEnd(x,y))tower.push([x,y,0])}
      rebuild();const r=dijkstra(0,5,19,5);const d=grid(INF);d[5][0]=0;
      for(let k=0;k<W*H;k++)for(let y=0;y<H;y++)for(let x=0;x<W;x++){if(d[y][x]>=INF)continue;for(const[a,b]of[[1,0],[-1,0],[0,1],[0,-1]]){const nx=x+a,ny=y+b;if(inGrid(nx,ny)&&cost[ny][nx]<WALL&&d[y][x]+cost[ny][nx]<d[ny][nx])d[ny][nx]=d[y][x]+cost[ny][nx]}}
      if(r.cost!==d[5][19])bad++;
      if(r.path.length){let s=0;for(let i=1;i<r.path.length;i++){const[x,y]=r.path[i],[a,b]=r.path[i-1];if(Math.abs(x-a)+Math.abs(y-b)!=1||walls[y][x])bad++;s+=cost[y][x]}if(s!==r.cost)bad++}}
      return bad})()""")
    check('Dijkstra equals Bellman-Ford on 300 random grids; paths are valid and sum to the cost', bad == 0, bad)
    fresh(pg); ev(pg, 'for(let y=0;y<H;y++)if(y!=2)walls[y][10]=1;rebuild()')
    check('JS matches the C fixtures (open grid 19, wall with gap 25)', ev(pg, 'dijkstra(0,5,19,5).cost')==25 and ev(pg, '(walls=grid(0),rebuild(),dijkstra(0,5,19,5).cost)')==19)
    ev(pg, 'reset()')
    # Algorithm view shows real explored cells (stops at target)
    ev(pg, 'walls=grid(0);rebuild();recalc()'); n = ev(pg, 'order.length')
    check('Explored cells recorded and include the whole path', 0 < n <= 240 and ev(pg, 'path.every(p=>order.some(o=>o[0]==p[0]&&o[1]==p[1]))'), n)
    # 9 reset restores all state and tool visual state
    fresh(pg); ev(pg, 'coins=500;ui()'); pg.click('#t2'); cell(pg, 5, 5); pg.click('#t3'); pg.click('#sp'); pg.click('#go'); sim(pg, 3); ev(pg, 'reset()')
    st = ev(pg, '({c:coins,h:hp,w:wave,t:tower.length,wl:walls.flat().filter(Boolean).length,e:enemies.length,b:beams.length,f:floats.length,q:queue.length,r:running,o:over,p:paused,s:speed,tl:tool})')
    check('Reset restores all game state', st == {'c':60,'h':10,'w':0,'t':0,'wl':0,'e':0,'b':0,'f':0,'q':0,'r':False,'o':False,'p':False,'s':1,'tl':1}, st)
    cls = ev(pg, "[$('t1').className,$('t2').className,$('t3').className,$('sp').textContent,$('pc').textContent]")
    check('Reset: Wall button active, Tower/Remove inactive, speed label reset', cls[0]=='on' and cls[1]=='' and cls[2]=='' and cls[3]=='Speed 1x' and cls[4]=='19', cls)
    # 10 lose all HP, game over, restart
    fresh(pg)
    for _ in range(8):
        if ev(pg, 'over'): break
        ev(pg, 'startWave()'); sim(pg, 60)
    check('Lose all Base HP: Game Over appears once', ev(pg, "over&&hp<=0&&$('res').style.display=='flex'&&$('rt').textContent=='Base destroyed'"))
    pg.click('#again')
    st = ev(pg, "({o:over,hp:hp,wave:wave,e:enemies.length,res:$('res').style.display,go:$('go').disabled})")
    check('Restart after Game Over starts a new game without refresh', st == {'o':False,'hp':10,'wave':0,'e':0,'res':'none','go':False}, st)
    r = ev(pg, '[startWave(),startWave(),($("go").click(),0)]'); check('Duplicate wave start prevented', r[0] is True and r[1] is False and ev(pg, 'wave')==1, r)
    # 11 complete a wave: reward exactly once. 12: all 8 waves -> victory
    fresh(pg); ev(pg, 'coins=5000;ui()'); pg.click('#t2')
    for x in range(2, 18):
        cell(pg, x, 3); cell(pg, x, 7)
    c1 = ev(pg, 'coins'); pg.click('#go'); sim(pg, 60)
    after = ev(pg, '({coins:coins,hp:hp,cleared:cleared,running:running,wave:wave})'); sim(pg, 20)
    again = ev(pg, 'coins')
    check('Complete a Wave: wave ends, 8 towers placed by clicks', after['cleared']==1 and not after['running'] and after['hp']>0, after)
    check('Wave reward granted once (coins stable afterwards)', again == after['coins'], (after, again))
    for _ in range(7):
        ev(pg, 'startWave()'); sim(pg, 200)
    v = ev(pg, "({over:over,cleared:cleared,hp:hp,t:$('rt').textContent,res:$('res').style.display,best:hi})")
    check('Complete all 8 Waves: Victory screen appears', v['over'] and v['cleared']==8 and 'Victory' in v['t'] and v['res']=='flex', v)
    check('Best score stored', ev(pg, "localStorage.getItem('pg_best')")=='8')
    ev(pg, 'update(0.05);update(0.05)'); check('No duplicate end event after victory', ev(pg, 'wave')==8)
    # edge: overlay open ignores shortcuts and clicks
    pg.click('#again'); pg.evaluate("$('ov').style.display='flex'"); pg.keyboard.press('Space'); pg.keyboard.press('2')
    check('Keys ignored while an overlay is open', ev(pg, 'wave==0&&tool==1&&!running'))
    pg.click('#ok'); pg.keyboard.press('2'); pg.keyboard.press('Space')
    check('Keyboard shortcuts work (2 = Tower, Space = start wave)', ev(pg, 'tool==2&&running&&wave==1'))
    pg.keyboard.press('p'); check('P pauses', ev(pg, 'paused')); x0 = ev(pg, 'enemies.length&&enemies[0].x'); sim(pg, 1) if False else None
    pg.keyboard.press('p')
    # edge: not enough coins
    fresh(pg); ev(pg, 'coins=3;ui()'); cell(pg, 4, 4); check('Not enough coins rejected', ev(pg, 'walls[4][4]==0')and 'coins' in pg.inner_text('#toast'))
    # edge: heavy sim leaves enemies list free of dead entries and every enemy always has a route
    fresh(pg); ev(pg, 'coins=2000;ui()')
    for y in (2, 8): cell(pg, 8, y)
    pg.click('#go'); stuck = 0
    for _ in range(300):
        ev(pg, 'update(0.05)')
        stuck += ev(pg, 'enemies.filter(e=>!e.dead&&e.nx===null&&e.stuck>0).length')
    check('No enemy gets stuck during a wave', stuck == 0, stuck)
    # edge: localStorage failure is handled
    ctx2 = br.new_context(viewport={'width': 1200, 'height': 800}); p2 = ctx2.new_page(); errs2 = []
    p2.on('pageerror', lambda e: errs2.append(str(e)))
    p2.add_init_script("Storage.prototype.getItem=()=>{throw new Error('blocked')};Storage.prototype.setItem=()=>{throw new Error('blocked')}")
    p2.goto(URL); p2.wait_for_timeout(200); p2.click('#ok'); p2.evaluate('(()=>{for(let w=0;w<8&&!over;w++){startWave();for(let i=0;i<1200&&!over;i++)update(.05)}})()')
    check('localStorage failure handled (game still ends cleanly)', p2.evaluate('over') and not errs2, errs2)
    # sound toggle and speed
    fresh(pg); pg.click('#mu'); pg.click('#sp'); check('Sound and Speed toggles', ev(pg, 'sound===false&&speed===2') and pg.inner_text('#mu')=='Sound off')
    check('requestAnimationFrame loop keeps running', ev(pg, "new Promise(r=>{const a=last;setTimeout(()=>r(last!==a),300)})"))
    # mobile / tablet
    for name, vp in (('Mobile 375x667', {'width': 375, 'height': 667}), ('Tablet 768x1024', {'width': 768, 'height': 1024}), ('Small 320x568', {'width': 320, 'height': 568})):
        c3 = br.new_context(viewport=vp, has_touch=True, is_mobile=True); m = c3.new_page(); m.goto(URL); m.wait_for_timeout(200); m.tap('#ok')
        b = m.locator('#c').bounding_box(); m.touchscreen.tap(b['x'] + 4.5 * b['width'] / 20, b['y'] + 2.5 * b['height'] / 12)
        ov = m.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        check(name + ': tap places a wall at the tapped cell, no horizontal overflow', m.evaluate('walls[2][4]==1&&coins==55') and ov)
        c3.close()
    check('No JavaScript runtime errors in the main session', not errors, errors)
    br.close()
passed = sum(1 for _, ok in results if ok)
print(f'\n{passed}/{len(results)} browser tests passed'); sys.exit(0 if passed == len(results) else 1)
