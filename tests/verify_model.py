import sys, json, random, math
from playwright.sync_api import sync_playwright
PATH=sys.argv[1]; random.seed(7)
def jsround(x): return math.floor(x+0.5)
def tm(s): h,m=map(int,s.split(':')); return (h%24)*60+m%60
def model(sc):
    s=tm(sc['shiftStart']); e=tm(sc['shiftEnd']); L=(e-s)%1440 or 1440
    bLen=max(0,min(sc['breakMinutes'],L-1)); win=None
    if bLen and sc['breakStart']:
        bs=(tm(sc['breakStart'])-s)%1440
        if bs<L: win=(bs,min(L,bs+bLen))
    ded=(win[1]-win[0] if win else bLen) if sc['deductBreak'] else 0
    total=max(1,L-ded)
    def eff(x):
        x=max(0,min(x,L))
        if not ded: return x
        if win:
            if x<=win[0]: return x
            if x<=win[1]: return win[0]
            return x-(win[1]-win[0])
        return x*(L-ded)/L
    off=(tm(sc['now'])-s)%1440
    if off>L+180: off=0
    off=min(off,L); el=eff(off)
    pn=sc.get('pickNorm',22); tn=sc.get('transNorm',19); g=sc.get('goalPct',100)/100
    earned=sc['pickCount']/pn+sc['transCount']/tn
    segs=sc['segments']
    def fnm(fn,up):
        t=0
        for i,g in enumerate(segs):
            a=g['o']; b=segs[i+1]['o'] if i+1<len(segs) else 1e9
            if g['fn']!=fn: continue
            b=min(b,up)
            if b>a: t+=eff(b)-eff(a)
        return t
    rem=total-el; act=sc['activeFn']
    pm=fnm('pick',off)+(rem if act=='pick' else 0); tmn=fnm('trans',off)+(rem if act=='trans' else 0)
    remN=max(0,total/60*g-earned)
    r={'stripPct':f"{math.floor(earned*60/total*100+1e-9)}%",
       'stripPlan':f"{jsround(el/total*100*g)}%",
       'pickTarget':str(math.ceil(pm/60*pn*g-1e-9)),'transTarget':str(math.ceil(tmn/60*tn*g-1e-9)),
       'worked':f"Wypracowano: {earned:.2f}h / {total/60:.2f}h"}
    dm=jsround((earned-el/60*g)*60)
    r['balance']=f"+{dm} min" if dm>0 else (f"{dm} min" if dm<0 else "±0 min")
    pmS=fnm('pick',off); tmS=fnm('trans',off)
    r['pickPace']=f"{(sc['pickCount']/(pmS/60) if pmS>1 else 0):.1f}"
    r['transPace']=f"{(sc['transCount']/(tmS/60) if tmS>1 else 0):.1f}"
    if remN<=0: r['reqTrans']='0.0 transp./h'
    elif rem<=0: r['reqTrans']='∞ transp./h'
    else: r['reqTrans']=f"{remN*tn/(rem/60):.1f} transp./h"
    return r
def scenario():
    st,en=random.choice([('06:00','14:00'),('14:00','22:00'),('22:00','06:00'),('07:00','15:30'),('20:00','08:00')])
    s=tm(st); L=(tm(en)-s)%1440 or 1440
    bmin=random.choice([0,15,30]); bkind=random.random()
    bstart='' if bkind<0.35 else (f"{(s+random.randint(60,L-30))//60%24:02d}:{(s+random.randint(0,59))%60:02d}" if bkind<0.85 else f"{(s+L+120)//60%24:02d}:00")
    off=random.randint(-90,L+90); now=(s+off)%1440
    o=max(0,min(off,L))
    segs=[{'fn':random.choice(['pick','trans']),'o':0}]
    for _ in range(random.randint(0,2)):
        if o<=segs[-1]['o']+1: break
        segs.append({'fn':'trans' if segs[-1]['fn']=='pick' else 'pick','o':random.randint(segs[-1]['o']+1,o)})
    return {'shiftStart':st,'shiftEnd':en,'breakMinutes':bmin,'breakStart':bstart,'deductBreak':random.random()<0.75,
            'now':f"{now//60:02d}:{now%60:02d}",'pickCount':random.randint(0,200),'transCount':random.randint(0,180),
            'segments':segs,'activeFn':segs[-1]['fn'],'cfgVersion':3,
            # połowa scenariuszy: domyślne normy i cel 100%, reszta losowe
            **({} if random.random()<0.5 else {'pickNorm':random.choice([18,20,22,24.5,30]),'transNorm':random.choice([15,19,21,25]),'goalPct':random.choice([100,105,110,115,120,90])})}
ids={'stripPct':'#stripPct','stripPlan':'#stripPlan','pickTarget':'#pickTargetText','transTarget':'#transTargetText',
     'worked':'#workedHoursBadge','balance':'#stripBalance','pickPace':'#pickPaceText','transPace':'#transPaceText','reqTrans':'#reqTransPaceText'}
bad=0; N=int(sys.argv[2]) if len(sys.argv)>2 else 200
with sync_playwright() as p:
    b=p.chromium.launch()
    for i in range(N):
        sc=scenario()
        ctx=b.new_context(offline=True); pg=ctx.new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.clock.install(time=f"2026-12-08T{sc['now']}:00")
        pg.add_init_script(f"localStorage.setItem('normalive_dual_v1', {json.dumps(json.dumps(sc))})")
        pg.goto('file://'+__import__('os').path.abspath(PATH))
        got={k:pg.inner_text(v).strip() for k,v in ids.items()}
        exp=model(sc)
        diff={k:(got[k],exp[k]) for k in exp if got[k]!=exp[k]}
        if diff or errs:
            bad+=1
            if bad<=6: print('MISMATCH', sc, diff, errs)
        ctx.close()
    b.close()
print(f'{N-bad}/{N} scenariuszy zgodnych')
