"""Validate all trials and reproduce the paper's descriptive and paired statistics."""
import argparse, csv, json, math, random, statistics
from collections import Counter, defaultdict
from pathlib import Path
from charts import GAPS, LABELS, scenes, conditions
from shift import test_charts, MODES

KEYS = ["SN","ST","SF","SM","LN","LT","LF","LM","SL","SZ"]
PAIRS = [("SN","SF"),("LN","LF"),("SF","LF"),("SF","SM"),
         ("SF","SZ"),("SM","SZ"),("SL","SZ"),("LM","SZ")]
def code(t):
    suffix={"linear":"L","focus":"Z","mask":"M"}
    return t["size"]+suffix.get(t["method"],t["title"][0].upper())

def pctile(vals,p):
    v=sorted(vals)
    k=(len(vals)-1)*p
    a=math.floor(k)
    return round(v[a]+(v[math.ceil(k)]-v[a])*(k-a),3)

def read(folder,filename):
    return [json.loads(row) for row in (folder/(filename+".jsonl")).read_text(encoding="utf-8").splitlines()]

def write_table(folder,filename,rows):
    with (folder/(filename+".csv")).open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def paired(a,b):
    """Exact two-sided conditional binomial test. Units are distinct charts."""
    assert set(a)==set(b)
    gains=sum(not a[i]["correct"] and b[i]["correct"] for i in a)
    losses=sum(a[i]["correct"] and not b[i]["correct"] for i in a)
    discord=gains+losses
    p=min(1.,2*sum(math.comb(discord,i) for i in range(min(gains,losses)+1))/2**discord)
    return dict(gains=gains,losses=losses,change_pp=round(100*(gains-losses)/len(a),3),p_exact=p)

def main(folder):
    data=read(folder,"trials")
    shift=read(folder,"shift")
    templates=read(folder,"template")
    ocr=read(folder,"read_title")
    pilot=read(folder,"pilot")
    expected={s["id"]:s for s in scenes()}
    bykey=defaultdict(dict)
    assert len(data)==len(expected)*len(KEYS)==1920
    assert [d["order"] for d in data]==list(range(1,1921))
    jobs=[(i,*c) for i in expected for c in conditions()]
    random.Random(271828).shuffle(jobs)
    for r,job in zip(data,jobs):
        assert (r["id"],r["size"],r["title"],r["method"])==job
        s=expected[r["id"]]
        assert all(s[k]==r[k] for k in s)
        sorted_y=sorted(zip(r["values"],r["labels"]),reverse=True)
        assert sorted_y[0][1]==r["answer"] and sorted_y[1][1]==r["runner"]
        assert round(5*(sorted_y[0][0]-sorted_y[1][0]))==r["gap"]
        assert r["valid"]==(r["output"] in list(LABELS))
        assert r["correct"]==(r["output"]==r["answer"])
        assert r["pipeline_ms"]>=r["http_ms"]>0
        bykey[code(r)][r["id"]]=r
    assert len(set(r["png_sha256"] for r in data))==len(data)
    assert set(bykey)==set(KEYS) and all(set(d)==set(expected) for d in bykey.values())
    for g in GAPS:
        group=[s for s in expected.values() if s["gap"]==g]
        assert set(Counter(s["answer"] for s in group).values())=={8}
        assert set(Counter(s["labels"].index(s["answer"]) for s in group).values())=={8}
    summary=[]
    for k in KEYS:
        rows=list(bykey[k].values())
        row=dict(key=k,n=len(rows),correct=sum(d["correct"] for d in rows),
                 runner=sum(d["output"]==d["runner"] for d in rows))
        row["acc_pct"]=round(100*row["correct"]/row["n"],3)
        for gap in GAPS:
            row[f"g{gap}"]=sum(d["correct"] for d in rows if d["gap"]==gap)
        for metric in ("prep_ms","http_ms","pipeline_ms","prompt_tokens","output_tokens"):
            row[metric]=pctile([d[metric] for d in rows],.5)
        row["p95_ms"]=pctile([d["pipeline_ms"] for d in rows],.95)
        summary.append(row)
    write_table(folder,"summary",summary)
    # Timing fields reported by llama.cpp. The period boundaries use global request order.
    profile=[]
    for k in ("SF","LF","SZ"):
        subset=list(bykey[k].values())
        periods=[[r for r in subset if (r["order"]-1)//480==p] for p in range(4)]
        profile.append(dict(key=k,
            prompt_ms=pctile([r["timings"]["prompt_ms"] for r in subset],.5),
            predicted_ms=pctile([r["timings"]["predicted_ms"] for r in subset],.5),
            **{f"http_block{n}_ms":pctile([r["http_ms"] for r in group],.5)
               for n,group in enumerate(periods,1)}))
    write_table(folder,"profile",profile)
    extra=[]
    shift_scenes={s["id"]:s for s in test_charts()}
    assert len(shift)==240 and len({d["png_sha256"] for d in shift})==240
    for size,title,method in MODES:
        rows=[r for r in shift if (r["size"],r["title"],r["method"])==(size,title,method)]
        assert len(rows)==48 and {r["id"] for r in rows}==set(shift_scenes)
        for r in rows:
            assert all(r[k]==v for k,v in shift_scenes[r["id"]].items())
            assert r["correct"]==(r["output"]==r["answer"])
        extra.append(dict(key=code(rows[0]),n=len(rows),correct=sum(r["correct"] for r in rows),
                          g1=sum(r["correct"] for r in rows if r["gap"]==1),
                          g3=sum(r["correct"] for r in rows if r["gap"]==3),
                          median_ms=pctile([r["pipeline_ms"] for r in rows],.5)))
    write_table(folder,"shift_summary",extra)
    stats=[dict(before=a,after=b,**paired(bykey[a],bykey[b])) for a,b in PAIRS]
    prior=0.
    for j,r in enumerate(sorted(stats,key=lambda d:d["p_exact"])):
        prior=max(prior,min(1.,(len(stats)-j)*r["p_exact"]))
        r["p_holm"]=prior
    write_table(folder,"paired",stats)
    per=[]
    for i,s in expected.items():
        per.append(dict(**s,**{k:bykey[k][i]["output"] for k in KEYS}))
    write_table(folder,"predictions",per)
    assert len(pilot)==40 and len(templates)==len(expected)
    assert {d["id"] for d in templates}==set(expected)
    assert len(ocr)==96 and {(s["id"],s["size"]) for s in ocr}=={
        (i,k) for i in expected if int(i[-3:])<12 for k in "SL"}
    for d in ocr:
        assert d["png_sha256"]==bykey[d["size"]+"F"][d["id"]]["png_sha256"]
        assert d["title_correct"]==(d["output"]==expected[d["id"]]["runner"])
    for d in templates:
        assert d["correct"]==(d["output"]==expected[d["id"]]["answer"])
    audit=dict(invalid=sum(not r["valid"] for r in data),
               inputs={size:sorted(set(d["prompt_tokens"] for d in data if d["size"]==size)) for size in "SL"},
               generated=sorted(set(r["output_tokens"] for r in data)),
               cached=sorted(set(r["timings"].get("cache_n") for r in data)),
               pilot_correct=sum(d["correct"] for d in pilot),
               template_correct=sum(d["correct"] for d in templates),
               template_median_ms=pctile([d["ms"] for d in templates],.5),
               first=data[0]["utc"],last=data[-1]["utc"])
    for size in "SL":
        rows=[d for d in ocr if d["size"]==size]
        audit[size]=dict(title_correct=sum(d["title_correct"] for d in rows),
            winner_given_main_task=sum(bykey[size+"F"][d["id"]]["correct"] for d in rows),
            both=sum(d["title_correct"] and bykey[size+"F"][d["id"]]["correct"] for d in rows),
            unique_predictions_across_titles=sum(len({d[size+t] for t in "NTF"})==1 for d in per),
            neutral_correct_to_runner=sum(d[size+"N"]==d["answer"] and d[size+"F"]==d["runner"] for d in per))
    (folder/"audit.json").write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(audit,indent=2))
    print((folder/"summary.csv").read_text(),(folder/"paired.csv").read_text())

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--folder",type=Path,default=Path("results"))
    main(parser.parse_args().folder)
