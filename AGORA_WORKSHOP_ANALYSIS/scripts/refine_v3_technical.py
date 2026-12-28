"""V3 technical plates. This entry point reads no restricted briefing contents."""
import argparse
from pathlib import Path

from run_all import AMBER, BLUE, INK, TEAL, MUTED, export, panel, sheet
from refine_v2 import jobs


def overhead(d):
    a, b = d["bundles"]
    return [
        {"metric": key, "clean": a[key], "fault": b[key],
         "difference": b[key] - a[key],
         "percent_change": 100 * (b[key] - a[key]) / a[key] if a[key] else None}
        for key in ("invocations", "events", "context_references", "deliveries")
    ]


def fault_v3(d):
    f = sheet("Execution under injected faults",
              "Two mock executions; contrasts describe this pair, not a population effect.", 143)
    ax = f.add_axes([.15, .56, .36, .25])
    panel(ax, "A", "Attempt amplification")
    planned = d["bundles"][0]["opportunities"]
    for y, row, color in zip((1, 0), d["bundles"], (BLUE, TEAL)):
        ax.barh(y, row["invocations"], height=.38, color="#d6e0e7")
        ax.barh(y, row["successful_opportunities"], height=.38, color=color)
        ax.text(.5, y, f'{row["successful_opportunities"]} completed', color="white", va="center", fontsize=7)
        ax.text(row["invocations"]+.55, y, str(row["invocations"]), va="center", fontsize=7.5)
    ax.axvline(planned, color=INK, lw=.8, ls=":")
    ax.set(yticks=[0, 1], yticklabels=["Fault", "Clean"], xlim=(0, 34),
           xlabel=f"Attempts (light extent); {planned} scheduled each", ylim=(-.52, 1.52))

    recovery = f.add_axes([.61, .56, .32, .25])
    panel(recovery, "B", "Opportunity recovery")
    n = d["fault_affected_opportunities"]
    k = d["bundles"][1]["recovered_opportunities"]
    exhausted = d["bundles"][1]["retry_exhausted"]
    if n != k + exhausted or not n:
        raise ValueError("Recovery disposition is incomplete")
    recovery.barh(0, k, color=TEAL, height=.26)
    recovery.barh(0, exhausted, left=k, color=AMBER, height=.26)
    recovery.text(k/2, 0, f"{k} recovered", color="white", ha="center", va="center", fontsize=7.5)
    recovery.text(k+exhausted/2, 0, f"{exhausted} exhausted", color="white", ha="center", va="center", fontsize=6.5)
    recovery.set(yticks=[], xticks=range(n+1), ylim=(-.55,.55), xlim=(0,n),
                 xlabel="Distinct opportunities with failed attempts")
    recovery.text(.5, .88, f'{d["bundles"][1]["infra_failures"]} failed attempts; '
                               f'{d["bundles"][1]["retries_scheduled"]} retries scheduled',
                  color=MUTED, ha="center", fontsize=7, transform=recovery.transAxes)

    table = f.add_axes([.15, .15, .78, .26])
    panel(table, "C", "Ledger, context and delivery")
    table.axis("off")
    xp = [.01, .56, .74, .98]
    for x, h, ha in zip(xp, ["Recorded quantity", "Clean", "Fault", "Change"], ["left","right","right","right"]):
        table.text(x, .84, h, ha=ha, fontweight="bold", transform=table.transAxes)
    slots = {row["metric"]: row for row in d["overhead"]}
    for i,(key,label) in enumerate([("events","Event entries"),("context_references","Context references"),("deliveries","Deliveries")]):
        row = slots[key]
        y=.60-i*.22
        table.plot([0,1],[y+.16,y+.16],transform=table.transAxes,color="#d6e0e7",lw=.7)
        text=[label,str(row["clean"]),str(row["fault"]),f'{row["difference"]:+d} ({row["percent_change"]:+.1f}%)']
        for x, value, ha in zip(xp,text,["left","right","right","right"]):
            table.text(x,y,value,ha=ha,transform=table.transAxes)
    return f


def technical_jobs():
    prior=jobs()
    d=prior["P1-F04"][1]
    data=dict(d, overhead=overhead(d))
    common={k:prior[k] for k in ("P1-F01","P1-F02","P1-F03")}
    render, t0=prior["P1-F05"]
    t0=dict(t0, tested_input_classes=["null", "empty", "whitespace-only", "malformed"],
            unit="invalid successful provider envelopes tested across conditions A–D, per implementation")
    return {**common,"P1-F04":(fault_v3,data),"P1-F05":(render,t0)}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--figure",choices=[f"P1-F0{i}" for i in range(1,6)])
    args=parser.parse_args()
    for key,(render,data) in technical_jobs().items():
        if args.figure and args.figure!=key:
            continue
        export(render(data),args.out,key,data)
        print(key)


if __name__=="__main__":
    main()
