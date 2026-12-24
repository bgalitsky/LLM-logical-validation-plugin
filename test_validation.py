import copy, json, unittest, os
from unittest.mock import patch
from validator import ROOT, validate, compile_plan, solve

class Audit(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'example.json').read_text(encoding='utf8'))
        self.plan=self.data.pop('plan')
        self.rules=self.plan['clauses']
    def first(self):
        return solve(compile_plan(self.plan,self.data),3)[0]['status']
    def test_fixture(self):
        self.assertEqual(validate({},True)['decision'],'correct')
    def test_wrong_scope(self):
        del self.rules[:2]
        self.assertEqual(self.first(),'unknown')
    def test_wrong_day(self):
        self.rules[0]['day']=20270102
        self.assertEqual(self.first(),'unknown')
    def test_no_evidence(self):
        self.rules.clear()
        self.assertEqual(self.first(),'unknown')
    def test_conflict(self):
        self.rules.append(dict(self.rules[2],scope=self.rules[0]['scope']))
        self.assertEqual(self.first(),'conflict')
    def test_quote(self):
        self.rules[0]['quote']='invented premise'
        with self.assertRaises(ValueError): self.first()
    def test_injection(self):
        self.rules[0]['head']['key']='x). :- halt. %'
        with self.assertRaises(ValueError): self.first()
    def test_mock_http_roundtrip(self):
        from io import BytesIO
        def reply(value):
            return BytesIO(json.dumps(dict(status='completed',output=[dict(type='message',content=[
                dict(type='output_text',text=json.dumps(value))])])).encode())
        with patch.dict(os.environ,OPENAI_API_KEY='mock'),patch('urllib.request.urlopen',side_effect=[
                reply(self.plan),reply(dict(answer='Corrected',explanation='Witness'))]) as http:
            result=validate(self.data)
            self.assertEqual(result['review']['answer'],'Corrected')
            sent=json.loads(json.loads(http.call_args.args[0].data)['input'])
            self.assertEqual(sent['proofs'][0]['status'],'refuted')
            self.assertEqual(http.call_count,2)
if __name__=='__main__': unittest.main()
