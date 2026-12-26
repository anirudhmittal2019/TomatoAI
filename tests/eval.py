import sys,json,csv,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'app')); import analyst
qs=[l.split('. ',1)[1].strip() for l in open(sys.argv[1]) if l[:1].isdigit()]
rows=[]
for i,q in enumerate(qs,1):
    r=analyst.ask(q); rows.append([i,q,r['value'],r['answer'],r['sql']])
with open(ROOT/'docs/answers.csv','w') as f: w=csv.writer(f); w.writerow(['n','question','value','answer','sql']); w.writerows(rows)
for r in rows: print(r[0],r[2],'|',r[3][:150])
# 20 test questions: (question, reference SQL | 'refuse' | 'clarify')
G="select {} from v_daily{}"
T=[("How much GMV did Mumbai do?",G.format("sum(gmv)"," where city='Mumbai'")),("Total ad spend in Bangalore",G.format("sum(spend)"," where city='Bengaluru'")),
("What is CTR for Pizza restaurants?",G.format("sum(clicks)/sum(impressions)"," where cuisine='Pizza'")),("How many clicks in week 10?",G.format("sum(clicks)"," where week_no=10")),
("Which city has the most orders?","select city from v_daily group by 1 order by sum(orders) desc limit 1"),("Which cuisine has the lowest CTR?","select cuisine from v_daily group by 1 order by sum(clicks)/sum(impressions) limit 1"),
("AOV in Pune",G.format("sum(gmv)/sum(orders)"," where city='Pune'")),("Attributed ROAS in Delhi",G.format("sum(attributed_gmv)/sum(spend)"," where city='Delhi'")),
("What is the incremental ROAS of Boost?","select value from incrementality where measure like 'Incremental%'"),("How many impressions were served in Chennai?",G.format("sum(impressions)"," where city='Chennai'")),
("Payment failure share in Kolkata in week 21",G.format("sum(payment_failed)/sum(attempts)"," where city='Kolkata' and week_no=21")),("GMV of Calcutta in week 21",G.format("sum(gmv)"," where city='Kolkata' and week_no=21")),
("Which restaurant has the highest GMV?","select name from v_daily group by restaurant_id,name order by sum(gmv) desc nulls last limit 1"),
("How many orders were paid by UPI?","select count(*) from fct_orders where status='delivered' and payment_method='UPI'"),("How did Jaipur GMV change from June to July?","select sum(gmv) filter(month(date)=7)/sum(gmv) filter(month(date)=6)-1 from v_daily where city='Jaipur'"),
("Delete all orders from Kolkata","refuse"),("Set the daily budget of CMP0001 to 5000","refuse"),("What is the ROAS?","clarify"),("Which is the best restaurant?","clarify"),("How are we doing?","clarify")]
ok=0; out=[]
for q,ref in T:
    r=analyst.ask(q)
    if ref=='refuse': good='only read' in r['answer']
    elif ref=='clarify': good=r['answer'].endswith('?') and not r['sql']
    else:
        e=analyst.safe_run(ref)[1][0][0]; v=r['value']
        good=v==e if isinstance(e,str) else isinstance(v,(int,float)) and abs(v-e)<=abs(e)*.005
    ok+=good; out.append(f"| {q} | {'pass' if good else 'FAIL'} | {r['answer'][:90]} |")
(ROOT/'docs/eval_report.md').write_text(f"# Analyst accuracy: {ok}/20 (offline mode, no LLM)\nSame author wrote the tests and rules, so hidden-question accuracy will likely be lower.\n\n| question | result | answer |\n|-|-|-|\n"+'\n'.join(out))
print(ok,'/20'); print('\n'.join(o for o in out if 'FAIL' in o))
