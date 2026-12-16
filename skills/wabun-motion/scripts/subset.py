"""Read a local GlyphWiki newest-only dump. Extract only the requested dependency closure."""
import argparse, json, tarfile
from pathlib import Path

def subset(dump, ids):
    # Keep just a single index for the glyphs reachable from the requested roots.
    # Repeat a streaming scan for unresolved references; no extraction to disk.
    need, out = set(ids), {}
    while need:
        wanted = {s.encode() for s in need}
        with tarfile.open(dump, "r|*") as tar:
            for entry in tar:
                if entry.isfile() and entry.name.endswith("dump_newest_only.txt"):
                    for row in tar.extractfile(entry):
                        name, _, rest = row.partition(b"|")
                        if name.strip() not in wanted:
                            continue
                        k = name.strip().decode()
                        out[k] = rest.partition(b"|")[2].strip().decode()
                        wanted.remove(name.strip())
                        if not wanted: break
                    break
        if wanted:
            raise ValueError("Missing or historical IDs. Supply exact components: " + repr(wanted))
        need = {s.split(":")[7] for k in need for s in out[k].split("$") if s.startswith("99:")} - out.keys()
    return out

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dump",type=Path)
    p.add_argument("text")
    p.add_argument("out",type=Path)
    p.add_argument("--ids",nargs="+",help="Exact regional glyph IDs instead of automatic Unicode IDs.")
    a=p.parse_args()
    ids=a.ids or ["u%04x"%ord(ch) for ch in a.text if not ch.isspace()]
    data=subset(a.dump,ids)
    with a.out.open("x",encoding="utf8") as f: json.dump(data,f,indent=2,sort_keys=True)
    print(len(data),"GlyphWiki records",ids)
