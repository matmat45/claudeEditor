"""Who is working on which project right now: one agent per project, whatever the mix of Claude and Antigravity.

    python -m editor claim                 who holds which project (reads Drive; says "free" or who)
    python -m editor claim <project>       take it (the first command of `ready` does this for the project it picks)
    python -m editor claim <project> --release     let it go (also done by `editor close`)
    python -m editor claim <project> --take-over   hold it although another agent's claim looks live (the user said so)

Why (the user, 2026-12-04): "I never thought about working with multiple projects at same time ... one in Claude, one in
pure antigravity, two in Claude, two in pure antigravity, any scenario". The rule "one agent at a time on a project"
was prose; two chats could overwrite each other's rounds and neither would know. A claim is a small file in the project's
Drive working folder, named after who holds it (`CLAIM <agent> <machine> <id>.json`); its modified time is the heartbeat,
refreshed whenever the agent runs `ready`, `checkpoint` or its end-of-turn hook, and a claim silent for 3 hours counts as
gone (a cloud chat ends without saying so). It is a warning, never a lock: the user can always say "take it over".

Two chats on ONE checkout (two Antigravity conversations in the same folder) share a working tree and an index: give the
second its own folder, `git worktree add ../claudeEditor-b -b <branch> origin/main`. Claude cloud chats each have their own.
Nothing in a claim holds a name, an email or a token: the agent, the kind of machine and a short hash.
"""
import hashlib, json, os, socket, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = Path(os.environ.get('CLAUDE_BRAIN_STATE') or Path.home() / '.cache' / 'claude-brain')
TTL_S = 3 * 3600
PREFIX = 'CLAIM '


def agent():
    if os.environ.get('CLAUDE_CODE_REMOTE') or os.environ.get('CLAUDECODE') or os.environ.get('CLAUDE_CODE_ENTRYPOINT'):
        return 'claude-code'
    return os.environ.get('STUDIO_AGENT') or 'antigravity'


def machine():
    try:
        from editor import doctor
        return doctor.machine()
    except Exception:
        return 'unknown'


def ident():
    """who I am: the agent, the kind of machine, and a short hash of this checkout (two chats on one checkout are one holder)"""
    h = hashlib.sha1(f'{socket.gethostname()}|{REPO}'.encode()).hexdigest()[:6]
    return agent(), machine(), h


def _folder(p):
    meta = json.loads((REPO / 'projects' / p / 'project.json').read_text(encoding='utf-8'))
    return (meta.get('drive') or {}).get('work')


def projects(active_only=True):
    out = []
    for f in sorted((REPO / 'projects').glob('*/project.json')):
        try:
            st = json.loads(f.read_text(encoding='utf-8')).get('status') or {}
        except Exception:
            continue
        if active_only and str(st.get('stage', '')).lower().startswith('done'):
            continue
        out.append(f.parent.name)
    return out


_TOUCHED = {}


def _touched(name):
    """when the project's folder last changed in git (seconds): the day in `status.updated` is too coarse to tell two
    projects touched on the same day apart (lesson 82)"""
    if name not in _TOUCHED:
        try:
            import subprocess
            out = subprocess.run(['git', '-C', str(REPO), 'log', '-1', '--format=%ct', '--', f'projects/{name}'],
                                 capture_output=True, text=True, timeout=10).stdout.strip()
            _TOUCHED[name] = int(out) if out else 0
        except Exception:                                          # noqa: BLE001
            _TOUCHED[name] = 0
    return _TOUCHED[name]


def rank(updated, name):
    """sort key for projects in work, newest first when reversed: the date, then the last change in git, then the name.
    The same on every machine and in every list (`ready`, the hooks, `status`): no tie is settled by directory order."""
    return (updated or '', _touched(name), name)


def ordered():
    """the projects in work, the one touched last first (the test project is never one to continue)"""
    rows = []
    for f in (REPO / 'projects').glob('*/project.json'):
        try:
            st = json.loads(f.read_text(encoding='utf-8')).get('status') or {}
        except Exception:
            continue
        if f.parent.name != 'desk-test' and not str(st.get('stage', '')).lower().startswith('done'):
            rows.append((rank(st.get('updated', ''), f.parent.name), f.parent.name))
    return [n for _, n in sorted(rows, reverse=True)]


def _age_s(iso):
    t = datetime.fromisoformat(iso.replace('Z', '+00:00'))
    return (datetime.now(timezone.utc) - t).total_seconds()


def read(p):
    """the claims on one project: [{id, who, since, age_s, live, mine}] (raises when Drive is not signed in)"""
    from pacer import drive
    fid = _folder(p)
    if not fid:
        return []
    me = ident(); out = []
    for f in drive.ls(fid):
        if not f['name'].startswith(PREFIX):
            continue
        a, m, h = (f['name'][len(PREFIX):].rsplit('.json', 1)[0].split(' ') + ['?', '?', '?'])[:3]
        age = _age_s(f['modifiedTime'])
        out.append(dict(id=f['id'], agent=a, machine=m, host=h, since=f['modifiedTime'], age_s=age, live=age < TTL_S,
                        mine=(a, m, h) == me))
    return out


def _cache(claims_by_project):
    """what the hooks read between messages (no network there)"""
    me = '-'.join(ident())
    rows, mine = {}, []
    for p, cl in claims_by_project.items():
        for c in cl:
            if c['mine']:
                mine.append(p)
            if not c['mine'] and c['live']:
                rows[p] = dict(agent=c['agent'], machine=c['machine'], since=c['since'], age_min=int(c['age_s'] // 60),
                               live=True, session='-'.join((c['agent'], c['machine'], c['host'])))
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        (STATE / 'claims.json').write_text(json.dumps(dict(session=me, time=time.time(), mine=mine, claims=rows)))
    except OSError:
        pass


def status(quiet=False):
    got = {}
    for p in projects():
        try:
            got[p] = read(p)
        except Exception as e:                                      # noqa: BLE001
            if not quiet:
                print(f'claims unknown ({str(e)[:80]}): Drive is not signed in here (python -m editor ready)')
            return None
    _cache(got)
    if not quiet:
        for p, cl in got.items():
            live = [c for c in cl if c['live']]
            if not live:
                print(f'■ {p}: free' + (f' ({len(cl)} old claim(s) expired)' if cl else ''))
            for c in live:
                print(f"■ {p}: held by {c['agent']} on {c['machine']} since {c['since'][11:16]} UTC, seen {int(c['age_s'] // 60)} min ago"
                      + ('  (this checkout)' if c['mine'] else ''))
    return got


def take(p, doing='', force=False, release_others=True):
    """hold the project: (True, []) or (False, [the live claims of others]); the heartbeat of mine is refreshed"""
    from pacer import drive
    fid = _folder(p)
    if not fid:
        return True, []                                            # a project without a Drive folder cannot be claimed
    cl = read(p)
    others = [c for c in cl if c['live'] and not c['mine']]
    if others and not force:
        return False, others
    me = ident(); name = f'{PREFIX}{me[0]} {me[1]} {me[2]}.json'
    for c in cl:
        if c['mine'] or not c['live']:
            try:
                drive.delete(c['id'])                              # my old file, or an expired claim of anybody: tidy
            except Exception:                                      # noqa: BLE001
                pass
    branch = os.popen(f'git -C "{REPO}" rev-parse --abbrev-ref HEAD 2>/dev/null').read().strip()
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as t:
        json.dump(dict(project=p, agent=me[0], machine=me[1], host=me[2], branch=branch, doing=doing,
                       taken=datetime.now(timezone.utc).isoformat(timespec='seconds')), t)
    try:
        drive.upload(t.name, fid, name, 'application/json')
    finally:
        os.unlink(t.name)
    if release_others:
        for other in projects():                                   # one project at a time per checkout
            if other != p:
                release(other, quiet=True)
    try:
        status(quiet=True)                                         # the cache the hooks read between messages (no network there)
    except Exception:                                              # noqa: BLE001
        pass
    return True, []


def release(p, quiet=False):
    try:
        for c in read(p):
            if c['mine']:
                from pacer import drive
                drive.delete(c['id'])
                if not quiet:
                    print(f'released {p}')
    except Exception:                                              # noqa: BLE001
        pass


def refresh(p):
    """the heartbeat: renew my claim on p when I hold one (called by ready and the end-of-turn hook; quiet, never raises)"""
    try:
        if any(c['mine'] for c in read(p)):
            take(p, release_others=False)
    except Exception:                                              # noqa: BLE001
        pass


def pick(preferred):
    """"continue" with several projects: the one touched last that no other agent holds right now"""
    for p in ordered():
        try:
            if not [c for c in read(p) if c['live'] and not c['mine']]:
                return p
        except Exception:                                          # noqa: BLE001
            return preferred
    return preferred


def heartbeat(max_age_s=900):
    """called at the end of a turn: renew my claims when the cache is older than 15 min (one or two Drive calls, rarely)"""
    try:
        c = json.loads((STATE / 'claims.json').read_text())
    except Exception:
        return
    if time.time() - c.get('time', 0) < max_age_s or not c.get('mine'):
        return
    for p in c['mine']:
        refresh(p)
    status(quiet=True)


def message(p, others):
    o = others[0]
    return (f"{p} is held by {o['agent']} on {o['machine']} (since {o['since'][11:16]} UTC, seen {int(o['age_s'] // 60)} min ago). "
            'Two agents on one project overwrite each other\'s rounds. Ask the user: work on another project, wait, or '
            f'take it over (`python -m editor claim {p} --take-over`) if that chat is closed.')


def main(argv=None):
    a = list(sys.argv[2:] if argv is None else argv)
    force = '--take-over' in a
    rel = '--release' in a
    names = [x for x in a if not x.startswith('--')]
    if not names:
        return 0 if status() is not None else 1
    p = names[0]
    if not (REPO / 'projects' / p / 'project.json').exists():
        print(f'no project {p}'); return 1
    try:
        if rel:
            release(p); return 0
        ok, others = take(p, force=force)
    except Exception as e:                                         # noqa: BLE001
        print(f'could not reach Drive ({str(e)[:80]}): sign in first (python -m editor ready)'); return 1
    if not ok:
        print('! ' + message(p, others)); return 3
    print(f'holding {p} (a claim in its Drive working folder; it expires after 3 hours without a heartbeat)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
