from fastapi.testclient import TestClient
from app import app,has_type
client=TestClient(app)
def test_home(): assert client.get('/').status_code==200
def test_sample():
    r=client.post('/api/run',json=client.get('/api/suite').json()); assert r.status_code==200 and r.json()['passed']==6
def case(**kw): return {'name':'test','method':'GET','path':'/health','status':200,**kw}
def run(c): return client.post('/api/run',json={'cases':[c]})
def test_status_failure(): assert run(case(status=201)).json()['failed']==1
def test_type_failure(): assert 'expected integer' in run(case(fields={'status':'integer'})).json()['results'][0]['failures'][0]
def test_value_failure(): assert run(case(equals={'status':'down'})).json()['failed']==1
def test_type_bool(): assert not has_type(True,'integer') and not has_type(True,'number')
def test_empty(): assert client.post('/api/run',json={'cases':[]}).status_code==422
def test_url_rejected(): assert run(case(path='https://example.com')).status_code==422
def test_limit(): assert client.post('/api/run',json={'cases':[case()]*21}).status_code==422
def test_schema(): assert '/orders' in client.get('/api/fixture-schema').json()['paths']
def test_negative_order(): assert run(case(method='POST',path='/orders',body={'product_id':1,'quantity':0},status=422)).json()['passed']==1

def test_unknown_route(): assert run(case(path='/docs',status=404)).json()['passed']==1

def test_diagnostic_404():
    r=run(case(path='/products/999')).json()['results'][0]; assert 'identifier' in r['suggestions'][0]
def test_diagnostic_schema():
    r=run(case(fields={'status':'integer'})).json()['results'][0]; assert 'schema' in r['suggestions'][0]


def test_frontend_assets():
    html=client.get('/').text
    for path,media in [('/assets/styles.css','text/css'),('/assets/app.js','application/javascript')]:
        assert path in html
        response=client.get(path)
        assert response.status_code==200 and media in response.headers['content-type'] and response.content
