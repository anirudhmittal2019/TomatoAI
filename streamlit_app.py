import streamlit as st, pandas as pd, json, sys, subprocess, pathlib, os, io, zipfile, urllib.request
ROOT=pathlib.Path(__file__).parent; M=ROOT/'data/marts'
URL='https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip'
st.set_page_config(page_title='Tomato Boost',layout='wide')

@st.cache_resource(show_spinner='First load: downloading data and building models...')
def setup():
    if not (ROOT/'data/tomato.duckdb').exists():
        raw=ROOT/'raw'
        if not list(raw.rglob('orders.csv')):
            zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(URL,timeout=120).read())).extractall(raw)
        folder=next(raw.rglob('orders.csv')).parent
        subprocess.run([sys.executable,str(ROOT/'pipeline/build.py'),str(folder)],check=True,cwd=ROOT)
    try:
        if 'ANTHROPIC_API_KEY' in st.secrets: os.environ['ANTHROPIC_API_KEY']=st.secrets['ANTHROPIC_API_KEY']
    except FileNotFoundError: pass
    sys.path.insert(0,str(ROOT/'app')); import analyst; return analyst
analyst=setup()
rd=lambda f:pd.read_csv(M/f'{f}.csv')
R=json.loads((ROOT/'analysis/results.json').read_text()); m,c=R['main'],R['cause']
daily=rd('mart_daily').merge(rd('dim_restaurant')[['restaurant_id','name','city']],on='restaurant_id').merge(rd('dim_date'),on='date')

st.title('Tomato Boost: is it incremental?')
team,rest,ai=st.tabs(['Ads team','Restaurant view','AI analyst'])
with team:
    k=st.columns(5)
    for col,(label,val) in zip(k,[('GMV',f"Rs {daily.gmv.sum()/1e7:.1f} Cr"),('Ad spend',f"Rs {daily.spend.sum()/1e5:.1f} L"),('CTR',f"{daily.clicks.sum()/daily.impressions.sum():.2%}"),('Attributed ROAS',f"{daily.attributed_gmv.sum()/daily.spend.sum():.2f}x"),('Incremental ROAS',f"{m['iroas']:.2f}x")]): col.metric(label,val)
    st.caption(f"Incremental ROAS 95% CI: {m['lo']:.2f} to {m['hi']:.2f} (difference-in-differences, 1 Jun to 26 Jul).")
    st.error(f"Kolkata week 21: Android 7.4 UPI failure {c['fail_rate']:.0%} against {c['baseline_rate']:.1%} normal, about Rs {c['lost_gmv']/1e5:.1f} L lost.")
    w=rd('city_week'); city=st.selectbox('City',sorted(w.city.unique()),index=sorted(w.city.unique()).index('Kolkata'))
    st.subheader('Weekly GMV and expected level'); st.line_chart(w[w.city==city].set_index('week_no')[['gmv','expected']])
    st.subheader('Event study: extra GMV per Boost restaurant-week (launch after week 8)')
    e=rd('event_study'); e['low']=e.effect-e.ci; e['high']=e.effect+e.ci; st.line_chart(e.set_index('week')[['effect','low','high']])
    st.subheader('Segments'); st.dataframe(rd('segment_incrementality')[['dimension','segment','naive','iroas','lo','hi','restaurants']],hide_index=True)
    st.subheader('All-India weekly GMV forecast (80% interval)'); st.dataframe(rd('forecast'),hide_index=True)
with rest:
    ads=daily[daily.restaurant_id.isin(daily[daily.spend>0].restaurant_id)]
    name=st.selectbox('Restaurant',sorted(ads['name'].unique()))
    d=ads[ads['name']==name]; k=st.columns(4)
    for col,(label,val) in zip(k,[('Spend',f"Rs {d.spend.sum():,.0f}"),('Clicks',f"{d.clicks.sum():,.0f}"),('Orders after a click',f"{d.attributed_orders.sum():,.0f}"),('Their value',f"Rs {d.attributed_gmv.sum():,.0f}")]): col.metric(label,val)
    st.bar_chart(d.groupby('week_no')[['spend','attributed_gmv']].sum(),stack=False)
    st.caption('Orders after a click include orders you may have received anyway. Demo view: a live product needs a login.')
with ai:
    q=st.text_input('Ask a question',placeholder='What is the overall CTR of Boost?',max_chars=500)
    if q:
        r=analyst.ask(q); st.write(r['answer'])
        if len(r['chart'])>1: st.bar_chart(pd.DataFrame(r['chart']).set_index('label'))
        if r['sql']: st.code(r['sql'],language='sql')
