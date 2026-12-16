"""Per-stroke, even-odd vector treatments for KAGE Gothic / existing SVG contours."""
import numpy as np
import shapely as sh

def silhouette(loops):
    region=sh.Polygon()
    for loop in loops:
        a=np.asarray(loop,float).reshape(-1,3,2)
        b=np.roll(a,-1,axis=0)
        t=np.arange(12)[None,:,None]/12
        u=1-t
        xy=(u**3*a[:,0:1]+3*u*u*t*(a[:,0:1]+a[:,2:3])
            +3*u*t*t*(b[:,0:1]+b[:,1:2])+t**3*b[:,0:1])
        region=region.symmetric_difference(sh.Polygon(xy.reshape(-1,2)).buffer(0))
    return region.simplify(.025)

def pixelate(poly,step):
    left,top,right,bottom=poly.bounds
    stripes=[]
    xs=np.arange(np.floor(left/step),np.ceil(right/step))
    for y in np.arange(np.floor(top/step),np.ceil(bottom/step)):
        row=sh.intersects_xy(poly,(xs+.5)*step,(y+.5)*step)
        edges=np.flatnonzero(np.diff(np.r_[False,row,False]))
        for a,b in edges.reshape(-1,2):
            stripes.append(sh.box(xs[a]*step,y*step,(xs[b-1]+1)*step,(y+1)*step))
    return sh.union_all(stripes).simplify(0)

def finish(loops,g,unit,index):
    face=g.get('face','mincho')
    if face not in ('round','bevel','pixel','inline'):
        if face not in ('mincho','gothic','svg'):raise ValueError('Unknown face '+face)
        return loops
    opt=g.get('finish',{})
    opt={**opt,**g.get('strokes',{}).get(str(index),{}).get('finish',{})}
    radius=float(opt.get('radius',{'round':4,'bevel':3,'pixel':5,'inline':2.3}[face]))
    if not .5<=radius<=32:raise ValueError('Use 0.5..32 in the 200-unit grid')
    r=radius*unit/200
    src=silhouette(loops)
    if face=='pixel':
        dst=pixelate(src,r)
    elif face=='inline':
        inner=src.buffer(-r)
        if inner.is_empty:raise ValueError('Thin stroke, reduce inline radius')
        dst=src.difference(inner)
    else:
        core=src.buffer(-r,join_style='mitre')
        if core.is_empty:raise ValueError('Thin stroke, reduce corner radius')
        dst=core.buffer(r,quad_segs=7,join_style=face,cap_style='round')
    result=[]
    for p in sh.get_parts(dst.simplify(.025*unit/200)):
        if p.geom_type!='Polygon' or p.is_empty:continue
        for ring in [p.exterior,*p.interiors]:
            result.append([[x,y,0.,0.,0.,0.] for x,y in list(ring.coords)[:-1]])
    if not result:raise ValueError('Empty styled stroke '+str(index))
    return result

