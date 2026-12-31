"""Invoke the packaged CLI in an isolated temporary directory."""
from pathlib import Path
import tempfile,subprocess,sys
exe=Path('dist/RepoCheck.exe' if sys.platform=='win32' else 'dist/RepoCheck').resolve()
with tempfile.TemporaryDirectory(dir='.') as d:
 root=Path(d)/'project Ω'
 for args in [['--version'],['demo',root],['status',root]]:
  subprocess.run([exe,*args],check=True)
 notes=(root/'05-report/debug-and-learn.md').read_text(encoding='utf8')
 assert 'Missing evidence' in notes and 'labels.py' not in notes
 assert 'Open work' in (root/'05-report/report.txt').read_text(encoding='utf8')
 print('PASS packaged demo, status, Unicode path and unverified outcome')

# Closed-loop fixture. Execute only these developer-supplied test functions.
import json, platform, re, runpy
with tempfile.TemporaryDirectory(dir='.') as d:
    tmp=Path(d)
    root=tmp/'extended'
    source=tmp/'depot.py'
    original = b"""def forward(events, cursor, send):
    for i, item in enumerate(events):
        if i < cursor[0]:
            continue
        cursor[0] = i+1
        if item:
            send(item)

def index(codes):
    return {code:i for i,code in enumerate(codes)}
"""
    source.write_bytes(original)
    def run(op,*args):
        subprocess.run([exe,op,*args],check=True)
    def submit(doc):
        reply=tmp/'reply.json'
        reply.write_text(json.dumps(doc),encoding='utf8')
        run('next',root,reply)
    def template(name):
        return json.loads((root/name/'template.json').read_bytes())
    def issue(line,cause,fix,retest):
        return dict(file='depot.py',line=line,cause=cause,impact='Incorrect mirror result',fix=fix,retest=retest)
    def review(name,items):
        prompt=(root/name/'prompt.txt').read_text(encoding='utf8')
        snap=re.search('snapshot ID: ([a-f0-9]{64})',prompt)[1]
        submit(dict(snapshot=snap,cases=[dict(id=1,findings=items)],limits='Packaged fixture',verdict='Check dispatch'))
    run('prepare',source,root,'--extended')
    for workspace in (root, tmp/'standard'):
        if workspace != root:
            run('prepare',source,workspace)
        packet=workspace/'01-review'
        assert 'assessment.json' in (packet/'prompt.txt').read_text(encoding='utf8')
        checks=' '.join(json.loads((packet/'assessment.json').read_bytes())['checks'])
        for term in ('Launchers','limits','Start.sh','Start.cmd','Start.command','not needed','unverified','paths with spaces'):
            assert term in checks, term
    print('PASS standard and extended launcher coverage')

    empty=issue(6,'Drops empty bytes','Send all payloads','Empty reaches send')
    first=issue(10,'Last occurrence wins','Sort input','Duplicate at 0')
    retry=issue(5,'Advances before success','Advance after send','Failed send leaves position unchanged')
    review('01-review',[empty,first])
    review('01-independent',[empty])
    doc=template('02-challenge')
    doc['decisions']={'1.1':dict(decision='accept',reason='Required tombstone'),
        '1.2':dict(decision='replace',reason='Keep original order',replacement=first|dict(fix='Use setdefault')),
        '2.1':dict(decision='merge',reason='Same filter',into='1.1')}
    doc['additions']=[retry]
    submit(doc)
    candidate=root/'03-repair/candidate/depot.py'
    repaired = b"""def forward(events, cursor, send):
    for i, item in enumerate(events):
        if i < cursor[0]:
            continue
        send(item)
        cursor[0] = i+1

def index(codes):
    positions = {}
    for i,code in enumerate(codes):
        positions.setdefault(code,i)
    return positions
"""
    candidate.write_bytes(repaired)
    run('ready',root)
    def observe(path, expected):
        # Test the exact workspace bytes without executing from the workspace.
        data = path.read_bytes()
        if data != expected:
            raise ValueError(f"Unexpected fixture contents in {path.name}")
        with tempfile.TemporaryDirectory(dir=tmp) as scratch:
            fixture = Path(scratch) / "depot.py"
            fixture.write_bytes(data)
            api = runpy.run_path(str(fixture))
        seen=[]
        api['forward']([b''],[0],seen.append)
        cursor=[0]
        attempts=[]
        delivered=[]
        def fail(item):
            attempts.append(item)
            raise ValueError
        try:
            api['forward']([b'x'],cursor,fail)
        except ValueError:
            retry_ok = attempts == [b'x'] and cursor == [0]
        else:
            retry_ok = False
        for _ in range(2):
            api['forward']([b'x'],cursor,delivered.append)
            retry_ok &= delivered == [b'x'] and cursor == [1]
        ordinary=[]
        position=[0]
        api['forward']([b'y'],position,ordinary.append)
        assert ordinary == [b'y'] and position == [1]
        old=api['index'](['a','a'])['a']
        return {'1.1':seen==[b''],'2.1':len(seen)==1,'1.2':old==0,'3.1':retry_ok}
    before,after=observe(source, original), observe(candidate, repaired)
    assert not any(before.values()) and all(after.values())
    doc=template('03-tests')
    assert doc['tests'].keys()==before.keys()
    for key in before:
        print(key,before[key],after[key])
        doc['tests'][key].update(platform=platform.system(),check='smoke.py observe '+key,
            before='fail',before_evidence=str(before[key]),after='pass',after_evidence=str(after[key]))
    doc['tests']['2.1']=dict(shared_with='1.1',coverage='Same delivery list contains exactly the empty byte string',before='fail',after='pass')
    submit(doc)
    doc=template('04-reassess')
    for row in doc['outcomes'].values():
        row.update(status='resolved',reason='Fixture assertion now holds')
    submit(doc|dict(limits='Automated fixture only',verdict='Fixture passed'))
    run('status',root)
    ledger=json.loads((root/'05-report/ledger.json').read_bytes())['findings']
    assert ledger.keys()==before.keys() and all(e['state']=='reported fixed' for e in ledger.values())
    assert ledger['1.2']['original']==first and ledger['1.2']['finding']['fix']=='Use setdefault'
    assert ledger['2.1']['test']['shared_with']=='1.1'
    notes=(root/'05-report/debug-and-learn.md').read_text(encoding='utf8')
    assert 'shared with 1.1' in notes and '## 2.1' not in notes
    assert 'Reported fixed' in notes
    for directory,filename,phrase in [('03-repair','handoff.txt','unaffected control'),
                                      ('03-tests','prompt.txt','expected and actual'),
                                      ('04-reassess','prompt.txt','inherited failures')]:
        assert phrase in (root/directory/filename).read_text(encoding='utf8')
    print('PASS Debug and Learn, grouped checks and regression handoff')
    assert source.read_bytes()==original
    print('PASS packaged extended Depot fixture including replacement, merged retests, new issue and unchanged source')
