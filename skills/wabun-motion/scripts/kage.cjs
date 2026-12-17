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
function compile({id,font={},edit={},groups,face="mincho",whole=false,elong}){
  const k=new Kage();
  if(!['mincho','gothic','round','pixel','bevel','inline'].includes(face)) throw Error("Unknown face "+face);
  if(face!=='mincho'){ k.kShotai=k.kGothic; k.kFont.kWidth=face==='inline'?8:6; }
  k.kUseCurve=true;
  for(const [key,v] of Object.entries(font)){
    if(!Object.hasOwn(k.kFont,key)||!key.startsWith("k")||!([v].flat().every(Number.isFinite))) throw Error("Unknown font value "+key);
    k.kFont[key]=v;
  }
  // Reject missing references and loops, which may otherwise silently remove components.
  const provenance = [];
  const loaded = new Set();
  function walk(key, chain=[]){
    const names = chain.map(frame => frame.id);
    const trace = [...names, key].join(" -> ");
    if(names.includes(key)) throw Error("Dependency cycle: "+trace);
    if(!Object.hasOwn(input.db,key)) throw Error("Missing component: "+trace);
    const data = input.db[key];
    if(typeof data !== "string" || !data.trim()) throw Error("Empty definition: "+trace);
    if(!loaded.has(key)){
      k.kBuhin.push(key,data);
      loaded.add(key);
    }
    data.split('$').forEach((record,index) => {
      const frame = {id:key, row:index+1, record};
      const fields = record.split(':');
      if(fields[0] === "99") walk(fields[7],[...chain,frame]);
      else if(input.audit) provenance.push({source:key, row:index+1, record, chain});
    });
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
  const rawShapes = parts.map(part => [...part.generateSVG(true).matchAll(/<path d="([^"]+)"/g)].map(m => m[1]));
  const controls = rows.flatMap((row,i) => row[0] === 0 && rawShapes[i].length === 0 ? [i+1] : []);
  const rawIds = rows.map((_,i) => i+1);
  const effective = input.audit ? rawIds.filter(n => !controls.includes(n)) : rawIds;
  if(input.audit && effective.some(n => rawShapes[n-1].length === 0))
    throw Error("Empty non-control segment(s) in "+id+": "+effective.filter(n => !rawShapes[n-1].length));
  const suggested = input.audit ? proposed.map(group => group.filter(n => effective.includes(n))).filter(group => group.length) : proposed;
  const grouped = whole ? [effective] : (groups ?? suggested);
  if(!Array.isArray(grouped) || !grouped.length || grouped.some(g => !Array.isArray(g) || !g.length))
    throw Error("Groups require nonempty arrays");
  const flat = grouped.flat().sort((a,b)=>a-b);
  if(flat.length!==effective.length || flat.some((n,i)=>n!==effective[i]))
    throw Error("Every effective raw segment must be used exactly once (effective: "+effective+")");
  const shapes=grouped.map(indices=>indices.flatMap(n=>rawShapes[n-1]));
  const output = {id,rows,proposed:suggested,grouped,shapes};
  if(elong!==undefined){
    if(whole || Object.keys(edit).length || !Array.isArray(elong) || !elong.length)
      throw Error("Use a nonempty elong array with separate strokes and no edit");
    const used=new Set();
    output.elong=elong.map(spec=>{
      const {seg,side,target_x,f0,f1,curve="smooth",gap=4}=spec;
      const row=rows[seg-1];
      const stroke=grouped.findIndex(group=>group.includes(seg));
      if(!Number.isInteger(seg) || !row || row[0]!==1 || row[4]!==row[6] ||
         row[3]>=row[5] || stroke<0 || grouped[stroke].length!==1)
        throw Error("elong needs a standalone horizontal segment: "+seg);
      if(used.has(seg)) throw Error("Duplicate elong segment "+seg);
      used.add(seg);
      if(![f0,f1,input.frames].every(Number.isInteger) || f0<0 || f1<=f0 || f1>=input.frames)
        throw Error("Invalid elong frame range");
      if(!["left","right"].includes(side) || !Number.isFinite(target_x) ||
         (side==="left" ? target_x>=row[3] : target_x<=row[5]))
        throw Error("elong must extend the specified endpoint outward");
      if(!Number.isFinite(gap) || gap<0) throw Error("Invalid elong gap");
      const easing={smooth:t=>t*t*(3-2*t),linear:t=>t,in:t=>t**3,out:t=>1-(1-t)**3};
      if(!Object.hasOwn(easing,curve)) throw Error("Invalid elong curve");
      const start=side==="left" ? row[3] : row[5];
      const samples=[];
      for(let f=f0;f<=f1;f++){
        const x=start+(target_x-start)*easing[curve]((f-f0)/(f1-f0));
        // Preserve component transforms and options. Freeze all other strokes.
        const strokes=k.getEachStrokes(data);
        strokes[seg-1][side==="left" ? "x1" : "x2"]=x;
        const polygons=new engine.Polygons();
        k.kFont.getDrawers(strokes)[seg-1](polygons);
        const paths=[...polygons.generateSVG(true).matchAll(/<path d="([^"]+)"/g)].map(m=>m[1]);
        if(!paths.length) throw Error("Empty elong at frame "+f);
        samples.push({x,paths});
      }
      return {seg,stroke:stroke+1,side,f0,f1,gap,samples};
    });
  }
  if(input.audit) Object.assign(output,{rawShapes,controls,provenance});
  return output;
}
for(const job of input.jobs){
  try {
    result.push(compile(job));
  } catch(error){
    if(!input.audit) throw error;
    result.push({id:job.id,error:error.message});
  }
}
process.stdout.write(JSON.stringify(result));
