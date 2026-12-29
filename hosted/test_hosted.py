import io, os, tempfile, unittest, zipfile
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from fastapi.testclient import TestClient
from hosted import accounts, api

class Hosted(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,LLP_DB=tmp.name+'/db',OPENAI_API_KEY='')
        env.start()
        self.addCleanup(env.stop)
        token=accounts.issue('demo',1)
        self.headers={'Authorization':'Bearer '+token}
        self.url='/validllp/api/validate'
        self.client=TestClient(api.app)
        self.addCleanup(self.client.close)

    def send(self,**payload):
        return self.client.post(self.url,headers=self.headers,json=payload)

    def test_demo_and_revocation(self):
        self.assertEqual(self.client.post(self.url,json={'demo':True}).status_code,401)
        for _ in range(2):
            r=self.send(demo=True)
            self.assertEqual(r.json()['proofs'][0]['status'],'refuted')
            self.assertEqual(r.headers['cache-control'],'no-store')
        accounts.revoke('demo')
        self.assertEqual(self.send(demo=True).status_code,401)

    def test_malformed(self):
        self.assertEqual(self.send(demo='false').status_code,422)
        self.assertEqual(self.send(prolog='arbitrary').status_code,422)
        self.assertEqual(self.send(answer='x'*12001).status_code,422)
        self.assertEqual(self.send(answer='x'*400001).status_code,413)
        self.assertEqual(self.send(answer='Test').status_code,503)

    def test_quota(self):
        with patch.dict(os.environ,OPENAI_API_KEY='mock'),patch.object(api,'validate',return_value={'review':{'answer':'done'}}):
            self.assertEqual(self.send(answer='test').status_code,200)
            self.assertEqual(self.send(answer='test').status_code,429)
            self.headers={'Authorization':'Bearer '+accounts.issue('other',1)}
            self.assertEqual(self.send(answer='test').status_code,200)

    def test_race(self):
        token=accounts.issue('test',2)
        with ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(lambda _:accounts.check(token,True),range(10))).count(200),2)

    def test_package(self):
        self.assertEqual(self.client.get('/').status_code,404)
        self.assertEqual(self.client.get('/validllp/health').json()['version'],'2.1.0')
        package=self.client.get('/validllp/extension.zip')
        with zipfile.ZipFile(io.BytesIO(package.content)) as z:
            self.assertIn(b'https://app.knowledge-trail.com/validllp/api/validate',z.read('audit.js'))
            self.assertNotIn(b'127.0.0.1',z.read('audit.js'))
            self.assertNotIn('validator.py',z.namelist())
