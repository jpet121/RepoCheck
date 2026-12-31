# RepoCheck 1.0.0

RepoCheck keeps a local record of a source review. You choose the reviewers, decide which repairs to authorize and run the tests. RepoCheck copies the source, checks the structure of replies and records the evidence. It does not run or upload your code, judge the accuracy of a reply or approve releases. Only public GitHub intake requires a network connection.

## Launcher checks

Every standard and extended review includes launcher coverage in `assessment.json`. Check that the reviewer starts `limits` with **Launchers** and accounts for each supported platform, including a reason when no separate launcher is needed. Request missing coverage before importing a reply. During challenge, check the launch paths against the actual distribution and record overlooked defects as additions. RepoCheck supplies these instructions to reviewers. It does not automatically detect or run launchers.

## First review
Extract the entire archive. Open `dist/RepoCheck.exe` on Windows x64 or `dist/RepoCheck` on Linux x86-64. Keep `_internal` beside it. Both packages include Python and Tk. Windows builds are unsigned. Linux requires compatible glibc. Only desktop mode needs a display.

**Try example** creates a finished review in a new folder. The report shows open work because the example has no real test results. Return **Home** for setup. See **START HERE.txt** for a walkthrough.
Choose a trusted source. Use **Review focus** to describe a specific concern or leave it blank for the full snapshot. Choose **Create workspace** and select a parent folder outside the source. To return later, **Resume review** opens the dated folder containing `01-review`. Use the same operating system and release that created it.

**Before sharing**, inspect hidden files, uncommitted changes, credentials and private data. Never share the entire workspace. RepoCheck provides no execution sandbox.

**Standard** (default) uses one reviewer and a fresh challenger. **Extended** adds a blind second assessment for costly failures, persistent state or heavy workloads. Ask the second reviewer to check failure paths, boundaries and scaling. Start a fresh session with only the 01-independent prompt and three items from 01-review. Supply source/, catalogue-v0.5.md and assessment.json. Withhold the first prompt and answer. RepoCheck records both replies before combining findings. Anyone with workspace access can read the first reply, so enforce independence yourself.

If all requested reviews find nothing, RepoCheck reports scope and limits immediately. This does not verify runtime behavior.

## What to share at each step
**Copy tab** copies text only. Attach the files separately. Keep replies outside the workspace. Use **Paste response** or **Import JSON** for raw UTF-8 JSON without Markdown fences. Keep all IDs and references unchanged. The step selector lets you read earlier steps. Return to the latest step before importing.

| Step | Recipient and material |
|---|---|
| Review the snapshot | First reviewer gets the inspected `01-review` folder only. |
| Blind second review | New reviewer gets the current Instructions and only `source/`, `catalogue-v0.5.md` and `assessment.json` from `01-review`. Never send `01-independent/input.json`. |
| Challenge the findings | Fresh challenger for Standard, second reviewer for Extended. Send the current Instructions, `findings.txt` and `01-review/source`. |
| Repair the copy | Authorized maintainer works from `03-repair/handoff.txt` and edits only `03-repair/candidate`. |
| Record test evidence | Tester uses disposable copies of both versions. Use **Fill template** to record each observed result. |
| Reassess the changes | Fresh reviewer gets the current Instructions, `01-review/source`, `03-repair/candidate`, `03-repair/handoff.txt`, `03-tests/changes.json` and `04-reassess/evidence.json`. |

## Command line
Use ./RepoCheck on Linux, .\RepoCheck.exe in Windows PowerShell or python src/main.py from source. Stop at the first report. Standard skips --extended and independent.json.

Run these examples from the extracted `dist` directory. Replace the example paths with your own. Use a new destination for each review. Reply filenames are examples of files you supply. Keep the working directory fixed or use absolute paths.

    ./RepoCheck demo "Example"
    ./RepoCheck prepare "My project" "Review 1" --extended --scope "Check export and cancellation"
    ./RepoCheck status "Review 1"

Import each response after the reviewer completes that step.

    ./RepoCheck next "Review 1" first.json
    ./RepoCheck next "Review 1" independent.json
    ./RepoCheck next "Review 1" decisions.json

Inspect 03-repair/handoff.txt. Reproduce on a disposable copy of 01-review/source. Apply only authorized edits to 03-repair/candidate. Add focused regression tests. Once edits are complete, record the candidate.

    ./RepoCheck ready "Review 1"
    ./RepoCheck next "Review 1" evidence.json
    ./RepoCheck next "Review 1" reassessment.json

To stop at repair with unresolved work instead, use **Leave open** or run ./RepoCheck ready "Review 1" --leave-open. This is a final report. A zero exit means the command completed. No quality guarantee follows.

## Challenge and repair
Follow the Instructions tab or prompt.txt. Preserve the reference and every ID. Give reasons and get owner review before import.

| Decision | Use |
|---|---|
| accept | Accept the problem and proposed fix. |
| replace | Retain the ID and original in the ledger. Supply a full corrected finding, including file and line. |
| reject | The diagnosis is unsupported. A bad fix alone calls for replace. |
| defer | Keep the problem visible and open without authorizing work. |
| merge | Same root cause. Point into a primary accepted, replaced or deferred ID. No merge chains. |

Example rows inside the decisions object

    "1.1": {"decision":"replace","reason":"Keep first match",
            "replacement":{"file":"index.py","line":4,"cause":"Last match wins",
                           "impact":"Wrong position","fix":"Use setdefault","retest":"Duplicate returns zero"}},

    "2.1": {"decision":"merge","into":"1.1","reason":"Same last-match behavior"}

Reviews use prefixes 1 and 2. Put new causes in additions using the six replacement fields. Import authorizes repairs for these additions, numbered 3.1 onward. Use an empty array otherwise.

Each merged ID needs a retest. Keep separate rows unless one check proves both conditions with identical outcomes. Then record the primary test once. Replace the merged row in tests with a reference and its own observations.

    "2.1": {"shared_with":"1.1","coverage":"The same output also shows the duplicate key retained position zero.","before":"fail","after":"pass"}

Reassess every ID separately. One open condition keeps the group open.

## Evidence and results
1. Keep replies outside the workspace. Edit only 03-repair/candidate during repair. Retry rejected references with the current workspace prompt.
2. Close editors before submitting. RepoCheck rechecks files before publishing each step but cannot lock other programs.
3. **Ready to test** freezes the candidate. Run identical checks on disposable copies of both versions. Record platform, working directory, command and a short observed excerpt. Explain each not-run result.
4. Give a fresh reassessor the listed files. Only a fail-to-pass result and resolved reassessment support **reported fixed**. New concerns stay open as N1, N2 and so on. Address them in another review.
5. If recorded files change, restore them exactly or start over. Review a revised candidate in a new workspace. RepoCheck never stages a release.

The report summarizes each ID. Review ledger.json before sharing original findings, decisions and observations. It may expose private data. Keep external logs separately.

Receipts track stale handoffs and changes to file paths and contents. Linux also checks owner execute bits on local files and Unix ZIP entries. Windows cannot verify Unix permissions. Receipts omit other permissions, ACLs, timestamps and empty directories. They cannot prove identity or test execution. They cannot prevent deliberate replacement.

## Recover a review
| What happened | What to do |
|---|---|
| Import rejected | Check the current Instructions and response form. Correct the JSON or reference and retry the same step. |
| Step saved but refresh failed | Choose **Check files**. If the next step is visible, the previous response was saved. Do not submit it twice. |
| Window closed or process stopped | **Resume review** and verify the latest stage. From the CLI run `./RepoCheck status "Review 1"`. Retry only the unfinished step. If the first stage never committed, use a new workspace. |
| A file is locked or storage is full | Close editors or free space, then check the workspace before retrying. |
| Recorded content changed | Restore the exact recorded files and permissions from a trusted copy. Start a new review if you want to keep the changes. |
| A temporary folder remains after interruption | Treat it as private. It may contain source or replies. Keep the numbered folders intact. Confirm no writer is active and inspect the contents before removing any temporary copy. |

**Leave open** is final. To revisit unfinished repairs after a report, start another review. Finish older reviews with their original release.

## Input limits
- Snapshots allow 10,000 files and 100 MiB. Intake excludes .git metadata. Select a source outside .git and enter paths without adding quotes. Use regular files and portable paths. Links, special files and conflicting spellings like Foo/a and foo/b fail.
- Each ZIP or download allows 100 MiB. ZIPs retain wrapper directories. Limits include 20,000 entries counting directories and 12 MiB of central directory metadata. Preflight uses bundled CPython to read declared metadata.
- Public GitHub URLs fetch the current default branch. Export a ZIP to pin a revision.
- Line citations require UTF-8 without NUL bytes. Submit raw UTF-8 JSON up to 4 MiB. RepoCheck checks evidence form size before repair. Split large reviews and keep observations short to leave room for results.

## Debug and Learn
Open **Debug and Learn** beside Report or read debug-and-learn.md in any final step folder. This read-only worksheet groups linked checks and flags missing evidence, possible regressions and retests. Verify claims against the ledger and external logs.

Define expected results first. Include a working control, interacting options and repeated calls where relevant. Investigate the trigger if the original passes. Flag a possible regression if only the candidate fails. Separate distinct causes and keep tests with the project.

For optional learning, choose **Copy question template** or copy the worksheet’s three template lines. Save at most one new or revised question privately outside the source and workspace. Never copy the report. For example, does delivery resume exactly once after interruption? Compare interrupted and uninterrupted runs.

RepoCheck never reads your notes. Withhold them from blind reviewers. After the challenger drafts decisions, offer one relevant question before import. Require fresh evidence and strengthen the matching retest or review a distinct addition. Keep finished reviews sealed.

## From source
Use Python 3.12 or newer with Tk. Run python -B -m unittest discover -s src -v on a desktop. Tests mock the clipboard and file dialogs. For headless checks run python -B src/test_workflow.py and, from src, python -B -m unittest test_extended. No runtime dependencies outside the standard library.

Build separately on each platform in a virtual environment with PyInstaller 6.22.3. Run python build.py and python smoke.py. The latter exercises the packaged application and executes only the small developer test fixture it creates. Use linux_window.py on X11 or window_test.py on Windows to exercise the packaged window. Build in a fresh source directory. Distribute the entire dist folder with the executable, _internal and both guides. Finish older workspaces in their original release.
