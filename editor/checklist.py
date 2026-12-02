"""The setup checklist: what this machine and agent need before work, in plain words.

    python -m editor checklist [--json]

The user (2026-12-02): "a dedicated chat to open and ask for the setup, and it guides me and makes sure everything is
ready, so I can open another chat and start working normally". The `setup` skill runs this, walks the user through each
missing item, and runs it again until everything needed is ready. `python -m editor doctor` is the detailed version.

Groups: ready · needed now (the core work stops without it) · needed for some steps · optional. Each missing item
says why in one line, who does it (you / me), and how. Nothing here wakes a sleeping Studio.
"""
import importlib, json, os, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def _ok(cmd, timeout=60):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).returncode == 0
    except Exception:
        return False


def items():
    from . import doctor as D
    where, claude = D.machine(), D.is_claude()
    persistent = where != 'claude-cloud'
    out = []

    def add(group, ok, name, why, how=''):
        out.append(dict(group=group if not ok else 'ready', ok=bool(ok), name=name, why=why, how='' if ok else how))

    # the repo itself
    _ok(['git', '-C', REPO, 'fetch', '-q', 'origin', 'main'], 120)
    current = _ok(['git', '-C', REPO, 'merge-base', '--is-ancestor', 'origin/main', 'HEAD'])
    add('now', current, 'the latest brain (main)', 'every lesson and tool so far',
        'me: git pull (or merge the working branch into main), then start again')
    pushes = _ok(['git', '-C', REPO, 'ls-remote', '--exit-code', 'origin', 'HEAD'], 60) and \
        (where == 'claude-cloud' or _ok(['gh', 'auth', 'status'], 30))
    add('now', pushes, 'GitHub (saving the brain)', 'each checkpoint is merged into main so the next session finds it',
        'you: sign in once on this machine: gh auth login (I will show you how)' if persistent else 'the cloud session provides it')
    # software
    miss = []
    for m in D.PY:
        try:
            importlib.import_module(m)
        except Exception:
            miss.append(m)
    add('now', not miss, 'Python packages', 'voice, picture and sound tools', 'me: bash setup.sh' + (f' (missing: {", ".join(miss)})' if miss else ''))
    add('now', shutil.which('ffmpeg') and shutil.which('node') and os.path.isdir(os.path.join(REPO, 'motion', 'node_modules')),
        'ffmpeg, Node and the picture engine', 'every render', 'me: bash setup.sh')
    add('now', os.path.isdir(os.path.join(REPO, '.agents', 'skills')), 'skills visible to every agent',
        'Antigravity finds the skills there', 'me: python -m editor selftest --fix')
    # accounts
    drive = False
    try:
        from pacer import drive as DR
        drive = bool(DR.token())
    except Exception:
        pass
    add('now', drive, 'Google Drive', 'your takes, references, inbox and every delivery live there',
        'you: open a sign-in link and paste the code it shows (about a minute); me: start it')
    colab = False
    try:
        from . import colab_gpu as CG
        if CG.installed():
            r = subprocess.run(['colab', 'usage'], capture_output=True, text=True, timeout=60, env=CG.env(), stdin=subprocess.DEVNULL)
            colab = 'balance' in (r.stdout + r.stderr).lower()
    except Exception:
        pass
    add('steps', colab, 'Google Colab (GPU builds)', 'picture builds and AI models run on Colab GPUs',
        'me: restore it from your Studio (Claude cloud) or start a sign-in; you: open the link and paste the code' if not persistent
        else 'you: open the sign-in link and paste the code (once on this machine)')
    if where == 'claude-cloud':
        lit = os.path.exists(os.path.expanduser('~/.lightning/login.json'))
        add('steps', lit, 'Lightning (your Studio)', 'scores, YouTube downloads, Antigravity jobs and the inbox scout run on your Studio',
            'you: approve a Lightning sign-in link and paste the code (lasts 7 days on this machine)')
        alive = False
        try:
            from . import bridge
            alive = bool(bridge.status().get('alive_now'))
        except Exception:
            pass
        out.append(dict(group='info', ok=True, name='the Studio', why='awake now' if alive else 'asleep: it starts by itself when a step needs it (about 3 min)', how=''))
    else:
        add('steps', shutil.which('yt-dlp') or os.path.exists(os.path.expanduser('~/.local/bin/yt-dlp')), 'yt-dlp (downloads)',
            'YouTube and other links for references, drills and the scout', 'me: bash setup.sh')
        try:
            from score import libs as SL
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                libs = SL.check()
        except Exception:
            libs = False
        add('steps', libs, 'instrument libraries (scores)', 'the strings and the grand piano the scores are played on',
            'me: python -m score.libs (about 6.4 GB, once; I will ask before downloading)')
        try:
            from . import scout
            up = scout.running()
        except Exception:
            up = False
        add('optional', up, 'the inbox scout', 'mark videos, pictures and sounds before they go into the inbox',
            'me: python -m editor.scout install (Studio) or serve it on this computer when you want it')
    # keys and extras
    D.load_env()
    for k, what, how, _ in D.CREDS:
        add('optional', bool(os.environ.get(k)), k.replace('_API_KEY', '').title() + ' key', what,
            'asked when a step needs it' + (' (secure form, never chat)' if claude else ' (.env on this machine)') + f'; get it: {how}')
    if drive:
        try:
            from . import studio_layout as SL
            extra, missing = SL.check(); fine = not extra and not missing
        except Exception:
            fine, extra, missing = False, ['(could not read Drive)'], []
        add('now', fine, 'your Drive Studio folder matches its READ ME', 'every folder there is explained to you and to any agent',
            f"me: describe {extra or missing} in editor/studio_layout.py, then python -m editor.studio_layout write")
    try:
        from pacer import drive_auth
        own = os.path.exists(drive_auth.TOKEN)
    except Exception:
        own = False
    add('optional', own, 'Drive on your own Google client', 'removes the occasional Drive delays (a shared Google quota)',
        'you: about 5 minutes in Google Cloud (docs/environment.md → Google Drive → own client)')
    try:
        from . import selftest
        probs = selftest.run(quick=True)
    except Exception as e:
        probs = [str(e)]
    add('now', not probs, 'repo health', 'no stale guide or broken path to mislead an agent',
        'me: python -m editor selftest, then fix' + (f' ({len(probs)} problem(s))' if probs else ''))
    return dict(machine=where, agent='Claude Code' if claude else 'another agent (Antigravity …)', items=out)


def main(argv=None):
    data = items()
    if argv and '--json' in argv:
        return print(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"Setup checklist · machine: {data['machine']} · agent: {data['agent']}")
    for g, title in [('ready', 'READY'), ('now', 'NEEDED NOW'), ('steps', 'NEEDED FOR SOME STEPS'), ('optional', 'OPTIONAL'), ('info', 'GOOD TO KNOW')]:
        rows = [i for i in data['items'] if i['group'] == g]
        if rows:
            print(f'\n{title} ({len(rows)})')
            for i in rows:
                mark = '✓' if g == 'ready' else ('·' if g == 'info' else '✗')
                print(f"  {mark} {i['name']} — {i['why']}" + (f"\n      → {i['how']}" if i['how'] else ''))
    need = [i for i in data['items'] if i['group'] == 'now']
    print('\n' + ('Ready to work.' if not need else f'{len(need)} thing(s) needed before work (see NEEDED NOW).'))


if __name__ == '__main__':
    main(sys.argv[1:])
