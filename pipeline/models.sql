-- Staging + star schema. {raw} = folder holding the source CSVs.
create table stg_orders as
  select distinct on (order_id) * from read_csv_auto('{raw}/orders.csv');
create table dim_restaurant as select * from read_csv_auto('{raw}/restaurants.csv');
create table dim_campaign as select * from read_csv_auto('{raw}/campaigns.csv');
create table dim_date_city as select *, (date_diff('day', date '2026-04-06', date)//7)+1 as week_no from read_csv_auto('{raw}/calendar.csv');
create table dim_city as select city, case when city in ('Bengaluru','Hyderabad','Pune','Chennai') then date '2026-06-01' else date '2026-07-27' end as launch_date
  from (select distinct city from dim_restaurant);
create table fct_orders as
  select o.order_id, o.restaurant_id, o.customer_id, r.city, o.order_ts, cast(o.order_ts as date) as date,
    (date_diff('day', date '2026-04-06', cast(o.order_ts as date))//7)+1 as week_no,
    o.platform, o.app_version, o.payment_method, o.items_value_inr, o.delivery_fee_inr, o.discount_inr, o.status
  from stg_orders o join dim_restaurant r using (restaurant_id);
create table fct_clicks as
  select k.click_id, k.campaign_id, k.restaurant_id, r.city, k.customer_id, k.click_ts, cast(k.click_ts as date) as date,
    (date_diff('day', date '2026-04-06', cast(k.click_ts as date))//7)+1 as week_no, k.cost_inr, k.platform,
    cast(k.click_ts as date) < c.start_date as before_campaign_start
  from read_csv_auto('{raw}/ad_clicks.csv') k join dim_restaurant r using (restaurant_id) join dim_campaign c using (campaign_id);
create table fct_impressions as
  select i.*, c.restaurant_id, r.city from read_csv_auto('{raw}/ad_impressions.csv') i
  join dim_campaign c using (campaign_id) join dim_restaurant r using (restaurant_id);
create table fct_sessions as select *, (date_diff('day', date '2026-04-06', date)//7)+1 as week_no from read_csv_auto('{raw}/sessions.csv');
-- attribution: delivered order, same customer + restaurant, within 24h after a click; each order counted once (last click)
create table fct_attribution as
  select o.order_id, o.restaurant_id, o.city, o.items_value_inr, o.order_ts, max(k.click_ts) as click_ts, arg_max(k.click_id,k.click_ts) as click_id
  from fct_orders o join fct_clicks k on o.customer_id=k.customer_id and o.restaurant_id=k.restaurant_id
    and o.order_ts>=k.click_ts and o.order_ts<=k.click_ts + interval 24 hour
  where o.status='delivered' group by all;
