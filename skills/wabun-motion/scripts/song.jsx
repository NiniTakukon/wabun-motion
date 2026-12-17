// Adapted from the local editable MV experiment. Run in a clean session.
(function(d){
    var base=File($.fileName).parent.fsName+"/";
    var proj=app.project, start=new Date().getTime();
    var count=0,moving=0,transformKeys=0;
    var W=d.width,H=d.height,FPS=d.fps,TOTAL_F=d.total_frames;
    function log(s){
        var f=File(base+"song.log");
        f.encoding="UTF-8";
        if(!f.open("a")) throw Error("Cannot log");
        f.writeln(s);
        f.close();
    }
    var dst=File(base+"Song.aep");
    if(!proj || proj.file || proj.numItems || proj.dirty || dst.exists) throw Error("Requires empty project and fresh output");
    var fMaster=proj.items.addFolder("00_Master");
    var fActs=proj.items.addFolder("01_Acts");
    var fCues=proj.items.addFolder("02_Cues");
    var fMedia=proj.items.addFolder("03_Media");
    function footage(path,sequence){
        var opt=new ImportOptions(File(path));
        if(sequence){opt.sequence=true; opt.forceAlphabetical=true;}
        var item=proj.importFile(opt);
        if(sequence){
            item.mainSource.conformFrameRate=FPS;
            item.mainSource.alphaMode=AlphaMode.PREMULTIPLIED;
        }
        item.parentFolder=fMedia;
        return item;
    }
    function makeComp(name, durFrames, folder) {
      var c = proj.items.addComp(name, W, H, 1, durFrames / FPS, FPS);
      c.motionBlur = true;
      c.shutterAngle = 144;
      c.shutterPhase = -72;
      if (folder) c.parentFolder = folder;
      return c;
    }

    function bezShape(loop) {
      var p = new Shape();
      var v = [], i = [], o = [];
      for (var m = 0; m < loop.length; m++) {
        v.push([loop[m][0], loop[m][1]]);
        i.push([loop[m][2], loop[m][3]]);
        o.push([loop[m][4], loop[m][5]]);
      }
      p.vertices = v;
      p.inTangents = i;
      p.outTangents = o;
      p.closed = true;
      return p;
    }

    function polylineShape(pts) {
      var p = new Shape();
      var v = [], i = [], o = [];
      for (var m = 0; m < pts.length; m++) {
        v.push([pts[m][0], pts[m][1]]);
        i.push([0, 0]);
        o.push([0, 0]);
      }
      p.vertices = v;
      p.inTangents = i;
      p.outTangents = o;
      p.closed = false;
      return p;
    }

    function applyEase(prop, keysArr) {
      if (!prop || prop.numKeys < 2) return;
      var vt = prop.propertyValueType;
      var isSpatial = (vt === PropertyValueType.TwoD_SPATIAL || vt === PropertyValueType.ThreeD_SPATIAL);
      for (var k = 1; k <= prop.numKeys; k++) {
        var row = keysArr[k - 1];
        var etype = (row && typeof row[row.length - 1] === "string") ? row[row.length - 1] : "out";
        if (etype === "hold") {
          prop.setInterpolationTypeAtKey(k, KeyframeInterpolationType.HOLD, KeyframeInterpolationType.HOLD);
          continue;
        }
        if (etype === "linear") {
          prop.setInterpolationTypeAtKey(k, KeyframeInterpolationType.LINEAR, KeyframeInterpolationType.LINEAR);
          continue;
        }
        var inflIn = 78, inflOut = 78;
        if (etype === "out") { inflIn = 84; inflOut = 28; }
        else if (etype === "in") { inflIn = 28; inflOut = 76; }
        else if (etype === "smooth") { inflIn = 62; inflOut = 62; }
        var eIn = new KeyframeEase(0, inflIn);
        var eOut = new KeyframeEase(0, inflOut);
        try {
          if (isSpatial) {
            prop.setTemporalEaseAtKey(k, [eIn], [eOut]);
          } else {
            var val = prop.keyValue(k);
            var dim = (val instanceof Array) ? val.length : 1;
            var aIn = [], aOut = [];
            for (var d = 0; d < dim; d++) { aIn.push(eIn); aOut.push(eOut); }
            prop.setTemporalEaseAtKey(k, aIn, aOut);
          }
        } catch (e) { log("warning "+e.toString()); }
      }
    }

    function addAirCushion(comp, cu, durF) {
      var sw = Math.max(64, Math.round(cu.rx * 2));
      var sh = Math.max(64, Math.round(cu.ry * 2));
      var sol = comp.layers.addSolid([0.031, 0.016, 0.051], "Air Cushion", sw, sh, 1, durF / FPS);
      sol.position.setValue([cu.x, cu.y]);
      // Soft elliptical mask matching radial dark-velvet falloff
      var mask = sol.Masks.addProperty("ADBE Mask Atom");
      mask.maskMode = MaskMode.ADD;
      var rx = sw * 0.44, ry = sh * 0.44, cx = sw * 0.5, cy = sh * 0.5;
      var k = 0.5522847;
      var mShape = new Shape();
      mShape.vertices = [[cx, cy - ry], [cx + rx, cy], [cx, cy + ry], [cx - rx, cy]];
      mShape.inTangents = [[-rx * k, 0], [0, -ry * k], [rx * k, 0], [0, ry * k]];
      mShape.outTangents = [[rx * k, 0], [0, ry * k], [-rx * k, 0], [0, -ry * k]];
      mShape.closed = true;
      mask.property("ADBE Mask Shape").setValue(mShape);
      mask.property("ADBE Mask Feather").setValue([sw * 0.36, sh * 0.44]);
      mask.property("ADBE Mask Offset").setValue(-Math.min(sw, sh) * 0.16);
      var op = sol.property("ADBE Transform Group").property("ADBE Opacity");
      var peak = Math.min(72, cu.strength * 72);
      var fin = Math.min(5, Math.max(2, Math.floor(durF * 0.15)));
      var fout = Math.max(fin + 1, durF - 5);
      op.setValueAtTime(0, 0);
      op.setValueAtTime(fin / FPS, peak);
      op.setValueAtTime(fout / FPS, peak);
      op.setValueAtTime(durF / FPS, 0);
      sol.label = 11;
    }

    function populateCueComp(comp, cd, groupFilter) {
      var durF = cd.dur_f;
      // 1. Air cushions (bottom-most)
      if (!groupFilter || groupFilter === "front") {
        // Put cushions behind front reading text (on split_puppet, cushion goes in front comp right behind reading line!)
        for (var ci = 0; ci < cd.cushions.length; ci++) {
          addAirCushion(comp, cd.cushions[ci], durF);
        }
      }

      // 2. Hairline rules & arcs (native AE Trim Paths!)
      for (var ri = 0; ri < cd.rules.length; ri++) {
        var r = cd.rules[ri];
        if (groupFilter && r.group !== groupFilter) continue;
        var rl = comp.layers.addShape();
        rl.name = r.name || ("rule_" + ri);
        rl.motionBlur = true;
        rl.inPoint = r.in_f / FPS;
        rl.outPoint = r.out_f / FPS;
        rl.label = 2;
        var rtr = rl.property("ADBE Transform Group");
        rtr.property("ADBE Anchor Point").setValue([0, 0]);
        rtr.property("ADBE Position").setValue([0, 0]);

        var rRoot = rl.property("ADBE Root Vectors Group");
        var rPathGrp = rRoot.addProperty("ADBE Vector Shape - Group");
        rPathGrp.property("ADBE Vector Shape").setValue(polylineShape(r.pts));
        var rStroke = rRoot.addProperty("ADBE Vector Graphic - Stroke");
        rStroke.property("ADBE Vector Stroke Color").setValue(r.color);
        rStroke.property("ADBE Vector Stroke Width").setValue(r.width);
        rStroke.property("ADBE Vector Stroke Line Cap").setValue(1); // Butt cap for razor-sharp ends!

        var trim = rRoot.addProperty("ADBE Vector Filter - Trim");
        var tStart = trim.property("ADBE Vector Trim Start");
        var tEnd = trim.property("ADBE Vector Trim End");
        for (var ti = 0; ti < r.trim_keys.length; ti++) {
          var tk = r.trim_keys[ti];
          tStart.setValueAtTime(tk[0] / FPS, tk[1]);
          tEnd.setValueAtTime(tk[0] / FPS, tk[2]);
        }
        applyEase(tEnd, [[0, 0, "out"], [1, 100, "out"]]);

        var rOp = rtr.property("ADBE Opacity");
        for (var oi = 0; oi < r.op_keys.length; oi++) {
          rOp.setValueAtTime(r.op_keys[oi][0] / FPS, r.op_keys[oi][1]);
        }
      }

      // 3. Vector Shape Layers (True KAGE Razor Mincho strokes + NotoSerifJP Mincho outlines + diamonds)
      for (var si = 0; si < cd.shapes.length; si++) {
        var sh = cd.shapes[si];
        if (groupFilter && sh.group !== groupFilter) continue;
        var l = comp.layers.addShape();
        l.name = sh.name;
        l.motionBlur = true;
        l.inPoint = sh.in_f / FPS;
        l.outPoint = sh.out_f / FPS;
        l.label = sh.morph_frames ? 1 : 9;
        count++;
        if(sh.morph_frames) moving++;

        var tr = l.property("ADBE Transform Group");
        tr.property("ADBE Anchor Point").setValue([0, 0]);

        var root = l.property("ADBE Root Vectors Group");
        var baseLoops = sh.loops;
        var nLoops = baseLoops.length;
        for (var li = 0; li < nLoops; li++) {
          var pg = root.addProperty("ADBE Vector Shape - Group");
          pg.name = "Path " + (li + 1);
          if (!sh.morph_frames) {
            pg.property("ADBE Vector Shape").setValue(bezShape(baseLoops[li]));
          }
        }

        // Write KAGE parametric horizontal elongation morph frames (if present!)
        if (sh.morph_frames && sh.morph_frames.length > 0) {
          for (var mi = 0; mi < sh.morph_frames.length; mi++) {
            var mf = sh.morph_frames[mi];
            var mt = mf[0] / FPS;
            var mLoops = mf[1];
            for (var lp_i = 0; lp_i < nLoops; lp_i++) {
              root.property(lp_i + 1).property("ADBE Vector Shape").setValueAtTime(mt, bezShape(mLoops[lp_i]));
            }
          }
        }

        // Fill (EvenOdd) or Outline Stroke (for ghost echo layers)
        if (sh.stroke_width && sh.stroke_width > 0) {
          var st = root.addProperty("ADBE Vector Graphic - Stroke");
          st.property("ADBE Vector Stroke Color").setValue(sh.color);
          st.property("ADBE Vector Stroke Width").setValue(sh.stroke_width);
        } else {
          var fl = root.addProperty("ADBE Vector Graphic - Fill");
          fl.property("ADBE Vector Fill Color").setValue(sh.color);
          fl.property("ADBE Vector Fill Rule").setValue(2); // Even-Odd preserves all inner counters!
        }

        function setTrack(prop,rows,dimensions){
          var times=[], values=[];
          for(var k=0;k<rows.length;k++){
            times.push(rows[k][0]/FPS);
            values.push(dimensions===1?rows[k][1]:[rows[k][1],rows[k][2]]);
          }
          if(!times.length) return;
          var constant=true;
          for(var v=1;v<values.length;v++){
            if(String(values[v])!==String(values[0])) constant=false;
          }
          if(constant) prop.setValue(values[0]);
          else {
            prop.setValuesAtTimes(times,values);
            applyEase(prop,rows);
          }
          transformKeys+=prop.numKeys;
        }
        if(!d.reference){
          setTrack(tr.property("ADBE Position"),sh.pos_keys,2);
          setTrack(tr.property("ADBE Scale"),sh.scale_keys,2);
          setTrack(tr.property("ADBE Rotate Z"),sh.rot_keys,1);
          setTrack(tr.property("ADBE Opacity"),sh.op_keys,1);
          continue;
        }
        // Reference per-key writer
        var pProp = tr.property("ADBE Position");
        for (var pi = 0; pi < sh.pos_keys.length; pi++) {
          var pk = sh.pos_keys[pi];
          pProp.setValueAtTime(pk[0] / FPS, [pk[1], pk[2]]);
        }
        applyEase(pProp, sh.pos_keys);

        var sProp = tr.property("ADBE Scale");
        for (var ki = 0; ki < sh.scale_keys.length; ki++) {
          var sk = sh.scale_keys[ki];
          sProp.setValueAtTime(sk[0] / FPS, [sk[1], sk[2]]);
        }
        applyEase(sProp, sh.scale_keys);

        var rotProp = tr.property("ADBE Rotate Z");
        for (var rki = 0; rki < sh.rot_keys.length; rki++) {
          var rk = sh.rot_keys[rki];
          rotProp.setValueAtTime(rk[0] / FPS, rk[1]);
        }
        applyEase(rotProp, sh.rot_keys);

        var opProp = tr.property("ADBE Opacity");
        for (var oki = 0; oki < sh.op_keys.length; oki++) {
          var ok = sh.op_keys[oki];
          opProp.setValueAtTime(ok[0] / FPS, ok[1]);
        }
        applyEase(opProp, sh.op_keys);
      }
    }

    function applyCompPolish(layer, cd, isBackPass) {
      // Comp-level unified optical drop shadow + micro cinema glow (ZERO intra-stroke shadows!)
      var fx = layer.property("ADBE Effect Parade");
      if (cd.shadow && !isBackPass) {
        try {
          var ds = fx.addProperty("ADBE Drop Shadow");
          ds.property("ADBE Drop Shadow-0001").setValue([0.025, 0.012, 0.045]);
          ds.property("ADBE Drop Shadow-0002").setValue(116); // ~45% opacity
          ds.property("ADBE Drop Shadow-0003").setValue(135);
          ds.property("ADBE Drop Shadow-0004").setValue(3.5);
          ds.property("ADBE Drop Shadow-0005").setValue(14);
        } catch (e) { log("warning "+e.toString()); }
      }
      if (cd.glow && cd.glow > 0.01) {
        try {
          var gl = fx.addProperty("ADBE Glo2");
          gl.property("ADBE Glo2-0002").setValue(198); // ~78% threshold — whispers only on highlights!
          gl.property("ADBE Glo2-0003").setValue(20);
          gl.property("ADBE Glo2-0004").setValue(cd.glow);
        } catch (e) { log("warning "+e.toString()); }
      }
    }

    function addWhitePlateCrimsonReg(actComp, cueComp, startSec, dx, dy, opPct) {
      // Comp-level unified crimson letterpress registration plate BEHIND obsidian ink (ZERO internal seam bleed!)
      var reg = actComp.layers.add(cueComp);
      reg.name = cueComp.name + " [Crimson Reg]";
      reg.startTime = startSec;
      reg.position.setValue([W * 0.5 + dx, H * 0.5 + dy]);
      reg.opacity.setValue(opPct);
      var tint = reg.property("ADBE Effect Parade").addProperty("ADBE Tint");
      tint.property("ADBE Tint-0001").setValue([0.765, 0.031, 0.145]);
      tint.property("ADBE Tint-0002").setValue([0.765, 0.031, 0.145]);
      tint.property("ADBE Tint-0003").setValue(100);
      return reg;
    }

    function addWaterReflection(actComp, cueComp, startSec) {
      // Genuine AE animated Ocean Ripple Reflection below waterline y=(cd.waterline || H*.68)!
      var ref = actComp.layers.add(cueComp);
      ref.name = cueComp.name + " [Ocean Reflection]";
      ref.startTime = startSec;
      ref.blendingMode = BlendingMode.SCREEN;
      var tr = ref.property("ADBE Transform Group");
      tr.property("ADBE Anchor Point").setValue([W * 0.5, (cd.waterline || H*.68)]);
      tr.property("ADBE Position").setValue([W * 0.5, (cd.waterline || H*.68)]);
      tr.property("ADBE Scale").setValue([100, -86]);
      tr.property("ADBE Opacity").setValue(44);

      // Clip cleanly below the ocean horizon (in layer-local space, y<=(cd.waterline || H*.68) mirrors into screen y>=(cd.waterline || H*.68)!)
      var m = ref.Masks.addProperty("ADBE Mask Atom");
      var ms = new Shape();
      ms.vertices = [[0, 0], [W, 0], [W, (cd.waterline || H*.68)], [0, (cd.waterline || H*.68)]];
      ms.inTangents = [[0, 0], [0, 0], [0, 0], [0, 0]];
      ms.outTangents = [[0, 0], [0, 0], [0, 0], [0, 0]];
      ms.closed = true;
      m.property("ADBE Mask Shape").setValue(ms);
      m.property("ADBE Mask Feather").setValue([0, 22]);

      var fx = ref.property("ADBE Effect Parade");
      try {
        var ww = fx.addProperty("ADBE Wave Warp");
        ww.property("ADBE Wave Warp-0002").setValue(6);   // Wave Height
        ww.property("ADBE Wave Warp-0003").setValue(54);  // Wave Width
        ww.property("ADBE Wave Warp-0004").setValue(90);  // Horizontal ripples
        ww.property("ADBE Wave Warp-0005").setValue(0.85);
      } catch (e) { log("warning "+e.toString()); }
      try {
        var bl = fx.addProperty("ADBE Box Blur2");
        bl.property("ADBE Box Blur2-0001").setValue(2.6);
      } catch (e) { log("warning "+e.toString()); }
      return ref;
    }

    var master=makeComp("00_Master",TOTAL_F,fMaster);
    if(d.audio) master.layers.add(footage(d.audio,false));
    if(d.plate) master.layers.add(footage(d.plate,false)).audioEnabled=false;
    function place(comp,source,frame){
        var layer=comp.layers.add(source);
        layer.startTime=frame/FPS;
        return layer;
    }
    function foreground(act,cd){
        if(cd.foreground) place(act,footage(cd.foreground.path,true),cd.foreground.start_f-cd.actStart);
    }
    for(var a=0;a<d.acts.length;a++){
        var meta=d.acts[a];
        var act=makeComp(meta.name,meta.end_f-meta.start_f,fActs);
        place(master,act,meta.start_f);
        for(var j=0;j<d.cues.length;j++){
            var cd=d.cues[j];
            if(cd.act!==meta.id) continue;
            cd.actStart=meta.start_f;
            var offset=cd.start_f-meta.start_f;
            var split=cd.plate_mode==="split_puppet";
            if(split){
                var back=makeComp(cd.name+"_Back",cd.dur_f,fCues);
                populateCueComp(back,cd,"back");
                applyCompPolish(place(act,back,offset),cd,true);
                foreground(act,cd);
            }
            var cue=makeComp(cd.name,cd.dur_f,fCues);
            populateCueComp(cue,cd,split?"front":null);
            if(cd.plate_mode==="white"){
                var reg=cd.registration||[5,4,76];
                addWhitePlateCrimsonReg(act,cue,offset/FPS,reg[0],reg[1],reg[2]);
            }
            applyCompPolish(place(act,cue,offset),cd,false);
            if(cd.plate_mode==="water") addWaterReflection(act,cue,offset/FPS);
            if(!split) foreground(act,cd);
            log("cue "+cd.index+" layers "+cue.numLayers);
        }
    }
    if(count!==d.expected) throw Error("Vector layer count mismatch "+count+" vs "+d.expected);
    var queue=proj.renderQueue.items.add(master);
    queue.timeSpanStart=d.render[0]/FPS;
    queue.timeSpanDuration=(d.render[1]-d.render[0])/FPS;
    var om=queue.outputModule(1), templates=om.templates, selected=null;
    for(var t=0;t<templates.length;t++){
        if(/H\.264/i.test(templates[t]) && /40 Mbps/.test(templates[t])) selected=templates[t];
    }
    if(!selected) throw Error("H.264 40 Mbps template unavailable");
    om.applyTemplate(selected);
    queue.outputModule(1).file=File(base+"preview.mp4");
    proj.save(dst);
    log("metrics "+[count,moving,transformKeys,new Date().getTime()-start].join(" "));
})(/*DATA*/);
