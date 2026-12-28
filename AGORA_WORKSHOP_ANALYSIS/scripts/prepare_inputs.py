"""Recreate safe figure inputs from the specified local evidence; writes only aggregates."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json
from phase0 import recompute

ROOT=Path(__file__).resolve().parents[1]

def schedule():
    """Illustrative schedule under balanced cyclic roles, not an executed roster."""
    rows=[]
    for cell in "ABCD":
        report=cell in "BD"
        models=["Gemma"]*3 if cell in "AB" else ["Gemma","Gemini","Qwen"]
        for rep in (1,2,3):
            def add(slot,stage,round_=None,role=None):
                rows.append(dict(workshop=f"{cell}{rep}", condition=cell, slot=f"P{slot+1}", model=models[slot],
                                 stage=stage, round=round_, report_role=role, evidence_class="DESIGN_DERIVED"))
            for s in range(3):add(s,"T0")
            for rd in range(1,7):
                for s in range(3):add(s,"Public",rd)
            for s in range(3):add(s,"T6")
            if report:
                s=rep-1
                for slot,role in [(s,"Draft"),((s+1)%3,"Review 1"),((s+2)%3,"Review 2"),(s,"Revision")]:
                    add(slot,"Report",role=role)
                for s in range(3):add(s,"TR")
    return rows

def phase0_report(doc):
    from docx import Document
    import re
    document=Document(doc)
    rows=[]
    for table in document.tables:
        for row in table.rows:
            cells=[c.text for c in row.cells]
            if len(cells)!=6 or cells[0] not in ["agora_phase0_smoke","agora_phase0_v1","agora_phase0_v1_faultdemo"]:
                continue
            pub,priv,fail,duration=re.search(r"(\d+) public / (\d+) private; (\d+) failed; ([\d.]+) s",cells[4]).groups()
            rows.append(dict(configuration=cells[0], run_alias=cells[1], public=int(pub), private=int(priv),
                             failed=int(fail), seconds=float(duration), evidence_class="REPORTED_AGGREGATE"))
    assert len(rows)==6 and len({r["run_alias"] for r in rows})==6
    ps="\n".join(p.text for p in document.paragraphs)
    checks=["437 context references across 31 invocations", "138 delivery records, 339 structured events",
            "recorded six infrastructure failures", "five retries were scheduled", "three opportunities later succeeded"]
    if not all(x in ps for x in checks):raise ValueError("Historical report not recognized")
    return dict(six_runs=rows, named_baseline=dict(alias="9164f088",context_refs=437,unauthorized=0,invocations=31,events=339,deliveries=138,artifacts=32),
                named_fault=dict(alias="c01e6309",infra_failures=6,retries=5,recovered=3,exhausted=1),
                caveat="Run-level summary from closure report Table 6 and sections 2, 8-9; reported, not re-derived.", evidence_class="REPORTED_AGGREGATE")

def robustness(prior):
    """Use the prior execution artifacts without importing traces or prompts."""
    old=Path(prior)
    def read(file):return json.loads((old/file).read_text(encoding="utf-8-sig"))
    a=read("02_PAPER_01_TECHNICAL_EVIDENCE/SYNTHETIC_ENGINEERING_ONLY/results.json")
    boundary=read("02_PAPER_01_TECHNICAL_EVIDENCE/t0_boundary_comparison.json")["rows"]
    stats={}
    for version in ["master","integrated_wp06"]:
        v=read(f"08_REPRODUCIBILITY/{version}_vitest.json")
        rows=[r for r in boundary if r["version"]==version and r["mode"]!="valid"]
        stats[version]=dict(passed=v["numPassedTests"],total=v["numTotalTests"], invalid_count=len(rows),
                            blocked_before_public=sum(r["public_calls"]==0 for r in rows),
                            no_public_or_disclosure=sum(r["public_calls"]==0 and r["disclosures"]==0 for r in rows),
                            invalid_never_committed=sum(not r["baseline_artifacts"] for r in rows),
                            null_fabricated=sum("[success]" in r["baseline_artifacts"] for r in rows))
    import re
    linux=(old/"08_REPRODUCIBILITY/linux_python_deployment.stderr.txt").read_text(encoding="utf-8")
    assert re.search(r"Ran 11 tests",linux) and linux.rstrip().endswith("OK")
    return dict(cross_version=stats, engineering={k:a[k] for k in ["workshops","context_checks","tamper_rejections","cli_preview_parity_checks","calls"]},
                linux_python=dict(passed=11,total=11), integrated_source=a["source_commit"],
                master_source="7b6a4dc73dc2cf386a72c933aff09ae1794ca417",evidence_class="SYNTHETIC_VALIDATION",
                provenance="Previous offline evidence package: full Vitest JSON, WSL unittest log, 12 synthetic engineering runs and paired synthetic t0 probes.")

def dump(path,value):
    p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--closure-doc",required=True)
    ap.add_argument("--mock-root",required=True,type=Path)
    ap.add_argument("--prior",required=True)
    args=ap.parse_args()
    dump("01_MVP_PHASE_0/data/reported_runs.json",phase0_report(args.closure_doc))
    dump("01_MVP_PHASE_0/results/local_mock_recomputation.json",[recompute(args.mock_root),recompute(args.mock_root/"fault_run")])
    dump("02_PHASE_1A/data/design_schedule.json",schedule())
    dump("02_PHASE_1A/results/offline_validation.json",robustness(args.prior))
