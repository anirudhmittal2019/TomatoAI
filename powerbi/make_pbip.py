"""Writes TomatoBoost.pbip (semantic model + report) next to this file, reading ../data/marts."""
import json,pathlib,pandas as pd,uuid
H=pathlib.Path(__file__).parent; M=H.parent/'data/marts'
def W(p,o): p=H/p; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=1))
TABLES=['mart_daily','dim_restaurant','dim_date','mart_week_segment','mart_sessions','city_week','incrementality','segment_incrementality','event_study','forecast']
MEAS={'GMV':'SUM(mart_daily[gmv])','Ad spend':'SUM(mart_daily[spend])','CTR':'DIVIDE(SUM(mart_daily[clicks]),SUM(mart_daily[impressions]))','Conversion rate':'DIVIDE(SUM(mart_daily[attributed_orders]),SUM(mart_daily[clicks]))',
'Attributed ROAS':'DIVIDE(SUM(mart_daily[attributed_gmv]),[Ad spend])','Incremental ROAS':'CALCULATE(MAX(incrementality[value]),incrementality[measure]="Incremental (DiD)")','AOV':'DIVIDE([GMV],SUM(mart_daily[orders]))'}
tabs=[]
for t in TABLES:
    d=pd.read_csv(M/f'{t}.csv'); cols=[]; types=[]
    for c in d.columns:
        k='dateTime' if c in('date','onboarded_at') else 'boolean' if d[c].dtype==bool else 'int64' if d[c].dtype.kind=='i' else 'double' if d[c].dtype.kind=='f' else 'string'
        cols.append(dict(name=c,dataType=k,sourceColumn=c,summarizeBy='none'))
        types.append('{"%s", %s}'%(c,dict(dateTime='type date',boolean='type logical',int64='Int64.Type',double='type number',string='type text')[k]))
    src=['let',f'  S = Csv.Document(File.Contents(DataFolder & "\\{t}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),','  H = Table.PromoteHeaders(S),',f'  N = Table.ReplaceValue(H, "", null, Replacer.ReplaceValue, Table.ColumnNames(H)),',f'  T = Table.TransformColumnTypes(N, {{{", ".join(types)}}}, "en-US")','in T']
    tb=dict(name=t,columns=cols,partitions=[dict(name=t,mode='import',source=dict(type='m',expression=src))])
    if t=='mart_daily': tb['measures']=[dict(name=k,expression=v,formatString='0.00%' if k in('CTR','Conversion rate') else '#,0.00' if 'ROAS' in k else '#,0') for k,v in MEAS.items()]
    tabs.append(tb)
rels=[dict(name=str(uuid.uuid4()),fromTable='mart_daily',fromColumn=c,toTable=t,toColumn=c) for c,t in [('restaurant_id','dim_restaurant'),('date','dim_date')]]
W('TomatoBoost.SemanticModel/model.bim',dict(compatibilityLevel=1567,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',tables=tabs,relationships=rels,expressions=[dict(name='DataFolder',kind='m',expression=['"C:\\\\TomatoBoost\\\\data\\\\marts" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'])])))
W('TomatoBoost.SemanticModel/definition.pbism',dict(version='1.0',settings={}))
def vis(i,kind,x,y,w,h,roles):
    ents={}; sel=[]; proj={}
    for role,fields in roles.items():
        for f in fields:
            t,c,*agg=f; a=ents.setdefault(t,f't{len(ents)}'); ref={'Expression':{'SourceRef':{'Source':a}},'Property':c}
            n=f'{t}.{c}'; proj.setdefault(role,[]).append({'queryRef':n})
            sel.append({'Measure':ref,'Name':n} if agg==['m'] else {'Aggregation':{'Expression':{'Column':ref},'Function':0},'Name':n} if agg==['s'] else {'Column':ref,'Name':n})
    cfg=dict(name=f'v{i}',layouts=[dict(id=0,position=dict(x=x,y=y,width=w,height=h,z=i))],singleVisual=dict(visualType=kind,projections=proj,prototypeQuery=dict(Version=2,From=[dict(Name=a,Entity=t,Type=0) for t,a in ents.items()],Select=sel)))
    return dict(x=x,y=y,z=i,width=w,height=h,filters='[]',config=json.dumps(cfg))
m=lambda n:('mart_daily',n,'m')
team=[vis(i,'card',10+i*210,10,200,110,{'Values':[m(n)]}) for i,n in enumerate(['GMV','Ad spend','CTR','Conversion rate','Attributed ROAS','Incremental ROAS'])]
team+=[vis(10,'lineChart',10,130,630,280,{'Category':[('city_week','week_no')],'Series':[('city_week','city')],'Y':[('city_week','gmv','s')]}),
 vis(11,'clusteredColumnChart',650,130,620,280,{'Category':[('dim_restaurant','city')],'Y':[m('CTR')]}),
 vis(12,'tableEx',10,420,630,290,{'Values':[('segment_incrementality',c) for c in ['dimension','segment','naive','iroas','lo','hi']]}),
 vis(13,'lineChart',650,420,620,290,{'Category':[('event_study','week')],'Y':[('event_study','effect','s')]})]
rest=[vis(20,'slicer',10,10,300,700,{'Values':[('dim_restaurant','name')]})]+[vis(21+i,'card',320+i*240,10,230,110,{'Values':[m(n)]}) for i,n in enumerate(['GMV','Ad spend','Attributed ROAS','AOV'])]
rest+=[vis(30,'clusteredColumnChart',320,130,950,580,{'Category':[('dim_date','week_no')],'Y':[m('GMV'),m('Ad spend')]})]
W('TomatoBoost.Report/report.json',dict(config=json.dumps({'version':'5.43'}),layoutOptimization=0,sections=[dict(name=f's{i}',displayName=n,displayOption=1,width=1280,height=720,config='{}',filters='[]',visualContainers=v) for i,(n,v) in enumerate([('Ads team',team),('Restaurant view',rest)])]))
W('TomatoBoost.Report/definition.pbir',dict(version='1.0',datasetReference=dict(byPath=dict(path='../TomatoBoost.SemanticModel'),byConnection=None)))
W('TomatoBoost.pbip',dict(version='1.0',artifacts=[dict(report=dict(path='TomatoBoost.Report'))],settings=dict(enableAutoRecovery=True)))
(H/'measures.dax').write_text('\n'.join(f'{k} = {v}' for k,v in MEAS.items()))
