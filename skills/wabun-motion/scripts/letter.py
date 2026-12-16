from fontTools.svgLib.path import parse_path
from fontTools.pens.basePen import BasePen
from faces import finish
import skia as sk,numpy as np,json,xml.etree.ElementTree as ET,subprocess,re,argparse,math
from pathlib import Path
class Paths(BasePen):
 def __init__(self):super().__init__(None);self.p=sk.Path()
 def _moveTo(self,p):self.p.moveTo(*p)
 def _lineTo(self,p):self.p.lineTo(*p)
 def _qCurveToOne(self,a,b):self.p.quadTo(*a,*b)
 def _curveToOne(self,a,b,c):self.p.cubicTo(*a,*b,*c)
 def _closePath(self):self.p.close()
def get(s):
 pen=Paths();parse_path(s,pen);return pen.p
def union(ss):
 result=get(ss[0])
 for s in ss[1:]:result=sk.Op(result,get(s),sk.PathOp.kUnion_PathOp)
 return result
def points(p):
 out=[]
 for u,pts in p:
  pt=[np.array([a.x(),a.y()]) for a in pts]
  if u==sk.Path.kClose_Verb:continue
  if u==sk.Path.kMove_Verb:
   cur=[];out.append(cur)
  i=o=np.zeros(2)
  if u==sk.Path.kQuad_Verb:
   o=(pt[1]-pt[0])*2/3;i=(pt[1]-pt[2])*2/3
  if u==sk.Path.kCubic_Verb:o=pt[1]-pt[0];i=pt[2]-pt[3]
  if cur:cur[-1][4:6]=o.tolist()
  cur.append([*pt[-1],*i,0,0])
 for c in out:
  if c[-1][:2]==c[0][:2]:c[0][2:4]=c.pop()[2:4]
 return [c for c in out if len(c)>=3]

# Build the same native Bezier paths for proofing, motion audits, and AE.
BASE=Path(__file__).resolve().parent
ASSETS=BASE.parent/'assets'
def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def load_glyphs(plan,root):
    import svgref
    result=[]
    jobs=[g for g in plan['glyphs'] if 'svg' not in g and 'file' not in g and not g.get('animcjk')]
    if jobs:
        dbpath=Path(plan['db']); dbroot=dbpath if dbpath.is_absolute() else root/dbpath
        if not dbroot.is_file():
            bundled=ASSETS/'glyphwiki'/dbpath.name
            if bundled.is_file():dbroot=bundled
        if not dbroot.is_file():raise FileNotFoundError('KAGE database not found: '+plan['db'])
        req=dict(db=read(dbroot),jobs=[dict(g,id=g.get('id','u%04x'%ord(g['char']))) for g in jobs])
        data=iter(json.loads(subprocess.check_output(['node',str(BASE/'kage.cjs')],input=json.dumps(req).encode())))
    for g in plan['glyphs']:
        if 'file' in g:
            from fonts import extract
            result.append(extract(g,root));continue
        if 'svg' in g or g.get('animcjk'):
            spec=g.get('svg')
            info=svgref.resolve_reference(g['char'],spec,root,svg_char=g.get('svg_char'),require_medians=False)
            unit=info['unit']
        else:
            unit=200
            info=next(data)
        if not info['shapes']: raise ValueError('No contours for '+g['char'])
        info['char']=g['char']
        result.append((g,unit,info))
    return result

def geom(g,unit,info):
    X,Y,W,H=g['box']
    if not all(np.isfinite([X,Y,W,H])) or min(W,H)<=0: raise ValueError('Invalid box')
    source=info.get('curves',info.get('shapes'))
    if len(source)!=g['count']:
        raise ValueError('%s expected %d got %d. Review segments.json and groups.'%(g['char'],g['count'],len(source)))
    out=[]
    for n,ss in enumerate(source,1):
        if not ss or ('curves' not in info and not all(s.strip().lower().endswith('z') for s in ss)): raise ValueError('Open/empty contour')
        p=ss if 'curves' in info else points(union(ss))
        if not p: raise ValueError('Empty stroke')
        if str(n) in g.get('replace',{}):
            p=points(get(g['replace'][str(n)]))
            if not p:raise ValueError('Empty custom path')
        if ('svg' in g or g.get('animcjk')) and g.get('face') in ('gothic','mincho'):
            raise ValueError('Use svg, round, bevel, inline or pixel on SVG paths')
        p=finish(p,g,unit,n)
        polys=[]
        for loop in p:
            a=np.array(loop,float).reshape(-1,3,2)*[W/unit,H/unit]
            shear=float(g.get('slant',0))
            a[:,:,0]-=shear*a[:,:,1]
            a[:,0]+=[X+shear*H*.5,Y]
            polys.append(a)
        out.append(polys)
    return out

def track(cfg,frames):
    keys=np.array(cfg.get('keys',[[0,0,0,1,1,0,100]]),float)
    if keys.ndim!=2 or keys.shape[1]!=7 or not len(keys) or not np.isfinite(keys).all():raise ValueError('keys: [frame,dx,dy,sx,sy,deg,opacity]')
    fs=keys[:,0].astype(int)
    if fs[0]<0 or fs[-1]>=frames or not np.all(fs==keys[:,0]) or np.any(np.diff(fs)<=0):raise ValueError('Bad key times')
    first,last=fs[0],int(cfg.get('end',frames))
    if last>frames or last<=fs[-1]:raise ValueError('Bad end (exclusive)')
    for f in range(first,last):
        j=fs.searchsorted(f,side='right')-1
        key=keys[j]
        if j<len(keys)-1:
            u=(f-fs[j])/(fs[j+1]-fs[j])
            curve=cfg.get('curve','out')
            u={'out':1-(1-u)**3,'in':u**3,'smooth':u*u*(3-2*u),'linear':u,'hold':0}[curve]
            key=key+(keys[j+1]-key)*u
        yield int(f),key[1:]

def compile_layers(glyphs,plan):
    layers=[]
    for j,(g,unit,info) in enumerate(glyphs,1):
        paths=geom(g,unit,info)
        if any(not 1<=int(k)<=len(paths) for k in g.get('strokes',{})):raise ValueError('Unknown stroke')
        for n,polys in enumerate(paths,1):
            cfg=g.get('strokes',{}).get(str(n),{})
            pivot=np.array(cfg.get('pivot',np.vstack(polys)[:,0].mean(0)),float)
            frames=[]
            for f,(x,y,sx,sy,deg,opacity) in track(cfg,plan['frames']):
                if min(sx,sy)<=0 or not 0<=opacity<=100:raise ValueError('Use positive scales, 0..100 opacity')
                c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
                transform=np.array([[sx*c,sx*s],[-sy*s,sy*c]])
                curves=[]
                for poly in polys:
                    a=poly.copy()
                    a[:,0]-=pivot
                    a=a@transform
                    a[:,0]+=pivot+[x,y]
                    curves.append(a.round(4).reshape(-1,6).tolist())
                if not np.isfinite([*pivot,x,y,opacity]).all():raise ValueError('Nonfinite path')
                frames.append([f,round(float(opacity),3),curves])
            name='%02d %s %02d %s'%(j,g['char'],n,cfg.get('name',''))
            layers.append(dict(id='%d.%d'%(j,n),name=name.strip(),color=cfg.get('color',g.get('color',[.99,.976,.93])),frames=frames))
    return layers

def trace(curve):
    a=np.array(curve).reshape(-1,3,2)
    b=np.roll(a,-1,axis=0)
    return a[:,0],a[:,0]+a[:,2],b[:,0]+b[:,1],b[:,0]

def proof(layers,plan,out):
    import shapely as sh
    from shapely.strtree import STRtree
    from collections import defaultdict
    times=plan['frames'];settle=plan['settle']
    if not 0<=settle<times:raise ValueError('Missing reading frame')
    w,h=plan['size']
    samples=sorted(set([settle]+plan.get('proof',[])))
    if not all(0<=i<times for i in samples):raise ValueError('Bad proof frames')
    ims={k:sk.Surface(w,h) for k in samples}
    for im in ims.values():im.getCanvas().clear(sk.Color4f(*plan.get('background',[17/255,24/255,41/255]),1))
    shapes=[{} for _ in range(times)]
    problems=defaultdict(list);contacts=defaultdict(list)
    t=np.linspace(0,1,17,endpoint=False)[None,:,None];u=1-t
    for layer in layers:
        ident=layer['id']
        for f,a,paths in layer['frames']:
            if a<=0:continue
            shape=sh.Polygon()
            path=sk.Path();path.setFillType(sk.PathFillType.kEvenOdd)
            for curve in paths:
                v,o,i,b=[p[:,None,:] for p in trace(curve)]
                xy=u**3*v+3*u*u*t*o+3*u*t*t*i+t**3*b
                q=sh.Polygon(xy.reshape(-1,2))
                if not q.is_valid:
                    problems['invalid '+ident].append(f)
                    q=q.buffer(0)
                shape=shape.symmetric_difference(q)
                if f in ims:
                    path.moveTo(*v[0,0])
                    for r,s,d in zip(o[:,0],i[:,0],b[:,0]):path.cubicTo(*r,*s,*d)
                    path.close()
            if shape.is_empty:problems['empty '+ident].append(f);continue
            x,y,X,Y=shape.bounds
            if min(x,y,w-X,h-Y)<-.1:problems['cropped '+ident].append(f)
            shapes[f][ident]=shape
            if f in ims:
                color=sk.Color4f(*layer['color'],a/100)
                ims[f].getCanvas().drawPath(path,sk.Paint(Color4f=color,AntiAlias=True))
    for f,cur in enumerate(shapes):
        ids=list(cur);geo=list(cur.values())
        if not ids:continue
        pairs=STRtree(geo).query(geo,predicate='intersects').T
        for j,k in pairs:
            if j<k:contacts[(ids[j],ids[k])].append(f)
    for pair,fs in contacts.items():
        if settle not in fs:problems['transient '+' '.join(pair)]=fs
    for g in plan.get('checks',[]):
        left,right=g['pair']
        for f in range(*g.get('range',[settle,settle+1])):
            a,b=shapes[f].get(left),shapes[f].get(right)
            if a is None or b is None or not g.get('min',0)<=a.distance(b)<=g.get('max',1e8):
                problems['distance '+left+' '+right].append(f)
    for g in plan.get('inside',[]):
        for f in range(*g.get('range',[settle,settle+1])):
            body=shapes[f].get(g['stroke'])
            if body is None or not body.buffer(-g.get('margin',0)).covers(sh.Point(*g['point'])):
                problems['outside '+g['stroke']+' '+str(g['point'])].append(f)
    for f,im in ims.items():
        (out/('proof-%04d.png'%f)).write_bytes(bytes(im.makeImageSnapshot().encodeToData()))
    # Probe an actual animated vertex, e.g. where a hook should hide under a dot.
    lookup={l['id']:dict((f,paths) for f,a,paths in l['frames'] if a>0) for l in layers}
    for g in plan.get('joins',[]):
        src,dst=g['tip'],g['body']
        for f in range(*g.get('range',[settle,settle+1])):
            body=shapes[f].get(dst)
            paths=lookup[src].get(f)
            if paths and body is not None:
                tip=paths[g.get('loop',0)][g['vertex']][:2]
                if body.buffer(-g.get('margin',0)).covers(sh.Point(*tip)):continue
            problems['tip outside '+src+' in '+dst].append(f)
    report={'layers':len(layers),'settle':settle,'visible_at_settle':list(shapes[settle]),
            'contacts_at_settle':[list(pair) for pair,fs in contacts.items() if settle in fs],
            'review':{k:sorted(set(v)) for k,v in problems.items()}}
    for l in layers:
        if l['id'] not in shapes[settle]:report['review']['absent '+l['id']]=[settle]
    (out/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
    print(len(layers),'layers;',len(report['review']),'flags. Inspect check.json and proof images.')

def main():
    parser=argparse.ArgumentParser(description='Build editable multi-contour strokes and flag contacts.')
    parser.add_argument('plan',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--segments',action='store_true')
    args=parser.parse_args()
    plan=read(args.plan)
    gs=load_glyphs(plan,args.plan.parent)
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'segments.json').write_text(json.dumps([g[2] for g in gs],ensure_ascii=False,indent=1),encoding='utf8')
    if args.segments:return
    layers=compile_layers(gs,plan)
    proof(layers,plan,args.out)
    # Drop duplicate holds but key both ends of each hold.
    for layer in layers:
        fs=layer['frames']
        layer['frames']=[v for i,v in enumerate(fs) if i==0 or i==len(fs)-1 or not fs[i-1][1:]==v[1:]==fs[i+1][1:]]
    info={k:plan[k] for k in ['size','fps','frames','settle']}
    info['background']=plan.get('background',[17/255,24/255,41/255])
    info['layers']=layers
    js=(BASE/'native.jsx').read_text(encoding='utf8').replace('/*PLAN*/',json.dumps(info,allow_nan=False,ensure_ascii=True,separators=(',',':')))
    (args.out/'Build.jsx').write_text(js,encoding='utf-8-sig')
if __name__=='__main__':main()

