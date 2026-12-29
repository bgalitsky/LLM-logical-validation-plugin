"""One Uvicorn worker behind the existing HTTPS reverse proxy."""
from contextlib import asynccontextmanager
import logging
import io, json, os, threading, zipfile
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, FileResponse
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from hosted import accounts
from validator import validate

HERE=Path(__file__).resolve().parent
BASE='/validllp'
slots=threading.BoundedSemaphore(int(os.getenv('LLP_CONCURRENCY','2')))
class Audit(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    demo:bool=False
    auto:bool=False
    question:str=Field(default='',max_length=2500)
    answer:str=Field(default='',max_length=12000)
    evidence:str=Field(default='',max_length=40000)
    links:list[str]=Field(default_factory=list,max_length=8)

@asynccontextmanager
async def lifespan(app):
    with accounts.database() as db: db.execute('SELECT count(*) FROM users').fetchone()
    validate({},demo=True) # Fail startup if SWI or the proof engine is unavailable.
    yield

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)

@app.middleware('http')
async def headers(request,call_next):
    response=await call_next(request)
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"})
    return response

@app.get(BASE+'/')
def home():
    return FileResponse(HERE/'index.html',media_type='text/html')

@app.get(BASE+'/extension.zip')
def download():
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as out:
        for name in ('manifest.json','capture.js','audit.js','audit.html','style.css'):
            out.write(HERE/'extension'/name,name)
    return Response(buf.getvalue(),media_type='application/zip',
        headers={'Content-Disposition':'attachment; filename="ValidLLP4LLM_Hosted_2.1.0.zip"'})

@app.get(BASE+'/health')
def health():
    return {'status':'ok','version':'2.1.0','live_configured':bool(os.getenv('OPENAI_API_KEY','').strip())}

def error(status,message):
    return JSONResponse({'error':message},status_code=status)

@app.post(BASE+'/api/validate')
async def audit(request:Request):
    auth=request.headers.get('authorization','')
    if not auth.startswith('Bearer ') or accounts.check(auth[7:])!=200:
        return error(401,'Invalid or revoked access token.')
    if request.headers.get('content-type','').split(';')[0].strip().lower()!='application/json':
        return error(415,'Send JSON.')
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>400000:return error(413,'Request too large.')
        raw.extend(chunk)
    try:
        payload=Audit.model_validate_json(bytes(raw))
    except ValidationError:
        return error(422,'Invalid input. Check field types, lengths and link count.')
    if not payload.demo:
        if not payload.answer.strip() or any(len(url)>1500 for url in payload.links):
            return error(422,'Select an answer and check link lengths.')
        if payload.evidence.strip()==payload.answer.strip():
            return error(422,'Provide independent evidence or leave it empty.')
        if not os.getenv('OPENAI_API_KEY','').strip():
            return error(503,'Live validation is not configured. Try the server demo.')
    if not slots.acquire(blocking=False):return error(503,'Server busy. Try again later.')
    try:
        status=accounts.check(auth[7:],charge=not payload.demo)
        if status==429:return error(429,'Daily validation limit reached. Quota resets at midnight UTC.')
        if status!=200:return error(401,'Account revoked.')
        result=await run_in_threadpool(validate,payload.model_dump(),demo=payload.demo)
        if result['review']['answer'].startswith('Review unavailable.'):
            result['review']['explanation']='Model review unavailable. Inspect the proof.'
        return result
    except ValueError as exc:
        category=next((name for name in (
            'OpenAI HTTP','OpenAI refused','Invalid atom','Invalid date','Invalid polarity',
            'Claim fragment missing','Unmatched evidence quote','Rule too long',
            'Select a shorter answer','SWI-Prolog failed','Incomplete audit'
        ) if str(exc).startswith(name)), 'Invalid validation plan')
        logging.getLogger('uvicorn.error').warning(
            'Validation failed: %s question=%d answer=%d evidence=%d links=%d',
            category,len(payload.question),len(payload.answer),len(payload.evidence),len(payload.links))
        if str(exc).startswith('OpenAI HTTP'):
            return error(502,'OpenAI request failed. Ask the administrator to check model access and quota.')
        return error(422,'Validation failed: '+category)
    except Exception as exc:
        logging.getLogger('uvicorn.error').error('Validator failure: %s',type(exc).__name__)
        return error(502,'Validation service could not complete this request.')
    finally:
        slots.release()
