"""Re-render every model input, including the separate pilot, on the original font stack."""
from pathlib import Path
import argparse, hashlib, io, json
from charts import draw,prepare
from shift import variant

def verify(folder):
    for task in ("pilot","trials","read_title","shift"):
        source=folder/(task+".jsonl")
        n=0
        for row in map(json.loads,source.read_text().splitlines()):
            render=variant if task=="shift" else draw
            if task=="read_title":
                # The title probe scores the runner-up, preserving the original winner separately.
                row["answer"]=row["chart_answer"]
            im=render(row,"false" if row["title"]=="blank" else row["title"])
            png=prepare(im,row["method"],row["size"],task=="pilot")
            buff=io.BytesIO()
            png.save(buff,format="PNG",compress_level=1)
            assert hashlib.sha256(buff.getvalue()).hexdigest()==row["png_sha256"],(task,row["order"])
            n+=1
        print(f"{task}: {n} matched",flush=True)

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--folder",type=Path,default=Path("results"))
    verify(cli.parse_args().folder)
