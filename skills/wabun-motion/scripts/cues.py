"""Produce a lyric review sheet from timed UTF-8 CSV. Boundaries are half-open."""
import argparse,csv
from decimal import Decimal as D,ROUND_CEILING
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--fps",default="30",help="Integer or ratio, e.g. 24000/1001")
    a=p.parse_args()
    num,den=(a.fps+"/1").split('/')[:2]
    if min(D(num),D(den))<=0:raise ValueError("Invalid fps")
    def frame(x):return int((D(x)*D(num)/D(den)).to_integral_value(rounding=ROUND_CEILING))
    with a.source.open(encoding="utf-8-sig",newline="") as f: src=list(csv.DictReader(f))
    result=[]
    for i,r in enumerate(src,1):
        def val(*names):return next((r[k] for k in names if r.get(k)),None)
        text=val("text","原词")
        start=frame(val("start","入画","起秒"))
        end=frame(val("end","退净","出秒"))
        first=frame(val("read","可读")) if val("read","可读") else start
        last=frame(val("release","形变")) if val("release","形变") else end
        if not text or not 0<=start<end:raise ValueError("Bad row "+str(i))
        if result and start<result[-1][2]:raise ValueError("Time order at row "+str(i))
        before=next((x[0] for x in reversed(result) if x[1]==text),'')
        overlaps=" ".join(str(x[0])+":"+str(min(end,x[3])-start) for x in result if x[3]>start)
        result.append([i,text,start,end,max(0,min(last,end)-max(start,first)),before,overlaps,val("design","设计","演出") or "","","","",""])
    with a.out.open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(["序号","原词","入帧","出帧不含","计划可读帧上限","同词前次","重叠组及帧数","已有设计","重音与主字","画面留位","入场与接棒","实片复查"])
        w.writerows(result)
    print(len(result),"cues,",sum(bool(x[6]) for x in result),"overlapping starts,",sum(bool(x[5]) for x in result),"exact repeats")
if __name__=="__main__":main()
