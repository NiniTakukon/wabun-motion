// Read JSON over stdin. Resolve dependencies from the caller's project, not the skill.
const fs = require('node:fs');
const path = require('node:path');
const bundled = path.join(__dirname, '..', 'assets', 'kage-engine');
let engine;
try { engine = require(bundled); }
catch (e) {
  if (!fs.existsSync(path.join(bundled, 'package.json'))) engine = require(require.resolve('@kurgm/kage-engine', { paths: [process.cwd()] }));
  else throw e;
}
const { Kage } = engine;
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const result=[];
for(const {id,font={},edit={},groups,face="mincho"} of input.jobs){
  const k=new Kage();
  if(!['mincho','gothic','round','pixel','bevel','inline'].includes(face)) throw Error("Unknown face "+face);
  if(face!=='mincho'){ k.kShotai=k.kGothic; k.kFont.kWidth=face==='inline'?8:6; }
  k.kUseCurve=true;
  for(const [key,v] of Object.entries(input.db)) k.kBuhin.push(key,v);
  for(const [key,v] of Object.entries(font)){
    if(!Object.hasOwn(k.kFont,key)||!key.startsWith("k")||!([v].flat().every(Number.isFinite))) throw Error("Unknown font value "+key);
    k.kFont[key]=v;
  }
  // Reject missing references and loops, which may otherwise silently remove components.
  function walk(key,stack=[]){
    if(stack.includes(key)||!Object.hasOwn(input.db,key)) throw Error("Unresolved component "+key);
    for(const q of input.db[key].split('$')) if(q.startsWith("99:"))walk(q.split(':')[7],stack.concat(key));
  }
  walk(id);
  const raw=k.getEachStrokes(input.db[id]);
  if(!raw.length)throw Error("Empty glyph "+id);
  const rows=raw.map(s=>[s.a1_100,s.a2_100,s.a3_100,s.x1,s.y1,s.x2,s.y2,s.x3,s.y3,s.x4,s.y4].filter(Number.isFinite));
  let data=input.db[id];
  if(Object.keys(edit).length){
    for(const [key,coords] of Object.entries(edit)){
      const row=rows[Number(key)-1];
      if(!row||coords.length!==row.length-3||!coords.every(Number.isFinite)) throw Error("Use complete coordinates for segment "+key);
      row.splice(3,coords.length,...coords);
    }
    // Only edit coordinates on plain forms. Preserve options by refusing lossy round-tripping.
    if(raw.some(s=>s.a1_opt||s.a2_opt||s.a3_opt||!s.a1_100)) throw Error("Use a tuned data record for option-bearing KAGE strokes");
    data=rows.map(s=>s.join(':')).join('$');
  }
  const parts=k.makeGlyph3(data);
  if(parts.length!==rows.length) throw Error('Segment count changed for '+id);
  let proposed=[];
  rows.forEach((s,i)=>{
    const prev=rows[i-1];
    const join=prev&&prev[0]===1&&prev[2]===2&&s[1]===22&&prev[5]===s[3]&&prev[6]===s[4];
    if(!join)proposed.push([]);
    proposed.at(-1).push(i+1);
  });
  const grouped=groups||proposed;
  if(grouped.flat().sort((a,b)=>a-b).some((n,i)=>n!==i+1)||grouped.flat().length!==rows.length)throw Error("Every raw segment must be used exactly once");
  const shapes=grouped.map(indices=>indices.flatMap(n=>[...parts[n-1].generateSVG(true).matchAll(/<path d="([^"]+)"/g)].map(m=>m[1])));
  result.push({id,rows,proposed,grouped,shapes});
}
process.stdout.write(JSON.stringify(result));
