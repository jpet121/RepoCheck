"""Sharing instructions for each stage."""


def guidance(stage, done, extended):
    if done:
        return 'Check report.txt for open work and limits. See Debug and Learn for suggested retests.'
    if stage == '01-review':
        return 'Check for secrets, including hidden files. Share only 01-review with the first reviewer. Save replies outside the workspace.'
    if stage == '01-independent':
        return ('Use a fresh reviewer. Share only this prompt plus source/, catalogue-v0.5.md and assessment.json from 01-review. Exclude the first prompt. Never share the '
                '01-independent folder. Its input.json contains the first reply.')
    if stage == '02-challenge':
        reader = 'Continue with the second reviewer.' if extended else 'Start with a fresh reviewer.'
        return reader + ' Share only this prompt, findings.txt and 01-review/source. Check decisions before importing.'
    if stage == '03-repair':
        return ('Read the Repair plan (03-repair/handoff.txt). Edit only 03-repair/candidate. Choose Ready to test '
                'to record your changes, or Leave open to finish with unresolved work.')
    if stage == '03-tests':
        return ('Keep the recorded candidate unchanged. Run checks on disposable copies of '
                '01-review/source and 03-repair/candidate. Enter observed results in the response form.')
    return ('Give a fresh reviewer this prompt, 01-review/source, 03-repair/candidate, '
            '03-repair/handoff.txt, 03-tests/changes.json and 04-reassess/evidence.json. Check for secrets first.')
