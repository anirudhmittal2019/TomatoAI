# Models (star schema)
| table | grain | keys / notes |
|---|---|---|
| fct_orders | order attempt (deduplicated) | order_id; restaurant_id; city taken from restaurant; week_no; status; items_value_inr (GMV when delivered); delivery_fee_inr, discount_inr; platform, app_version, payment_method |
| fct_clicks | Boost click | click_id; campaign_id; cost_inr; before_campaign_start flag |
| fct_impressions | campaign x day | impressions, viewable_impressions |
| fct_sessions | city x day x platform x app version | sessions |
| fct_attribution | attributed order | last click within 24h, same customer and restaurant, delivered |
| dim_restaurant | restaurant | city, cuisine, rating, avg_item_price, onboarded_at |
| dim_campaign | campaign | start/end date, cpc bid, daily budget, objective |
| dim_city | city | launch_date |
| dim_date_city | date x city | week_no, rain_mm, festival |
| v_daily | restaurant x day | semantic-layer view: attempts, orders, gmv, clicks, spend, impressions, attributed_orders, attributed_gmv |

Tests (unique, not null, relationships, row reconciliation) run in `pipeline/build.py`.

# Metric definitions and resolved ambiguities
| metric | definition | why |
|---|---|---|
| GMV | items value, delivered only | cancelled and failed orders are not sales; fees and discounts are not restaurant food value |
| CTR | clicks / served impressions | billing is per click; viewable CTR would be higher |
| Conversion rate | attributed orders / clicks | each order counted once |
| ROAS | attributed GMV (24h) / spend | reproduces sales' ~3x (3.12x over six months); 7 days gives 3.79x |
| Incremental ROAS | DiD extra GMV / spend of the same advertisers, 1 Jun to 26 Jul | only window with untreated cities |
| Active campaign | date between start_date and end_date | |
| Week | Monday to Sunday, week 1 = 6 April 2026 | "week 21" is not ISO week 21 |
