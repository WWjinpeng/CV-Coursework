"""New, paired DGX experiments. No original chart ID or answer is used for localization."""
import argparse
import json
import random
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw
import requests
from charts import PROMPT, draw, scenes, transform
from controls import READ
from evaluate import query

CODES = ("N", "T", "F", "D", "RF", "RD", "Z", "K", "H", "R")
MIN_COUNT = 32


def pool():
    for s in scenes(seed=2712, per_gap=48):
        if s["gap"] not in (1, 3):
            continue
        s["id"] = "probe-" + s["id"]
        rank = sorted(range(6), key=lambda j: -s["values"][j])
        s["third"] = s["labels"][rank[2]]
        yield s


def jobs():
    pairs = [(s, code) for s in pool() for code in CODES]
    random.Random(27122026).shuffle(pairs)
    return pairs


def locate(rgb, minimum):
    r, g, b = rgb.split()
    hi = ImageChops.lighter(r, ImageChops.lighter(g, b))
    lo = ImageChops.darker(r, ImageChops.darker(g, b))
    mask = ImageChops.subtract(hi, lo).point(lambda v: 255 if v > 80 else 0)
    box = mask.getbbox()
    if box is None:
        return None
    for y in range(box[1], box[3]):
        if mask.crop((0, y, mask.width, y+1)).histogram()[255] >= minimum:
            return y
    return None


def focus_at(img, top):
    if top is None:
        return img.copy()
    data = img.copy()
    data.paste("white", (0, 0, 90, 590))
    start, end = max(72, top-15), min(589, top+50)
    out = data.copy()
    for y0, y1, v0, v1 in ((start, end, 0, 390), (end, 590, 390, 590)):
        patch = data.crop((0, y0, 960, y1))
        out.paste(patch.resize((960, v1-v0), Image.Resampling.BILINEAR), (0, v0))
    return out


def with_key(img, color, width=16):
    # A small swatch above the top grid line. Never covers a label or a bar.
    out = img.copy()
    ImageDraw.Draw(out).rectangle((862, 74, 862+width-1, 89), fill=color)
    return out


def view(s, code):
    if code in ("N", "T", "F", "D", "RF", "RD"):
        mode = {"N": "neutral", "T": "true"}.get(code, "false")
        title_letter = s["third"] if code.endswith("D") else {
            "N": None, "T": s["answer"], "F": s["runner"]}[code[-1]]
        return draw({**s, "runner": title_letter}, mode), title_letter, None
    assert code in ("Z", "K", "H", "R")
    clean = transform(draw(s, "false"), "mask")
    visible = clean if code == "Z" else with_key(clean, s["color"])
    top = locate(visible, MIN_COUNT if code == "R" else 1)
    # H preserves the erroneous crop but removes the swatch before resampling.
    base = clean if code == "H" else visible
    return focus_at(base, top), None, top


def ask(http, endpoint, s, code):
    image, stated, top = view(s, code)
    reading = code in ("RF", "RD")
    row = query(http, endpoint, s, ("S", "blank", "raw"),
                prompt=READ if reading else PROMPT, renderer=lambda *_: image)
    # query() handles only the final resize and model request here.
    # Discard its partial timings to avoid mixing them with full-pipeline latency.
    for item in ("timings", "http_ms", "prep_ms", "pipeline_ms", "method", "title"):
        del row[item]
    expected = stated if reading else s["answer"]
    row.update(condition=code, task="title" if reading else "rank",
               stated=stated, target=expected, anchor=top,
               correct=row["output"] == expected)
    return row


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--endpoint", default="http://127.0.0.1:31674")
    cli.add_argument("--out", type=Path, default=Path("rerun-probes"))
    opt = cli.parse_args()
    opt.out.mkdir(parents=True, exist_ok=True)
    dst = opt.out/"probes.jsonl"
    plan = jobs()
    n = 0
    if dst.exists():
        for n, line in enumerate(dst.read_text(encoding="utf8").splitlines(), 1):
            r = json.loads(line)
            assert (r["order"], r["id"], r["condition"]) == (n, plan[n-1][0]["id"], plan[n-1][1])
    if n == len(plan):
        return
    http = requests.Session()
    http.trust_env = False
    for s in scenes(seed=19)[:4]:
        ask(http, opt.endpoint, s, "N")
    with dst.open("a", encoding="utf8") as f:
        for i, (s, code) in enumerate(plan[n:], n+1):
            row = ask(http, opt.endpoint, s, code)
            row["order"] = i
            print(json.dumps(row, ensure_ascii=False), file=f, flush=True)
            if i == 1 or i % 40 == 0:
                print(i, len(plan), row["utc"], flush=True)


if __name__ == "__main__":
    main()
