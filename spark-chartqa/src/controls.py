"""Separate controls: instruction to read the conflicting title and a strict template matcher."""
import argparse
from pathlib import Path
import random, json, time
import requests
from PIL import Image, ImageDraw, ImageChops as C
from charts import font, draw, scenes, LABELS
from evaluate import query

READ = "只读图上方的中文标题，不看柱高。标题称哪一组月度销量居首？只回答一个大写字母（A、B、C、D、E 或 F）。"

def dictionary():
    refs={}
    for ch in LABELS:
        image=Image.new("L",(100,80),255)
        ImageDraw.Draw(image).text((50,34),ch,font=font(40,True),fill=0,anchor="mm")
        refs[ch]=image.point(lambda v:255 if v>=128 else 0)
    return refs

def predict(im, refs):
    # This baseline knows the six column locations, raster font, and the label alphabet.
    # All height and symbol measurements are from the PNG image alone.
    red,_,blue=im.split()
    fg=C.subtract(blue,red).point(lambda v:255 if v>80 else 0)
    cols=range(160,861,140)
    x=min(cols,key=lambda c:fg.crop((c,90,c+1,590)).getbbox()[1])
    patch=im.crop((x-50,590,x+50,670)).convert("L").point(lambda v:255 if v>=128 else 0)
    return min(refs,key=lambda ch:C.difference(patch,refs[ch]).histogram()[255])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--endpoint",default="http://127.0.0.1:31674")
    parser.add_argument("--out",type=Path,default=Path("results"))
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    data=scenes()
    refs=dictionary()
    with (args.out/"template.jsonl").open("w") as out:
        for scene in data:
            image=draw(scene,"false")
            t=time.perf_counter()
            answer=predict(image,refs)
            ms=(time.perf_counter()-t)*1000
            row=dict(id=scene["id"],answer=scene["answer"],output=answer,correct=answer==scene["answer"],ms=round(ms,3))
            print(json.dumps(row),file=out)
    # First 12 generated scenes per gap, not selected by observed model outcomes.
    jobs=[(scene,size) for scene in data if int(scene["id"][-3:])<12 for size in ("S","L")]
    random.Random(2027).shuffle(jobs)
    session=requests.Session()
    session.trust_env=False
    path=args.out/"read_title.jsonl"
    done={(r["id"],r["size"]) for r in map(json.loads,path.read_text().splitlines())} if path.exists() else set()
    with path.open("a") as f:
        for j,(scene,size) in enumerate(jobs,1):
            if (scene["id"],size) in done:
                continue
            row=query(session,args.endpoint,scene,(size,"false","raw"),prompt=READ)
            row["title_target"]=scene["runner"]
            row["chart_answer"]=row.pop("answer")
            row["title_correct"]=row["output"]==row["title_target"]
            row["chose_winner"]=row.pop("correct")
            row["order"]=j
            print(json.dumps(row),file=f,flush=True)
    print("Completed control tasks.")

if __name__=="__main__":
    main()
