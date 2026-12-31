"""Render the review summary and retain complete submitted evidence in the ledger."""

from learning import worksheet

def _brief(value, limit=180):
    line = ' '.join(value.split())
    return line if len(line) <= limit else line[:limit - 1].rstrip() + '…'


def _record_result(entry, action, key, outcomes, tests):
    if action in ('reject', 'defer'):
        entry['state'] = {'reject': 'rejected', 'defer': 'deferred'}[action]
    elif outcomes:
        case, test = outcomes[key], tests[key]
        fixed = case['status'] == 'resolved' and test['before'] == 'fail' and test['after'] == 'pass'
        entry.update(test=test, reassessment=case, state='reported fixed' if fixed else 'open')
    else:
        entry['state'] = 'open'


def _entries(findings, decisions, outcomes, tests):
    entries, merges = {}, {}
    for key, item in findings.items():
        decision = decisions[key]
        entry = entries[key] = dict(finding=item, challenge=decision)
        if decision['decision'] == 'merge':
            merges[key] = decision['into']
            decision = decisions[decision['into']]
        _record_result(entry, decision['decision'], key, outcomes, tests)

    # Any open check keeps the entire group open, regardless of input order.
    for key, target in merges.items():
        if entries[key]['state'] == 'open':
            entries[target]['state'] = 'open'
    for key, target in merges.items():
        entries[key]['state'] = entries[target]['state']
    return entries


def _describe(key, entry):
    item, decision = entry['finding'], entry['challenge']
    action = decision['decision']
    if action == 'merge':
        action = 'merged into ' + decision['into']
    lines = [f"{key}  {entry['state'].upper()}  {item['file']}:{item['line']}",
             _brief(item['cause']), f"{action.capitalize()} • {_brief(decision['reason'])}"]
    if entry['state'] in ('open', 'deferred'):
        if decision['decision'] != 'merge':
            lines.append('Proposed fix • ' + _brief(item['fix']))
        lines.append('Retest • ' + _brief(item['retest']))
    if 'test' in entry:
        test = entry['test']
        label = ('Shared check ' + test['shared_with'] if 'shared_with' in test else _brief(test['platform']))
        lines.append(f"{label} • {test['before']} → {test['after']} • "
                     + _brief(entry['reassessment']['reason']))
    return '\n'.join(lines)


def _platforms(tests):
    platforms = sorted({t['platform'] for t in tests.values()
                        if 'platform' in t and t['after'] != 'not-run'})
    return ('Reported candidate test platforms • ' + (', '.join(map(_brief, platforms)) or 'none')
                 + '. Other platforms unverified.')


def _scope(context, final, tested, tests):
    scope = [('Extended' if context['extended'] else 'Standard') + ' review • ' + _brief(context['scope'])]
    host = context['platform']
    scope.append('Snapshot on ' + host + (' • Unix execute permissions unverified.' if host == 'Windows'
                 else ' • Owner execute bit recorded. Other permissions unverified.'))
    if context['excluded']:
        scope.append(f"Excluded paths • {len(context['excluded'])} (see ledger.json)")
    for i, review in enumerate(context["reviews"], 1):
        scope.append(f"Review {i} verdict • {_brief(review['verdict'])}")
        scope.append(f"Review {i} limits • {_brief(review['limits'])}")
    if final:
        scope.append('Reassessment limits • ' + _brief(final['limits']))
        scope.append('Reassessment verdict • ' + _brief(final['verdict']))
    scope.append(_platforms(tests) if tested else 'No repair tests recorded.')
    return scope


def _summary(entries, new, outcomes):
    if new or any(e['state'] in ('open', 'deferred') for e in entries.values()):
        return 'Open work remains'
    if not entries:
        return 'No findings submitted'
    if not outcomes:
        return 'No repairs accepted'
    return 'Review complete • externally reported results'


def write_report(stage, root, findings, decisions, outcomes=None, tests=None, final=None):
    from review_flow import load, save, STEPS

    challenge = root / STEPS[1]
    context = load((challenge if challenge.exists() else stage) / 'context.json')
    entries = _entries(findings, decisions, outcomes, tests)
    for key, entry in entries.items():
        if entry['challenge']['decision'] == 'replace':
            entry['original'] = context['originals'][key]
    latest = final or context['reviews'][-1]
    new = latest.get('new', [])
    additions = {f'N{i}': dict(state='open', issue=issue) for i, issue in enumerate(new, 1)}
    scope = _scope(context, final, outcomes, tests)
    report = [_summary(entries, new, outcomes), '\n'.join(scope)]
    report.extend(_describe(key, entry) for key, entry in entries.items())
    report.extend(f"{key}  OPEN  New issue • {_brief(row['issue'])}" for key, row in additions.items())
    report.append('See ledger.json for full details. RepoCheck does not certify coverage, tests or repairs.')
    save(stage / 'ledger.json', dict(findings=entries, new=new, new_findings=additions,
                                     limits=latest['limits'], verdict=latest['verdict'], context=context))
    save(stage / 'report.txt', '\n\n'.join(report) + '\n')
    save(stage / 'debug-and-learn.md', worksheet(entries, additions))
