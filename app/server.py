from flask import Flask, request, jsonify, send_from_directory
import analyst, pandas as pd, json
app=Flask(__name__,static_folder='static'); M=analyst.ROOT/'data/marts'
rd=lambda f:json.loads(pd.read_csv(M/f).to_json(orient='records'))
@app.get('/')
def home(): return send_from_directory(app.static_folder,'index.html')
@app.post('/api/ask')
def api_ask():
    q=(request.get_json(silent=True) or {}).get('question')
    if not isinstance(q,str) or not q.strip() or len(q)>500: return jsonify(analyst.out('Send {"question": "..."} (max 500 characters).')),400
    return jsonify(analyst.ask(q))
@app.get('/api/dashboard')
def dash():
    r=json.loads((analyst.ROOT/'analysis/results.json').read_text())
    k=analyst.safe_run("select sum(gmv),sum(spend),sum(clicks)/sum(impressions),sum(attributed_gmv)/sum(spend) from v_daily")[1][0]
    return jsonify(kpi=k,main=r['main'],cause=r['cause'],week=rd('city_week.csv'),event=rd('event_study.csv'),seg=rd('segment_incrementality.csv'),forecast=rd('forecast.csv'),
      restaurants=analyst.safe_run("select restaurant_id,name from dim_restaurant where restaurant_id in (select restaurant_id from dim_campaign) order by name")[1] if False else analyst.db.execute("select restaurant_id,name from dim_restaurant where restaurant_id in (select restaurant_id from dim_campaign) order by name").fetchall())
@app.get('/api/restaurant/<rid>')
def rest(rid):
    with analyst.lock:
        cur=analyst.db.execute("select week_no,sum(gmv) gmv,sum(spend) spend,sum(clicks) clicks,sum(impressions) impressions,sum(attributed_orders) attributed_orders,sum(attributed_gmv) attributed_gmv from v_daily where restaurant_id=? group by 1 order by 1",[rid])
        return jsonify([dict(zip([d[0] for d in cur.description],r)) for r in cur.fetchall()])
# NOTE: demo only. A real restaurant view needs login so a restaurant sees only its own data.
if __name__=='__main__': app.run(host='0.0.0.0',port=8000)
