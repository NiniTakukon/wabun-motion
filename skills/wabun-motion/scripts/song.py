"""Build an editable song from cue-local vectors and render a master frame range."""
import argparse
import copy
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent


def _loops_to_skpath(loops, sk):
    p=sk.Path()
    p.setFillType(sk.PathFillType.kEvenOdd)
    for lp in loops:
        if len(lp)<3:
            continue
        p.moveTo(lp[0][0],lp[0][1])
        n=len(lp)
        for i in range(n):
            a=lp[i]; b=lp[(i+1)%n]
            p.cubicTo(a[0]+a[4],a[1]+a[5],b[0]+b[2],b[1]+b[3],b[0],b[1])
        p.close()
    return p


def _loops_bounds(loops):
    xs=[]; ys=[]
    for lp in loops:
        for pt in lp:
            xs.extend((pt[0],pt[0]+pt[2]*0.5,pt[0]+pt[4]*0.5))
            ys.extend((pt[1],pt[1]+pt[3]*0.5,pt[1]+pt[5]*0.5))
    return min(xs),min(ys),max(xs),max(ys)


def _clean_loop(lp, eps=0.05):
    pts=[list(pt) for pt in lp]
    changed=True
    while changed and len(pts)>3:
        changed=False
        n=len(pts)
        for i in range(n):
            j=(i+1)%n
            if math.hypot(pts[j][0]-pts[i][0],pts[j][1]-pts[i][1])<eps:
                pts[i][4]=pts[j][4]; pts[i][5]=pts[j][5]
                pts.pop(j)
                changed=True
                break
    return pts


def _loop_abs_area(lp):
    n=len(lp)
    if n<3:
        return 0.0
    s=0.0
    for i in range(n):
        x0,y0=lp[i][0],lp[i][1]
        x1,y1=lp[(i+1)%n][0],lp[(i+1)%n][1]
        s+=x0*y1-x1*y0
    return abs(s)*0.5


def _loops_valid(loops, trace_fn, Polygon, np):
    t_arr=np.linspace(0,1,20,endpoint=False)[None,:,None]
    u_arr=1.0-t_arr
    for lp in loops:
        if len(lp)<3:
            return False
        v,o,inn,b=[q[:,None,:] for q in trace_fn(lp)]
        xy=u_arr**3*v+3*u_arr*u_arr*t_arr*o+3*u_arr*t_arr*t_arr*inn+t_arr**3*b
        poly=Polygon(xy.reshape(-1,2))
        if not poly.is_valid or poly.area<1e-4:
            return False
    return True


def _sanitize_loops(loops, sk, points_fn, trace_fn, Polygon, np):
    """Repair micro self-intersections/pinches on a single layer while leaving valid loops untouched."""
    if _loops_valid(loops,trace_fn,Polygon,np):
        return loops,False
    p=_loops_to_skpath(loops,sk)
    sp=sk.Simplify(p)
    bez=[_clean_loop(lp) for lp in points_fn(sp)]
    bez=[[[round(v,2) for v in pt] for pt in lp] for lp in bez if len(lp)>=3 and _loop_abs_area(lp)>=0.05]
    if bez and _loops_valid(bez,trace_fn,Polygon,np):
        return bez,True
    return loops,False


def _settled(keys):
    return keys[1] if len(keys)>=2 else keys[0]


def _check_merge_warnings(cue_idx, char, unit, sis, subs):
    """Detect attribute/motion disagreements among legacy layers merged into one verified stroke."""
    first=subs[0]
    f_pos=_settled(first["pos_keys"])
    f_rel=[(round(k[1]-f_pos[1],2),round(k[2]-f_pos[2],2)) for k in first["pos_keys"]]
    f_rot=[round(k[1],2) for k in first["rot_keys"]]
    f_scl=[(round(k[1],2),round(k[2],2)) for k in first["scale_keys"]]
    f_peak=max(k[1] for k in first["op_keys"])
    diffs=set()
    for other in subs[1:]:
        if other.get("color")!=first.get("color"):
            diffs.add("color")
        if other.get("group")!=first.get("group"):
            diffs.add("group")
        if other.get("stroke_width",0.0)!=first.get("stroke_width",0.0):
            diffs.add("stroke_width")
        o_pos=_settled(other["pos_keys"])
        o_rel=[(round(k[1]-o_pos[1],2),round(k[2]-o_pos[2],2)) for k in other["pos_keys"]]
        if o_rel!=f_rel:
            diffs.add("pos_offset")
        if [round(k[1],2) for k in other["rot_keys"]]!=f_rot:
            diffs.add("rot_keys")
        if [(round(k[1],2),round(k[2],2)) for k in other["scale_keys"]]!=f_scl:
            diffs.add("scale_keys")
        if max(k[1] for k in other["op_keys"])!=f_peak:
            diffs.add("opacity_peak")
    if diffs:
        return dict(cue=cue_idx,char=char,unit=unit,source_segs=list(sis),diffs=sorted(diffs))
    return None


def _path_to_centered_layer(sk_path, r0, sk, points_fn, trace_fn=None, Polygon=None, np=None):
    """Extract, clean, and center an unrotated screen-space Skia path; simplify only if invalid."""
    def extract(path_obj):
        bez=[_clean_loop(lp) for lp in points_fn(path_obj)]
        bez=[lp for lp in bez if len(lp)>=3 and _loop_abs_area(lp)>=0.05]
        if not bez:
            return None
        x0,y0,x1,y1=_loops_bounds(bez)
        ucx=(x0+x1)*0.5; ucy=(y0+y1)*0.5
        centered=[[[round(pt[0]-ucx,2),round(pt[1]-ucy,2),round(pt[2],2),round(pt[3],2),
                    round(pt[4],2),round(pt[5],2)] for pt in lp] for lp in bez]
        radp=math.radians(r0); cp=math.cos(radp); sp_=math.sin(radp)
        return centered,round(ucx*cp-ucy*sp_,2),round(ucx*sp_+ucy*cp,2)

    res=extract(sk_path)
    if res is not None and (trace_fn is None or _loops_valid(res[0],trace_fn,Polygon,np)):
        return res
    simp=extract(sk.Simplify(sk_path))
    if simp is not None and (trace_fn is None or _loops_valid(simp[0],trace_fn,Polygon,np)):
        return simp
    if res is not None:
        return res
    if simp is not None:
        return simp
    raise ValueError("Empty reconstructed contour")


def _merge_verified_unit(subs, sk, points_fn, trace_fn=None, Polygon=None, np=None):
    """Merge constituent sNN layers belonging to one verified stroke unit in unrotated frame."""
    for sh in subs:
        if sh.get("morph_frames"):
            raise ValueError(f"Cannot merge morphing stroke layer {sh['name']}")
    rep=subs[0]
    r0=_settled(rep["rot_keys"])[1]
    rad=math.radians(-r0); cr=math.cos(rad); sr=math.sin(rad)
    merged=None
    for sh in subs:
        px,py=_settled(sh["pos_keys"])[1:3]
        ri=_settled(sh["rot_keys"])[1]
        ux=px*cr-py*sr; uy=px*sr+py*cr
        p=_loops_to_skpath(sh["loops"],sk)
        if abs(ri-r0)>1e-4:
            mat=sk.Matrix(); mat.postRotate(ri-r0); p.transform(mat)
        p.offset(ux,uy)
        merged=p if merged is None else sk.Op(merged,p,sk.PathOp.kUnion_PathOp)
    return _path_to_centered_layer(merged,r0,sk,points_fn,trace_fn,Polygon,np)


def _path_vertex_centroid(sk_path, points_fn):
    xs=[]; ys=[]
    for lp in points_fn(sk_path):
        for pt in lp:
            xs.append(pt[0]); ys.append(pt[1])
    if xs:
        return sum(xs)/len(xs),sum(ys)/len(ys)
    b=sk_path.getBounds()
    return b.centerX(),b.centerY()


def _fit_kage_affine(by_seg, src_groups, raw_shapes, r0, sk, union_fn, points_fn, np):
    """Fit 2D affine matrix from KAGE 200-unit space to unrotated screen space for split-unit fallback."""
    rad=math.radians(-r0); cr=math.cos(rad); sr=math.sin(rad)
    k_pts=[]; s_pts=[]
    k_all=sk.Rect.MakeEmpty(); s_all=sk.Rect.MakeEmpty()
    for si,segs in enumerate(src_groups,1):
        sh=by_seg[si]
        if sh.get("morph_frames"):
            continue
        svg_ds=[d for r in segs for d in raw_shapes[r-1]]
        if not svg_ds:
            continue
        kp=union_fn(svg_ds)
        k_all.join(kp.getBounds())
        px,py=_settled(sh["pos_keys"])[1:3]
        ri=_settled(sh["rot_keys"])[1]
        ux=px*cr-py*sr; uy=px*sr+py*cr
        sp=_loops_to_skpath(sh["loops"],sk)
        if abs(ri-r0)>1e-4:
            mat=sk.Matrix(); mat.postRotate(ri-r0); sp.transform(mat)
        sp.offset(ux,uy)
        s_all.join(sp.getBounds())
        k_pts.append(_path_vertex_centroid(kp,points_fn))
        s_pts.append(_path_vertex_centroid(sp,points_fn))
    if len(k_pts)>=3:
        A=np.array([[x,y,1.0] for x,y in k_pts],float)
        if np.linalg.matrix_rank(A)>=3:
            bx=np.array([x for x,_ in s_pts],float)
            by=np.array([y for _,y in s_pts],float)
            ax,_,_,_=np.linalg.lstsq(A,bx,rcond=None)
            ay,_,_,_=np.linalg.lstsq(A,by,rcond=None)
            if abs(ax[0]*ay[1]-ax[1]*ay[0])>1e-4:
                return sk.Matrix.MakeAll(float(ax[0]),float(ax[1]),float(ax[2]),
                                         float(ay[0]),float(ay[1]),float(ay[2]),0.0,0.0,1.0)
    sc_x=s_all.width()/max(1e-3,k_all.width())
    sc_y=s_all.height()/max(1e-3,k_all.height())
    sc=sc_y if k_all.height()>1e-2 else sc_x
    mat=sk.Matrix()
    mat.postTranslate(-k_all.centerX(),-k_all.centerY())
    mat.postScale(sc,sc)
    mat.postTranslate(s_all.centerX(),s_all.centerY())
    return mat


def _split_verified_unit(raw_segs, raw_shapes, affine_mat, r0, sk, union_fn, points_fn, trace_fn=None, Polygon=None, np=None):
    """Build one split verified stroke unit by transforming KAGE raw segments with the fitted affine."""
    svg_ds=[d for r in raw_segs for d in raw_shapes[r-1]]
    if not svg_ds:
        raise ValueError(f"Empty KAGE contours for raw segments {raw_segs}")
    kp=union_fn(svg_ds)
    kp.transform(affine_mat)
    return _path_to_centered_layer(kp,r0,sk,points_fn,trace_fn,Polygon,np)


def _shift_entrance_track(keys, start, exit_start):
    """Shift a layer's entrance keyframe window to align with stroke-order start."""
    if not keys:
        return keys
    if len(keys)==1:
        keys[0][0]=start
        return keys
    in_dur=max(1,keys[1][0]-keys[0][0])
    limit=(keys[2][0]-1) if len(keys)>=3 else exit_start
    if limit<=start:
        if len(keys)>=3 and start<keys[2][0]:
            return [[start,*keys[1][1:]]]+keys[2:]
        return keys
    keys[0][0]=start
    keys[1][0]=min(start+in_dur,limit)
    return keys


def _shift_morph_frames(morph_frames, delta, start, exit_start):
    """Shift elong morph_frames alongside staggered stroke entrance while staying before exit."""
    if not morph_frames:
        return morph_frames
    f0=morph_frames[0][0]; f1=morph_frames[-1][0]
    max_f1=max(start,exit_start-1)
    if delta==0 and f1<=max_f1:
        return morph_frames
    if f1+delta<=max_f1 and f0+delta>=0:
        return [[f+delta,paths] for f,paths in morph_frames]
    span=f1-f0
    if span<=max_f1-start:
        eff_delta=max_f1-f1
        return [[max(0,f+eff_delta),paths] for f,paths in morph_frames]
    if span<=0 or max_f1<=start:
        return [[start,morph_frames[-1][1]]]
    remapped={}
    for f,paths in morph_frames:
        nf=start+int(round((f-f0)*(max_f1-start)/span))
        remapped[nf]=paths
    return [[nf,remapped[nf]] for nf in sorted(remapped)]


def _compute_unit_starts(n_units, base, step, fade, exit_start, max_stagger_span):
    """Compute monotonically ordered per-unit entrance start frames with optional span cap."""
    if n_units<=1:
        return [base]
    natural=(n_units-1)*step
    cap=natural
    if max_stagger_span is not None and max_stagger_span>0:
        cap=min(cap,max_stagger_span)
    avail=max(0,exit_start-fade-base) if exit_start-fade>base else max(0,exit_start-1-base)
    cap=min(cap,avail)
    if cap>=natural:
        return [base+(u-1)*step for u in range(1,n_units+1)]
    return [base+int(round((u-1)*cap/(n_units-1))) for u in range(1,n_units+1)]


def _resolve_unit_mapping(char, n_items, proposed, raw_count, vgroups):
    """Map verified stroke units (1..M) to input sNN layer indices (1..N), flagging any splits."""
    if n_items==len(proposed):
        src_groups=proposed
    elif n_items==raw_count:
        src_groups=[[i] for i in range(1,raw_count+1)]
    else:
        raise ValueError(f"{char}: unexpected legacy layer count {n_items} (proposed={len(proposed)}, raw={raw_count})")
    raw_to_src={}
    for si,grp in enumerate(src_groups,1):
        for r in grp:
            raw_to_src[r]=si
    expected_raw=sorted(raw_to_src)
    ver_raw=sorted(r for grp in vgroups for r in grp)
    if ver_raw!=expected_raw or len(ver_raw)!=len(set(ver_raw)):
        raise ValueError(f"{char}: verified groups do not partition effective KAGE segments")
    unit_specs=[]
    used_src=set()
    has_splits=False
    for grp in vgroups:
        gset=set(grp)
        sis=sorted({raw_to_src[r] for r in grp})
        is_split=any(not set(src_groups[si-1]).issubset(gset) for si in sis)
        if is_split:
            has_splits=True
        used_src.update(sis)
        unit_specs.append((sis,is_split,list(grp)))
    if len(used_src)!=n_items:
        raise ValueError(f"{char}: verified units cover {len(used_src)}/{n_items} legacy layers")
    return unit_specs,src_groups,has_splits


def retime_verified(data, index_path, step=1, fade=3, max_stagger_span=12):
    """Rebuild and stagger verified glyph layers in verified stroke order."""
    if step<1 or fade<1:
        raise ValueError("step and fade must be positive")
    if max_stagger_span is not None and max_stagger_span<0:
        raise ValueError("max_stagger_span must be nonnegative")
    index=json.loads(Path(index_path).read_text(encoding="utf-8-sig"))
    verified={}
    for c,g in index["glyphs"].items():
        st=g.get("styles",{})
        ms=st.get("mincho",{}); gs=st.get("gothic",{})
        if ms.get("status")=="verified_strokes" and gs.get("status")=="verified_strokes":
            if ms.get("groups")!=gs.get("groups"):
                raise ValueError(f"Verified mincho/gothic groups disagree for {c}")
            verified[c]=(g["id"],ms["groups"])

    cue_instances=[]
    needed_chars=set()
    for cue in data["cues"]:
        instances=[]
        current={}
        for idx_s,shape in enumerate(cue.get("shapes",[])):
            match=re.match(r"^(.) s(\d+)",shape["name"])
            if not match or match.group(1) not in verified:
                continue
            char=match.group(1); seg=int(match.group(2))
            entry=current.get(char)
            if entry is None or seg<=entry["last"] or idx_s!=entry["last_idx"]+1:
                entry=dict(char=char,last=seg,last_idx=idx_s,start_idx=idx_s,items=[])
                instances.append(entry)
                current[char]=entry
            entry["last"]=seg
            entry["last_idx"]=idx_s
            entry["items"].append((seg,shape))
            needed_chars.add(char)
        cue_instances.append((cue,instances))

    if not needed_chars:
        meta=data.setdefault("meta",{})
        meta.update(stroke_retimed=0,verified_instances=0,verified_source_layers=0,
                    verified_merged_units=0,verified_split_units=0,verified_sanitized_units=0,
                    verified_morphs_shifted=0,merge_warnings=[])
        return 0

    from glyph_source import closure, run_kage
    from letter import points, trace, union
    import numpy as np
    from shapely.geometry import Polygon
    import skia as sk

    subset_db={}
    jobs=[]
    ordered_chars=sorted(needed_chars)
    for char in ordered_chars:
        gid,_=verified[char]
        subset_db.update(closure(index["db"],gid))
        jobs.append({"id":gid,"face":"mincho"})
    kage_by_char={}
    for char,res in zip(ordered_chars,run_kage(subset_db,jobs),strict=True):
        if "error" in res:
            raise ValueError(f"KAGE failed for {char}: {res['error']}")
        kage_by_char[char]=(res["proposed"],len(res["rows"]),res["rawShapes"])

    total_units=0
    total_instances=0
    total_source=0
    merged_units=0
    split_units=0
    sanitized_units=0
    morphs_shifted=0
    merge_warnings=[]

    for cue,instances in cue_instances:
        if not instances:
            continue
        dur_f=cue.get("dur_f",cue["end_f"]-cue["start_f"])
        shapes=cue["shapes"]
        replacements={}
        for entry in instances:
            char=entry["char"]; items=entry["items"]
            _,vgroups=verified[char]
            proposed,raw_count,raw_shapes=kage_by_char[char]
            by_seg={}
            for seg,sh in items:
                if seg in by_seg:
                    raise ValueError(f"Cue {cue['index']} {char}: duplicate segment s{seg:02d}")
                by_seg[seg]=sh
            if sorted(by_seg)!=list(range(1,len(items)+1)):
                raise ValueError(f"Cue {cue['index']} {char}: non-contiguous sNN sequence")
            unit_specs,src_groups,has_splits=_resolve_unit_mapping(char,len(items),proposed,raw_count,vgroups)
            base=min(sh["op_keys"][0][0] for _,sh in items)

            # Determine instance-level earliest exit for smooth adaptive span compression
            inst_exits=[]
            for _,sh in items:
                ks=sh["op_keys"]
                ex=None
                for i in range(len(ks)-1):
                    if ks[i][1]>ks[i+1][1]:
                        ex=ks[i][0]
                inst_exits.append(ex if ex is not None else min(dur_f-2,max(base+fade,ks[-1][0])))
            min_exit=min(inst_exits)
            unit_starts=_compute_unit_starts(len(unit_specs),base,step,fade,min_exit,max_stagger_span)

            affine_mat=None
            inst_r0=_settled(items[0][1]["rot_keys"])[1]
            if has_splits:
                affine_mat=_fit_kage_affine(by_seg,src_groups,raw_shapes,inst_r0,sk,union,points,np)

            rebuilt=[]
            for unit,((sis,is_split,raw_segs),start) in enumerate(zip(unit_specs,unit_starts),1):
                subs=[by_seg[si] for si in sis]
                layer=copy.deepcopy(subs[0])
                orig_start=layer["op_keys"][0][0]
                if is_split:
                    if any(sh.get("morph_frames") for sh in subs):
                        raise ValueError(f"Cue {cue['index']} {char} u{unit:02d}: cannot split morphing stroke")
                    rep_rcx,rep_rcy=_settled(layer["pos_keys"])[1:3]
                    centered,new_rcx,new_rcy=_split_verified_unit(raw_segs,raw_shapes,affine_mat,inst_r0,sk,union,points,trace,Polygon,np)
                    dx=new_rcx-rep_rcx; dy=new_rcy-rep_rcy
                    layer["loops"]=centered
                    layer["pos_keys"]=[[k[0],round(k[1]+dx,2),round(k[2]+dy,2),k[3]] for k in layer["pos_keys"]]
                    split_units+=1
                elif len(subs)>1:
                    warn=_check_merge_warnings(cue["index"],char,unit,sis,subs)
                    if warn:
                        merge_warnings.append(warn)
                    rep_rcx,rep_rcy=_settled(layer["pos_keys"])[1:3]
                    centered,new_rcx,new_rcy=_merge_verified_unit(subs,sk,points,trace,Polygon,np)
                    dx=new_rcx-rep_rcx; dy=new_rcy-rep_rcy
                    layer["loops"]=centered
                    layer["pos_keys"]=[[k[0],round(k[1]+dx,2),round(k[2]+dy,2),k[3]] for k in layer["pos_keys"]]
                    merged_units+=1
                elif not layer.get("morph_frames"):
                    cleaned,did_fix=_sanitize_loops(layer["loops"],sk,points,trace,Polygon,np)
                    if did_fix:
                        layer["loops"]=cleaned
                        sanitized_units+=1

                keys=layer["op_keys"]
                exit_start=exit_end=peak=None
                for i in range(len(keys)-1):
                    if keys[i][1]>keys[i+1][1]:
                        exit_start,exit_end,peak=keys[i][0],keys[i+1][0],keys[i][1]
                if exit_start is None:
                    exit_start=min(dur_f-2,max(base+fade,keys[-1][0]))
                    exit_end=dur_f
                    peak=max(k[1] for k in keys)
                if exit_start>base:
                    start=min(start,exit_start-1)
                end=min(start+fade,exit_start)
                peak_f=float(peak)
                if end<exit_start:
                    layer["op_keys"]=[[start,0.0,"out"],[end,peak_f,"out"],
                                      [exit_start,peak_f,"in"],[exit_end,0.0,"in"]]
                else:
                    layer["op_keys"]=[[start,0.0,"out"],[exit_start,peak_f,"in"],[exit_end,0.0,"in"]]
                layer["in_f"]=start
                if layer.get("morph_frames"):
                    delta=start-orig_start
                    shifted=_shift_morph_frames(layer["morph_frames"],delta,start,exit_start)
                    if [m[0] for m in shifted]!=[m[0] for m in layer["morph_frames"]]:
                        morphs_shifted+=1
                    layer["morph_frames"]=shifted
                    layer["loops"]=shifted[0][1]
                    for track in ("pos_keys","scale_keys","rot_keys"):
                        if len(layer[track])==1:
                            layer[track][0][0]=start
                else:
                    for track in ("pos_keys","scale_keys","rot_keys"):
                        layer[track]=_shift_entrance_track(layer[track],start,exit_start)
                suffix=re.sub(r"^. s\d+","",layer["name"])
                layer["name"]=f"{char} u{unit:02d}{suffix}"
                rebuilt.append(layer)
            replacements[entry["start_idx"]]=(entry["last_idx"],rebuilt)
            total_instances+=1
            total_source+=len(items)
            total_units+=len(rebuilt)
        new_shapes=[]
        i=0
        while i<len(shapes):
            if i in replacements:
                end_i,rebuilt=replacements[i]
                new_shapes.extend(rebuilt)
                i=end_i+1
            else:
                new_shapes.append(shapes[i])
                i+=1
        cue["shapes"]=new_shapes

    meta=data.setdefault("meta",{})
    meta.update(stroke_retimed=total_units,verified_instances=total_instances,
                verified_source_layers=total_source,verified_merged_units=merged_units,
                verified_split_units=split_units,verified_sanitized_units=sanitized_units,
                verified_morphs_shifted=morphs_shifted,merge_warnings=merge_warnings)
    return total_units


def prepare(data,root):
    acts={a["id"]:a for a in data["acts"]}
    if len(acts)!=len(data["acts"]):
        raise ValueError("Duplicate act")
    def media(path):
        return (root/path).resolve(strict=True).as_posix()
    for key in ("audio","plate"):
        if data.get(key):
            data[key]=media(data[key])
    ids=set()
    count=0
    for act in acts.values():
        if not 0<=act["start_f"]<act["end_f"]<=data["total_frames"]:
            raise ValueError(act)
    for cue in data["cues"]:
        act=acts[cue["act"]]
        if cue["index"] in ids or not act["start_f"]<=cue["start_f"]<cue["end_f"]<=act["end_f"]:
            raise ValueError(f"Check cue timing or duplicate index {cue['index']}")
        ids.add(cue["index"])
        cue["dur_f"]=cue["end_f"]-cue["start_f"]
        if "plan" in cue:
            from song_layers import convert, read
            path=root/cue["plan"]
            plan=read(path)
            if (plan["frames"]!=cue["dur_f"] or plan["fps"]!=data["fps"]
                    or plan["size"]!=[data["width"],data["height"]]):
                raise ValueError(f"Shot and master dimensions or timing disagree: {path}")
            cue["shapes"],cue["source_report"]=convert(plan,path.parent)
        cue.setdefault("name",f"Cue_{cue['index']:02}")
        cue.setdefault("rules",[])
        cue.setdefault("cushions",[])
        if cue.get("foreground"):
            fg=cue["foreground"]
            fg["path"]=media(fg["path"])
        for shape in cue["shapes"]:
            count+=1
            loops=shape["loops"]
            if not loops or any(len(loop)<3 for loop in loops):
                raise ValueError("Empty outline "+shape["name"])
            for frame,paths in shape.get("morph_frames") or []:
                if len(paths)!=len(loops):
                    raise ValueError("Contour count changed "+shape["name"])
    data["expected"]=count
    first,end=data.setdefault("render",[0,data["total_frames"]])
    if not 0<=first<end<=data["total_frames"]:
        raise ValueError("Render interval out of range")
    return data


BOOT=r"""
(function(base){
    function write(value){
        var f=File(base+"/done.txt");
        f.encoding="UTF-8";
        if(f.open("w")){f.writeln(value);f.close();}
    }
    if(!app.project || app.project.file || app.project.numItems || app.project.dirty){
        write("Not empty");return;
    }
    app.beginSuppressDialogs();
    try{
        var result=$.evalFile(File(base+"/Build.jsx"));
        if(!app.project.file || !File(base+"/Song.aep").exists) throw Error("Build failed "+result);
        write("ok");
    }catch(e){write("ERROR "+e.toString()+" line "+e.line);}
    finally{
        app.endSuppressDialogs(false);
        if(!app.project.dirty) app.quit();
    }
})(BASE);
"""


def execute(out,support,timeout):
    begin=time.monotonic()
    with tempfile.TemporaryDirectory(prefix="song_",ignore_cleanup_errors=True) as folder:
        boot=Path(folder)/"boot.jsx"
        if not str(boot).isascii():
            raise ValueError("Choose an ASCII TEMP directory")
        boot.write_text(BOOT.replace("BASE",json.dumps(out.as_posix())),encoding="ascii")
        with (out/"launcher.log").open("wb") as log:
            proc=subprocess.Popen([support/"AfterFX.com","-m","-noui","-r",boot],
                                  stdout=log,stderr=subprocess.STDOUT)
            flag=out/"done.txt"
            while not flag.exists() or not flag.stat().st_size:
                if time.monotonic()-begin>timeout:
                    raise TimeoutError("Inspect AE and launcher.log")
                time.sleep(.5)
            status=flag.read_text(encoding="utf-8-sig").strip()
            if status!="ok":
                raise RuntimeError(status)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
    project=out/"Song.aep"
    layers,morphs,keys,ms=map(int,(out/"song.log").read_text(encoding="utf-8-sig").split("metrics ")[-1].split())
    report=dict(layers=layers,morphs=morphs,transform_keys=keys,build_ms=ms,
                build_wall=time.monotonic()-begin,bytes=project.stat().st_size)
    metrics=out/"metrics.json"
    metrics.write_text(json.dumps(report,indent=2))
    print(report,flush=True)
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--support",type=Path)
    p.add_argument("--reference",action="store_true")
    p.add_argument("--verified-index",type=Path,help="Stagger layers in stroke order using a verified KAGE index JSON")
    p.add_argument("--stroke-step",type=int,default=1)
    p.add_argument("--stroke-fade",type=int,default=3)
    p.add_argument("--max-stagger-span",type=int,default=12,
                   help="Cap per-glyph entrance stagger span in frames (0 disables capping)")
    p.add_argument("--timeout",type=int,default=1800)
    args=p.parse_args()
    raw=json.loads(args.data.read_text(encoding="utf-8-sig"))
    if args.verified_index:
        retime_verified(raw,args.verified_index,args.stroke_step,args.stroke_fade,args.max_stagger_span)
    data=prepare(raw,args.data.parent)
    data["reference"]=args.reference
    dst=args.output.resolve()
    script=(HERE/"song.jsx").read_text(encoding="utf8").replace("/*DATA*/",json.dumps(data,allow_nan=False,separators=(",",":")))
    dst.mkdir(parents=True,exist_ok=False)
    reports={c["index"]:c["source_report"] for c in data["cues"] if "source_report" in c}
    if reports:
        (dst/"sources.json").write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding="utf8")
    (dst/"Build.jsx").write_text(script,encoding="utf-8-sig")
    if args.support:
        report=execute(dst,args.support,args.timeout)
        start=time.monotonic()
        with (dst/"render.log").open("wb") as log:
            subprocess.run([args.support/"aerender.exe","-project",dst/"Song.aep"],stdout=log,
                           stderr=subprocess.STDOUT,check=True,timeout=args.timeout)
        report["render_seconds"]=time.monotonic()-start
        report["frames"]=data["render"][1]-data["render"][0]
        report["fps"]=report["frames"]/report["render_seconds"]
        report["video_bytes"]=(dst/"preview.mp4").stat().st_size
        (dst/"metrics.json").write_text(json.dumps(report,indent=2))
        print(report)

if __name__=="__main__":
    main()

