"""Compare the final flat AE proof against the target font ink. Inspect flags at full size."""
from pathlib import Path
from PIL import Image
import numpy as np
import argparse,json,math,skia as sk
from scipy.ndimage import binary_erosion,binary_dilation
from fonts import source,resolve_font

DEFAULT_BACKGROUND=[17/255,24/255,41/255]

def background(plan):
    return np.asarray(plan.get('background',DEFAULT_BACKGROUND),float)*255

def read_rgb(image,size,bg):
    w,h=size
    with Image.open(image) as im:
        if im.size!=(w,h):raise ValueError("Use an original-size PNG")
        has_alpha=('A' in im.getbands() or 'transparency' in im.info
                   or im.mode in ('RGBA','LA','PA','RGBa','La'))
        if has_alpha:
            rgba=np.asarray(im.convert('RGBA'),float)
            a=rgba[:,:,3:4]/255.0
            return rgba[:,:,:3]*a+bg*(1.0-a)
        return np.asarray(im.convert('RGB'),float)

def slant_of(g):
    return float(g.get('slant',0) or 0)

def audit(plan,root,image,region=None):
    w,h=plan['size']
    bg=background(plan)
    surface=sk.Surface(w,h);canvas=surface.getCanvas();canvas.clear(0)
    for g in plan['glyphs']:
        x,y,W,H=g['box']
        slant=slant_of(g)
        localized='typography' in plan and not g.get('recipe')
        f,name,p,_=source(resolve_font(g,root),g['char'],g.get('index',0),g.get('axes'),localized=localized)
        canvas.save()
        # Match letter.py geom: scale into the box, shear in output pixels, then place.
        canvas.translate(x+slant*H*.5,y)
        if slant:canvas.skew(-slant,0)
        canvas.scale(W/420,H/420)
        canvas.drawPath(p,sk.Paint(Color=sk.ColorWHITE,AntiAlias=True))
        canvas.restore()
        f.close()
    target=np.asarray(surface.makeImageSnapshot())[:,:,3]>127
    roi=np.zeros((h,w),bool)
    for g in plan['glyphs']:
        x,y,W,H=g['box']; pad=12
        shear=abs(slant_of(g))*H*.5
        x0=max(0,int(math.floor(x-shear-pad))); y0=max(0,int(math.floor(y-pad)))
        x1=min(w,int(math.ceil(x+W+shear+pad))+1); y1=min(h,int(math.ceil(y+H+pad))+1)
        roi[y0:y1,x0:x1]=True
    rgb=read_rgb(image,(w,h),bg)
    colors=[np.asarray(s.get('color',g.get('color',[.99,.976,.93])))*255 for g in plan['glyphs'] for s in [{}]+list(g.get('strokes',{}).values())]
    # Minimum coverage needed to produce a pixel over the known background.
    strength=np.zeros((h,w))
    for ch in range(3):
        offsets=[a[ch]-bg[ch] for a in colors]
        delta=rgb[:,:,ch]-bg[ch]
        strength=np.maximum(strength,np.maximum(delta/max(4,max(offsets)),-delta/max(4,-min(offsets))))
    if region:
        x,y,X,Y=region
        target=target[y:Y,x:X];strength=strength[y:Y,x:X];roi=roi[y:Y,x:X]
    pred=(strength>.5)&roi
    target=target&roi
    kernel=np.ones((5,5),bool)
    core=binary_erosion(target,structure=kernel)
    outside=~binary_dilation(target,structure=kernel)
    holes=core & (strength<.5)
    spill=outside & pred
    # Calibrate weak-seam threshold against the least contrasting intended color.
    bound=min(max(max((a[i]-bg[i])/max(4,max(v[i]-bg[i] for v in colors)),
                      (bg[i]-a[i])/max(4,max(bg[i]-v[i] for v in colors))) for i in range(3)) for a in colors)
    weak=core & (strength<bound*.92)
    return dict(iou=float((target & pred).sum()/max(1,(target|pred).sum())),missing=int(holes.sum()),extra=int(spill.sum()),weak=int(weak.sum()),min_ink=float(bound))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path);p.add_argument('image',type=Path)
    p.add_argument('--region',nargs=4,type=int)
    args=p.parse_args()
    print(json.dumps(audit(json.loads(args.plan.read_text(encoding='utf-8-sig')),args.plan.parent,args.image,args.region)))

