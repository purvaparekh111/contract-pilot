from pathlib import Path
from typing import Literal, Any
import time, json
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

app=FastAPI(title='ContractPilot',version='0.2.0')
fixture=FastAPI(title='Fictional catalog fixture',docs_url=None,redoc_url=None,openapi_url=None)

@fixture.get('/health')
def health(): return {'status':'ok'}
@fixture.get('/products/{id}')
def product(id:int):
    if id!=1: raise HTTPException(404,'Product not found')
    return {'id':1,'name':'Desk lamp','price':29.5,'in_stock':True}
class Order(BaseModel):
    product_id: int
    quantity: int=Field(gt=0,le=10)
@fixture.post('/orders',status_code=201)
def order(body:Order):
    if body.product_id!=1: raise HTTPException(404,'Product not found')
    return {'order_id':'demo-001','quantity':body.quantity,'status':'created'}

class Case(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    method:Literal['GET','POST']
    path:str=Field(min_length=1,max_length=100,pattern=r'^/[a-zA-Z0-9/_-]+$')
    body:dict[str,Any]|None=None
    status:int=Field(ge=100,le=599)
    fields:dict[str,Literal['string','integer','number','boolean','object','array']]=Field(default_factory=dict)
    equals:dict[str,Any]=Field(default_factory=dict)

class Suite(BaseModel):
    cases:list[Case]=Field(min_length=1,max_length=20)

def default_cases():
    return [Case(name='Health contract',method='GET',path='/health',status=200,equals={'status':'ok'}),Case(name='Product contract',method='GET',path='/products/1',status=200,fields={'id':'integer','name':'string','price':'number','in_stock':'boolean'}),Case(name='Missing product',method='GET',path='/products/999',status=404),Case(name='Order creation',method='POST',path='/orders',body={'product_id':1,'quantity':2},status=201,equals={'status':'created','quantity':2}),Case(name='Reject invalid quantity',method='POST',path='/orders',body={'product_id':1,'quantity':0},status=422),Case(name='Reject unknown product',method='POST',path='/orders',body={'product_id':9,'quantity':1},status=404)]

def has_type(value,kind):
    if kind=='number': return type(value) in (int,float)
    return type(value) is {'string':str,'integer':int,'boolean':bool,'object':dict,'array':list}[kind]

def diagnose(actual, expected, failures):
    if not failures: return []
    tips=[]
    if actual!=expected:
        if actual==422: tips.append('Inspect request body, required fields and data types.')
        elif actual==404: tips.append('Verify the route and fixture resource identifier.')
        elif actual>=500: tips.append('Inspect exception logs and dependencies.')
        else: tips.append('Compare the actual HTTP status to the intended contract.')
    if any(x.startswith('Field ') for x in failures): tips.append('Inspect the JSON response for schema or value drift.')
    return tips

async def execute(cases):
    results=[]
    # ASGI transport exercises actual HTTP request/response behavior in-process, without external URLs.
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=fixture),base_url='http://fixture.local') as client:
        for case in cases:
            start=time.perf_counter(); response=await client.request(case.method,case.path,json=case.body)
            elapsed=round((time.perf_counter()-start)*1000,2)
            try: payload=response.json()
            except ValueError: payload=response.text[:2000]
            failures=[]
            if response.status_code!=case.status: failures.append(f'Expected HTTP {case.status}; got {response.status_code}')
            for key,kind in case.fields.items():
                if not isinstance(payload,dict) or key not in payload or not has_type(payload[key],kind): failures.append(f'Field {key}: expected {kind}')
            for key,value in case.equals.items():
                if not isinstance(payload,dict) or key not in payload or type(payload[key]) is not type(value) or payload[key]!=value: failures.append(f'Field {key}: expected {json.dumps(value)}')
            results.append({'name':case.name,'method':case.method,'path':case.path,'passed':not failures,'expected_status':case.status,'actual_status':response.status_code,'duration_ms':elapsed,'failures':failures,'response':payload,'suggestions':diagnose(response.status_code, case.status, failures)})
    passed=sum(r['passed'] for r in results)
    return {'total':len(results),'passed':passed,'failed':len(results)-passed,'results':results}

@app.get('/')
def home(): return FileResponse(Path(__file__).parent/'index.html')
@app.get('/api/suite')
def suite(): return {'cases':default_cases()}
@app.post('/api/run')
async def run(suite:Suite): return await execute(suite.cases)
@app.get('/api/fixture-schema')
def schema(): return fixture.openapi()

@app.get('/assets/styles.css', include_in_schema=False)
def stylesheet(): return FileResponse(Path(__file__).parent/'frontend'/'styles.css', media_type='text/css')

@app.get('/assets/app.js', include_in_schema=False)
def javascript(): return FileResponse(Path(__file__).parent/'frontend'/'app.js', media_type='application/javascript')
