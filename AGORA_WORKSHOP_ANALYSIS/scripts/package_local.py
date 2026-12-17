"""Assemble a restricted, self-contained local publication package and verify extraction."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from pypdf import PdfReader, PdfWriter
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
NAME="AGORA_WORKSHOP_SCIENTIFIC_FIGURES_V1"

def assemble(dst):
    d=dst/NAME
    gallery=PdfWriter()
    thumbs=[]
    count=0
    for paper,ids in [("PAPER_01",[f"P1-F0{i}" for i in (1,2,3,4,6)]),("PAPER_02",[f"P2-F0{i}" for i in (1,2,3,4)])]:
        p=d/paper
        for ident in ids:
            source=ROOT/"05_PAPER_01_FIGURES" if ident in [f"P1-F0{i}" for i in range(1,5)] else p/"Figures"
            for ext in ["SVG","PDF","PNG","TIFF"]:
                target=p/"Figures"/ext/f"{ident}.{ext.lower()}";target.parent.mkdir(parents=True,exist_ok=True)
                if source != p/"Figures":shutil.copy2(source/ext/target.name,target)
                if ext=="SVG":
                    svg=ET.parse(target)
                    assert any(node.tag.endswith("}text") for node in svg.getroot().iter())
                elif ext=="PDF":
                    pdf=PdfReader(target)
                    assert len(pdf.pages)==1 and pdf.pages[0].extract_text().strip() and not len(pdf.pages[0].images)
                    gallery.append(pdf)
                    with tempfile.TemporaryDirectory(dir=dst,prefix="gallery_preview_") as temp:
                        preview=Path(temp)/"page"
                        subprocess.run(["pdftoppm","-r","100","-png","-singlefile",str(target),str(preview)],check=True)
                        with Image.open(preview.with_suffix(".png")) as im:
                            thumbs.append((ident,im.convert("RGB")))
                else:
                    with Image.open(target) as img:
                        assert abs(img.info["dpi"][0]-(300 if ext=="PNG" else 600))<.1
                        img.verify()
            (p/"Figure_Data").mkdir(exist_ok=True)
            data=source/"source_data"/f"{ident}.json"
            json.loads(data.read_text(encoding="utf-8"))
            shutil.copy2(data,p/"Figure_Data"/data.name)
            count+=1
    gallery.write(d/"Figure_Gallery.pdf")
    gallery.close()
    contact=Image.new("RGB",(1800,1380),"#e9eff4"); text=ImageDraw.Draw(contact)
    for i,(ident,img) in enumerate(thumbs):
        img.thumbnail((570,415)); x=(i%3)*600;y=(i//3)*460
        contact.paste(img,(x+(600-img.width)//2,y+27));text.text((x+18,y+8),ident,fill="#17283a")
    contact.save(d/"Contact_Sheet.png")
    for name in ["SCIENTIFIC_ANALYSIS_REPORT.md","FIGURE_INDEX.md","DATA_AVAILABILITY.md","REPRODUCE.md"]:
        shutil.copy2(ROOT/name,d/name)
    shutil.copy2(ROOT/"09_PUBLICATION_INTEGRATION/CLAIM_EVIDENCE_MATRIX.csv",d/"CLAIM_EVIDENCE_MATRIX.csv")
    target=d/"ANALYSIS_SCRIPTS";target.mkdir(exist_ok=True)
    shutil.copytree(ROOT,target/"AGORA_WORKSHOP_ANALYSIS",dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__","SVG","PNG","PDF","TIFF"))
    shutil.copy2(dst/"local_inputs.json",target/"local_inputs.json")
    shutil.copytree(ROOT/"07_SUPPLEMENTARY_FIGURES",d/"SUPPLEMENTARY_FIGURES",dirs_exist_ok=True)
    for paper in ["PAPER_01","PAPER_02"]:
        for f in ["Figure_Captions.md","Manuscript_Integration.md"]:
            assert (d/paper/f).read_text(encoding="utf-8").strip()
    report=(d/"VALIDATION_REPORT.md").read_text(encoding="utf-8")
    assert "9 plates" in report and count==9
    manifest=[{"path":x.relative_to(d).as_posix(),"bytes":x.stat().st_size,"sha256":hashlib.sha256(x.read_bytes()).hexdigest()}
              for x in sorted(d.rglob("*")) if x.is_file() and x.name!="SHA256_MANIFEST.json"]
    (d/"SHA256_MANIFEST.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    archive=dst/(NAME+".zip")
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for x in sorted(d.rglob("*")):
            if x.is_file():z.write(x,x.relative_to(dst))
    with tempfile.TemporaryDirectory(dir=dst,prefix="extract_check_") as temp:
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(temp)
        p=Path(temp)/NAME
        for x in manifest:
            raw=(p/x["path"]).read_bytes()
            assert len(raw)==x["bytes"] and hashlib.sha256(raw).hexdigest()==x["sha256"]
        pdf=PdfReader(p/"Figure_Gallery.pdf")
        assert len(pdf.pages)==9 and all(page.extract_text() for page in pdf.pages)
        with Image.open(p/"Contact_Sheet.png") as im:im.verify()
    return {"verified_files":len(manifest),"rendered_plates":count,"sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"archive":str(archive)}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("restricted_location",type=Path);a=ap.parse_args()
    if a.restricted_location.resolve().is_relative_to(ROOT.parent):ap.error("Deliver the archive outside Git.")
    print(json.dumps(assemble(a.restricted_location),indent=2))
