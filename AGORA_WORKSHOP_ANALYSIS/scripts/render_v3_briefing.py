"""Render workshop briefing figures from local, author-reviewed secondary records."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
from textwrap import fill

from briefing_contract import slides, profiles, tree, check_observations, verify_manifest, LIMIT
from run_all import plt, export, sheet, panel, BLUE, TEAL, VIOLET, INK, MUTED, AMBER, LIGHT, Rectangle
from refine_v3_technical import technical_jobs

NAMES=("Agora_Pilot_Findings_2026-11-15.html","Agora_Presentation_2026-11-15.pdf","Agora_Speaker_Notes_2026-11-15.html")
STAGE_COLORS={"public_discussion":TEAL,"original_draft":BLUE,"independent_review":AMBER,"original_revision":BLUE,"supplemental_revision":VIOLET}
MODEL_COLORS={"Gemma":BLUE,"Gemini":TEAL,"Qwen":VIOLET}


def frame(title,footer,height=145):
    fig=sheet(title, footer, height)
    ax=fig.add_axes([.073,.11,.86,.78]);ax.set(xlim=(0,100),ylim=(0,100));ax.axis("off")
    return fig,ax


def linkmap(d):
    fig,ax=frame("How proposal content and qualifications survive",
                "Selected cases from one briefing; labels describe reported transformations, not population rates.")
    columns=[(1,"Case"),(12,"Public problem or constraint"),(50,"Documented transformation"),(83,"Outcome type")]
    for x,h in columns:ax.text(x,97,h,fontsize=8.2,fontweight="bold",color=INK)
    for i,(k,a,b,c) in enumerate(d["linkmap"]):
        y=85-i*20
        ax.axhline(y-9,color=LIGHT,lw=.9)
        ax.text(1,y,k,color=TEAL,fontweight="bold",va="center")
        ax.text(12,y,fill(a,25),va="center",fontsize=8)
        ax.annotate("",(48,y),(37,y),arrowprops=dict(arrowstyle="->",lw=.8,color=MUTED))
        ax.text(50,y,fill(b,29),va="center",fontsize=8)
        ax.text(83,y,fill(c,18),va="center",fontsize=7.3,color=AMBER)
    return fig


def matrix(d):
    fig=sheet("Workshop themes and depth of evidence",
              "Marks are editorial mappings of documented content; blanks are unassessed, not absence.",151)
    ax=fig.add_axes([.12,.14,.77,.61]);themes=d["theme_columns"]; cases=sorted(d["profiles"])
    ax.set(xlim=(0,len(themes)+1),ylim=(len(cases),0))
    ax.set_yticks([i+.5 for i in range(12)],cases)
    ax.set_xticks([i+.5 for i in range(len(themes)+1)],[fill(t,14,break_long_words=False) for t in themes+["Detailed case"]],rotation=40,ha="left")
    ax.xaxis.tick_top();ax.tick_params(length=0,labelsize=7.5)
    detailed={r["workshop"] for r in d["records"]}
    for i,k in enumerate(cases):
        for j,t in enumerate(themes+["Detailed case"]):
            ax.add_patch(Rectangle((j+.04,i+.04),.92,.92,facecolor=LIGHT,linewidth=0))
            if t in d["themes"][k]:ax.scatter(j+.5,i+.5,s=18,c=TEAL)
            if t=="Detailed case" and k in detailed:ax.scatter(j+.5,i+.5,s=21,c=AMBER,marker="D")
    for t in (3,6,9):ax.axhline(t,c="#8498aa",lw=.8)
    for sp in ax.spines.values():sp.set_visible(False)
    return fig


def trajectories(d):
    fig,ax=frame("Public objections and two report chains",
                 "Columns are distinct source stages. A dash means no stage-specific interpretation recovered.",171)
    columns=[(10,"Public discussion"),(29,"Original draft"),(47,"Draft-only review"),(65,"Original revision"),(83,"Supplemental revision")]
    for x,h in columns:ax.text(x,97,fill(h,17),fontsize=7.5,va="top",fontweight="bold")
    for i,(k,*labels) in enumerate(d["trajectories"]):
        y=80-i*22
        ax.axhline(y-10,c=LIGHT,lw=1)
        ax.text(1,y,k,color=TEAL,fontweight="bold",va="center")
        for j,((x,_),lab) in enumerate(zip(columns,labels)):
            ax.text(x,y,fill(lab,17),fontsize=7,va="center",color=MUTED if lab=="—" else INK)
            if lab!="—":
                ax.plot([x,x+12],[y-8,y-8],lw=1.5,c=[TEAL,BLUE,AMBER,BLUE,VIOLET][j])
    return fig


def contributions(d):
    fig,ax=frame("Different contributions across documented cases",
                 "Model attributions are reported; arrows mark documented sequence only.",161)
    relays=set(d.get("reported_relays", []))
    for i,(case,heading,types) in enumerate(d["comparisons"]):
        y=92-i*23
        ax.text(0,y,f"{case}   {heading}",fontweight="bold",fontsize=8.5)
        for j,(model,phase,act) in enumerate(types):
            x=1+j*33
            color=MODEL_COLORS.get(model,MUTED)
            ax.text(x,y-6,f"{model}  ·  {phase}",color=color,fontweight="bold",fontsize=7.6)
            ax.text(x,y-9,fill(act,25),va="top",fontsize=7.5)
            if case in relays and j+1<len(types):ax.annotate("",(x+32,y-7),(x+27,y-7),arrowprops=dict(arrowstyle="->",lw=.7,color=MUTED))
        if i<3:ax.axhline(y-19,c=LIGHT,lw=.9)
    return fig


def report_caps(d):
    fig=sheet("Reported generation ceilings by report chain",
              "Higher output caps and new stochastic draws changed together. Completion is not fidelity.",122)
    ax=fig.add_axes([.30,.32,.62,.45])
    keys=["original_draft","original_revision","supplemental_draft","supplemental_revision"]
    names=["Original draft","Original revision","Supplemental draft","Supplemental revision"]
    for y,k in enumerate(keys):
        n,den=d["length_stops"][k]
        ax.barh(y,den,height=.44,color=LIGHT);ax.barh(y,n,height=.44,color=AMBER if y<2 else VIOLET)
        ax.text(6.16,y,f"{n}/{den}",va="center",fontweight="bold",fontsize=8)
    ax.set(yticks=range(4),yticklabels=names,xlim=(0,7),xticks=range(7),xlabel="Reports ending at the output limit")
    ax.invert_yaxis()
    fig.text(.075,.20,"Original caps: Gemma / Qwen 1,024 tokens; Gemini 4,096.",fontsize=8)
    fig.text(.075,.135,"Supplemental caps: 8,192 draft/revision; 4,096 review. No new TR.",fontsize=8)
    return fig


def crosswalk(deck,pdf,notes):
    """Validate appendix text and detailed-slide excerpts without claiming transcript verification."""
    pdf_pages=subprocess.run(["pdftotext","-layout",str(pdf),"-"],check=True,capture_output=True).stdout.decode("utf-8").split("\f")
    pdf_pages=[p for p in pdf_pages if p.strip()]
    notes_text=tree(notes).text()
    if len(deck)!=len(pdf_pages) or len(deck)!=21:raise ValueError("Briefing version length differs")
    def key(s):return " ".join(s.casefold().split())
    out=[]
    for i in sorted(deck):
        titles=deck[i].all("h2") or deck[i].all("h1")
        title=titles[0].text() if titles else None
        out.append(dict(html_slide=i,pdf_page=i,notes_position=i,title=title,
                        pdf_title_clean_match=key(title or "") in key(pdf_pages[i-1]),
                        notes_title_clean_match=key(title or "") in key(notes_text),
                        version_relationship="Same briefing; formatting/text differences are not independent evidence"))
    return out


def combine(source,payload):
    deck=slides(source/NAMES[0]); ps=profiles(deck)
    cols=sorted(set(t for ts in payload["themes"].values() for t in ts))
    if set(payload["themes"])!=set(ps):raise ValueError("Theme appendix mismatch")
    check_observations(payload["rows"],deck)
    xwalk=crosswalk(deck,source/NAMES[1],source/NAMES[2])
    return {**payload,"profiles":ps,"records":payload["rows"],"theme_columns":cols,
            "crosswalk":xwalk,"manifest":verify_manifest(source),
            "evidence_class":LIMIT,"primary_span_verified":False}


def csv_records(path,records):
    keys=list(dict.fromkeys(k for r in records for k in r))
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(records)


def produce(source,payload,out):
    d=combine(source,payload)
    evidence=out/"EVIDENCE";evidence.mkdir(parents=True,exist_ok=True)
    csv_records(evidence/"workshop_profiles.csv",list(d["profiles"].values()))
    csv_records(evidence/"reported_records.csv",d["records"])
    csv_records(evidence/"briefing_crosswalk.csv",d["crosswalk"])
    (evidence/"reported_generation_and_lineage.json").write_text(json.dumps(d["report_scope"],indent=2),encoding="utf-8")
    jobs={**technical_jobs(),"P1-F07":(report_caps,d["report_scope"]),
          "P2-F01":(linkmap,{k:d[k] for k in ("linkmap","records","evidence_class")}),
          "P2-F02":(matrix,{k:d[k] for k in ("profiles","theme_columns","themes","records","evidence_class")}),
          "P2-F03":(trajectories,{k:d[k] for k in ("trajectories","records","evidence_class")}),
          "P2-F04":(contributions,{k:d[k] for k in ("comparisons","records","evidence_class","reported_relays")})}
    for id,(plot,data) in jobs.items():
        target=out/("PAPER_01" if id.startswith("P1") else "PAPER_02")/"FIGURES"
        export(plot(data),target,id,data)
    print(json.dumps({"profiles":len(d["profiles"]),"version_crosswalk":len(d["crosswalk"]),"records":len(d["records"]),
                      "quoted_fragments":sum(bool(r["quote"]) for r in d["records"]),"figures":len(jobs)}))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True);p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if not a.out.is_absolute() or any(q.parent!=q and (q/".git").exists() for q in [a.out,*a.out.parents]):
        p.error("Use an authorized, access-controlled output directory outside Git")
    produce(a.source,json.loads(a.input.read_text(encoding="utf-8-sig")),a.out)
