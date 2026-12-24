import json, secrets, os, getpass, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from validator import validate, MODEL, SWI

TOKEN=secrets.token_hex(16)
slot=threading.BoundedSemaphore(2)
class Handler(BaseHTTPRequestHandler):
    def send_json(self,status,data):
        payload=json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
    def do_POST(self):
        self.connection.settimeout(10)
        if (self.path!='/validate' or self.headers.get('Host')!='127.0.0.1:8765'
            or not secrets.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+TOKEN).encode())):
            return self.send_json(403,dict(error='Check the pairing code in the server window.'))
        if not slot.acquire(False):
            return self.send_json(429,dict(error='Busy. Retry shortly.'))
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=400000:
                raise ValueError('Invalid request size.')
            data=json.loads(self.rfile.read(size))
            result=validate(data,demo=data.get('demo') is True)
        except Exception as e:
            return self.send_json(400,dict(error=str(e)[:600]))
        finally:
            slot.release()
        self.send_json(200,result)

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    if not os.getenv('OPENAI_API_KEY'):
        os.environ['OPENAI_API_KEY']=getpass.getpass('OpenAI API key (hidden, Enter for offline only): ').strip()
    print('ValidLLP4LLM |',MODEL,'|',SWI)
    print('Pairing code:',TOKEN,flush=True)
    print('Keep this window open. Ctrl+C stops the service.',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
