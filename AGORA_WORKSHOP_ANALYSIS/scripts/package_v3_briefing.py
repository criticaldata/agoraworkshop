"""Verify the consolidated V3 exports and build an offline restricted delivery."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from run_all import ROOT

PLATES={"PAPER_01":[f"P1-F0{i}" for i in (1,2,3,4,5,7)],
        "PAPER_02":[f"P2-F0{i}" for i in range(1,5)]}


def verify_figures(out):
    gallery=PdfWriter()
    items=[]
    with tempfile.TemporaryDirectory(dir=out,prefix="render_") as temp:
        for paper,ids in PLATES.items():
            f=out/paper/"FIGURES"
            for k in ids:
                source=json.loads((f/"source_data"/(k+".json")).read_text(encoding="utf-8"))
                assert source
                pdf=f/"PDF"/(k+".pdf")
                r=PdfReader(pdf)
                assert len(r.pages)==1 and r.pages[0].extract_text() and not len(r.pages[0].images)
                assert any(n.tag.endswith("}text") for n in ElementTree.parse(f/"SVG"/(k+".svg")).iter())
                for ext,dpi in (("PNG",300),("TIFF",600)):
                    with Image.open(f/ext/(k+"."+ext.lower())) as im:
                        assert abs(im.info["dpi"][0]-dpi)<.2 and abs(im.width/dpi*25.4-180)<.2
                        im.verify()
                gallery.append(r)
                p=Path(temp)/k
                subprocess.run(["pdftoppm","-scale-to-x","530","-scale-to-y","-1","-png","-singlefile",str(pdf),str(p)],check=True)
                with Image.open(p.with_suffix(".png")) as img:
                    items.append((k,img.convert("RGB")))
    gallery.write(out/"FIGURE_GALLERY.pdf")
    img=Image.new("RGB",(1120,5*470),"#edf1f5"); draw=ImageDraw.Draw(img)
    for i,(key,src) in enumerate(items):
        src.thumbnail((540,434))
        x=(i%2)*560;y=(i//2)*470
        img.paste(src,(x+(560-src.width)//2,y+22));draw.text((x+13,y+5),key,fill="#162838")
    img.save(out/"CONTACT_SHEET.png")
    assert len(items)==10


def package(out,source,docs,preview_only=False):
    verify_figures(out)
    if preview_only:return
    for n in ("SCIENTIFIC_FINDINGS.md","FIGURE_INDEX.md","REPRODUCE.md"):
        shutil.copy2(docs/n,out/n)
    for key in PLATES:
        shutil.copy2(docs/(key+"_INTEGRATION.md"),out/key/"FIGURE_CAPTIONS_AND_INTEGRATION.md")
    shutil.copy2(ROOT/"09_PUBLICATION_INTEGRATION/PAPER_01_V3_TECHNICAL.md",out/"PAPER_01"/"TECHNICAL_RESULTS.md")
    shutil.copy2(source/"curated_v3_input.json",out/"EVIDENCE"/"curated_v3_input.json")
    shutil.copy2(source/"SHA256_MANIFEST.csv",out/"EVIDENCE"/"briefing_source_manifest.csv")
    for n in ("scripts","01_MVP_PHASE_0","02_PHASE_1A"):
        shutil.copytree(ROOT/n,out/"ANALYSIS"/n,dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    status={"figures":10,"formats":["SVG","vector PDF","300 DPI PNG","600 DPI TIFF"],"workshop_profiles":12,
            "reported_records":22,"briefing_excerpts":6,"original_transcripts_verified":0,
            "independent_human_annotations_used":0,"raw_briefing_bundled":False}
    (out/"VALIDATION.json").write_text(json.dumps(status,indent=2),encoding="utf-8")
    contents={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(out.rglob("*")) if p.is_file() and p.name!="SHA256_MANIFEST.json"}
    (out/"SHA256_MANIFEST.json").write_text(json.dumps(contents,indent=2),encoding="utf-8")
    z=out.with_suffix(".zip")
    with ZipFile(z,"w",ZIP_DEFLATED,compresslevel=6) as f:
        for p in sorted(out.rglob("*")):
            if p.is_file():f.write(p,p.relative_to(out.parent))
    with tempfile.TemporaryDirectory(dir=out.parent,prefix="v3_check_") as tmp, ZipFile(z) as f:
        assert f.testzip() is None
        f.extractall(tmp)
        test=Path(tmp)/out.name
        assert all(hashlib.sha256((test/n).read_bytes()).hexdigest()==h for n,h in contents.items())
        assert len(PdfReader(test/"FIGURE_GALLERY.pdf").pages)==10
    print(json.dumps({"files_verified":len(contents),"zip":str(z),"sha256":hashlib.sha256(z.read_bytes()).hexdigest()}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);p.add_argument("source",type=Path);p.add_argument("docs",type=Path)
    p.add_argument("--preview-only",action="store_true");a=p.parse_args()
    if not a.out.is_absolute() or any(q.parent!=q and (q/".git").exists() for q in [a.out,*a.out.parents]):
        p.error("Delivery must stay outside Git")
    package(a.out,a.source,a.docs,a.preview_only)
