"""Validate, assemble, and verify a local V2 archive from explicitly enumerated files."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from run_all import ROOT

NAME="AGORA_WORKSHOP_SCIENTIFIC_FIGURES_V2"
IDS={"PAPER_01":["P1-F01","P1-F02","P1-F03","P1-F04","P1-F05","P1-F07"],
     "PAPER_02":["P2-F01","P2-F02","P2-F03","P2-F04"]}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def package(local,stage,preview_only=False):
    d=local/NAME
    gallery=PdfWriter()
    thumbs=[];small=[]
    for paper,ids in IDS.items():
        for key in ids:
            base=d/paper
            json.loads((base/"SOURCE_DATA"/(key+".json")).read_text(encoding="utf8"))
            for ext in ("SVG","PDF","PNG","TIFF"):
                f=base/"FIGURES"/ext/(key+"."+ext.lower())
                if ext=="SVG":
                    tree=ET.parse(f); assert any(n.tag.endswith("}text") for n in tree.iter())
                elif ext=="PDF":
                    r=PdfReader(f)
                    assert len(r.pages)==1 and r.pages[0].extract_text().strip() and not len(r.pages[0].images)
                    assert abs(float(r.pages[0].mediabox.width)*25.4/72-180)<.1
                    gallery.append(r)
                    with tempfile.TemporaryDirectory(dir=local,prefix="v2_preview_") as tmp:
                        for width,target in [(930,thumbs),(335,small)]:
                            preview=Path(tmp)/str(width)
                            subprocess.run(["pdftoppm","-scale-to-x",str(width),"-scale-to-y","-1","-png","-singlefile",str(f),str(preview)],check=True)
                            with Image.open(preview.with_suffix(".png")) as img:
                                target.append((key,img.convert("RGB")))
                else:
                    with Image.open(f) as im:
                        dpi=300 if ext=="PNG" else 600
                        assert abs(im.info["dpi"][0]-dpi)<.2 and abs(im.width/dpi*25.4-180)<.2
                        im.verify()
    def contact(p,items,width,step):
        rows=(len(items)+1)//2
        page=Image.new("RGB",(width*2,step*rows),"#e8eef3")
        draw=ImageDraw.Draw(page)
        for i,(label,im) in enumerate(items):
            im.thumbnail((width-20,step-26))
            x=(i%2)*width;y=(i//2)*step
            page.paste(im,(x+(width-im.width)//2,y+20))
            draw.text((x+14,y+5),label,fill="#17283a")
        page.save(p)
    contact(d/"CONTACT_SHEET.png",thumbs,970,785)
    contact(d/"JOURNAL_SCALE_PROOF.png",small,355,290)
    gallery.write(d/"FIGURE_GALLERY.pdf")
    if preview_only: return
    for n in ("SCIENTIFIC_FINDINGS.md","FIGURE_INDEX.md","SOURCE_COVERAGE.csv","VALIDATION_REPORT.md"):
        shutil.copy2(stage/n,d/n)
    shutil.copy2(ROOT/"V2_REPRODUCE.md",d/"REPRODUCE.md")
    shutil.copy2(ROOT/"FIGURE_VERSION_MAPPING.csv",d/"FIGURE_VERSION_MAPPING.csv")
    for paper in IDS:
        for f in ("FIGURE_CAPTIONS.md","MANUSCRIPT_INTEGRATION.md"):
            shutil.copy2(stage/(paper+"_"+f),d/paper/f)
    aux=d/"ANALYSIS_SCRIPTS";aux.mkdir(exist_ok=True)
    r=aux/"AGORA_WORKSHOP_ANALYSIS";r.mkdir(exist_ok=True)
    for n in ("scripts","01_MVP_PHASE_0","02_PHASE_1A"):
        shutil.copytree(ROOT/n,r/n,dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    for n in ("V2_REPRODUCE.md","FIGURE_VERSION_MAPPING.csv"):shutil.copy2(ROOT/n,r/n)
    shutil.copy2(stage/"local_v2_inputs.json",aux/"local_v2_inputs.json")
    supp=d/"SUPPLEMENTARY_FIGURES";supp.mkdir(exist_ok=True)
    shutil.copy2(ROOT/"07_SUPPLEMENTARY_FIGURES"/"README.md",supp/"README.md")
    manifest=[(p.relative_to(d).as_posix(),p.stat().st_size,sha(p))
              for p in sorted(d.rglob("*")) if p.is_file() and p.name!="SHA256_MANIFEST.csv"]
    with (d/"SHA256_MANIFEST.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.writer(f);w.writerow(["path","bytes","sha256"]);w.writerows(manifest)
    out=local/(NAME+".zip")
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as zip_:
        for p in sorted(d.rglob("*")):
            if p.is_file():zip_.write(p,p.relative_to(local))
    with tempfile.TemporaryDirectory(dir=local,prefix="check_v2_") as tmp:
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None
            z.extractall(tmp)
        x=Path(tmp)/NAME
        assert len(PdfReader(x/"FIGURE_GALLERY.pdf").pages)==sum(map(len, IDS.values()))
        for name,size,hash_ in manifest:
            p=x/name
            assert p.stat().st_size==size and sha(p)==hash_
    print(json.dumps({"zip":str(out),"files_verified":len(manifest),"sha256":sha(out)},indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("local",type=Path);p.add_argument("stage",type=Path);p.add_argument("--preview-only",action="store_true")
    a=p.parse_args()
    if a.local.resolve().is_relative_to(ROOT.parent):p.error("Publication package must stay outside the checkout")
    package(a.local,a.stage,a.preview_only)
