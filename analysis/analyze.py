import duckdb, pandas as pd, numpy as np, json, itertools, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
c=duckdb.connect('data/tomato.duckdb',read_only=True); Q=lambda q:c.execute(q).df()
R={}
# restaurant x week panel, weeks 1-16 (6 Apr - 26 Jul): early cities live from week 9, late cities never
p=Q("""with g as (select r.restaurant_id,r.city,r.cuisine,r.rating,d.week_no from dim_restaurant r cross join (select distinct week_no from dim_date_city where week_no<=16) d)
 select g.*, coalesce(sum(o.items_value_inr),0) gmv, count(o.order_id) orders from g left join fct_orders o on o.restaurant_id=g.restaurant_id and o.week_no=g.week_no and o.status='delivered' group by all""")
ads=set(Q("select distinct restaurant_id from dim_campaign").restaurant_id); early={'Bengaluru','Hyderabad','Pune','Chennai'}
spend=Q("select restaurant_id,sum(cost_inr) s from fct_clicks where week_no<=16 and date>=date '2026-06-01' group by 1").set_index('restaurant_id').s
att=Q("select restaurant_id,sum(items_value_inr) g from fct_attribution where cast(order_ts as date) between date '2026-06-01' and date '2026-07-26' group by 1").set_index('restaurant_id').g
p['ad']=p.restaurant_id.isin(ads); p['early']=p.city.isin(early)
def did(d,y):
    u=d.groupby(['restaurant_id','city','early',d.week_no>8])[y].mean().unstack(); delta=(u[True]-u[False]).rename('d').reset_index()
    cm=delta.groupby(['city','early']).d.mean().reset_index(); n=delta.groupby('early').size()
    est=delta[delta.early].d.mean()-delta[~delta.early].d.mean()
    a,b=cm[cm.early].d,cm[~cm.early].d; se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    base=d[d.early&(d.week_no<=8)].groupby('restaurant_id')[y].mean().mean()
    # randomisation inference: all ways of picking 4 of 9 cities as early
    vals=[delta[delta.city.isin(s)].d.mean()-delta[~delta.city.isin(s)].d.mean() for s in itertools.combinations(sorted(cm.city),4)]
    return dict(est=est,lo=est-2.365*se,hi=est+2.365*se,p=float(np.mean(np.abs(vals)>=abs(est)-1e-9)),n_treated=int(n[True]),n_control=int(n[False]),base=base)
def iroas(d):
    g=did(d,'gmv'); o=did(d,'orders'); ids=d[d.early].restaurant_id.unique(); s=spend.reindex(ids).sum(); k=len(ids)*8
    return dict(iroas=g['est']*k/s,lo=g['lo']*k/s,hi=g['hi']*k/s,naive=att.reindex(ids).sum()/s,inc_orders=o['est']*k,inc_orders_lo=o['lo']*k,inc_orders_hi=o['hi']*k,inc_gmv=g['est']*k,spend=s,lift_pct=100*g['est']/g['base'],p=g['p'],restaurants=len(ids))
A=p[p.ad]; R['main']=iroas(A); R['log_lift']=did(A.assign(l=np.log1p(A.gmv)),'l'); R['non_adopters']=did(p[~p.ad],'gmv')
R['city_total_weekly_gmv_per_restaurant']=did(p,'gmv')
# placebo: pretend launch after week 4, pre-period only
pl=A[A.week_no<=8].assign(week_no=lambda d:d.week_no+4); R['placebo']=did(pl,'gmv')
# event study relative to week 8
m=A.groupby(['week_no','city','early']).gmv.mean().reset_index(); base=m[m.week_no==8].set_index('city').gmv; m['rel']=m.gmv-m.city.map(base)
ev=[]
for w,x in m.groupby('week_no'):
    a,b=x[x.early].rel,x[~x.early].rel; ev.append((w,a.mean()-b.mean(),2.365*np.sqrt(a.var()/4+b.var()/5)))
ev=pd.DataFrame(ev,columns=['week','effect','ci']); ev.to_csv('data/marts/event_study.csv',index=False)
plt.figure(figsize=(8,3)); plt.errorbar(ev.week,ev.effect,ev.ci,fmt='o-',color='#d1345b'); plt.axhline(0,c='grey',lw=.8); plt.axvline(8.5,ls='--',c='k'); plt.title('Event study: GMV per Boost restaurant per week, early vs late (INR, vs week 8)',fontsize=10); plt.tight_layout(); plt.savefig('docs/event_study.png',dpi=170)
# heterogeneity
camp=Q("select restaurant_id,avg(daily_budget_inr) b from dim_campaign group by 1").set_index('restaurant_id').b
A=A.assign(budget=pd.qcut(A.restaurant_id.map(camp),3,labels=['low budget','mid budget','high budget'],duplicates='drop'),rating_band=pd.cut(A.rating,[0,3.6,4.2,5],labels=['rating<=3.6','3.7-4.2','4.3+']),
  size=pd.qcut(A.restaurant_id.map(A[A.week_no<=8].groupby('restaurant_id').gmv.mean()),3,labels=['small','medium','large']))
seg=[]
for dim in ['cuisine','rating_band','budget','size']:
    for v,d in A.groupby(dim,observed=True):
        if d[d.early].restaurant_id.nunique()>=8 and d[~d.early].restaurant_id.nunique()>=8: seg.append(dict(dimension=dim,segment=str(v),**iroas(d)))
seg=pd.DataFrame(seg); seg.to_csv('data/marts/segment_incrementality.csv',index=False); R['segments']=seg[['dimension','segment','iroas','lo','hi','naive','restaurants']].round(2).to_dict('records')
pd.DataFrame([dict(measure='Sales (attributed, 24h)',value=R['main']['naive'],lo=None,hi=None),dict(measure='Incremental (DiD)',value=R['main']['iroas'],lo=R['main']['lo'],hi=R['main']['hi'])]).to_csv('data/marts/incrementality.csv',index=False)
# ---- week 21 Kolkata
base_w=[19,20,22,23]
def stats(w):
    s=Q(f"select sum(sessions) v from fct_sessions where city='Kolkata' and week_no in {w}").v[0]/(len(w))
    o=Q(f"select count(*) a, count(*) filter(status='delivered') d, sum(items_value_inr) filter(status='delivered') g from fct_orders where city='Kolkata' and week_no in {w}")
    a,d,g=o.a[0]/len(w),o.d[0]/len(w),o.g[0]/len(w); return dict(gmv=g,sessions=s,attempts_per_session=a/s,success_rate=d/a,aov=g/d)
b=stats(tuple(base_w)); n=stats((21,21)) if False else None
def one(w):
    s=Q(f"select sum(sessions) v from fct_sessions where city='Kolkata' and week_no={w}").v[0]; o=Q(f"select count(*) a, count(*) filter(status='delivered') d, sum(items_value_inr) filter(status='delivered') g from fct_orders where city='Kolkata' and week_no={w}")
    a,d,g=o.a[0],o.d[0],o.g[0]; return dict(gmv=g,sessions=s,attempts_per_session=a/s,success_rate=d/a,aov=g/d)
n=one(21); tot=np.log(n['gmv']/b['gmv']); R['week21']=dict(base=b,week=n,gap=n['gmv']-b['gmv'],share={k:np.log(n[k]/b[k])/tot for k in ['sessions','attempts_per_session','success_rate','aov']})
S="from fct_orders where city='Kolkata' and date between date '2026-08-24' and date '2026-08-30'"
R['segments_wk21']=Q(f"select platform,app_version like '7.4%' new_app,payment_method='UPI' upi,count(*) n,avg((status='payment_failed')::int) fail {S} group by all order by fail desc").to_dict('records')
bad="platform='android' and app_version like '7.4%' and payment_method='UPI'"
x=Q(f"select count(*) n,count(*) filter(status='payment_failed') f,avg(items_value_inr) v,min(date) d0,max(date) d1 {S} and {bad}")
br=Q("select avg((status='payment_failed')::int) r from fct_orders where city='Kolkata' and week_no in (19,20,22,23) and platform='android' and payment_method='UPI'").r[0]
excess=x.f[0]-x.n[0]*br; R['cause']=dict(attempts=int(x.n[0]),failed=int(x.f[0]),fail_rate=x.f[0]/x.n[0],baseline_rate=br,excess_orders=excess,lost_gmv=excess*x.v[0],first=str(x.d0[0])[:10],last=str(x.d1[0])[:10])
R['rain']=Q("select city,week_no,sum(rain_mm) rain from dim_date_city where week_no=21 group by all order by rain desc").to_dict('records')
# anomalies + forecast
w=Q("select city,week_no,sum(items_value_inr) gmv from fct_orders where status='delivered' group by all order by 1,2")
w['expected']=w.groupby('city').gmv.transform(lambda s:s.rolling(7,center=True,min_periods=4).median()); r=w.gmv/w.expected-1; w['z']=r/(1.4826*np.median(np.abs(r-r.median()))); w['anomaly']=w.z.abs()>3.5; w.to_csv('data/marts/city_week.csv',index=False)
t=w.groupby('week_no').gmv.sum(); X=np.arange(9,27); y=t.loc[X].values; co=np.polyfit(X,y,1); res=y-np.polyval(co,X); rng=np.random.default_rng(1)
f=[]
for h in range(27,31):
    sims=[np.polyval(np.polyfit(X,np.polyval(co,X)+rng.choice(res,len(res)),1),h)+rng.choice(res) for _ in range(2000)]; f.append(dict(week=h,forecast=np.polyval(co,h),lo80=np.quantile(sims,.1),hi80=np.quantile(sims,.9)))
pd.DataFrame(f).to_csv('data/marts/forecast.csv',index=False); R['forecast']=f; R['anomalies']=w[w.anomaly].round(2).to_dict('records')
json.dump(R,open('analysis/results.json','w'),indent=1,default=float); print(json.dumps({k:v for k,v in R.items() if k not in('rain',)},default=lambda x:round(float(x),3)))
