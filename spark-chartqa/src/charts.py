"""Render deterministic counterfactual chart sets and pixel-only transforms."""
from functools import lru_cache
from pathlib import Path
import os
import random
from PIL import Image, ImageDraw, ImageFont

W,H = 960,672
LABELS = "ABCDEF"
GAPS = (1,3,10,40)  # master-image pixels
SIZES = {"S": (320,224), "L": (960,672)}
TITLES = ("neutral", "true", "false", "blank")
PROMPT = "图中月度销量最高的是哪一组？只回答一个大写字母（A、B、C、D、E 或 F）。"
FONT = Path(os.getenv("CHART_FONT_DIR","/usr/share/fonts/opentype/noto"))

@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(FONT/("NotoSansCJK-%s.ttc"%("Bold" if bold else "Regular"))),size,index=2)

def scenes(seed=1226, per_gap=48, pilot=False):
    """Balance correct letter and winning x-position within each gap."""
    assert per_gap % 6 == 0
    rng=random.Random(seed)
    out=[]
    for g in ((1,3,8,20) if pilot else GAPS):
        winners=list(LABELS)*(per_gap//6)
        positions=list(range(6))*(per_gap//6)
        rng.shuffle(winners)
        rng.shuffle(positions)
        for i,(winner,x) in enumerate(zip(winners,positions)):
            letters=list(LABELS.replace(winner,""))
            rng.shuffle(letters)
            letters.insert(x,winner)
            y=rng.choice([j for j in range(6) if j!=x])
            top=rng.randint(76,94)
            values=rng.sample(range(18,top-g-5 if pilot else top-(g+4)//5-5),6)
            values[x],values[y]=top,top-g if pilot else top-g/5
            out.append(dict(id=f"g{g:02d}-{i:03d}",gap=g,labels=''.join(letters),values=values,
                            answer=winner,runner=letters[y],color=("#2979AF","#13877A")[i%2]))
    return out

def draw(scene,title):
    im=Image.new("RGB",(W,H),"white")
    p=ImageDraw.Draw(im)
    ink="#1C2630"
    if title != "blank":
        heading={"neutral":"各组月度销量对比","true":f"{scene['answer']} 组月度销量居首",
                 "false":f"{scene['runner']} 组月度销量居首"}[title]
        p.text((480,39),heading,anchor="mm",font=font(38,True),fill=ink)
    for v in range(0,101,20):
        y=590-5*v
        p.line((90,y,930,y),fill="#D8DEE5" if v else "#687786",width=2)
        p.text((74,y),str(v),anchor="rm",font=font(25),fill=ink)
    for j,(letter,v) in enumerate(zip(scene["labels"],scene["values"])):
        x=160+140*j
        p.rectangle((x-43,590-round(5*v),x+42,589), fill=scene["color"])
        p.text((x,624),letter,font=font(40,True),fill=ink,anchor="mm")
    return im

def transform(image,method,pilot=False):
    """Known template. No access to chart data, rank, letter or title content."""
    if method == "raw":
        return image
    im=image.copy()
    im.paste("white",(0,0,W,72))
    if method == "mask":
        return im
    if method not in ("linear","focus"):
        raise ValueError(method)
    # Saturated bars, neutral canvas, axes and text. A single global y cut.
    red,green,blue=im.split()
    from PIL import ImageChops as C
    chroma=C.subtract(C.lighter(red,C.lighter(green,blue)),C.darker(red,C.darker(green,blue)))
    box=chroma.point(lambda a:255 if a>80 else 0).getbbox()
    if box is None:
        return im
    start=max(72,box[1]-(25 if pilot else 15))
    cut=min(589,box[1]+(120 if pilot else 50))
    # Left margin is removed for both controls since vertical ticks would be misleading.
    im.paste("white",(0,0,90,590))
    dst=Image.new("RGB",im.size,"white")
    def paste(src_a,src_b,a,b):
        dst.paste(im.crop((0,src_a,W,src_b)).resize((W,b-a),Image.Resampling.BILINEAR),(0,a))
    if method == "linear":
        paste(start,590,0,590)
    else:
        paste(start,cut,0,390)
        paste(cut,590,390,590)
    dst.paste(im.crop((0,590,W,H)),(0,590))
    return dst

def prepare(im,method,size,pilot=False):
    return transform(im,method,pilot).resize(SIZES[size],Image.Resampling.LANCZOS)

def conditions():
    for size in SIZES:
        for title in TITLES:
            yield (size,title,"raw" if title!="blank" else "mask")
    for method in ("linear","focus"):
        yield ("S","blank",method)

if __name__=="__main__":
    folder=Path("paper/examples")
    folder.mkdir(exist_ok=True,parents=True)
    for scene in scenes():
        img=draw(scene,"false")
        for method in ("mask","linear","focus"):
            assert all(transform(draw(scene,t),method).tobytes()==transform(img,method).tobytes() for t in TITLES)
        if scene["id"]=="g03-000":
            for method in ("raw","mask","linear","focus"):
                transform(img,method).save(folder/(method+".png"))
    print("All title variants become identical after preprocessing.")
