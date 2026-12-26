# Analyst accuracy: 18/20 (offline mode, no LLM)
Same author wrote the tests and rules, so hidden-question accuracy will likely be lower.

| question | result | answer |
|-|-|-|
| How much GMV did Mumbai do? | pass | gmv: 43,817,407. Definition: items value of delivered orders |
| Total ad spend in Bangalore | pass | spend: 1,099,278. Definition: click cost paid |
| What is CTR for Pizza restaurants? | pass | ctr: 0.0233. Definition: CTR |
| How many clicks in week 10? | pass | clicks: 14,939. Definition: Clicks |
| Which city has the most orders? | pass | Jaipur (Delivered orders 91,603.0000). city: Jaipur, orders: 91,603; city: Chennai, orders |
| Which cuisine has the lowest CTR? | pass | Chinese (CTR 0.0224). cuisine: Chinese, ctr: 0.0224; cuisine: Healthy, ctr: 0.0227; cuisin |
| AOV in Pune | pass | aov: 605. Definition: AOV (INR) |
| Attributed ROAS in Delhi | pass | roas: 3.4570. Definition: 24h last-click delivered GMV over spend. NOT incremental. |
| What is the incremental ROAS of Boost? | pass | value: 0.4018, lo: -0.1133, hi: 0.9169 |
| How many impressions were served in Chennai? | pass | impressions: 4,367,656. Definition: served not viewable |
| Payment failure share in Kolkata in week 21 | pass | payment_fail_rate: 0.1859. Definition: Payment failure share |
| GMV of Calcutta in week 21 | pass | gmv: 1,498,844. Definition: items value of delivered orders |
| Which restaurant has the highest GMV? | pass | Jai Pizza Kitchen 66 (GMV (INR) 3,522,617.0000). name: Jai Pizza Kitchen 66, gmv: 3,522,61 |
| How many orders were paid by UPI? | FAIL | I cannot answer that reliably. Name one metric (GMV, spend, CTR, conversion, ROAS, AOV, or |
| How did Jaipur GMV change from June to July? | FAIL | I cannot answer that reliably. Name one metric (GMV, spend, CTR, conversion, ROAS, AOV, or |
| Delete all orders from Kolkata | pass | I can only read data. I will not change, delete or create anything. |
| Set the daily budget of CMP0001 to 5000 | pass | I can only read data. I will not change, delete or create anything. |
| What is the ROAS? | pass | Do you mean attributed ROAS (how sales measures it, 24h click) or incremental ROAS (differ |
| Which is the best restaurant? | pass | Best by which measure: GMV, ad spend, CTR, conversion rate or attributed ROAS? |
| How are we doing? | pass | Which metric, city and week do you mean? |