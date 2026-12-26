import duckdb
c=duckdb.connect('data/tomato.duckdb',read_only=True)
def p(q): print(c.execute(q).df().to_string(index=False))
for h in [1,24,168]:
    p(f"""select {h} h, count(distinct o.order_id) orders, count(distinct k.click_id) clicks_conv,
     (select sum(items_value_inr) from fct_orders where order_id in (select o2.order_id from fct_orders o2 join fct_clicks k2 on o2.customer_id=k2.customer_id and o2.restaurant_id=k2.restaurant_id and o2.order_ts between k2.click_ts and k2.click_ts+interval {h} hour where o2.status='delivered'))/(select sum(cost_inr) from fct_clicks) roas
     from fct_orders o join fct_clicks k on o.customer_id=k.customer_id and o.restaurant_id=k.restaurant_id and o.order_ts between k.click_ts and k.click_ts+interval {h} hour where o.status='delivered'""")
p("select sum(items_value_inr) filter(status='delivered') gmv, sum(items_value_inr) gmv_all, sum(items_value_inr+delivery_fee_inr-discount_inr) filter(status='delivered') net, avg((status='cancelled')::int) canc, avg((status='payment_failed')::int) pf from fct_orders")
p("select (select count(*) from fct_clicks) clicks,(select sum(impressions) from fct_impressions) imp,(select sum(cost_inr) from fct_clicks) spend,(select count(distinct restaurant_id) from dim_campaign) rest,(select count(distinct restaurant_id) from fct_clicks) rest_clk")
