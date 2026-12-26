import duckdb, yaml, re, os, json, threading, urllib.request, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
S=yaml.safe_load((ROOT/'app/semantic.yaml').read_text())
db=duckdb.connect(':memory:')
db.execute(f"attach '{ROOT}/data/tomato.duckdb' as src (read_only)")
for (t,) in db.execute("select table_name from information_schema.tables where table_catalog='src'").fetchall():
    db.execute(f'create view {t} as select * from src.{t}')
db.execute(f"create table incrementality as select * from read_csv_auto('{ROOT}/data/marts/incrementality.csv')")
db.execute("set enable_external_access=false"); db.execute("set lock_configuration=true")
lock=threading.Lock()
WRITE=re.compile(r"\b(delete|drop|insert|update|alter|truncate|create|remove|erase|modify|overwrite|grant|attach|copy)\b|\b(set|change|increase|decrease|pause|stop)\b.*\b(budget|bid|campaign|price|status)\b",re.I)
CITIES=['Ahmedabad','Bengaluru','Chennai','Delhi','Hyderabad','Jaipur','Kolkata','Mumbai','Pune']
CUISINES=['Biryani','Chinese','Desserts','Healthy','North Indian','Pizza','South Indian','Street Food']

def safe_run(sql):
    st=duckdb.extract_statements(sql)
    if len(st)!=1 or st[0].type!=duckdb.StatementType.SELECT: raise ValueError('only a single SELECT is allowed')
    with lock:
        timer=threading.Timer(15,db.interrupt); timer.start()
        try:
            cur=db.execute(sql); cols=[d[0] for d in cur.description]; return cols,cur.fetchmany(200)
        finally: timer.cancel()

def out(answer,value=None,sql='',rows=None,cols=None):
    return dict(answer=answer,value=value,sql=sql,chart=[{'label':str(r[0]),'value':r[1]} for r in (rows or []) if len(r)>1 and isinstance(r[1],(int,float))] if rows else [], columns=cols or [])

def respond(sql,pick=True,note=''):
    cols,rows=safe_run(sql)
    if not rows or rows[0][0] is None: return out('No data for that.',None,sql)
    val=None
    if pick: val=rows[0][0]
    fmt=lambda v:f'{v:,.4f}' if isinstance(v,float) and abs(v)<10 else (f'{v:,.0f}' if isinstance(v,(int,float)) else str(v))
    text='; '.join(', '.join(f'{c}: {fmt(v)}' for c,v in zip(cols,r)) for r in rows[:12])
    chart=rows if len(cols)>1 and len(rows)>1 else ([(cols[0],rows[0][0])] if len(cols)==1 and isinstance(val,(int,float)) else [])
    return out(text+('. '+note if note else ''),val,sql,chart,cols)

def compile_question(q):
    m=None
    for name,d in S['metrics'].items():
        for s in d['synonyms']:
            if re.search(r'\b'+re.escape(s),q) and (m is None or len(s)>m[2]): m=(name,d,len(s))
    if not m: return None
    name,d,_=m; where=[]
    for a,c in S['city_aliases'].items(): q=q.replace(a,c.lower())
    cities=[c for c in CITIES if c.lower() in q]; cuis=[c for c in CUISINES if c.lower() in q]; weeks=re.findall(r'week\s*(\d+)',q)
    # anything the compiler cannot express goes to the LLM / clarification instead of a half-right answer
    if re.search(r'compare|versus|\bvs\b|change|fall|drop|why|top \d|customers|android|ios|web|upi|(by|per|last|this) month|april|may|june|july|august|september|october|before|after|incremental|without|not ',q) or max(len(cities),len(cuis),len(weeks))>1: return None
    if cities: where.append(f"city='{cities[0]}'")
    if cuis: where.append(f"cuisine='{cuis[0]}'")
    if weeks: where.append(f"week_no={int(weeks[0])}")
    w=(' where '+' and '.join(where)) if where else ''
    g=re.search(r'(?:which|by|per|each)\s+(city|cuisine|week|restaurant)',q)
    note=f"Definition: {d.get('definition',d['label'])}"
    if not g: return respond(f"select {d['sql']} as {name} from v_daily{w}",note=note)
    col=S['dimensions'][g[1]]; low=bool(re.search(r'lowest|worst|least|fewest',q)); best=bool(re.search(r'highest|best|most|top|lowest|worst|least|fewest',q))
    order=f"order by 2 {'asc' if low else 'desc'} nulls last" if best or g[1]!='week' else 'order by 1'
    r=respond(f"select {col}, {d['sql']} as {name} from v_daily{w} group by 1 {order}",pick=best,note=note)
    if best and r['chart']: r['answer']=f"{r['chart'][0]['label']} ({d['label']} {r['chart'][0]['value']:,.4f}). "+r['answer']
    return r

def llm(question):
    key=os.getenv('ANTHROPIC_API_KEY')
    if not key: return None
    schema=db.execute("select table_name, string_agg(column_name||' '||data_type, ', ') from information_schema.columns where table_catalog='memory' group by 1").fetchall()
    system=f"""You translate questions into one DuckDB SELECT. Semantic layer:\n{yaml.safe_dump(S)}\nSchema: {schema}
Data: 2026-04-06..2026-10-04, week_no 1 starts 2026-04-06. GMV = delivered items_value_inr. Attribution = fct_attribution. Put the headline value in the first column of the first row.
Reply with JSON only: {{"sql":"..."}} or {{"clarify":"question"}} if ambiguous, or {{"refuse":"reason"}} if it asks to change data or is not about this dataset."""
    body=json.dumps(dict(model=os.getenv('ANALYST_MODEL','claude-sonnet-5-6'),max_tokens=1000,system=system,messages=[{'role':'user','content':question}])).encode()
    req=urllib.request.Request('https://api.anthropic.com/v1/messages',body,{'x-api-key':key,'anthropic-version':'2023-06-01','content-type':'application/json'})
    text=''.join(b.get('text','') for b in json.load(urllib.request.urlopen(req,timeout=40))['content'])
    j=json.loads(text[text.find('{'):text.rfind('}')+1])
    if 'sql' in j: return respond(j['sql'])
    return out(j.get('clarify') or j.get('refuse') or 'Please rephrase.')

def ask(question):
    q=question.lower().strip()
    if WRITE.search(q) or ';' in q: return out('I can only read data. I will not change, delete or create anything.')
    if re.search(r'\b(best|top|worst)\b.*\b(restaurant|city|cuisine|campaign)',q) and not any(s in q for d in S['metrics'].values() for s in d['synonyms']) and 'click' not in q:
        return out('Best by which measure: GMV, ad spend, CTR, conversion rate or attributed ROAS?')
    if re.search(r'\broas\b|return on ad',q) and not re.search(r'incremental|sales|attribut|by |which|week|\b('+'|'.join(c.lower() for c in CITIES)+')',q):
        return out('Do you mean attributed ROAS (how sales measures it, 24h click) or incremental ROAS (difference-in-differences)?')
    if re.fullmatch(r'.{0,25}(sales|performance|numbers|how are we doing)\??',q): return out('Which metric, city and week do you mean?')
    try:
        for v in S['verified']:
            if all(re.search(p,q) for p in v['all']) and not any(u in q for u in v.get('unless',[])):
                return respond(v['sql'],pick=v.get('value')!='none')
        if os.getenv('ANTHROPIC_API_KEY'): return llm(question)
        return compile_question(q) or out('I cannot answer that reliably. Name one metric (GMV, spend, CTR, conversion, ROAS, AOV, orders) with an optional city, cuisine or week.')
    except Exception as e:
        return out(f'I could not run that safely ({type(e).__name__}). Please rephrase.')
