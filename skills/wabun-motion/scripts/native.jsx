// Generated standalone AE script. Run on an empty project only.
(function(d){
  var base=File($.fileName).parent.fsName+'/',dst=File(base+'Lettering.aep');
  if(dst.exists||!app.project||app.project.file||app.project.numItems)throw Error('Use an empty new project and a new output folder');
  var fps=d.fps;
  function comp(name){return app.project.items.addComp(name,d.size[0],d.size[1],1,d.frames/fps,fps)}
  var hero=comp('01   Lettering'), ink=comp('02   Strokes   /   Alpha');
  function bez(c){
    var p=new Shape(),v=[],i=[],o=[];
    for(var m=0;m<c.length;m++){v.push(c[m].slice(0,2));i.push(c[m].slice(2,4));o.push(c[m].slice(4,6))}
    p.vertices=v;p.inTangents=i;p.outTangents=o;p.closed=true;return p
  }
  for(var j=0;j<d.layers.length;j++){
    var b=d.layers[j],a=b.frames,l=ink.layers.addShape(),root=l.property('ADBE Root Vectors Group');
    l.name=b.name;l.inPoint=a[0][0]/fps;l.outPoint=(a[a.length-1][0]+1)/fps;
    l.label=Number(b.id.split('.')[0])%2?8:14;
    var tr=l.property('ADBE Transform Group');
    tr.property('ADBE Anchor Point').setValue([0,0]);tr.property('ADBE Position').setValue([0,0]);
    var paths=b.static_paths||a[0][2];
    for(var p=0;p<paths.length;p++)root.addProperty('ADBE Vector Shape - Group').name=b.name+' · '+(p+1);
    var fill=root.addProperty('ADBE Vector Graphic - Fill');
    fill.property('ADBE Vector Fill Color').setValue(b.color);
    fill.property('ADBE Vector Fill Rule').setValue(2);
    if(b.static_paths)for(p=0;p<paths.length;p++)root.property(p+1).property('ADBE Vector Shape').setValue(bez(paths[p]));
    for(var n=0;n<a.length;n++){
      var t=a[n][0]/fps;
      tr.property('ADBE Opacity').setValueAtTime(t,a[n][1]);
      if(!b.static_paths)for(p=0;p<paths.length;p++)root.property(p+1).property('ADBE Vector Shape').setValueAtTime(t,bez(a[n][2][p]));
    }
  }
  hero.layers.addSolid(d.background,'Proof background',d.size[0],d.size[1],1,d.frames/fps);
  hero.layers.add(ink);
  hero.time=ink.time=d.settle/fps;
  if(typeof wabunQueueFrame === "function"){
    wabunQueueFrame(ink,d.settle);
    app.project.save(dst);
  } else {
    hero.openInViewer();app.project.save(dst);
    hero.saveFrameToPng(d.settle/fps,File(base+'AE.png'));
  }
})(/*PLAN*/);
