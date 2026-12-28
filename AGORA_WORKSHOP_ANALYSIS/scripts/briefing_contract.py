"""Offline HTML extraction and validation for restricted secondary research evidence."""
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
import csv
import hashlib
import re

STAGES=("public_discussion","original_draft","independent_review",
        "original_revision","supplemental_draft","supplemental_review","supplemental_revision")
WORKSHOPS={f"{c}{i}" for c in "ABCD" for i in (1,2,3)}
LIMIT="REPORTED_SECONDARY_NOT_PRIMARY_VERIFIED"


@dataclass
class Node:
    tag: str
    attrs: dict=field(default_factory=dict)
    children: list=field(default_factory=list)

    def all(self, tag):
        return [n for c in self.children if isinstance(c,Node)
                for n in ([c] if c.tag==tag else [])+c.all(tag)]

    def text(self):
        def parts(n):
            if isinstance(n,str):return n
            if n.tag in ("script","style"):return ""
            if n.tag=="br":return " "
            return "".join(map(parts,n.children))
        return " ".join(parts(self).split())


class HTMLTree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[Node("root")]

    def handle_starttag(self,tag,attrs):
        n=Node(tag,dict(attrs))
        self.stack[-1].children.append(n)
        if tag not in ("area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"):
            self.stack.append(n)

    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==tag:
                del self.stack[i:]
                return

    def handle_data(self,data):
        self.stack[-1].children.append(data)


def tree(path):
    p=HTMLTree()
    p.feed(Path(path).read_text(encoding="utf-8-sig"))
    return p.stack[0]


def slides(path):
    out={}
    for n in tree(path).all("section"):
        match=re.fullmatch(r"Slide (\d+)",n.attrs.get("aria-label",""))
        if match:
            k=int(match[1])
            if k in out:raise ValueError("Duplicate slide ordinal")
            out[k]=n
    return out


def profiles(deck):
    out={}
    for slide,n in deck.items():
        for tr in n.all("tr"):
            cells=[c.text() for c in tr.all("td")]
            if len(cells)==3 and cells[0] in WORKSHOPS:
                case=cells[0]
                if case in out:raise ValueError("Duplicate workshop profile")
                out[case]=dict(workshop=case,condition=case[0],profile=cells[1],
                               report_availability=cells[2],briefing_slide=slide,
                               pdf_page=slide,notes_slide=slide,
                               round=None,slot=None,model=None,
                               evidence_class=LIMIT)
    if set(out)!=WORKSHOPS:raise ValueError("Incomplete appendix")
    return out


def verify_manifest(folder):
    folder=Path(folder)
    with (folder/"SHA256_MANIFEST.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    seen=set()
    for r in rows:
        n=r["path"]
        if Path(n).name!=n or n in seen:raise ValueError("Unsafe or duplicate manifest entry")
        seen.add(n)
        raw=(folder/n).read_bytes()
        if len(raw)!=int(r["bytes"]) or hashlib.sha256(raw).hexdigest().lower()!=r["sha256"].lower():
            raise ValueError("Source manifest mismatch")
    return rows


def check_observations(rows, deck):
    seen=set()
    for r in rows:
        key=r["record"]
        if key in seen or r["workshop"] not in WORKSHOPS:raise ValueError("Invalid record identity")
        seen.add(key)
        if r["stage"] not in STAGES:raise ValueError("Unknown report stage")
        if not r["stage"].startswith("public") and r["workshop"][0] not in "BD":
            raise ValueError("Report-stage claim in no-report condition")
        if r["round"] is not None and (type(r["round"]) is not int or not 1<=r["round"]<=6 or r["stage"]!="public_discussion"):
            raise ValueError("Round must refer to public discussion")
        if r["slot"] not in (None,"P1","P2","P3") or r["model"] not in (None,"Gemma","Gemini","Qwen"):
            raise ValueError("Unsupported attribution")
        page=deck[r["briefing_slide"]]
        if r.get("quote") and r["quote"] not in page.text():
            raise ValueError("Excerpt not found on cited slide")
        if r.get("reported_ids") and r["reported_ids"] not in page.text():
            raise ValueError("Evidence reference not found on cited slide")
        if r.get("evidence_class")!=LIMIT or r.get("primary_span_verified") is not False:
            raise ValueError("Secondary briefing does not verify spans")
    return seen
