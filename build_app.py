"""Scarica quote e risultati Serie A da football-data.co.uk e rigenera la pagina docs/quote/index.html."""
import csv,io,json,math,os,urllib.request,datetime as dt
from zoneinfo import ZoneInfo
FIX="https://www.football-data.co.uk/fixtures.csv"
RES="https://www.football-data.co.uk/mmz4281/%s/I1.csv"
HERE=os.path.dirname(os.path.abspath(__file__))
def get(u):
    r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
    return urllib.request.urlopen(r,timeout=60).read().decode("utf-8-sig")
def fl(x):
    try:return float(x)
    except:return 0.0
def pdate(s):
    for f in("%d/%m/%Y","%d/%m/%y"):
        try:return dt.datetime.strptime(s,f).date()
        except:pass
def pz(l,k):return math.exp(-l)*l**k/math.factorial(k)
def strengths(played,K=2.0):
    hg=sum(r[2] for r in played)/len(played);ag=sum(r[3] for r in played)/len(played)
    T=sorted({r[0] for r in played}|{r[1] for r in played});att={t:1.0 for t in T};dfn={t:1.0 for t in T}
    for _ in range(40):
        for t in T:
            gf=ea=ga=ed=0
            for h,a,x,y in played:
                if h==t:gf+=x;ea+=hg*dfn[a];ga+=y;ed+=ag*att[a]
                elif a==t:gf+=y;ea+=ag*dfn[h];ga+=x;ed+=hg*att[h]
            att[t]=(gf+K)/(ea+K);dfn[t]=(ga+K)/(ed+K)
    return hg,ag,att,dfn
def main(fix=None,res=None,out=None,today=None):
    today=today or dt.date.today()
    y=today.year if today.month>=7 else today.year-1
    rs=list(csv.DictReader(io.StringIO(res or get(RES%("%02d%02d"%(y%100,(y+1)%100))))))
    played=[(r["HomeTeam"],r["AwayTeam"],fl(r["FTHG"]),fl(r["FTAG"]),pdate(r["Date"])) for r in rs if r.get("FTHG","")!=""]
    played.sort(key=lambda r:r[4])
    hg,ag,att,dfn=strengths([p[:4] for p in played])
    fx=[r for r in csv.DictReader(io.StringIO(fix or get(FIX))) if r.get("Div")=="I1"]
    D=[];A={}
    for r in fx:
        d=pdate(r["Date"])
        if not d or d<today:continue
        h,a=r["HomeTeam"],r["AwayTeam"]
        if h not in att or a not in att:continue
        k=dt.datetime.combine(d,dt.datetime.strptime(r.get("Time") or "12:00","%H:%M").time(),ZoneInfo("Europe/London")).astimezone(ZoneInfo("Europe/Rome"))
        lh=round(hg*att[h]*dfn[a],2);la=round(ag*att[a]*dfn[h],2)
        P=[0,0,0]
        for i in range(10):
            for j in range(10):
                q=pz(lh,i)*pz(la,j);P[0 if i>j else 1 if i==j else 2]+=q
        s=sum(P);P=[round(x/s,4) for x in P]
        def l5(t):
            g=[(x if hh==t else yy) for hh,aa,x,yy,_ in played if t in(hh,aa)][-5:]
            return round(sum(g)/len(g),2) if g else 0
        i=len(D)
        mid="%s-%s-%s"%(k.date().isoformat(),h.replace(" ","").lower(),a.replace(" ","").lower())
        D.append(dict(id=mid,day=k.date().isoformat(),time=k.strftime("%H:%M"),home=h,away=a,p=P,lam=[lh,la],src="modello",models=0,stats={"Gol":[l5(h),l5(a)]}))
        o=dict(zip(["1","X","2","O25","U25"],[fl(r.get(c,"")) for c in("MaxH","MaxD","MaxA","Max>2.5","Max<2.5")]))
        A[mid]={k2:v for k2,v in o.items() if v>1}
    D.sort(key=lambda m:(m["day"],m["time"]))
    html=open(os.path.join(HERE,"template.html"),encoding="utf-8").read()
    snap=dt.datetime.now(ZoneInfo("Europe/Rome")).strftime("%d/%m/%Y %H:%M")
    html=html.replace("__D__",json.dumps(D,ensure_ascii=False).replace("<","\\u003c")).replace("__AUTO__",json.dumps(A)).replace("__SNAP__",snap)
    out=out or os.path.join(HERE,"docs","index.html")
    os.makedirs(os.path.dirname(out),exist_ok=True);open(out,"w",encoding="utf-8").write(html)
    print("Partite:",len(D),"con quote:",len(A),"->",out)
if __name__=="__main__":main()
