"""Offline paired analyses of probes.jsonl; --images also redraws and checks each PNG."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import io
import json
from analysis import paired, write_table
from probes import pool, jobs, CODES, view, with_key, locate, MIN_COUNT
from charts import LABELS, draw, prepare, transform

# Family of two-sided tests for the supplemental experiment only.
PAIRS = [("N", "F"), ("F", "D"), ("RF", "RD"), ("Z", "K"), ("K", "H"), ("H", "R")]
WIDTHS = (8, 16, 24, 31, 32, 48, 80)


def verify_images(folder, charts, by_id):
    matches = Counter()
    samples = folder / "probe_examples"
    samples.mkdir(exist_ok=True)
    for s in charts:
        sid = s["id"]
        clean = transform(draw(s, "false"), "mask")
        top = 590 - 5 * max(s["values"])
        for w in WIDTHS:
            marked = with_key(clean, s["color"], w)
            assert locate(marked, 1) == 74
            y = locate(marked, MIN_COUNT)
            matches[w] += (y == top)
        for code in CODES:
            img, stated, t = view(s, code)
            row = by_id[sid][code]
            assert t == row["anchor"] and stated == row["stated"]
            if code in ("Z", "K"):
                base = clean if code == "Z" else with_key(clean, s["color"])
                assert img.tobytes() == transform(base, "focus").tobytes()
            buf = io.BytesIO()
            prepare(img, "raw", "S").save(buf, format="PNG", compress_level=1)
            assert hashlib.sha256(buf.getvalue()).hexdigest() == row["png_sha256"], (sid, code)
            if s == charts[0] and code in ("F", "D", "Z", "K", "H", "R"):
                img.save(samples / (code + ".png"))
        if s == charts[0]:
            with_key(clean, s["color"]).save(samples / "marked.png")
    write_table(folder, "probe_width", [
        dict(width=w, tested=len(charts), one_pixel=0, count_32=matches[w]) for w in WIDTHS])
    print("PNG checks:", len(charts)*len(CODES), "width checks:", dict(matches))


def analyze(folder, images=False):
    charts = list(pool())
    rows = [json.loads(s) for s in (folder/"probes.jsonl").read_text(encoding="utf-8").splitlines()]
    plan = jobs()
    assert len(rows) == len(plan) == 960 and len(charts) == 96
    tracks = {s["id"]: {} for s in charts}
    for pos, (row, (s, code)) in enumerate(zip(rows, plan), 1):
        assert row["condition"] == code and row["order"] == pos
        assert all(row[k] == v for k, v in s.items())
        assert row["size"] == "S" and row["valid"] and row["output"] in LABELS
        stated = dict(T=s["answer"], F=s["runner"], D=s["third"], RF=s["runner"], RD=s["third"]).get(code)
        target = stated if code in ("RF", "RD") else s["answer"]
        assert row["stated"] == stated and row["target"] == target
        assert row["correct"] == (row["output"] == target)
        if code in ("K", "H"):
            assert row["anchor"] == 74
        if code in ("Z", "R"):
            assert row["anchor"] == 590 - 5 * max(s["values"])
        tracks[s["id"]][code] = row
    per = []
    for s in charts:
        r = tracks[s["id"]]
        assert set(r) == set(CODES)
        for a, b in (("RF", "F"), ("RD", "D"), ("Z", "R")):
            assert r[a]["png_sha256"] == r[b]["png_sha256"]
        per.append(dict(**s, **{k: r[k]["output"] for k in CODES}))
    write_table(folder, "probe_predictions", per)
    groups = {k: {sid: r[k] for sid, r in tracks.items()} for k in CODES}
    summary = []
    for k in CODES:
        block = list(groups[k].values())
        ranks = [sum(x["output"] == x[r] for x in block) for r in ("answer", "runner", "third")]
        summary.append(dict(code=k, task=block[0]["task"], n=len(block),
                            correct=sum(x["correct"] for x in block),
                            g1=sum(x["correct"] for x in block if x["gap"] == 1),
                            g3=sum(x["correct"] for x in block if x["gap"] == 3),
                            first=ranks[0], second=ranks[1], third=ranks[2], other=len(block)-sum(ranks)))
    write_table(folder, "probe_summary", summary)
    stats = [dict(before=a, after=b, **paired(groups[a], groups[b])) for a, b in PAIRS]
    prior = 0.
    for j, r in enumerate(sorted(stats, key=lambda x: x["p_exact"])):
        prior = max(prior, min(1., (len(stats)-j)*r["p_exact"]))
        r["p_holm"] = prior
    write_table(folder, "probe_paired", stats)
    review = [r for r in per if r["RF"] == r["runner"] and r["RD"] == r["third"]]
    audit = dict(n=len(rows), charts=len(per), png_pairs_verified=3*len(per),
                 min_third_gap_px=min(round(5*(max(s["values"])-s["values"][s["labels"].index(s["third"])])) for s in charts),
                 F_D_same=sum(r["F"] == r["D"] for r in per),
                 F_D_follow_both=sum(r["F"] == r["runner"] and r["D"] == r["third"] for r in per),
                 both_read=len(review), both_read_and_rank=sum(r["F"] == r["D"] == r["answer"] for r in review),
                 K_H_same=sum(r["K"] == r["H"] for r in per),
                 Z_R_same=sum(r["Z"] == r["R"] for r in per),
                 compressed_both=sum(x["Z"]["anchor"] >= 124 for x in tracks.values()),
                 tokens={k: sorted(set(r["prompt_tokens"] for r in groups[k].values())) for k in CODES},
                 start=rows[0]["utc"], end=rows[-1]["utc"])
    (folder/"probe_audit.json").write_text(json.dumps(audit, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))
    if images:
        verify_images(folder, charts, tracks)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--folder", type=Path, default=Path("rerun-probes"))
    cli.add_argument("--images", action="store_true", help="Requires original font and renderer versions")
    opts = cli.parse_args()
    analyze(opts.folder, opts.images)
