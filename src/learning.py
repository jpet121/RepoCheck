"""Owner-only review notes. Never import another project's results."""
from collections import defaultdict


QUESTION = """- When this applies …
- What previously working behavior could break?
- Check this input and this unaffected control …"""


def _next_step(entry):
    state = entry['state']
    if state == 'rejected':
        return 'Rejected. Keep the decision with the review.'
    if state == 'deferred':
        return 'Deferred. Resolve the uncertainty before proposing a repair.'
    test = entry.get('test')
    if not test or test['before'] == test['after'] == 'not-run':
        return 'Missing evidence. Neither version has a recorded result.'
    return _test_advice(state, test['before'], test['after'])


def _test_advice(state, before, after):
    if before == 'not-run':
        if after == 'fail':
            return 'Candidate failed. Original result missing. Reproduce before assigning a cause.'
        return 'Original result missing. A passing candidate alone cannot establish a fix.'
    if after == 'not-run':
        return 'Candidate result missing. Repeat the original check on the candidate.'
    if before == 'pass':
        if after == 'fail':
            return 'Possible regression. Recheck the previously passing input and a control.'
        return 'Original passed. Check the trigger and assertion before claiming a fix.'
    if after == 'fail':
        return 'Still failing. Trace the first difference from expected behavior.'
    if state == 'open':
        return 'Check passed after failure. Review the open decision and linked conditions.'
    return 'Reported fixed. Keep the regression check with the project.'


def _check_line(key, entry):
    test = entry.get('test', {})
    link = ' (check shared with ' + test['shared_with'] + ')' if 'shared_with' in test else ''
    result = f" • {test['before']} → {test['after']}" if test else ''
    return f"- {key}{link}{result} — {_next_step(entry)}"


def worksheet(entries, new):
    groups = defaultdict(list)
    for key, entry in entries.items():
        row = entry['challenge']
        groups[row['into'] if row['decision'] == 'merge' else key].append(key)

    lines = ['# Debug and Learn', '', 'Owner guidance • optional • visible to anyone with this workspace',
             'Use the report and ledger.json for evidence. These pointers reflect submitted results only.', '']
    for primary, keys in groups.items():
        lines.append('## ' + primary)
        lines.extend(_check_line(key, entries[key]) for key in keys)
        lines.append('')
    if new:
        lines.extend(['New issues • ' + ', '.join(new),
                      'Keep these open. Start a separate scoped review before attempting another repair.', ''])
    elif not groups:
        lines.extend(['No findings submitted. No lesson required.', ''])
    lines.append(f"""## Debug a mismatch
On authorized disposable copies, repeat the same check on both versions.
Record platform, action, expected and observed results, plus one unaffected control.
Change one condition at a time. Separate test mistakes, inherited defects,
intentional compatibility changes and new failures. Keep uncertain causes open.

## Keep one question only if it adds coverage
Copy just the three lines below into a private note outside the workspace and
source. Remove names, paths, IDs, data and secrets. Leave this sealed file alone.

{QUESTION}

Example • When a length limit and a separator interact, can a literal separator
inside a word cause a cut? Compare a word containing it with an exact fit.

After a future challenge draft, offer at most one relevant question before import.
Never give notes to blind reviewers. Require fresh evidence. Strengthen the existing
retest for the same cause or check a distinct addition before authorizing it.
RepoCheck never reads your private notes or updates the catalogue.""")
    return '\n'.join(lines) + '\n'
