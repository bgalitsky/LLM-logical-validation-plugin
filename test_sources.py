import unittest, os
from unittest.mock import patch
import retrieval as r
import validator as v

class Sources(unittest.TestCase):
    def test_changed_document(self):
        with self.assertRaisesRegex(ValueError,'PDF changed'):
            r.official(lambda u: (r.NOTICE+' '+r.PDF).encode() if u==r.COUNCIL else b'changed')

    def test_search_citations(self):
        def request(body):
            self.assertIn('web_search',str(body['tools']))
            return dict(status='completed',output=[dict(content=[dict(type='output_text',text='Summary',
                annotations=[dict(type='url_citation',url='https://example.org/rules.pdf')])])])
        info=r.retrieve(dict(question='Other',answer='Some claim'),[],request)
        self.assertEqual(info['sources'],['https://example.org/rules.pdf'])

    def test_incomplete_search(self):
        info=r.retrieve(dict(question='Other',answer='Example'),[],lambda body: dict(status='completed',output=[]))
        self.assertEqual(info['text'],'')
        self.assertEqual(info['kind'],'unavailable')

    def test_links(self):
        self.assertEqual(r.public_urls(['http://localhost','file:///x','https://x.io/a?key=secret#token',
                     'https://example.org@x.io','https://x.io/a']),['https://x.io/a'])

    def test_candidate_scope_is_separate(self):
        plan=dict(claims=[dict(scope='hse_candidate',day=r.DAY,target=dict(key=r.KEY))],clauses=[])
        r.hse_rules(plan)
        self.assertFalse(plan['clauses'])

    @unittest.skipUnless(os.getenv('TEST_HSE')=='1','optional live HSE document test')
    def test_real_pdf_mock_model(self):
        data=dict(auto=True,question='HSE Dr Sci in Computing publication requirements in 2027?',
          answer='Starting January 1, 2027, a CORE A/A* conference talk is mandatory in addition to the publication minimum.',evidence='')
        def model(prompt,inputs,schema):
            if schema==v.review_schema:
                self.assertEqual(inputs['proofs'][0]['status'],'refuted')
                return dict(answer='Test correction',explanation='Test review')
            self.assertIn(r.DSECTION,inputs['evidence'])
            return dict(claims=[dict(scope=r.SCOPE,day=r.DAY,meaning='Mandatory talk',
                        fragment=data['answer'],target=dict(key=r.KEY,sign='yes'))],clauses=[])
        result=v.validate(data,api=model)
        self.assertEqual(result['decision'],'correct')
        self.assertIn('s4',result['proofs'][0]['opposition'])
        print(result['proofs'])
