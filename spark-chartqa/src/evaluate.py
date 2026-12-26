"""Serial, randomized, resumable local llama.cpp measurements."""
from pathlib import Path
import argparse, time, json, io, hashlib, base64, random, datetime
import requests
from charts import scenes, draw, prepare, conditions, LABELS, PROMPT

def query(http, endpoint, scene, condition, pilot=False, prompt=PROMPT, renderer=draw):
    size,title,method=condition
    source=renderer(scene,"false" if title=="blank" else title)
    begin=time.perf_counter()
    im=prepare(source,method,size,pilot)
    prep=time.perf_counter()-begin
    buf=io.BytesIO()
    im.save(buf,format="PNG",compress_level=1)
    payload=buf.getvalue()
    image64=base64.b64encode(payload).decode("ascii")
    data=dict(model="local",temperature=0,seed=1226,max_tokens=8,stream=False,
              chat_template_kwargs={"enable_thinking":False},cache_prompt=False,
              messages=[dict(role="user",content=[
                  dict(type="image_url",image_url=dict(url="data:image/png;base64,"+image64)),
                  dict(type="text",text=prompt)])])
    start=time.perf_counter()
    reply=http.post(endpoint+"/v1/chat/completions",json=data,timeout=90)
    seconds=time.perf_counter()-start
    if not reply.ok:
        raise RuntimeError(reply.text[:400])
    result=reply.json()
    text=(result["choices"][0]["message"]["content"] or "").strip()
    use=result["usage"]
    return dict(**scene,size=size,title=title,method=method,
                png_sha256=hashlib.sha256(payload).hexdigest(),output=text,
                valid=text in list(LABELS),correct=text==scene["answer"],
                prep_ms=round(prep*1000,3),http_ms=round(seconds*1000,3),
                pipeline_ms=round((time.perf_counter()-begin)*1000,3),
                prompt_tokens=use["prompt_tokens"],output_tokens=use["completion_tokens"],
                timings=result.get("timings",{}),utc=datetime.datetime.now(datetime.UTC).isoformat())

def key(row):
    return tuple(row[k] for k in ("id","size","title","method"))

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--endpoint",default="http://127.0.0.1:31674")
    cli.add_argument("--pilot",action="store_true")
    cli.add_argument("--out",type=Path,default=Path("results"))
    args=cli.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    dest=args.out/("pilot.jsonl" if args.pilot else "trials.jsonl")
    done=set()
    if dest.exists():
        done={key(json.loads(line)) for line in dest.read_text().splitlines()}
    pool=scenes(seed=616,per_gap=24,pilot=True) if args.pilot else scenes()
    if args.pilot:
        pool=pool[::24]
    jobs=[(s,c) for s in pool for c in conditions()]
    random.Random(271828).shuffle(jobs)
    session=requests.Session()
    session.trust_env=False
    warm=scenes(seed=11)
    for i,c in enumerate([("S","neutral","raw"),("L","false","raw")]*2):
        ans=query(session,args.endpoint,warm[i],c)
        print("warm",c,ans["output"],ans["prompt_tokens"],ans["http_ms"],flush=True)
    with dest.open("a",encoding="utf-8") as f:
        for i,(s,c) in enumerate(jobs,1):
            if (s["id"],*c) in done:
                continue
            row=query(session,args.endpoint,s,c,args.pilot)
            row["order"]=i
            print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            if args.pilot or i%20==0 or not row["valid"]:
                print(i,len(jobs),s["id"],*c,repr(row["output"]),row["answer"],row["http_ms"],flush=True)
if __name__=="__main__":
    main()
