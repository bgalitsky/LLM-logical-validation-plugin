"""Exercise the API over HTTPS with a demo request without exposing tokens in command history."""
import getpass,json,urllib.request,sys
class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None
base='https://app.knowledge-trail.com/validllp/'
if '--local' in sys.argv:
    base='http://127.0.0.1:18765/validllp/'
client=urllib.request.build_opener(Direct)
with client.open(base+'health',timeout=15) as res:
    print(json.load(res))
token=getpass.getpass('Personal validator token: ').strip()
req=urllib.request.Request(base+'api/validate',b'{"demo":true}',
    {'Authorization':'Bearer '+token,'Content-Type':'application/json'})
with client.open(req,timeout=20) as res:
    result=json.load(res)
statuses=[row['status'] for row in result['proofs']]
if statuses!=['refuted','supported','supported']:
    raise SystemExit('Unexpected demo result')
print('Server demo passed',statuses)
