"""Self-contained walkthrough using illustrative observations, never user files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from review_flow import STEPS, prepare, load, pretty, advance, digest, ready, TESTS

NOTE = 'DEMO • simulated evidence. No test was run.'


def demo(root):
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'labels.py'
        path.write_text('def first(items):\n    """Read just one label."""\n    return list(items)[0]\n',encoding='utf-8')
        prepare(str(path),root,NOTE)
    snap = digest((root/STEPS[0]/'repository.json').read_bytes())
    item = dict(file='labels.py',line=3,cause='The function reads all labels to return one.',
                impact='An endless feed never returns.',fix='Read one element only.',
                retest='Supply A then raise on a second read. Expect A. Keep IndexError on empty input.')
    def send(**values):
        advance(root,pretty(values).encode())
    send(snapshot=snap,cases=[dict(id=1,findings=[item])],limits=NOTE,verdict='Prevent the second read.')
    def ref(n):
        return load(root/STEPS[n]/'template.json')['reference']
    send(reference=ref(1),decisions={'1.1':dict(decision='accept',reason='Preserve empty-input behavior.')})
    (root/STEPS[2]/'candidate'/'labels.py').write_text(
        'def first(items):\n    """Read just one label."""\n    for label in items:\n        return label\n    raise IndexError\n',
        encoding='utf-8')
    ready(root)
    send(reference=load(root/TESTS/'template.json')['reference'],tests={'1.1':dict(platform='Illustration',check=item['retest'],
         before='not-run',after='not-run',before_evidence=NOTE,after_evidence=NOTE)})
    send(reference=ref(3),outcomes={'1.1':dict(status='open',reason='Run the regression check first.')},
         new=[],limits=NOTE,verdict='The example remains open until tested.')
