"""Convert a cue-local letter plan to native AE transforms and path samples."""
import numpy as np
from glyph_source import preflight
from letter import geom, elong_paths, track, read


def relative(paths,pivot):
    result=[]
    for poly in paths:
        local=poly.copy()
        local[:,0]-=pivot
        result.append(local.reshape(-1,6).round(5).tolist())
    return result


def convert(plan,root):
    report,glyphs=preflight(plan,root,validate=geom)
    if not report["ok"]:
        raise ValueError(report)
    shapes=[]
    for j,(glyph,unit,info) in enumerate(glyphs,1):
        paths=geom(glyph,unit,info)
        morphs=elong_paths(glyph,unit,info)
        inherited={}
        for group in info.get("radical_groups",[]):
            center=np.vstack([np.vstack(paths[i-1])[:,0] for i in group["strokes"]]).mean(0)
            for i in group["strokes"]:
                inherited[i]={"pivot":center,**group}
        if any(not 1<=int(k)<=len(paths) for k in glyph.get("strokes",{})):
            raise ValueError("Unknown stroke")
        for n,polys in enumerate(paths,1):
            cfg={**inherited.get(n,{}),**glyph.get("strokes",{}).get(str(n),{})}
            pivot=np.asarray(cfg.get("pivot",np.vstack(polys)[:,0].mean(0)),float)
            keys=cfg.get("keys",[[0,0,0,1,1,0,100]])
            # Use the same timing validation as the standalone plan compiler.
            for _,(_,_,sx,sy,_,opacity) in track(cfg,plan["frames"]):
                if min(sx,sy)<=0 or not 0<=opacity<=100:
                    raise ValueError("Invalid transform")
            ease=cfg.get("curve","out")
            name=f"{j:02} {glyph['char']} {n:02} "+cfg.get("name","")
            layer=dict(name=name.strip(),group=glyph.get("group","front"),
                       in_f=keys[0][0],out_f=cfg.get("end",plan["frames"]),
                       loops=relative(polys,pivot),color=cfg.get("color",glyph.get("color",[.99,.976,.93])),
                       pos_keys=[],scale_keys=[],rot_keys=[],op_keys=[],morph_frames=None)
            for f,x,y,sx,sy,angle,opacity in keys:
                layer["pos_keys"].append([f,x+pivot[0],y+pivot[1],ease])
                layer["scale_keys"].append([f,100*sx,100*sy,ease])
                layer["rot_keys"].append([f,angle,ease])
                layer["op_keys"].append([f,opacity,ease])
            if n in morphs:
                spec,samples=morphs[n]
                layer["morph_frames"]=[[spec["f0"]+i,relative(sample,pivot)]
                                       for i,sample in enumerate(samples)]
            shapes.append(layer)
    return shapes,report

