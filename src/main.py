"""RepoCheck desktop and command line."""
import argparse
import sys
from pathlib import Path
from review_flow import VERSION, DEFAULT_SCOPE, prepare, current, _advance_file, steps, ready
from guidance import guidance
from example import demo


def _arguments(argv):
    parser = argparse.ArgumentParser(description='RepoCheck • local engineering reviews')
    parser.add_argument('--version',action='version',version='RepoCheck '+VERSION)
    commands = parser.add_subparsers(dest='op',required=True)

    def command(name, help_text, run, *paths):
        sub = commands.add_parser(name, help=help_text)
        sub.set_defaults(run=run)
        for path in paths:
            sub.add_argument(path, type=Path)
        return sub

    init = command('prepare', 'Copy a file, folder, ZIP or public GitHub repository',
                   lambda a: prepare(a.source, a.workspace, a.scope, extended=a.extended))
    init.add_argument('source')
    init.add_argument('workspace', type=Path)
    init.add_argument('--extended', action='store_true', help='Add a blind second review before challenge')
    init.add_argument('--scope', default=DEFAULT_SCOPE)
    command('next', 'Import the response to the current step',
            lambda a: _advance_file(a.workspace, a.response), 'workspace', 'response')
    command('status', 'Verify recorded hashes and show progress', None, 'workspace')
    record = command('ready', 'Record the candidate for tests or leave repairs open',
                     lambda a: ready(a.workspace, leave_open=a.leave_open), 'workspace')
    record.add_argument('--leave-open', action='store_true', help='Finish with unresolved repairs, even if unchanged')
    command('demo', 'Create a finished illustrative workspace in a new folder', lambda a: demo(a.workspace), 'workspace')
    return parser.parse_args(argv)


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if stream and not stream.isatty() and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    if not argv:
        from desktop import launch
        return launch()
    args = _arguments(argv)
    try:
        if args.run:
            args.run(args)
        _status(args.workspace)
        return 0
    except Exception as exc:
        print('Stopped:',exc,file=sys.stderr)
        return 1


def _status(root):
    folder, done = current(root)
    print('Report' if done else 'Next step',folder/('report.txt' if done else 'prompt.txt'))
    print(guidance(folder.name,done,'01-independent' in steps(root)))
    if not done and folder.name=='03-repair':
        print('Run ready WORKSPACE after edits. To finish without testing, run ready WORKSPACE --leave-open.')


if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
