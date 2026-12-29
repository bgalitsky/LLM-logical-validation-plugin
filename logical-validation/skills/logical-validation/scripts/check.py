"""Validate a plan, compile it to a labeled logic program and prove each claim."""
import datetime, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

def check(ok, message):
    if not ok:
        raise SystemExit('Rejected: ' + message)

def atom(x):
    check(isinstance(x, str) and re.fullmatch('[a-z][a-z0-9_]{0,79}', x), f'invalid identifier {x!r}')
    return x

def prop(item, lit):
    d = item['day']
    check(type(d) is int and (d == 0 or 10000101 <= d <= 99991231), f'invalid day {d!r}')
    if d:
        try:
            datetime.date(d // 10000, d // 100 % 100, d % 100)
        except ValueError:
            check(False, f'invalid day {d}')
    check(lit['sign'] in ('yes', 'no'), 'sign must be yes or no')
    return (atom(item['scope']), d, lit['sign'], atom(lit['key']))

def parse(data):
    claims, clauses = data['plan']['claims'], data['plan']['clauses']
    check(1 <= len(claims) <= 24 and len(clauses) <= 80, 'need 1-24 claims and at most 80 clauses')
    queries, rules = [], []
    for i, c in enumerate(claims, 1):
        check(c['fragment'].strip() and c['fragment'] in data['answer'], f'claim {i} fragment is not in the answer')
        queries.append(prop(c, c['target']))
    for i, c in enumerate(clauses, 1):
        check(c['quote'].strip() and c['quote'] in data['evidence'], f's{i} quote is not in the evidence')
        check(len(c['body']) <= 6, f's{i} has more than 6 premises')
        rules.append((prop(c, c['head']), [prop(c, b) for b in c['body']]))
    return queries, rules

def program(queries, rules):
    lines = [(Path(__file__).parent / 'engine.pl').read_text(encoding='utf8')]
    term = lambda p: 'prop(%s,%d,%s,%s)' % p
    for i, (s, d, sign, key) in enumerate(queries, 1):
        lines.append(f'query({i},{s},{d},{sign},{key}).')
    for i, (head, body) in enumerate(rules, 1):
        s, d = head[:2]
        label = (f'lab(time({d},{d}),space({s}),w(actual),src(s{i},1.0),'
                 f'arg(support,1,[s{i}],[]),prob(1.0,1.0),res(1))')
        goals = ','.join(f'pos({term(b)})' for b in body)
        lines.append(f'rule({label},{term(head)},[{goals}]).' if body else f'fact({label},{term(head)}).')
    return '\n'.join(lines) + '\n'

def solve_prolog(swipl, queries, rules):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'audit.pl'
        path.write_text(program(queries, rules), encoding='utf8')
        r = subprocess.run([swipl, '-q', '-f', 'none', '--stack-limit=128m', '-s', str(path)],
                           capture_output=True, timeout=30, cwd=folder)
        check(r.returncode == 0 and b'ERROR:' not in r.stderr, 'SWI-Prolog failed: ' + r.stderr.decode(errors='replace')[:500])
        return [row['status'] for row in json.loads(r.stdout)]

def solve_python(queries, rules):
    proved, grew = set(), True
    while grew:
        grew = False
        for head, body in rules:
            if head not in proved and all(b in proved for b in body):
                proved.add(head)
                grew = True
    out = []
    for s, d, sign, key in queries:
        yes = (s, d, sign, key) in proved
        no = (s, d, 'no' if sign == 'yes' else 'yes', key) in proved
        out.append('conflict' if yes and no else 'supported' if yes else 'refuted' if no else 'unknown')
    return out

if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    queries, rules = parse(data)
    swipl = shutil.which('swipl')
    statuses = solve_prolog(swipl, queries, rules) if swipl else solve_python(queries, rules)
    print(json.dumps({'engine': 'SWI-Prolog' if swipl else 'Python fallback (no SWI-Prolog)',
                      'results': [{'id': i, 'status': s, 'meaning': c['meaning']}
                                  for i, (s, c) in enumerate(zip(statuses, data['plan']['claims']), 1)]},
                     ensure_ascii=False, indent=2))
