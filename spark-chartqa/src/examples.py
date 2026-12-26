"""Render the two cases and the changed-style sample shown in the paper."""
from pathlib import Path
from charts import draw, transform, scenes
from shift import test_charts,variant

def export(folder=Path("paper/examples")):
    folder.mkdir(exist_ok=True,parents=True)
    charts={s["id"]:s for s in scenes()}
    for method in ("raw","mask","linear","focus"):
        im=transform(draw(charts["g03-000"],"false"),method)
        im.save(folder/(method+".png"))
    failed=charts["g01-038"]
    print(failed)
    transform(draw(failed,"false"),"focus").save(folder/"failed.png")
    variant(next(test_charts()),"false").save(folder/"heldout.png")

if __name__=="__main__":
    export()
