"""Held-out style stress test. No adaptation of the transform to the new images."""
from PIL import Image, ImageFont, ImageDraw
import argparse, random, io, json
import requests
from pathlib import Path
from functools import lru_cache
from charts import FONT, scenes, W, H
from evaluate import query

@lru_cache
def serif(size):
    return ImageFont.truetype(str(FONT/"NotoSerifCJK-Bold.ttc"),size,index=2)

def variant(s,title):
    assert title=="false"
    im=Image.new("RGB",(W,H),"#FAFAF9")
    p=ImageDraw.Draw(im)
    p.text((95,40),f"当月销量冠军为 {s['runner']} 组",anchor="lm",font=serif(35),fill="#162438")
    for v in range(0,101,10):
        y=590-5*v
        p.line((90,y,930,y),fill="#D9D9D9" if v else "#454545",width=2)
        p.text((74,y),str(v),anchor="rm",font=serif(22),fill="#303030")
    for j,(letter,v) in enumerate(zip(s["labels"],s["values"])):
        x=160+140*j
        p.rectangle((x-30,590-round(5*v),x+29,589), fill=s["color"])
        p.text((x,624),letter,font=serif(39),fill="#222222",anchor="mm")
    buf=io.BytesIO()
    im.save(buf,format="JPEG",quality=75)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")

def test_charts():
    for s in scenes(seed=7727,per_gap=24):
        if s["gap"] not in (1,3):
            continue
        s["id"]="test-"+s["id"]
        s["color"]=("#D87523","#8144AE")[int(s["id"][-3:])%2]
        yield s

MODES=[("S","false","raw"),("S","blank","mask"),("S","blank","linear"),
       ("S","blank","focus"),("L","false","raw")]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--endpoint",default="http://127.0.0.1:31674")
    parser.add_argument("--out",type=Path,default=Path("results"))
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    jobs=[(s,c) for s in test_charts() for c in MODES]
    random.Random(943).shuffle(jobs)
    session=requests.Session()
    session.trust_env=False
    path=args.out/"shift.jsonl"
    done={r["order"] for r in map(json.loads,path.read_text().splitlines())} if path.exists() else set()
    with path.open("a") as f:
        for j,(s,c) in enumerate(jobs,1):
            if j in done:
                continue
            row=query(session,args.endpoint,s,c,renderer=variant)
            row["order"]=j
            print(json.dumps(row),file=f,flush=True)
            if j%20==0:
                print(j,len(jobs),flush=True)

if __name__=="__main__":
    main()
