import json,duckdb,pathlib
from reportlab.platypus import *; from reportlab.lib.styles import getSampleStyleSheet; from reportlab.lib import colors; from reportlab.lib.pagesizes import A4
R=json.load(open('analysis/results.json')); m=R['main']; c=R['cause']; w=R['week21']
con=duckdb.connect('data/tomato.duckdb',read_only=True)
rep=con.execute("select avg((exists(select 1 from fct_orders o where o.customer_id=k.customer_id and o.restaurant_id=a.restaurant_id and o.status='delivered' and o.order_ts<k.click_ts))::int) from fct_attribution a join fct_clicks k using(click_id)").fetchone()[0]
S=getSampleStyleSheet(); S['BodyText'].fontSize=9.5; S['BodyText'].leading=12.5
P=lambda t,s='BodyText':Paragraph(t,S[s])
def T(d): return Table(d,hAlign='LEFT',style=[('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),8.5),('BACKGROUND',(0,0),(-1,0),colors.whitesmoke)])
B=lambda l:[P('• '+x) for x in l]
s=[P('CFO memo: is Boost incremental?','Title'),
P('<b>To:</b> CFO &nbsp; <b>Date:</b> 26 December 2026 &nbsp; <b>Subject:</b> Boost returns and pricing'),
P('<b>Decisions requested:</b> (1) withdraw the 3x claim; (2) hold any price rise; (3) approve a 4 to 6 week randomised holdout; (4) confirm the Android UPI fix. <b>Money at stake:</b> restaurants paid Rs 77.7 L for Boost clicks in six months. If they see little extra business, that revenue is at risk of churn (a risk we have not measured).'),
Spacer(1,6),
P(f"<b>Verdict: far less than sales claims.</b> Attributed ROAS is {m['naive']:.2f}x. Estimated incremental ROAS is <b>{m['iroas']:.2f}x</b> (95% CI {m['lo']:.2f} to {m['hi']:.2f}): each Rs 1 of clicks bought about Rs {m['iroas']:.2f} of extra order value. Even the upper bound is below 1x."),
P('Evidence','Heading2'),
T([['Measure (1 Jun to 26 Jul, early-city Boost restaurants)','Estimate','95% interval'],['Attributed (sales method, 24h click)',f"{m['naive']:.2f}x",'-'],['Incremental ROAS (difference-in-differences)',f"{m['iroas']:.2f}x",f"{m['lo']:.2f} to {m['hi']:.2f}"],['Incremental orders',f"{m['inc_orders']:,.0f}",f"{m['inc_orders_lo']:,.0f} to {m['inc_orders_hi']:,.0f}"],['GMV lift per advertiser',f"{m['lift_pct']:.1f}%",'-']]),
Spacer(1,6),Image('docs/event_study.png',width=480,height=165),
P('Why believe it, and why not','Heading2')]+B([
f"Compares {m['restaurants']} eventual advertisers in the 4 early cities with eventual advertisers in the 5 late cities, so both groups chose to buy Boost.",
f"Parallel trends: a fake launch after week 4 shows no significant effect (Rs {R['placebo']['est']:,.0f} per restaurant-week, CI {R['placebo']['lo']:,.0f} to {R['placebo']['hi']:,.0f}). This test is weak: the interval is wide and week 3 departs from trend.",
f"Only 9 cities. Permuting which 4 are 'early' gives p = {m['p']:.2f} for GMV, so we cannot rule out zero effect.",
f"Non-advertisers show no significant change (Rs {R['non_adopters']['est']:,.0f} per restaurant-week), so no sign of large cannibalisation, though small effects could be missed.",
f"{rep:.0%} of attributed orders came from customers who had already ordered from that restaurant before the click (within this data)."])+[PageBreak(),
P('Week 21 (24 to 30 Aug): Kolkata payment failure','Heading2'),
P(f"Kolkata GMV was Rs {w['week']['gmv']/1e5:.1f} L against a Rs {w['base']['gmv']/1e5:.1f} L baseline (weeks 19, 20, 22, 23): a gap of Rs {-w['gap']/1e5:.1f} L."),
T([['Driver','Baseline','Week 21','Share of fall']]+[[n,f"{w['base'][k]:{f}}",f"{w['week'][k]:{f}}",f"{w['share'][k]:.0%}"] for n,k,f in [('Sessions (traffic)','sessions',',.0f'),('Order attempts per session','attempts_per_session','.3f'),('Delivered / attempts','success_rate','.1%'),('Order value (INR)','aov','.0f')]]),
P(f"<b>Cause:</b> Android app 7.4.0/7.4.1 with UPI. {c['failed']} of {c['attempts']} attempts failed ({c['fail_rate']:.0%}) against a {c['baseline_rate']:.1%} norm, about {c['excess_orders']:.0f} lost orders and <b>Rs {c['lost_gmv']/1e5:.1f} L</b> of GMV."),
P("<b>Causal reading:</b> Kolkata also had heavy rain (241 mm), which correlates with the dip. But iOS, web and non-UPI orders on the same days in the same rain failed at normal rates, and traffic held. That points to the release, not the weather. Confirm with payment gateway logs."),
P('What to change','Heading2')]+B([
"<b>Stop quoting 3x.</b> Show restaurants spend, clicks and orders after a click, labelled as not necessarily extra.",
f"<b>Price:</b> at the point estimate, clicks would need to cost about {m['iroas']:.0%} of today's price just to return Rs 1 of order value per Rs 1, assuming the same results. At a restaurant margin of 25% (our assumption), break-even needs 4x, so the gap is larger still.",
f"<b>Targeting:</b> excluding past buyers alone will not fix this, since only {rep:.0%} of attributed orders came from them. Test new-customer-only charging in the holdout before rolling it out.",
"<b>Do not reallocate heavily by segment yet.</b> No cuisine, size, rating or budget segment has an upper bound above 2.2x, and most intervals include zero.",
"<b>Measure properly:</b> randomise a 10 to 20% holdout of customers or restaurants for 4 to 6 weeks before any price rise.",
"<b>Fix now:</b> verify the 7.4.x UPI flow is fixed, block bad releases with staged rollout, and alert on payment failure by city, app version and method."])+[
P('Data and definitions','Heading2'),P('GMV = item value of delivered orders (no delivery fee or discount). Attribution = same customer and restaurant within 24h, last click. CTR uses served impressions. Cleaned: duplicate order rows removed and city aliases mapped. 368 clicks dated 1 to 3 days before campaign start were kept in spend and flagged. Calendar weeks start Monday; week 1 is 6 April.')]
SimpleDocTemplate('docs/executive_readout.pdf',pagesize=A4,leftMargin=42,rightMargin=42,topMargin=32,bottomMargin=32).build(s)
