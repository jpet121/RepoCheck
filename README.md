# RepoCheck

Track a code review locally from the first finding to a retest, with a record of each decision and the evidence behind each fix.

## What it does

Follow each finding by ID through challenge, repair and reassessment.

For maintainers who work with human or AI reviewers. When a reviewer reports a fix, which test showed the original failure?

## Quick start

Download the Windows x64 or Linux x86-64 package from [Releases](https://github.com/jpet121/RepoCheck/releases/latest). Extract the entire archive.

1. Open `dist/RepoCheck.exe` on Windows or `dist/RepoCheck` on Linux. Keep `_internal` beside it.
2. Choose **Try example** and select a new folder.
3. Open the report and follow a finding back to its test evidence.

## Check the result

The example leaves work open because it has no real test results.

## Limitations

You supply reviewers and run tests yourself. Inspect source for secrets before sharing. Keep the full workspace private.

## Next steps

Read the [full guide](README-original.md) for the CLI, source setup and recovery.
