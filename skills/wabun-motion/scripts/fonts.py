"""Extract type outlines, preserve counters, and reconstruct strokes by landmark correspondence."""
from pathlib import Path
import argparse, csv, hashlib, json, re
import numpy as np
import skia as sk
import animcjk
import svgref
from fontTools.ttLib import TTFont,TTCollection
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.varLib.instancer import instantiateVariableFont

SKILL_ROOT=Path(__file__).resolve().parent.parent
ASSETS=SKILL_ROOT/'assets'

def resolve_font(g,root):
    p=Path(g['file'])
    if p.is_absolute():q=p
    else:q=root/p
    if q.is_file():return q
    q=ASSETS/'fonts'/p.name
    if q.is_file():return q
    raise FileNotFoundError('Font not found: '+str(g['file'])+' (looked in plan directory and skill assets/fonts)')

def cli_font_files(values):
    files=[]
    for value in values:
        p=Path(value)
        if p.is_dir():
            files.extend(q for q in p.iterdir() if q.suffix.lower() in ('.ttc','.otc','.ttf','.otf'))
            continue
        if not p.is_file() and len(p.parts)==1:
            bundled=ASSETS/'fonts'/p
            if bundled.is_file():p=bundled
        if p.suffix.lower() in ('.ttc','.otc','.ttf','.otf'):files.append(p)
    return files

def open_face(path,index=0,axes=None):
    f=TTFont(path,fontNumber=index,lazy=True)
    if axes:f=instantiateVariableFont(f,axes,inplace=False)
    return f

def inventory(files,text,out):
    with out.open("x",encoding="utf-8-sig",newline="") as stream:
        w=csv.writer(stream);w.writerow(["file","index","family","style","axes","missing"])
        for p in sorted(set(files)):
            try:
                faces=TTCollection(p,lazy=True).fonts if p.suffix.lower() in ('.ttc','.otc') else [open_face(p)]
                for i,f in enumerate(faces):
                    cmap=f.getBestCmap()
                    axes={a.axisTag:[a.minValue,a.maxValue] for a in f['fvar'].axes} if 'fvar' in f else {}
                    w.writerow([p,i,f['name'].getBestFamilyName(),f['name'].getBestSubFamilyName(),json.dumps(axes),''.join(dict.fromkeys(c for c in text if not c.isspace() and ord(c) not in cmap))])
                    f.close()
            except Exception as e:w.writerow([p,'ERROR',str(e)])

def source(file,c,index=0,axes=None,localized=False):
    from letter import get,points
    f=open_face(file,index,None if localized else axes)
    name=f.getBestCmap().get(ord(c))
    if not name:raise ValueError('Missing glyph '+c)
    gs=f.getGlyphSet(location=axes if localized else None)
    scale=420/f['head'].unitsPerEm
    pen=SVGPathPen(gs)
    gs[name].draw(TransformPen(pen,(scale,0,0,-scale,0,380)))
    raw=get(pen.getCommands())
    clean=sk.Simplify(raw)
    contours=points(clean)
    # The outer boundary of a counter owns the counter, including multiple holes.
    paths=[path([loop]) for loop in contours]
    areas=[area(p) for p in paths]
    parent=[]
    for i,loop in enumerate(contours):
        candidates=[j for j,p in enumerate(paths) if areas[j]>areas[i] and p.contains(*loop[0][:2])]
        parent.append(min(candidates,key=areas.__getitem__) if candidates else None)
    def depth(i):return 0 if parent[i] is None else 1+depth(parent[i])
    groups=[[loop]+[contours[j] for j,r in enumerate(parent) if r==i] for i,loop in enumerate(contours) if depth(i)%2==0]
    groups.sort(key=lambda s:(min(v[1] for v in s[0]),min(v[0] for v in s[0])))
    return f,name,raw,groups

def area(p):
    b=p.computeTightBounds();return b.width()*b.height()

def path(loops):
    p=sk.Path()
    p.setFillType(sk.PathFillType.kEvenOdd)
    for loop in loops:
        p.moveTo(*loop[0][:2])
        for a,b in zip(loop,loop[1:]+loop[:1]):
            p.cubicTo(a[0]+a[4],a[1]+a[5],b[0]+b[2],b[1]+b[3],b[0],b[1])
        p.close()
    return p

def nodes(f,name):
    if 'glyf' not in f: raise ValueError("Anchor recipes require quadratic glyf; use structure mode or supplied SVG strokes for CFF.")
    glyph=f['glyf'][name]
    xy,ends,flags=glyph.getCoordinates(f['glyf'])
    xy=np.asarray(xy,dtype=float)*[420/f['head'].unitsPerEm,-420/f['head'].unitsPerEm]+[0,380]
    return xy,list(ends),[int(q)&1 for q in flags]

def rebuild(points_data,recipe):
    from letter import points
    xy,ends,on=points_data
    def spine(row):
        if row.strip().startswith('@'):
            num=int(row.strip()[1:])
            indices=list(range(ends[num-1]+1 if num else 0,ends[num]+1))
            cp=[xy[i] for i in indices]
            tags=[on[i] for i in indices]
            if tags[0]:cp.append(cp[0]);tags.append(1)
            else:
                m=(cp[0]+cp[-1])*.5 if not tags[-1] else cp[-1]
                cp=[m]+cp+[m];tags=[1]+tags+[1]
            p=sk.Path();p.moveTo(*cp[0])
            for j in range(1,len(cp)):
                if not tags[j]:
                    end=cp[j+1] if tags[j+1] else (cp[j]+cp[j+1])*.5
                    p.quadTo(*cp[j],*end)
                elif tags[j-1]:p.lineTo(*cp[j])
            p.close()
            return p
        p=sk.Path()
        for token in row.split():
            if ',' in token:
                v=list(map(float,token.split(',')))
                if len(v)==4:p.quadTo(*v);continue
                ids=None
            else:
                t=re.fullmatch(r'(\d+)(?:([-~])(\d+))?',token)
                a=int(t[1]);b=int(t[3] or a)
                if not(on[a] and on[b]):raise ValueError('Use on-curve nodes for '+token)
                i=next(i for i,n in enumerate(ends) if n>=a)
                lo=ends[i-1]+1 if i else 0;hi=ends[i]
                if not lo<=b<=hi:raise ValueError('Arc crosses a contour '+token)
                step=-1 if t[2]=='~' else 1
                ids=[a]
                while ids[-1]!=b:ids.append(lo+(ids[-1]-lo+step)%(hi-lo+1))
                v=xy[a]
            if not p.countPoints():p.moveTo(*v)
            else:p.lineTo(*v)
            if ids:
                prev=None
                for j in ids[1:]:
                    if on[j]:
                        if prev is None:p.lineTo(*xy[j])
                        else:p.quadTo(*prev,*xy[j]);prev=None
                    else:
                        if prev is not None:p.quadTo(*prev,*((prev+xy[j])*.5))
                        prev=xy[j]
        p.close()
        return p
    result=[]
    for s in recipe:
        q=sk.Path()
        q.setFillType(sk.PathFillType.kEvenOdd)
        for r in s.split('|'):q.addPath(spine(r))
        result.append(points(q))
    return result

def raster(paths,size=1680,*,antialias=True):
    sf=sk.Surface(size,size);c=sf.getCanvas();c.clear(0);c.scale(size/420,size/420)
    for p in paths:c.drawPath(p,sk.Paint(Color=sk.ColorWHITE,AntiAlias=antialias))
    return np.asarray(sf.makeImageSnapshot())[:,:,3].copy()

def ink_metrics(expected,actual):
    total=int((expected|actual).sum())
    return dict(missing=int((expected&~actual).sum()),extra=int((~expected&actual).sum()),
                iou=float((expected&actual).sum()/total) if total else 0.0)

def extract(g,root,strict_reference=False,whole=False):
    file=resolve_font(g,root)
    f,name,raw,groups=source(file,g['char'],g.get('index',0),g.get('axes'),localized=strict_reference and not g.get('recipe'))
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    if g.get('sha256',digest)!=digest:raise ValueError('Font has changed. Remap the anchors.')
    meta=dict(char=g['char'],font=f['name'].getBestFullName(),glyph=name,sha256=digest,components=len(groups),outline_source=str(g['file']))
    old=raster([raw])>127
    geometry_only=whole and not g.get('recipe')
    if g.get('recipe'):
        meta['source_components']=len(groups)
        groups=rebuild(nodes(f,name),g['recipe'])
        meta['components']=len(groups)
        meta['kind']='guided-strokes'
        if not all(groups):raise ValueError("Empty region")
        raw_new=raster(list(map(path,groups)))>127
        meta.update(raw_missing=int((old&~raw_new).sum()),raw_extra=int((~old&raw_new).sum()),
                    raw_iou=float((old&raw_new).sum()/(old|raw_new).sum()))
        if meta['raw_iou']<g.get('min_iou',.997):raise ValueError(str(meta))
        # Extend only buried edges. Intersect with the original ink so no new ink
        # can appear beyond it, including in counters or brush voids.
        if g.get('bleed',0)>0:
            from letter import points
            amount=float(g['bleed'])
            if not 0<amount<=2:raise ValueError('bleed must be in (0,2] design units')
            pen=sk.Paint(Style=sk.Paint.kStrokeAndFill_Style,StrokeWidth=amount*2,StrokeJoin=sk.Paint.kRound_Join)
            adjusted=[]
            for stroke in groups:
                expanded=sk.Path()
                pen.getFillPath(path(stroke),expanded)
                cover=sk.Op(expanded,raw,sk.PathOp.kIntersect_PathOp)
                adjusted.append(points(cover))
            groups=adjusted
    elif whole:
        from letter import points
        # AE uses even-odd fill. Normalize overlapping contours when winding
        # differs, and compare geometric coverage without AA edge sampling.
        geometric_old=raster([raw],antialias=False)>127
        choices = [[points(raw)], [[loop for group in groups for loop in group]]]
        viable = [candidate for candidate in choices if all(candidate)]
        def fidelity(candidate):
            mask=raster([path(candidate[0])],antialias=False)>127
            return ink_metrics(geometric_old,mask)['iou']
        if viable:
            groups = max(viable, key=fidelity)
        meta.update(kind='whole', components=len(groups))
    else:meta['kind']='structure'
    f.close()
    if not all(groups):raise ValueError("Empty region")
    paths=list(map(path,groups))
    edge_metrics=ink_metrics(old,raster(paths)>127)
    if geometry_only:
        meta.update(ink_metrics(geometric_old,raster(paths,antialias=False)>127))
        meta.update(iou_sampling='binary_geometry',edge_iou=edge_metrics['iou'],
                    edge_missing=edge_metrics['missing'],edge_extra=edge_metrics['extra'])
    else:
        meta.update(edge_metrics)
    if meta['iou']<g.get('min_iou',.997):raise ValueError(str(meta))
    meta['curves']=groups
    ref=g.get('transfer')
    if ref is True:ref='animcjk'
    if ref is False:ref=None
    svg_char=g.get('svg_char')
    if ref is not None:
        if not g.get('recipe'):raise ValueError("Provide reconstructed contours first")
        resolved=svgref.resolve_reference(g['char'],ref,root,svg_char=svg_char,require_medians=True,allow_fallback=not strict_reference)
        from transfer import attach
        attach(meta,resolved,g.get('map'))
    elif g.get('recipe') and g.get('transfer') is not False and g.get('autotransfer',True):
        resolved=svgref.resolve_reference(g['char'],None,root,svg_char=svg_char,require_medians=True,missing_ok=True)
        if resolved is not None:
            from transfer import attach
            attach(meta,resolved,g.get('map'))
    return (g,420,meta)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('text');a.add_argument('out',type=Path);a.add_argument('fonts',type=Path,nargs='+')
    a.add_argument('--nodes',action='store_true')
    a.add_argument('--index',type=int,default=0,help='TTC/OTC face index for --nodes (default 0)')
    args=a.parse_args()
    files=cli_font_files(args.fonts)
    if not args.nodes:return inventory(files,args.text,args.out)
    with args.out.open('x',encoding='utf8') as out:
        for file in files:
            for ch in args.text:
                f,name,raw,groups=source(file,ch,index=args.index)
                xy,ends,on=nodes(f,name)
                print(file,ch,len(groups),ends,file=out)
                for i,(x,y) in enumerate(xy):
                    if on[i]:print(i,round(x,2),round(y,2),file=out)
                f.close()
if __name__=='__main__':main()


