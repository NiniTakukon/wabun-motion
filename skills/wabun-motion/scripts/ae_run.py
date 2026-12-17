"""Compile one lettering plan and render the transparent reading frame on Windows."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SCRIPT = Path(__file__).resolve().parent
BOOT = r"""
(function(base){
    function write(name, value, mode){
        var f=File(base+"/"+name);
        f.encoding="UTF-8";
        if(!f.open(mode)) throw Error("Cannot open "+name);
        f.writeln(value);
        f.close();
    }
    function log(value){ write("ae.log", value, "a"); }
    var status="failed", owned=false;
    try {
        log("AE "+app.version);
        if(!app.project || app.project.file || app.project.numItems || app.project.dirty)
            throw Error("Requires clean empty session");
        owned=true;
        app.beginSuppressDialogs();
        $.global.wabunQueueFrame=function(ink,frame){
            var item=app.project.renderQueue.items.add(ink);
            item.timeSpanStart=frame/ink.frameRate;
            item.timeSpanDuration=1/ink.frameRate;
            var om=item.outputModule(1), names=om.templates, png=null, tiff=null;
            log("layers="+ink.numLayers+" frame="+frame);
            for(var n=1;n<=ink.numLayers;n++){
                var layer=ink.layer(n);
                var vectors=layer.property("ADBE Root Vectors Group");
                var keys=vectors.property(1).property("ADBE Vector Shape").numKeys;
                log(layer.name+" pathKeys="+keys);
            }
            for(var i=0;i<names.length;i++){
                log("template "+names[i]);
                if(/png/i.test(names[i])) png=names[i];
                if(/tiff?/i.test(names[i]) && /alpha|\u900f\u660e|\u30a2\u30eb\u30d5\u30a1/i.test(names[i])) tiff=names[i];
            }
            var chosen=tiff||png;
            if(!chosen) throw Error("No Alpha TIFF or PNG template. See ae.log");
            om.applyTemplate(chosen);
            om=item.outputModule(1);
            log("chosen "+chosen);
            om.file=File(base+"/ink-[#####]."+(tiff?"tif":"png"));
        };
        $.evalFile(File(base+"/Build.jsx"));
        if(!app.project.file || !File(base+"/Lettering.aep").exists ||
           app.project.renderQueue.numItems!==1) throw Error("Queue or AEP missing");
        status="ok";
    } catch(e) {
        log("ERROR "+e.toString()+" line "+e.line);
    } finally {
        if(owned){
            delete $.global.wabunQueueFrame;
            app.endSuppressDialogs(false);
        }
        write("ae_done.flag",status,"w");
        if(owned && !app.project.dirty) app.quit();
    }
})(BASE_PATH);
"""


def export_png(rendered, png):
    from PIL import Image
    import tifffile
    with tifffile.TiffFile(rendered) as tif:
        page=tif.pages[0]
        data=page.asarray()
        if data.ndim!=3 or data.shape[2]!=4 or data.dtype.name!="uint8" or page.photometric.name!="RGB":
            raise ValueError("Expected an 8-bit RGBA TIFF")
        # AE's Alpha TIFF preset may label premultiplied alpha as unspecified.
        if page.extrasamples==(2,):
            image=Image.fromarray(data)
        else:
            image=Image.frombytes("RGBa",(data.shape[1],data.shape[0]),data.tobytes()).convert("RGBA")
        image.save(png)


def run(plan, out, support, timeout, temp_root=None):
    from PIL import Image
    start=time.monotonic()
    launcher=support/"AfterFX.com"
    renderer=support/"aerender.exe"
    for file in (launcher,renderer):
        if not file.is_file():
            raise FileNotFoundError(file)
    subprocess.run([sys.executable,"-B",str(SCRIPT/"letter.py"),str(plan),str(out)],check=True)
    cfg=json.loads(plan.read_text(encoding="utf-8-sig"))
    stage=Path(tempfile.mkdtemp(prefix="wabun_",dir=temp_root)).resolve()
    if not str(stage).isascii():
        raise ValueError("Use --temp-root with an ASCII-only path")
    boot=stage/"boot.jsx"
    boot.write_text(BOOT.replace("BASE_PATH",json.dumps(out.as_posix(),ensure_ascii=True)),encoding="ascii")
    flag=out/"ae_done.flag"
    with (out/"launcher.log").open("wb") as log:
        proc=subprocess.Popen([str(launcher),"-m","-noui","-r",str(boot)],
                              stdout=log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+timeout
        while not flag.exists() or not flag.stat().st_size:
            if time.monotonic()>deadline:
                raise TimeoutError(f"No completion marker. Inspect AE and {out} before retrying.")
            time.sleep(.4)
    # The completion marker can precede release of AE's working directory.
    for attempt in range(20):
        try:
            boot.unlink(missing_ok=True)
            stage.rmdir()
            break
        except OSError:
            time.sleep(.25)
    else:
        print(f"Temporary bootstrap still in use: {stage}",file=sys.stderr)
    if flag.read_text(encoding="utf-8-sig").strip()!="ok":
        raise RuntimeError((out/"ae.log").read_text(encoding="utf-8-sig"))
    project=out/"Lettering.aep"
    if not project.stat().st_size:
        raise RuntimeError("Empty AEP")
    with (out/"render.log").open("wb") as log:
        subprocess.run([str(renderer),"-project",str(project)],stdout=log,stderr=subprocess.STDOUT,
                       check=True,timeout=timeout)
    rendered,=[p for p in out.glob("ink-*") if p.suffix.lower() in (".tif",".tiff",".png")]
    png=rendered.with_suffix(".png")
    if png!=rendered:
        export_png(rendered,png)
    with Image.open(png) as image:
        image.load()
        if list(image.size)!=cfg["size"] or "A" not in image.getbands():
            raise ValueError("Expected full size RGBA PNG. Inspect the selected template.")
        alpha=image.getchannel("A").getextrema()
        if alpha[0]!=0 or alpha[1]==0:
            raise ValueError("Expected both transparent and visible pixels")
    with Image.open(png) as check:
        check.verify()
    result=dict(frame=cfg["settle"],png=png.name,alpha=alpha,aep_bytes=project.stat().st_size,
                elapsed=round(time.monotonic()-start,2),launcher_exit=proc.poll())
    (out/"ae-result.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--support",type=Path,required=True,help="AE Support Files directory")
    parser.add_argument("--temp-root",type=Path)
    parser.add_argument("--timeout",type=int,default=180)
    args=parser.parse_args()
    run(args.plan.resolve(),args.out.resolve(),args.support.resolve(),args.timeout,args.temp_root)

