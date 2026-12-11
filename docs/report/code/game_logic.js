function rebuild(){
 for(let y=0;y<H;y++)for(let x=0;x<W;x++)cost[y][x]=walls[y][x]?WALL:1;
 for(const t of tower)for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){const x=t[0]+dx,y=t[1]+dy;if((dx||dy)&&inGrid(x,y)&&!walls[y][x])cost[y][x]+=NEAR_COST}
}
function recalc(){const r=dijkstra(SP[0],SP[1],BS[0],BS[1],true);path=r.path;order=r.vis;reveal=0;$('pc').textContent=r.cost>=INF?'-':r.cost}
const nextStep=(x,y)=>dijkstra(x,y,BS[0],BS[1]).path[1]||null;

/* ---- Placement rules ---- */
const enemyOn=(x,y)=>enemies.some(e=>!e.dead&&((e.cx==x&&e.cy==y)||(e.nx==x&&e.ny==y)));
function routesProblem(){
 if(dijkstra(SP[0],SP[1],BS[0],BS[1]).cost>=INF)return 'route';
 for(const e of enemies){if(e.dead)continue;const sx=e.nx!==null?e.nx:e.cx,sy=e.nx!==null?e.ny:e.cy;if(dijkstra(sx,sy,BS[0],BS[1]).cost>=INF)return 'enemy'}
 return '';
}
function build(x,y){
 if(!inGrid(x,y))return false;
 if(tool==3){
  if(isEnd(x,y))return fail('Spawn and Base cannot be changed.',x,y);
  if(walls[y][x])walls[y][x]=0;else if(towerAt(x,y)>=0)tower.splice(towerAt(x,y),1);else return fail('Nothing to remove here.',x,y);
  rebuild();recalc();toast('Removed.','ok');beep(400,.06);return true;
 }
 if(isEnd(x,y))return fail('Spawn and Base cells are protected.',x,y);
 if(walls[y][x]||towerAt(x,y)>=0)return fail('That cell is already used.',x,y);
 const price=tool==1?WALL_PRICE:TOWER_PRICE;
 if(coins<price)return fail('Not enough coins ($'+price+' needed).',x,y);
 if(tool==1){
  if(enemyOn(x,y))return fail('An enemy is on or heading to that cell.',x,y);
  walls[y][x]=1;rebuild();const bad=routesProblem();
  if(bad){walls[y][x]=0;rebuild();return fail(bad=='route'?"Can't block the whole route. Leave a gap.":'That wall would trap an enemy.',x,y)}
  toast('Wall placed.','ok');
 }else{tower.push([x,y,0]);rebuild();toast('Tower placed. Dashed circle = range.','ok')}
 coins-=price;beep(520,.08);recalc();ui();return true;
}

