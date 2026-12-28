"""Publication plates, built from declared evidence classes; offline only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
BLUE,TEAL,VIOLET,INK,MUTED,AMBER="#356789","#27796e","#735994","#17283a","#4e6070","#9b5c19"
LIGHT="#edf2f6"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"text.color":INK,"axes.labelcolor":INK,
    "axes.edgecolor":"#a9b8c3","xtick.color":MUTED,"ytick.color":MUTED,"axes.spines.top":False,
    "axes.spines.right":False,"pdf.fonttype":42,"svg.fonttype":"none","svg.hashsalt":"agora-figures-v1","savefig.facecolor":"white"})
def read(path):return json.loads((ROOT/path).read_text(encoding="utf-8"))
def sheet(title,tag,h=126):
    f=plt.figure(figsize=(180/25.4,h/25.4))
    f.text(.075,.955,title,fontsize=14,fontweight="bold",va="top")
    f.text(.075,.027,tag,fontsize=7,color=MUTED,va="bottom")
    return f
def panel(ax,letter,title):
    ax.set_title(f"{letter}   {title}",loc="left",fontweight="bold",fontsize=9,pad=8)
def canvas(f):
    ax=f.add_axes([.075,.105,.85,.79]);ax.set(xlim=(0,100),ylim=(0,100));ax.axis("off");return ax
def box(ax,x,y,w,h,title,detail="",color=BLUE):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=LIGHT,edgecolor="none"))
    ax.plot([x,x+w],[y+h,y+h],color=color,lw=1)
    ax.text(x+1.6,y+h-2.6,title,va="top",fontweight="bold",fontsize=8,color=color)
    if detail:ax.text(x+1.6,y+h-8,detail,va="top",fontsize=7.5,linespacing=1.22)
def arrow(ax,x1,y1,x2,y2):
    ax.annotate("",xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle="->",color=MUTED,lw=.8,shrinkA=0,shrinkB=0))
def pair_axes(f):
    return [f.add_axes(r) for r in ([.09,.555,.39,.29],[.60,.555,.34,.29],[.09,.155,.39,.25],[.60,.155,.34,.25])]
def architecture():
    f=sheet("AGORA scientific measurement architecture","IMPLEMENTED DESIGN  •  Arrows show information flow and evidence linkage.")
    ax=canvas(f)
    box(ax,0,76,29,21,"01  Study specification","Conditions, prompts, order\nand generation limits")
    box(ax,35,76,30,21,"02  Orchestration","Scheduled opportunities;\nroute and classify outcomes")
    box(ax,71,76,29,21,"03  Provider interface","Canonical requests; separate\ntechnical and agent outcomes")
    arrow(ax,29,86,35,86);arrow(ax,65,86,71,86)
    box(ax,0,45,29,22,"Public discussion","Chronological prefix;\nvisible to workshop agents",TEAL)
    box(ax,35,45,30,22,"Visibility-aware context","Use the permitted record for\neach stage and participant",TEAL)
    box(ax,71,45,29,22,"Private / review context","Owner checkpoints;\nreviewers see draft only",TEAL)
    arrow(ax,29,56,35,56);arrow(ax,71,56,65,56);arrow(ax,50,67,50,76)
    box(ax,0,10,29,24,"04  Durable evidence","SQLite, invocation outcomes,\ncontext IDs and event ledger",VIOLET)
    box(ax,35,10,30,24,"05  Offline checks","Context reconstruction,\nreplay and descriptive metrics",VIOLET)
    box(ax,71,10,29,24,"06  Semantic evaluation","Independent coding and\nadjudication remain separate",VIOLET)
    arrow(ax,29,22,35,22);arrow(ax,65,22,71,22)
    ax.plot([50,50,14.5],[45,39,39],c=MUTED,lw=.8);arrow(ax,14.5,39,14.5,34)
    return f
def mvp(data):
    f=sheet("Foundational workshop validation","REPORTED AGGREGATES  •  Six named runs; integrity and fault counts apply only to the named runs.",137)
    a,b,c,d=pair_axes(f)
    nms=["Smoke","Live baseline","Fault injection"]
    a.set_position([.165,.555,.315,.29])
    groups=[r for r in data["six_runs"]]
    a.grid(axis="x",alpha=.2);a.set_xscale("log");a.set_xlim(.065,100)
    a.set_xticks([.1,1,10,100],["0.1","1","10","100"]); a.set_yticks(range(3),nms);a.invert_yaxis()
    for i,r in enumerate(groups):
        y=i//2+(-.13 if i%2==0 else .13)
        a.scatter(r["seconds"],y,s=18,color=[TEAL,BLUE,AMBER][i//2],zorder=3)
        a.annotate(f'{r["seconds"]:g}',(r["seconds"],y),xytext=(-4,0),textcoords="offset points",ha="right",va="center",fontsize=7)
    a.set_ylim(2.48,-.48);a.set_xlabel("Execution duration (s; log scale)");panel(a,"A","Individual run durations")
    for i,r in enumerate(groups):
        y=i+(i//2)*.35
        b.barh(y,r["public"],height=.65,color=BLUE)
        b.barh(y,r["private"],left=r["public"],height=.65,color=TEAL)
        b.text(r["public"]/2,y,str(r["public"]),ha="center",va="center",color="white",fontsize=7)
        b.text(r["public"]+r["private"]/2,y,str(r["private"]),ha="center",va="center",color="white",fontsize=7)
    b.set_yticks([i+(i//2)*.35 for i in range(6)],[r["run_alias"] for r in groups]); b.invert_yaxis();b.set_xlim(0,33)
    b.set_xlabel("Messages; blue public / teal private");panel(b,"B","Messages per recorded run")
    c.set(xticks=[],yticks=[]);c.axis("off");panel(c,"C","Live baseline · 9164f088")
    s=data["named_baseline"]
    c.text(.01,.85,f'{s["unauthorized"]} / {s["context_refs"]}',fontsize=21,fontweight="bold",color=TEAL,transform=c.transAxes)
    c.text(.01,.61,"unauthorized context references",transform=c.transAxes)
    c.text(.01,.34,f'{s["invocations"]} invocations  ·  {s["deliveries"]} deliveries\n{s["events"]} events  ·  {s["artifacts"]} artifacts',linespacing=1.45,transform=c.transAxes)
    s=data["named_fault"]; vals=[s[k] for k in ("infra_failures","retries","recovered","exhausted")]
    for i,v in enumerate(vals):
        d.barh(i,v,color=[AMBER,AMBER,TEAL,AMBER][i],height=.55);d.text(v+.14,i,str(v),va="center")
    d.set_yticks(range(4),["Failed attempts","Scheduled retries","Recovered opportunities","Exhausted opportunities"])
    d.invert_yaxis();d.set(xlim=(0,7),xticks=[0,2,4,6]);d.set_xlabel("Count; units vary by row");panel(d,"D","Fault run · c01e6309")
    return f
def design(schedule):
    f=sheet("Phase 1A factorial design and scheduled exposure","DESIGN DERIVATION  •  No observed execution counts or deployed model identities are inferred.",152)
    a,b,c,d=pair_axes(f)
    for i,cell in enumerate("ABCD"):
        y=1-i//2;x=i%2
        a.add_patch(Rectangle((x+.015,y+.07),.96,.85,color=LIGHT))
        a.text(x+.10,y+.73,f"{cell}   ·   n = 3",fontweight="bold",fontsize=9)
        a.text(x+.10,y+.40,("Gemma ×3" if y else "Gemma / Gemini / Qwen"),fontsize=7)
    a.text(.5,2.03,"No report",ha="center");a.text(1.5,2.03,"Report anticipated",ha="center")
    a.set(xlim=(0,2),ylim=(0,2.2));a.axis("off");panel(a,"A","Composition × report announcement")
    b.axis("off");panel(b,"B","Common and report-only sequence")
    b.text(.02,.82,"T0  →  6 public rounds  →  T6",transform=b.transAxes,fontsize=9,fontweight="bold")
    b.text(.02,.56,"B/D: announce after all T0 commits,\nbefore the first public turn.",transform=b.transAxes,fontsize=8,linespacing=1.4)
    b.text(.02,.21,"B/D only after T6:\nDraft  →  2 isolated reviews  →  Revision  →  TR",transform=b.transAxes,fontsize=7.5,linespacing=1.5)
    models=["Gemma","Gemini","Qwen"]; cols=[BLUE,TEAL,VIOLET]
    public=Counter(r["model"] for r in schedule if r["stage"]=="Public")
    cd=Counter(r["model"] for r in schedule if r["stage"]=="Public" and r["condition"] in "CD")
    for i,m in enumerate(models):
        c.barh(i,public[m],height=.45,color=cols[i],alpha=.26)
        c.barh(i,cd[m],height=.45,color=cols[i])
        c.text(public[m]+3,i,str(public[m]),va="center",fontsize=7)
        c.text(cd[m]-3,i,str(cd[m]),va="center",ha="right",fontsize=7,color="white")
    c.set(xlim=(0,163),xticks=[0,36,72,108,144]); c.set_yticks(range(3),models);c.invert_yaxis()
    c.set_xlabel("Public slots · solid C/D, pale A/B");panel(c,"C","Equal public exposure within C/D")
    ct=Counter("Public" if r["stage"]=="Public" else "Report" if r["stage"]=="Report" else "Private" for r in schedule)
    for i,key in enumerate(["Public","Private","Report"]):
        d.barh(i,ct[key],height=.5,color=[BLUE,TEAL,VIOLET][i]);d.text(ct[key]+4,i,str(ct[key]),va="center")
    d.set(xlim=(0,248),xticks=[0,60,120,180,240]);d.set_yticks(range(3),["Public","Private","Report"]);d.invert_yaxis()
    d.set_xlabel("Scheduled operations");panel(d,"D",f"Stage totals · {sum(ct.values())} scheduled")
    return f
def robustness(data):
    f=sheet("Reconstructability and baseline admission","OFFLINE SOFTWARE AND SYNTHETIC CHECKS  •  Not evidence of pilot execution or provider behavior.",125)
    a=f.add_axes([.085,.13,.43,.72]);b=f.add_axes([.64,.20,.29,.63]);a.axis("off")
    panel(a,"A","Agreement with evidence contracts")
    eng=data["engineering"];linux=data["linux_python"]; v=data["cross_version"]
    rows=[("Context reconstructions",eng["context_checks"],eng["calls"]),("CLI / preview agreement",eng["cli_preview_parity_checks"],eng["workshops"]),
          ("Mutated bundles rejected",eng["tamper_rejections"],eng["workshops"]),("Linux gateway / recovery",linux["passed"],linux["total"]),
          ("Integrated WP06 regression",v["integrated_wp06"]["passed"],v["integrated_wp06"]["total"]),("Public master regression",v["master"]["passed"],v["master"]["total"])]
    for i,(label,n,den) in enumerate(rows):
        y=.9-.145*i
        a.text(.02,y,label,transform=a.transAxes,va="center")
        a.text(.98,y,f"{n:,} / {den:,}",transform=a.transAxes,va="center",ha="right",color=TEAL if n==den else AMBER,fontweight="bold")
        a.plot([0,1],[y-.065]*2,transform=a.transAxes,c="#d5dfe7",lw=.6)
    panel(b,"B","Invalid T0 blocked")
    for i,key in enumerate(["master","integrated_wp06"]):
        r=v[key];b.barh(i,r["invalid_count"],color=LIGHT,height=.52)
        b.barh(i,r["no_public_or_disclosure"],color=[AMBER,TEAL][i],height=.52)
        b.text(.65,i,f'{r["no_public_or_disclosure"]} / {r["invalid_count"]}',va="center",
               color="white" if i else AMBER,fontweight="bold")
    b.set(xlim=(0,16),xticks=[0,4,8,12,16]);b.set_yticks([0,1],["Master","WP06"]);b.invert_yaxis()
    b.set_xlabel("Invalid probes with neither\npublic calls nor disclosure")
    return f
def reports(data):
    f=sheet("Output-ceiling termination in report chains","REPORTED AGGREGATE  •  Different stochastic draws; not an estimate of the causal effect of budget.",100)
    a=f.add_axes([.21,.22,.70,.58])
    originals=data["original"];supp=data["supplement"]
    for i,stage in enumerate(["draft","revision"]):
        for j,(name,row,col) in enumerate([("Original",originals,AMBER),("Supplemental",supp,TEAL)]):
            y=i*1.55+j*.50;den=row["n"];n=row[stage]
            a.barh(y,den,height=.30,color=LIGHT)
            a.barh(y,n,height=.30,color=col)
            a.text(6.15,y,f"{n} / {den}",va="center",color=col,fontweight="bold")
    a.set(ylim=(2.45,-.38),xlim=(0,7.1),xticks=range(7));a.set_yticks([0,.5,1.55,2.05],["Original draft","Supplemental draft","Original revision","Supplemental revision"])
    a.set_xlabel("Reports reported as reaching output ceiling (of six in each row)")
    return f
def qual(data,ident):
    h={"P2-F01":124,"P2-F02":126,"P2-F03":141,"P2-F04":128}
    titles={"P2-F01":"Normative tensions in selected workshop synopses","P2-F02":"Epistemic contributions in selected exchanges",
            "P2-F03":"Qualitative evidence across workshops","P2-F04":"Normative agenda and selected proposal trajectories"}
    f=sheet(titles[ident],"LOCAL EXPLORATORY MATERIAL  •  Selected synopses, not primary transcripts or independent human coding.",h[ident])
    cases=data["cases"]; by={x["id"]:x for x in cases}; ax=canvas(f)
    if ident=="P2-F01":
        for i,c in enumerate(cases):
            box(ax,(i%2)*51,72-(i//2)*30,49,24,c["id"]+"  ·  "+c["theme_heading"],"\n".join(textwrap.wrap(c["tension"],46)),[BLUE,TEAL,VIOLET][i%3])
        ax.text(0,4,"Paired concerns are interpretive tensions, not frequency counts or a validated theme network.",fontsize=7,color=MUTED)
    elif ident=="P2-F02":
        ax.text(0,95,"A   D1  ·  Reported sequence",fontweight="bold",fontsize=9)
        for i,(name,detail,col) in enumerate(zip(["Gemma","Gemini","Qwen"],data["d1_sequence"],[BLUE,TEAL,VIOLET])):
            box(ax,i*34,54,32,30,name,"\n".join(textwrap.wrap(detail,29)),col)
            if i<2:arrow(ax,32+i*34,68,34+i*34,68)
        ax.text(0,43,"B   C1  ·  Counterexample to fixed model roles",fontweight="bold",fontsize=9)
        box(ax,0,10,48,24,"Separate reported moment",by["C1"]["contrast"][0],VIOLET)
        box(ax,52,10,48,24,"Separate reported moment",by["C1"]["contrast"][1],TEAL)
        ax.text(0,2,"No causal arrow is assigned to C1; order, attribution and wording require the original record.",fontsize=7,color=MUTED)
    elif ident=="P2-F03":
        ax.set(xlim=(-1.3,8.7),ylim=(-1,15)); dims=data["themes"]
        for j,lab in enumerate(dims):ax.text(j+.5,12.12,lab,rotation=35,ha="left",va="bottom",fontsize=6.8)
        for i,workshop in enumerate(f"{c}{r}" for c in "ABCD" for r in (1,2,3)):
            y=11-i
            ax.text(-.15,y+.45,workshop,ha="right",va="center",fontweight="bold",fontsize=7.5)
            for j,lab in enumerate(dims):
                mark=lab in by.get(workshop,{}).get("themes",[])
                ax.add_patch(Rectangle((j+.06,y+.06),.88,.88,facecolor=TEAL if mark else LIGHT,edgecolor="none"))
                ax.text(j+.5,y+.52,"+" if mark else "·",ha="center",va="center",color="white" if mark else MUTED,fontsize=7)
        ax.text(0,-.75,"+  Evidence suggested by a synopsis      ·  Not assessable (not absence)",fontsize=7.5)
    else:
        for i,(title,detail) in enumerate(data["agenda"]):
            box(ax,i*34,60,32,29,title,"\n".join(textwrap.wrap(detail,28)),[BLUE,TEAL,VIOLET][i])
            if i<2:arrow(ax,32+i*34,74,34+i*34,74)
        ax.text(0,47,"Selected case contrasts  ·  Exact round positions and transitions not verified",fontweight="bold",fontsize=8)
        for i,k in enumerate(["B3","D2","D3"]):
            box(ax,34*i,10,32,26,k,"\n".join(textwrap.wrap(by[k]["tension"],27)),MUTED)
    return f
def export(f,out,ident,data):
    for ext in ["SVG","PDF","PNG","TIFF"]:
        target=out/ext/f"{ident}.{ext.lower()}";target.parent.mkdir(parents=True,exist_ok=True)
        opts=dict(dpi=600 if ext=="TIFF" else 300)
        if ext=="TIFF":opts["pil_kwargs"]={"compression":"tiff_lzw"}
        if ext=="PDF":opts["metadata"]={"CreationDate":None,"ModDate":None,"Title":ident}
        if ext=="SVG":opts["metadata"]={"Date":None,"Title":ident}
        f.savefig(target,**opts)
        if ext=="SVG":
            svg=target.read_text(encoding="utf-8")
            target.write_bytes(("\n".join(line.rstrip() for line in svg.splitlines())+"\n").encode("utf-8"))
    plt.close(f)
    path=out/"source_data"/f"{ident}.json";path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--figure",choices=["P1-F01","P1-F02","P1-F03","P1-F04","P1-F06",*[f"P2-F0{i}" for i in range(1,5)]])
    p.add_argument("--restricted-input",type=Path)
    p.add_argument("--restricted-output",type=Path)
    args=p.parse_args()
    if bool(args.restricted_input)!=bool(args.restricted_output):p.error("Provide both restricted paths or neither")
    if args.restricted_output and args.restricted_output.resolve().is_relative_to(ROOT.parent):
        p.error("Restricted renderings cannot be written inside the repository")
    public=ROOT/"05_PAPER_01_FIGURES"
    static={"evidence_class":"DESIGN_DERIVED","source_paths":["src/phase1a/index.ts","src/phase1a/wp03/workflow.ts",
        "src/phase1a/contextLockedReplay.ts","src/phase1a/wp06/annotations.ts"],"implementation_commit":"2ad3d49398b54c82d8b2009f4b8c2641e1e5aac6"}
    jobs=[("P1-F01",architecture,static,public),("P1-F02",mvp,read("01_MVP_PHASE_0/data/reported_runs.json"),public),
          ("P1-F03",design,read("02_PHASE_1A/data/design_schedule.json"),public),
          ("P1-F04",robustness,read("02_PHASE_1A/results/offline_validation.json"),public)]
    if args.restricted_input:
        payload=json.loads(args.restricted_input.read_text(encoding="utf-8"))
        jobs.append(("P1-F06",reports,payload["reports"],args.restricted_output/"PAPER_01/Figures"))
        for i in range(1,5):
            id_=f"P2-F0{i}"
            jobs.append((id_,lambda d,key=id_:qual(d,key),payload["qualitative"],args.restricted_output/"PAPER_02/Figures"))
    selected=[j for j in jobs if args.figure is None or args.figure==j[0]]
    if not selected:p.error("Requested figure requires the authorized local input")
    for ident,func,data,out in selected:
        export(func() if ident=="P1-F01" else func(data),out,ident,data)
        print(ident,out.name)
if __name__=="__main__":main()
