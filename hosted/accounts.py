"""Local administrator CLI. Tokens are displayed once and stored as digests."""
import argparse, datetime, hashlib, os, secrets, sqlite3
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def database():
    path=Path(os.getenv('LLP_DB','/var/lib/validllp/accounts.db'))
    db=sqlite3.connect(path,timeout=5)
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            name TEXT PRIMARY KEY, digest TEXT UNIQUE NOT NULL, daily INTEGER NOT NULL,
            day TEXT NOT NULL DEFAULT '', used INTEGER NOT NULL DEFAULT 0, disabled INTEGER DEFAULT 0)""")
        with db:
            yield db
    finally:
        db.close()

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def issue(name,daily):
    if not 1<=daily<=10000 or not name.strip() or len(name)>80 or not name.isprintable():
        raise ValueError('Invalid account or daily quota')
    token='llp_'+secrets.token_urlsafe(32)
    with database() as db:
        db.execute('INSERT INTO users(name,digest,daily) VALUES(?,?,?)',(name,digest(token),daily))
    return token

def check(token,charge=False):
    if not token.startswith('llp_') or len(token)!=47:
        return 401
    day=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT name,daily,day,used FROM users WHERE digest=? AND disabled=0',
                       (digest(token),)).fetchone()
        if not row:return 401
        name,daily,prev,used=row
        if charge:
            used=used if prev==day else 0
            if used>=daily:return 429
            db.execute('UPDATE users SET day=?,used=? WHERE name=?',(day,used+1,name))
    return 200

def revoke(name):
    with database() as db:
        return db.execute('UPDATE users SET disabled=1 WHERE name=?',(name,)).rowcount

if __name__=='__main__':
    os.umask(0o077)
    cli=argparse.ArgumentParser()
    commands=cli.add_subparsers(dest='op',required=True)
    add=commands.add_parser('issue')
    add.add_argument('name')
    add.add_argument('--daily',type=int,default=20)
    commands.add_parser('revoke').add_argument('name')
    commands.add_parser('list')
    args=cli.parse_args()
    if args.op=='issue':
        try:print(issue(args.name,args.daily))
        except sqlite3.IntegrityError:cli.error('Name taken. Use a new account name for replacement tokens.')
    elif args.op=='revoke':
        if not revoke(args.name):cli.error('Unknown account')
    else:
        with database() as db:
            print('name | daily limit | last UTC day | used | disabled')
            for row in db.execute('SELECT name,daily,day,used,disabled FROM users ORDER BY name'):
                print(' | '.join(map(str,row)))
