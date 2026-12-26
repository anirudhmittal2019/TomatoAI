"""Usage: python pipeline/build.py <raw_csv_folder>  -> data/tomato.duckdb + data/marts/*.csv; then runs tests."""
import duckdb, sys, os, pathlib
root=pathlib.Path(__file__).resolve().parents[1]; raw=sys.argv[1]
db=root/'data/tomato.duckdb'; db.unlink(missing_ok=True); con=duckdb.connect(str(db))
con.execute((root/'pipeline/models.sql').read_text().replace('{raw}',raw))
TESTS={f'unique_{t}_{k}':f'select count(*)-count(distinct {k}) from {t}' for t,k in [('fct_orders','order_id'),('fct_clicks','click_id'),('dim_restaurant','restaurant_id'),('dim_campaign','campaign_id'),('fct_attribution','order_id')]}
for t,ks in {'fct_orders':['order_id','restaurant_id','city','order_ts','status','items_value_inr'],'fct_clicks':['click_id','campaign_id','cost_inr','customer_id']}.items():
    for k in ks: TESTS[f'not_null_{t}_{k}']=f'select count(*) from {t} where {k} is null'
for f,k,d in [('fct_orders','restaurant_id','dim_restaurant'),('fct_clicks','restaurant_id','dim_restaurant'),('fct_clicks','campaign_id','dim_campaign'),('dim_campaign','restaurant_id','dim_restaurant'),('fct_orders','city','dim_city')]:
    TESTS[f'fk_{f}_{k}']=f'select count(*) from {f} a left join {d} b using({k}) where b.{k} is null'
TESTS['row_reconcile_orders']=f"select abs((select count(distinct order_id) from read_csv_auto('{raw}/orders.csv'))-(select count(*) from fct_orders))"
fail=0
for n,q in TESTS.items():
    v=con.execute(q).fetchone()[0]; fail+=v!=0; print('PASS' if v==0 else f'FAIL({v})',n)
os.makedirs(root/'data/marts',exist_ok=True)
MARTS={'mart_daily':"""with o as (select restaurant_id,date,count(*) attempts,count(*) filter(status='delivered') orders,sum(items_value_inr) filter(status='delivered') gmv,count(*) filter(status='payment_failed') payment_failed,count(*) filter(status='cancelled') cancelled from fct_orders group by all),
 k as (select restaurant_id,date,count(*) clicks,sum(cost_inr) spend from fct_clicks group by all),
 i as (select restaurant_id,date,sum(impressions) impressions from fct_impressions group by all),
 a as (select restaurant_id,cast(order_ts as date) date,count(*) attributed_orders,sum(items_value_inr) attributed_gmv from fct_attribution group by all)
 select * from o full join k using(restaurant_id,date) full join i using(restaurant_id,date) full join a using(restaurant_id,date)""",
 'dim_restaurant':'select * from dim_restaurant','dim_date':'select distinct date,week_no from dim_date_city',
 'mart_week_segment':"select city,week_no,platform,app_version,payment_method,status,count(*) orders,sum(items_value_inr) value from fct_orders group by all",
 'mart_sessions':'select city,date,week_no,platform,app_version,sessions from fct_sessions'}
for n,q in MARTS.items(): con.execute(f"create or replace table {n}_x as {q}"); con.execute(f"copy {n}_x to '{root}/data/marts/{n}.csv' (header)"); con.execute(f'drop table {n}_x')
con.execute('''create table v_daily as with d as (select * from read_csv_auto('{m}/mart_daily.csv'))
 select d.*, r.city, r.cuisine, r.name, (date_diff('day', date '2026-04-06', d.date)//7)+1 as week_no from d join dim_restaurant r using(restaurant_id)'''.replace('{m}',str(root/'data/marts')))
con.close(); print(len(TESTS),'tests,',fail,'failed'); sys.exit(1 if fail else 0)
