from pathlib import Path
import os, csv, json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from statistics import median
root=Path(__file__).resolve().parents[1]
fonts=Path(os.getenv("FIGURE_FONT_DIR","C:/Windows/Fonts"))
out=root/"rerun-figures"
out.mkdir(exist_ok=True)
ex=root/"paper/examples"
pdfmetrics.registerFont(TTFont('A',str(fonts/'arial.ttf')))
pdfmetrics.registerFont(TTFont('B',str(fonts/'arialbd.ttf')))
def table(f):
 return {r["key"]:r for r in csv.DictReader((root/"results"/(f+".csv")).open())}
rows=table("summary")
data=list(csv.DictReader((root/"results/predictions.csv").open()))
profile=table("profile")
style=table("shift_summary")
dark="#142F43"; gray="#485E70";teal="#007F78";blue="#2C679D";rust="#AE481B";purple="#75519B";light="#DDE5EB"
def text(x,y,t,s=8,col=dark,bold=False,anchor='l'):
 c.setFillColor(HexColor(col))
 c.setFont('B' if bold else 'A',s)
 {'l':c.drawString,'r':c.drawRightString,'m':c.drawCentredString}[anchor](x,y,str(t))
def line(x,y,u,v,col=light,th=.5):
 c.setStrokeColor(HexColor(col));c.setLineWidth(th);c.line(x,y,u,v)
def rect(x,y,w,h,col):
 c.setFillColor(HexColor(col));c.rect(x,y,w,h,stroke=0,fill=1)
def start(i,h,title):
 global c
 c=Canvas(str(out/f'chart{i}.pdf'),pagesize=(480,h),invariant=1)
 text(6,h-13,title,10.6,dark,True)
def img(fn,x,y,w):
 c.drawImage(str(ex/(fn+".png")),x,y,w,w*.7)
def dot(x,y,col,r=2.4):
 c.setFillColor(HexColor(col));c.circle(x,y,r,stroke=0,fill=1)
start(1,163,"Preserving a three-pixel difference between the tallest bars")
for j,(name,desc,note) in enumerate([("raw","(a) Misleading title","A = 91.4     D = 92.0"),("linear","(b) Uniform rescaling","Same crop, uniform scale"),("focus","(c) Local magnification","Top band expanded sixfold")]):
 x=j*159+4;text(x+76,130,desc,8.5,dark,True,'m')
 img(name,x+2,18,149)
 text(x+76,6,note,7.6,gray,False,'m')
c.save()
start(2,155,"Where do the errors occur?")
text(7,126,"(a) Wrong answers by source gap",8.4,dark,True)
text(253,126,"(b) Two questions on the same 48 images",8.4,dark,True)
for i,(k,col) in enumerate([("SF",blue),("LF",rust),("SL",purple),("SZ",teal)]):
 x=42+44*i
 rect(x,110,8,5,col);text(x+11,109,k,7.4,dark,True)
for n in [0,6,12,18,24]:
 y=24+n*3
 text(20,y-2.5,n,7,gray,False,"r");line(25,y,225,y)
for i,g in enumerate([1,3,10,40]):
 x=50+50*i
 text(x,12,str(g)+" px",7.2,dark,False,'m')
 for j,(k,col) in enumerate([("SF",blue),("LF",rust),("SL",purple),("SZ",teal)]):
  v=48-int(rows[k]["g"+str(g)])
  l=x+(j-1.5)*10.5
  rect(l-4,24,8,3*v,col)
  text(l,26+v*3,v,6.5,col,True,'m')
a=json.loads((root/'results/audit.json').read_text())
for j,(tag,col) in enumerate([("Small",blue),("Large",rust)]):
 x=320+j*58;rect(x,110,8,5,col);text(x+11,109,tag,7.4,dark,True)
for n in [0,12,24,36,48]:
 x=315+3*n
 text(x,12,n,7,gray,False,"m");line(x,24,x,99)
for j,(field,tag) in enumerate([("title_correct","Read title"),("winner_given_main_task","Find tallest"),("both","Both correct")]):
 y=87-j*25
 text(309,y-2,tag,7.5,dark,False,"r")
 for m,(k,col) in enumerate([("S",blue),("L",rust)]):
  v=a[k][field]
  rect(315,y+1-9*m,v*3,7,col);text(318+v*3,y+1.5-9*m,v,7,col,True)
c.save()
start(3,155,"Latency on a single DGX Spark")
text(7,125,"(a) End-to-end latency distribution",8.5,dark,True)
text(265,125,"(b) Median server times in milliseconds",8.5,dark,True)
rr=[json.loads(line) for line in (root/"results/trials.jsonl").read_text().splitlines()]
for n in range(0,101,25):
 y=26+n*.78
 line(31,y,235,y);text(27,y-2.6,str(n)+"%",7,gray,False,'r')
for n in range(200,601,100):
 x=32+(n-180)*.48
 text(x,14,n,7,gray,False,'m')
text(132,2,"Time per request (ms)",7.5,gray,False,'m')
for j,(k,col) in enumerate([("SF",blue),("SZ",teal),("LF",rust)]):
 ms=sorted(r['pipeline_ms'] for r in rr if r['size']==k[0] and (r["method"]=="focus" if k=="SZ" else r["title"]=="false"))
 assert len(ms)==192
 pts=[(32+(v-180)*.48,26+(i+1)*78/192) for i,v in enumerate(ms)]
 for (x,y),(u,v) in zip(pts,pts[1:]):line(x,y,u,v,col,1.15)
 rect(78+j*43,112,9,2,col);text(90+j*43,110,k,7,col,True)
 y=92-32*j;text(271,y-2,k,8,col,True);v=float(profile[k]['prompt_ms']);w=float(profile[k]['predicted_ms'])
 rect(292,y-4,v*.29,9,col);rect(292+v*.29,y-4,w*.29,9,"#586174")
 text(292,y-14,"Input %.1f      Generation %.1f"%(v,w),7,gray)
c.save()
start(4,127,"Does the position of the tallest bar matter?")
text(7,100,"Correct answers out of eight per cell, with a one-pixel gap",8,gray)
for i in range(6):
 text(107+i*65,81,f"Position {i+1}",7.6,dark,True,'m')
for j,k in enumerate(["SF","LF","SL","SZ"]):
 y=63-j*18
 text(41,y-2.6,k,8,dark,True,'m')
 for i in range(6):
  d=[v for v in data if v["gap"]=="1" and v["labels"].index(v["answer"])==i]
  assert len(d)==8
  v=sum(f[k]==f["answer"] for f in d)
  x=107+i*65
  rect(x-31,y-8,62,16,['#F2F6FC','#E6EDF6','#D4E3F2','#B8D5E7','#9CC6D7','#6CA6B7','#378493','#166C77','#065761'][v])
  text(x,y-2.8,v,8,'#FFFFFF' if v>5 else dark,True,'m')
c.save()
for idx,fn,case,title in [(5,"heldout","test-g01-000","A changed-style chart with a one-pixel gap"),(6,"failed","g01-038","A failure after local magnification")]:
 start(idx,172,title)
 img(fn,7,6,182)
 text(206,126,"(b) Predictions for "+case,8.5,dark,True)
 text(206,110,"Method",7.2,gray,True);text(367,110,"Output",7.2,gray,True,"m");text(442,110,"Correct",7.2,gray,True,"m")
 line(206,106,470,106,gray,.6)
 if idx==5:
  rr2=[json.loads(l) for l in (root/'results/shift.jsonl').read_text().splitlines() if json.loads(l)["id"]==case]
  pred={r["size"]+{"raw":"F","focus":"Z","mask":"M","linear":"L"}[r['method']]:r['output'] for r in rr2}
 else:pred=next(v for v in data if v['id']==case)
 for j,(k,t) in enumerate([("SF","Small image"),("LF","Large image"),("SM","Title masked"),("SL","Uniform rescaling"),("SZ","Local magnification")]):
  y=94-15*j;v=pred[k];color=teal if v=="A" else rust
  text(206,y,k+"   "+t,7.7,dark);text(367,y,v,8,color,True,'m');text(442,y,'Yes' if v=="A" else "No",7.8,color,True,'m')
  line(206,y-4,470,y-4)
 text(206,12,'Ground truth:  A = 91.0     D = 90.8' if idx==5 else 'Ground truth:  A = 87.0     F = 86.8',8.2,dark,True)
 text(98,141,'(a) JPEG, quality 75' if idx==5 else '(a) Magnified chart',8.2,dark,True,"m")
 c.save()
