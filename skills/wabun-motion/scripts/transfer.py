"""Transport AnimCJK pen order and medial guides onto reconstructed font strokes."""
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.ndimage import distance_transform_edt
from fonts import path,raster
import svgref
def bounds(p):
    b=p.computeTightBounds()
    return np.array([[b.left(),b.top()],[b.right(),b.bottom()]])
def normal(b):
    lo=b[:,0].min(0);hi=b[:,1].max(0)
    return ((b-lo)/(hi-lo)).reshape(len(b),4)

def _permutation(value,n):
    if not isinstance(value,(list,tuple)):
        raise ValueError('map must be a permutation of 1..n')
    order=[]
    for item in value:
        if isinstance(item,bool) or not isinstance(item,(int,np.integer)):
            raise ValueError('map must be a permutation of 1..n')
        order.append(int(item))
    if len(order)!=n or sorted(order)!=list(range(1,n+1)):
        raise ValueError('map must be a permutation of 1..n')
    return order

def attach(info,reference,mapping=None,svg_char=None):
    from letter import get
    if isinstance(reference,dict):
        source=svg_char or info.get('svg_char') or reference.get('svg_char')
        ref=svgref.validate_reference(reference,char=info.get('char'),svg_char=source)
    else:
        path_ref=Path(reference)
        source=svg_char or info.get('svg_char')
        ref=svgref.parse_svg_file(path_ref,info['char'],svg_char=source,require_medians=True)
        ref['requested_source']=str(reference)
        ref['actual_source']=str(path_ref)
        ref['source']=str(path_ref)
        ref['svg']=str(reference)
        ref['warnings']=[]
    for key in ('source','requested_source','actual_source','svg','reference_char','svg_char','warnings','fallback'):
        if key in ref:info[key]=ref[key]

    info['reference_source']=ref.get('actual_source',ref.get('source'))
    source_strokes=ref['strokes'];medians=ref['medians']
    if not source_strokes:raise ValueError('Reference character has no strokes')
    if len(source_strokes)!=len(medians):
        raise ValueError('Reference character, stroke count, or median IDs disagree')
    shape={}
    for i,d in enumerate(source_strokes,1):
        if not d.strip().lower().endswith('z'):raise ValueError('Reference stroke %d is not closed'%i)
        shape[i]=get(d)
    lines={}
    for i,median in enumerate(medians,1):
        line=np.asarray(median,float).reshape(-1,2)
        if len(line)<2 or not np.isfinite(line).all():
            raise ValueError('Reference median for stroke %d is incomplete'%i)
        lines[i]=line

    target_strokes=info['curves'];n=len(target_strokes)
    if set(lines)!=set(shape) or set(lines)!=set(range(1,n+1)):
        raise ValueError('Reference character, stroke count, or median IDs disagree')
    ref_boxes=np.stack([bounds(shape[j+1]) for j in range(n)])
    dst=np.stack([bounds(path(s)) for s in target_strokes])
    costs=np.linalg.norm(normal(ref_boxes)[:,None]-normal(dst)[None,:],axis=-1)
    pred=linear_sum_assignment(costs)[1].tolist()
    info['suggested']=[j+1 for j in pred]
    order=info['suggested'] if mapping is None else _permutation(mapping,n)
    order=_permutation(order,n)
    guides=[]
    for i,num in enumerate(order):
        j=num-1
        line=lines[i+1]
        if len(line)<2 or not np.isfinite(line).all():
            raise ValueError('Reference median for stroke %d is incomplete'%(i+1))
        # Snap normalized guide samples to the nearest interior of the target stroke.
        u=(line-ref_boxes[i,0])/np.maximum(ref_boxes[i,1]-ref_boxes[i,0],.01)
        q=dst[j,0]+u*(dst[j,1]-dst[j,0])
        if not np.isfinite(q).all():raise ValueError('Nonfinite mapped median for stroke %d'%(i+1))
        image=raster([path(target_strokes[j])],840)
        mask=image>220
        safe=distance_transform_edt(mask)>1.5
        if not safe.any():safe=mask
        if not safe.any():raise ValueError('Guide cannot fit inside stroke')
        y,x=np.where(safe)
        pts=np.stack([x,y],axis=1)*.5+.25
        guide=[pts[np.argmin(((pts-p)**2).sum(1))].tolist() for p in q]
        if len(guide)!=len(line) or not np.isfinite(np.asarray(guide,float)).all():
            raise ValueError('Incomplete mapped median for stroke %d'%(i+1))
        guides.append(guide)
    if len(guides)!=n:raise ValueError('Incomplete mapped medians')
    info.update(curves=[target_strokes[k-1] for k in order],order=order,guides=guides)

