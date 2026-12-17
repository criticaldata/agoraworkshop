"""Render restricted figures from independently verified, off-repository inputs."""
import argparse
from collections import Counter
from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from primary_corpus import read_json, require

INK, GRAY, GRID = "#183148", "#50616e", "#d6e1e7"
COLORS = dict(zip("ABCD", ("#306581", "#007f72", "#96630b", "#794981")))
SLOT_COLORS = ("#2a5b79", "#007868", "#947014")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK, "xtick.color": GRAY, "ytick.color": GRAY,
                     "pdf.fonttype": 42, "svg.fonttype": "path", "svg.hashsalt": "agora-v4", "savefig.facecolor": "white"})


def sheet(title, subtitle, note, height=4.3):
    f = plt.figure(figsize=(7.4, height))
    f.text(.06, .95, title, size=15, weight="bold", va="top")
    f.text(.06, .875, subtitle, size=8.3, color=GRAY, va="top")
    f.text(.06, .036, textwrap.fill(note, 111), size=7.3, color=GRAY, va="bottom")
    return f


def xy(f, location, title, direction="y"):
    ax = f.add_axes(location)
    ax.set_title(title, loc="left", weight="bold", size=9)
    ax.grid(axis=direction, color=GRID, linewidth=.6, zorder=0)
    ax.set_axisbelow(True)
    return ax


def export(f, out, name):
    options = {"svg": {"metadata": {"Date": None}}, "pdf": {"metadata": {"CreationDate": None, "ModDate": None}},
               "png": {"dpi": 300}, "tiff": {"dpi": 600, "pil_kwargs": {"compression": "tiff_lzw"}}}
    for ext, kw in options.items():
        f.savefig(out / f"{name}.{ext}", **kw)
    plt.close(f)


def dots(ax, groups, workshops, label, unit):
    for i, w in enumerate(workshops):
        xs = groups[w]
        ax.scatter(xs, [i]*len(xs), color=COLORS[w[0]], alpha=.68, s=18, linewidths=0)
        if len(xs) > 1:
            from statistics import median
            ax.scatter(median(xs), i, marker="|", s=120, color=INK)
    ax.set(yticks=range(len(workshops)), yticklabels=workshops, xlabel=unit)
    ax.invert_yaxis()
    ax.set_title(label, loc="left", fontsize=9, fontweight="bold")


def plate(cards, title, subtitle, note, columns=2):
    """Small multiples of analyst-curated logic, with primary evidence links."""
    nrows = (len(cards) + columns - 1) // columns
    f = sheet(title, subtitle, note, 2.2 + .88*nrows)
    for i, (heading, interpretation, refs) in enumerate(cards):
        row, col = divmod(i, columns)
        w, h = .88/columns, .73/nrows
        ax = f.add_axes([.06 + col*w, .81-(row+1)*h, w-.023, h-.012])
        ax.set_facecolor("#f0f5f7")
        ax.set(xticks=[], yticks=[])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.text(.045, .88, heading, transform=ax.transAxes, va="top", weight="bold", color=INK)
        ax.text(.045, .65, textwrap.fill(interpretation, 42 if columns == 2 else 76), transform=ax.transAxes, va="top", fontsize=8)
        ax.text(.045, .08, textwrap.fill(refs, 56 if columns == 2 else 103), transform=ax.transAxes, va="bottom", fontsize=6.6, color=GRAY)
    return f


def render(data, case_data, out):
    cases = case_data["cases"]
    curated = case_data["comparisons"]
    ws = [r["workshop"] for r in data["workshops"]]
    case = {c["workshop"]: c for c in cases}
    require(set(case) == set(ws), "Curated workshop roster does not match the analysis")
    marked = "Exploratory case selection; not a thematic frequency, validated code or model comparison."
    def refs(c):
        return " · ".join(r["evidence_id"] for r in c["spans"])
    def cards(names):
        return [(f"{w}  |  {case[w]['lens']}", case[w]["candidate_interpretation"], refs(case[w])) for w in names]

    f = sheet("Coverage of the retained public corpus", "Retained workshop as the unit of description · three workshops per condition",
              "Reporting and non-reporting workshops were checked separately. No report in A or C is a design feature, not missing data.")
    ax = xy(f, [.13,.19,.75,.56], "A   Verified public contributions")
    for i, c in enumerate("ABCD"):
        rows = [r for r in data["workshops"] if r["condition"] == c]
        count = sum(r["contributions"] for r in rows)
        ax.barh(i, count, color=COLORS[c], height=.55)
        rcount = sum(r["report_status"] == "ORIGINAL_FINAL" for r in rows)
        ax.text(count+1, i, f"{count}/54 turns · {rcount}/3 reports" if c in "BD" else f"{count}/54 turns · reports N/A", va="center", size=8)
    ax.set(xlim=(0,78), yticks=range(4), yticklabels=list("ABCD"), xlabel="Public contributions per condition")
    ax.invert_yaxis()
    export(f, out, "P1-V4-COVERAGE")

    f = sheet("Size and timing of public contributions", "Raw public records · 18 contributions and 17 within-workshop adjacent intervals per workshop",
              "Each line is a workshop. Black ticks mark within-workshop medians. Inter-record intervals are not provider latency.", 5.1)
    for pos, title, field, unit in [([.10,.16,.38,.64],"A   Contribution length","words","Lexical words"),
                                     ([.59,.16,.35,.64],"B   Adjacent public timestamps","public_gap_s","Seconds between records")]:
        ax = f.add_axes(pos)
        groups = {w: [r[field] for r in data["turns"] if r["workshop"] == w and r[field] is not None] for w in ws}
        dots(ax, groups, ws, title, unit)
        ax.grid(axis="x", color=GRID, linewidth=.6)
        ax.set_axisbelow(True)
    export(f, out, "P1-F06")

    f = sheet("Final-report length relative to public discussion", "Only the six original report-producing workshops · textual size, not information retention",
              "The denominator is the complete public transcript, excluding notices and prompts. A/C are structurally ineligible.")
    ax = xy(f, [.13,.19,.72,.58], "A   Original final report / public transcript", "x")
    for i, row in enumerate(data["reports"]):
        val = row["report_transcript_word_ratio"]
        ax.scatter(val, i, color=COLORS[row["workshop"][0]], s=35)
        ax.text(val+.002, i, f"{row['words']:,}/{row['transcript_words']:,}", va="center", size=8)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set(xlim=(.065,.172), yticks=range(6), yticklabels=[r["workshop"] for r in data["reports"]],
           xlabel="Report words as a share of transcript words")
    ax.invert_yaxis()
    export(f, out, "P1-V4-REPORT-SIZE")

    for name, title, subtitle, columns in [
        ("P2-F01", "Twelve workshop profiles", "One selected interpretive question per workshop; linked to verbatim primary source spans.", 2),
        ("P2-F02", "Proposal, qualification and restatement", "Selected sequences diagrammed at workshop level; later turns are not assumed to be direct replies.", 2),
        ("P2-F03", "Discussion compared with final report", "Original final reports only; neither drafts nor reviewer judgments are in the handoff.", 1),
        ("P2-F04", "Comparative contributions across workshops", "Within-workshop slots are not portable model identifiers.", 2),
        ("P2-F05", "Candidate lenses for independent reading", "Primary-source anchors for discussion, not an estimate of construct prevalence.", 2),
        ("P3-F03", "From observable exchange to review task", "Candidate relationships, not observed semantic edges, scores or causal influence.", 2),
    ]:
        if name == "P2-F01":
            entries = cards(ws)
        elif name in ("P2-F04", "P2-F05"):
            entries = cards(curated[name])
        else:
            entries = [(f"{w}  |  {heading}", summary, refs(case[w])) for w, heading, summary in curated[name]]
        export(plate(entries, title, subtitle, marked, columns), out, name)

    f = sheet("Participation and distribution of public text", "Equal observed turns do not imply equal contributions to the argument.",
              "Each participant slot has six recorded turns per workshop. Text share measures length only, not influence or authority.", 5.0)
    ax = xy(f,[.12,.17,.69,.61],"A   Within-workshop word shares","x")
    for i,w in enumerate(ws):
        left = 0
        for j,r in enumerate(z for z in data["slots"] if z["workshop"] == w):
            val = r["word_share"]
            ax.barh(i,val,left=left,color=SLOT_COLORS[j],height=.63,label=r["slot"] if i==0 else None)
            left += val
    ax.axvline(1/3,color=GRID,lw=.8,linestyle="--")
    ax.axvline(2/3,color=GRID,lw=.8,linestyle="--")
    ax.set(yticks=range(12),yticklabels=ws,xlim=(0,1),xlabel="Share of workshop public words",xticks=[0,.25,.5,.75,1])
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.invert_yaxis()
    ax.legend(loc="upper left",bbox_to_anchor=(1.01,1),frameon=False)
    export(f,out,"P3-F01")

    cues = data["lexical_cues"]
    tally = Counter((r["workshop"], r["marker"]) for r in cues)
    keys = ("agreement_wording","qualification_wording","objection_wording","withdrawal_wording","participant_reference")
    f = sheet("Observable wording cues for targeted review", "Counts of literal pattern occurrences; target, scope and stance are not adjudicated.",
              "Zero means no match under these patterns, not absence of disagreement or withdrawal. Repeated phrases can occur in one turn.", 5)
    ax = f.add_axes([.16,.20,.73,.57])
    matrix = [[tally[(w,k)] for k in keys] for w in ws]
    image = ax.pcolormesh(matrix, cmap="Blues", vmin=0, rasterized=False, shading="flat")
    ax.set_aspect("auto")
    ax.invert_yaxis()
    ax.set(xticks=[i+.5 for i in range(5)],xticklabels=["Agreement","Qualification","Objection","Withdrawal","Participant\nreference"],
           yticks=[i+.5 for i in range(12)],yticklabels=ws)
    for i,row in enumerate(matrix):
        for j,val in enumerate(row):
            ax.text(j+.5,i+.5,str(val),ha="center",va="center",fontsize=8,color="white" if val > .6*image.norm.vmax else INK)
    export(f,out,"P3-F02")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis", type=Path)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--restricted-output", type=Path, required=True)
    args = parser.parse_args()
    out = args.restricted_output.resolve()
    require(not any((p / ".git").exists() for p in [out, *out.parents] if p.parent != p), "Use outside the project checkout")
    out.mkdir(parents=True, exist_ok=True)
    render(read_json(args.analysis), read_json(args.cases), out)
