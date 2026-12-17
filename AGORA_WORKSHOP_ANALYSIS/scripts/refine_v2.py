"""V2 manuscript plates. Qualitative inputs stay in the restricted distribution."""
import argparse
from collections import Counter
import json
from pathlib import Path
from textwrap import fill

from run_all import (ROOT, plt, Rectangle, BLUE, TEAL, VIOLET, INK, MUTED, AMBER,
                     LIGHT, read, sheet, panel, arrow, export, mvp, design, reports)

def metrics(rows):
    a,b=rows
    if len({r["opportunities"] for r in rows})!=1 or a["opportunities"]<=0:
        raise ValueError("Requires comparable planned opportunity totals")
    for r in rows:
        if r["invocations"] < r["successful_opportunities"] or not 0 <= r["recovered_opportunities"] <= r["successful_opportunities"] <= r["opportunities"]:
            raise ValueError("Inconsistent opportunities")
        if min(r["infra_failures"],r["retries_scheduled"],r["context_unresolved"],r["unauthorized_resolvable_references"])<0:
            raise ValueError("Negative measurement")
    return {"evidence_class":"RECOMPUTED_FROM_PRIMARY_DATA", "bundles":rows,
            "attempts_per_opportunity":[r["invocations"]/r["opportunities"] for r in rows],
            "completion":[r["successful_opportunities"]/r["opportunities"] for r in rows],
            "event_delta":b["events"]-a["events"],"delivery_delta":b["deliveries"]-a["deliveries"],
            "context_delta":b["context_references"]-a["context_references"],
            "fault_affected_opportunities":b["infra_failed_opportunities"],
            "fault_recovery_fraction":b["recovered_opportunities"]/b["infra_failed_opportunities"] if b["infra_failed_opportunities"] else None}

def matrix_data(q):
    cases=q["cases"]
    if sorted(c["id"] for c in cases)!=[f"{c}{j}" for c in "ABCD" for j in (1,2,3)]:
        raise ValueError("Requires one synopsis row per workshop")
    allowed={"synopsis","transcript","explicitly_absent","not_assessed"}
    if len(set(q["themes"]))!=len(q["themes"]):raise ValueError("Duplicate theme")
    rows=[]
    for c in sorted(cases,key=lambda c:c["id"]):
        if c["level"]!="synopsis" or not set(c["themes"])<=set(q["themes"]):
            raise ValueError("This evidence release permits synopsis presence only")
        for theme in q["themes"]:
            state="synopsis" if theme in c["themes"] else "not_assessed"
            assert state in allowed
            rows.append(dict(workshop=c["id"],condition=c["id"][0],theme=theme,state=state,
                             evidence_id=c["evidence_id"] if state=="synopsis" else None,
                             round=None,participant=None,verified_model=None))
    return rows

def architecture_v2(_):
    f=sheet("From experimental assignment to evidence","A workshop is the experimental unit; invocations, messages and semantic observations are nested.",112)
    a=f.add_axes([.075,.12,.86,.74]);a.set(xlim=(0,100),ylim=(0,100));a.axis("off")
    tracks=[
        (85,"Assignment",["Composition & report notice","Prompts, order & budgets","Frozen study contract"]),
        (62,"Execution",["Orchestrated opportunity","Authorized request context","Provider attempt & outcome"]),
        (39,"Evidence",["Visibility & delivery","Events, hashes & traces","Failure / retry lineage"]),
        (16,"Evaluation",["Deterministic replay","Offline descriptive analysis","Independent human judgment"]),
    ]
    for y,lab,steps in tracks:
        a.text(0,y,lab,fontweight="bold",va="center",fontsize=9)
        a.plot([22,96],[y,y],color="#b4c2cc",lw=.8)
        for i,st in enumerate(steps):
            x=[24,59,95][i]
            a.scatter(x,y,s=23,color=[BLUE,TEAL,VIOLET,AMBER][tracks.index((y,lab,steps))],zorder=3)
            a.text(x,y+4,fill(st,22),va="bottom",ha=["left","center","right"][i],fontsize=7.5)
    for y in [85,62,39]: arrow(a,22,y-3,22,y-19)
    return f

def fault_plot(d):
    f=sheet("Fault injection changes attempts, not planned exposure","Two distinct 25-opportunity mock executions; recurrence and timing are not population estimates.",135)
    a=f.add_axes([.25,.57,.66,.26]); panel(a,"A","Completion and attempt amplification")
    for j,r in enumerate(d["bundles"]):
        y=1-j
        a.barh(y,r["invocations"],height=.32,color="#e2e8ee")
        a.barh(y,r["successful_opportunities"],height=.32,color=[BLUE,TEAL][j])
        a.plot([25,25],[y-.22,y+.22],color=INK,lw=1.2)
        a.text(r["invocations"]+.6,y,f'{r["successful_opportunities"]} committed / {r["invocations"]} attempts',va="center",fontsize=7)
    a.set_yticks([1,0],["Clean mock","Injected faults"]);a.set(xlim=(0,45),xlabel="Count; tick at 25 = scheduled opportunities")
    a.grid(axis="x",alpha=.18)
    b=f.add_axes([.25,.17,.66,.24]);panel(b,"B","Disposition of fault-affected opportunities")
    n=d["fault_affected_opportunities"]; k=d["bundles"][1]["recovered_opportunities"]
    b.barh([0],[k],color=TEAL,height=.38);b.barh([0],[n-k],left=k,color=AMBER,height=.38)
    b.text(k/2,0,f'{k} recovered',color="white",ha="center",va="center",fontweight="bold")
    b.text(k+(n-k)/2,0,f'{n-k} exhausted',color="white",ha="center",va="center",fontweight="bold",fontsize=7)
    b.set(yticks=[],ylim=(-.62,.62),xlim=(0,n),xticks=range(n+1),xlabel="Distinct opportunities with a failed attempt")
    return f

def validation_v2(d):
    f=sheet("Validation across implementation boundaries","Offline checks only. This experiment does not identify the implementation used in scientific collection.",120)
    a=f.add_axes([.13,.22,.33,.60]); b=f.add_axes([.57,.24,.38,.56])
    panel(a,"A","Invalid T0 inputs blocked")
    for i,k in enumerate(["master","integrated_wp06"]):
        row=d["cross_version"][k]
        a.plot([0,row["invalid_count"]],[i,i],color="#d4e0e7",lw=3)
        a.scatter(row["no_public_or_disclosure"],i,color=[AMBER,TEAL][i],s=36,zorder=3)
        a.text(8,i+.13,f'{row["no_public_or_disclosure"]}/{row["invalid_count"]}',ha="center",fontsize=8)
    a.set_yticks([0,1],["Master","Integrated"]);a.set(xlim=(-1,17),ylim=(-.4,1.45),xticks=[0,4,8,12,16],xlabel="Neither disclosure nor public call")
    panel(b,"B","Reconstruction and integrity")
    eng=d["engineering"]
    values=[("Request contexts",eng["context_checks"],eng["calls"]),("Analysis parity",eng["cli_preview_parity_checks"],eng["workshops"]),
            ("Altered bundles rejected",eng["tamper_rejections"],eng["workshops"]),("Linux gateway / restore",d["linux_python"]["passed"],d["linux_python"]["total"])]
    b.axis("off")
    for i,(label,k,n) in enumerate(values):
        y=.86-i*.20
        b.text(.01,y,label,transform=b.transAxes)
        b.text(.99,y,f"{k}/{n}",ha="right",transform=b.transAxes,color=TEAL,fontweight="bold")
        b.plot([0,1],[y-.06]*2,transform=b.transAxes,color=LIGHT,lw=1)
    return f

def concept(q):
    f=sheet("Human limitations, interventions and normative tensions","Synopsis-based interpretation. Edge labels give the case and relation; no frequency or effect weighting.",147)
    ax=f.add_axes([.05,.12,.91,.74]);ax.set(xlim=(0,100),ylim=(0,100));ax.axis("off")
    columns=["Human limitation","Proposed intervention","Normative tension"]
    for x,label in zip([1,36,72],columns):ax.text(x,99,label,fontsize=9,fontweight="bold")
    for i,edge in enumerate(q["edges"]):
        y=85-i*15; terms=[edge["limitation"],edge["mechanism"],edge["value"]]
        for j,(x,term) in enumerate(zip([1,36,72],terms)):
            ax.scatter(x,y,s=13,color=[MUTED,TEAL,AMBER][j],zorder=3)
            ax.text(x+1.5,y+.2,fill(term,24),va="center",fontsize=7.1)
        for x1,x2,key in [(24,35,"rel1"),(58,71,"rel2")]:
            arrow(ax,x1,y,x2,y)
            ax.text((x1+x2)/2,y+2.3,edge[key],ha="center",fontsize=6.2,color=MUTED)
        ax.text(1,y-5,edge["cases"],fontsize=6.5,color=TEAL,fontweight="bold")
    return f

def theme_matrix(d):
    f=sheet("Documented thematic evidence by workshop","A mark denotes synopsis-level evidence. Unmarked cells are not evidence of absence.",148)
    labels=d["themes"];rows=d["matrix"]; ax=f.add_axes([.19,.14,.75,.61])
    ax.set(xlim=(0,len(labels)),ylim=(12,0));ax.set_yticks([i+.5 for i in range(12)],[f"{c}{r}" for c in "ABCD" for r in (1,2,3)])
    ax.set_xticks([i+.5 for i in range(len(labels))],[fill(x,15,break_long_words=False) for x in labels],rotation=43,ha="left");ax.xaxis.tick_top()
    ax.tick_params(axis="both",length=0,labelsize=7,pad=4)
    for i,row in enumerate(rows):
        y,x=divmod(i,len(labels)); state=row["state"]
        ax.add_patch(Rectangle((x+.045,y+.045),.91,.91,facecolor="#eaf0f3",linewidth=0))
        if state=="synopsis":ax.scatter(x+.5,y+.5,s=21,color=TEAL)
    for cut in (3,6,9):ax.axhline(cut,lw=1,color="#8296a6")
    for sp in ax.spines.values():sp.set_visible(False)
    return f

def trajectories(q):
    f=sheet("Reported shifts in normative reasoning","Unweighted links denote an interpretive contrast in a synopsis, not a confirmed reply or chronological edge.",124)
    ax=f.add_axes([.06,.12,.89,.75]);ax.set(xlim=(0,100),ylim=(0,100));ax.axis("off")
    ax.text(11,96,"Starting frame",fontweight="bold");ax.text(61,96,"Challenge, reframing or alternative",fontweight="bold")
    for i,row in enumerate(q["contrasts"]):
        y=81-i*17
        ax.text(1,y,row["id"],color=TEAL,fontweight="bold",va="center")
        ax.text(11,y,fill(row["initial"],28),va="center")
        ax.plot([43,57],[y,y],ls="--",color=AMBER,lw=1)
        ax.text(61,y,fill(row["contrast"],33),va="center")
    return f

def epistemic(q):
    f=sheet("Epistemic contributions in two selected exchanges","Model labels and order are reported at synopsis level; neither deployment identity nor reply edges were independently verified.",112)
    ax=f.add_axes([.075,.15,.85,.71]);ax.set(xlim=(0,100),ylim=(0,100));ax.axis("off")
    ax.text(0,96,"A   D1: reported sequence",fontweight="bold")
    for j,(x,r) in enumerate(zip([5,39,72],q["d1"])):
        col=[BLUE,TEAL,VIOLET][j];ax.scatter(x,73,s=42,c=col)
        ax.text(x,80,r["model"],color=col,fontweight="bold")
        ax.text(x,64,fill(r["act"],23),va="top")
        if j<2:arrow(ax,x+2,73,x+32,73)
    ax.text(0,36,"B   C1: separate reported contributions, not a reply pair",fontweight="bold")
    for x,r,col in zip([5,54],q["c1"],[TEAL,BLUE]):
        ax.scatter(x,17,s=42,c=col);ax.text(x+3,20,r["model"],color=col,fontweight="bold")
        ax.text(x+3,13,fill(r["act"],28),va="top")
    return f

def jobs(payload=None):
    clean=read("01_MVP_PHASE_0/results/local_mock_recomputation.json")
    result={
        "P1-F01":(architecture_v2,{"evidence_class":"DESIGN_DERIVED","source":"Integrated WP06 2ad3d49; architecture V2"}),
        "P1-F02":(design,read("02_PHASE_1A/data/design_schedule.json")),
        "P1-F03":(mvp,read("01_MVP_PHASE_0/data/reported_runs.json")),
        "P1-F04":(fault_plot,metrics(clean)),
        "P1-F05":(validation_v2,read("02_PHASE_1A/results/offline_validation.json")),
    }
    if payload:
        q=payload["qualitative"]
        m=matrix_data(q)
        result.update({"P1-F07":(reports,payload["reports"]),"P2-F01":(concept,q),
                       "P2-F02":(theme_matrix,dict(q,matrix=m)),"P2-F03":(trajectories,q),"P2-F04":(epistemic,q)})
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--restricted-input",type=Path)
    p.add_argument("--figure")
    args=p.parse_args()
    if args.restricted_input and (args.out.resolve().is_relative_to(ROOT.parent) or (args.out/"../../.git").resolve().exists()):
        p.error("Restricted output must stay outside the checkout")
    payload=json.loads(args.restricted_input.read_text(encoding="utf-8")) if args.restricted_input else None
    selected=jobs(payload)
    if args.figure:
        if args.figure not in selected:p.error("Figure unavailable at this evidence level")
        selected={args.figure:selected[args.figure]}
    for key,(f,d) in selected.items():
        paper="PAPER_01" if key.startswith("P1") else "PAPER_02"
        export(f(d),args.out/paper/"FIGURES",key,d)
        produced=args.out/paper/"FIGURES"/"source_data"/f"{key}.json"
        data_dir=args.out/paper/"SOURCE_DATA";data_dir.mkdir(exist_ok=True)
        produced.replace(data_dir/produced.name)
        print(key,flush=True)

if __name__=="__main__":main()
