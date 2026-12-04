"""The brain loads itself: consulted before acting, closed out before stopping, in every agent, at every message.

    python -m editor brain brief <words...>                    the lessons, rules, library entries and skills that apply
    python -m editor brain hook <claude|antigravity> <Event>   what both agents' hooks run (their JSON arrives on stdin)
    python -m editor brain check                               is it wired? (hook files exist, run, answer in time)

Why (the user, 2026-12-04, after the "Desk check" chat): "the AI often goes against the brain, it does not consult it or
improve or anything ... should I always include in a prompt and every message/reply to look at the brain?" No. What a
chat read at its start is far away by its 500th message (that chat's requests carried 360-640k tokens of context), a
rule in prose depends on the agent remembering it, and the slips of lessons 57, 64, 70, 71 and 72 were all rules the
brain already held. So the brain is pushed, not pulled:

    start of a chat, and after a compaction   the state in a few lines, the first command (`ready`), the rules in force
    every message                              the rules that apply to what was just asked (`brief`), a notice while
                                               `ready` has not run, a warning when another agent holds the project
    before stopping                            if this turn changed files that `checkpoint` has not seen: the closeout, once

Claude Code: `.claude/settings.json`. Antigravity: `.agents/hooks.json` (its guide: agy-customizations, docs/hooks.md).
A hook never fails a turn: any error prints nothing. Nothing here touches the network (the claims cache is read, not
fetched), so a hook costs well under a second.
"""
import hashlib, json, math, os, re, subprocess, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = Path(os.environ.get('CLAUDE_BRAIN_STATE') or Path.home() / '.cache' / 'claude-brain')
READY = Path.home() / '.cache' / 'claude-ready' / 'last.json'          # written by `ready` (editor/ready.py)

# ---------------------------------------------------------------- the index: what a task's words find

STOP = set('''the and for with that this these those from have has had you your are was were been will would should could
can not but all any each every both few many much some more most other such into out over under again then than there
here what which when where who why how about before after between through during above below also only just very too
own same its our their them they his her she him let get got make made now going want need please ok okay yes thanks
do does did done doing like one two see look use used using it's i'm don't dont isn't what's thats that's
way ways right better sure maybe really thing things something there's its'''.split())

SYN = {   # words people and agents use for the same thing (retrieval only; no fact lives here)
    'render': 'build engine farm draft frames', 'rendering': 'render build', 'preview': 'render draft build',
    'previews': 'render draft build', 'draft': 'render preview build', 'build': 'render engine draft',
    'slow': 'speed budget profile farm wait', 'slowest': 'speed budget profile', 'fast': 'speed farm budget',
    'faster': 'speed budget', 'wait': 'speed budget', 'waiting': 'speed budget', 'hour': 'speed budget', 'hours': 'speed budget',
    'gpu': 'colab machine', 'colab': 'gpu machine ask farm', 'machine': 'colab farm', 'machines': 'colab farm',
    'music': 'score sound', 'score': 'sound music cue', 'track': 'score music', 'audio': 'sound voice',
    'silence': 'sound score', 'voiceover': 'voice take', 'take': 'voice intake', 'pacing': 'pace voice',
    'map': 'maps relief atlas', 'maps': 'map relief atlas', 'text': 'type label remotion', 'remotion': 'type text label',
    'inbox': 'scout reference practice', 'scout': 'inbox reference', 'reference': 'inbox taste study',
    'references': 'reference inbox', 'tutorial': 'practice study', 'practice': 'drill tutorial study', 'drill': 'practice',
    'desk': 'round notes marks', 'notes': 'desk round feedback', 'feedback': 'notes round learn',
    'storage': 'disk cache drive studio', 'disk': 'storage cache', 'cleanup': 'storage cache', 'clean': 'cache',
    'project': 'projects claim', 'projects': 'project claim', 'claim': 'project agent',
    'effort': 'model level review', 'model': 'effort review', 'review': 'deep audit health',
    'mistake': 'lesson check slip', 'mistakes': 'lesson check slip', 'slip': 'lesson check',
    'github': 'merge pull checkpoint', 'merge': 'checkpoint pull', 'commit': 'checkpoint',
    # the client's feeling words -> the editor's craft words (docs/direction.md → dictionary)
    'immersive': 'camera depth parallax travel push craft', 'transition': 'camera cut match whip push reveal craft',
    'transitions': 'camera cut match whip push reveal craft', 'smooth': 'ease eased blur motion craft',
    'boring': 'craft direction motion reveal hold', 'goofy': 'craft direction space coherent', 'powerpoint': 'craft direction space depth type',
    'polish': 'craft direction tells review', 'pro': 'craft direction', 'premium': 'craft direction', 'cinematic': 'craft camera direction',
    'default': 'craft direction', 'generic': 'craft direction', 'basic': 'craft direction default', 'dull': 'craft direction',
    'lazy': 'craft direction', 'zoom': 'camera push craft blur', 'camera': 'craft move ease parallax', 'animation': 'craft ease motion camera',
    'frantic': 'craft ease hold cut', 'feel': 'direction craft', 'taste': 'direction craft', 'fading': 'dissolve craft transition',
}


def stem(w):
    w = w.strip("'")
    for suf in ('ings', 'ing', 'ed', 'es', 's', 'ly'):
        if w.endswith(suf) and len(w) - len(suf) >= 4 and not w.endswith('ss'):
            return w[:-len(suf)]
    return w


def tokens(text):
    return [stem(w) for w in re.findall(r"[a-z][a-z0-9']{2,}", text.lower()) if w not in STOP]


def _read(rel):
    try:
        return (REPO / rel).read_text(encoding='utf-8')
    except OSError:
        return ''


def _above_history(text):
    m = re.search(r'^(?:## (?:History|Audit log)\b|\d+\. \*\*Evidence log\*\*)', text, re.M)
    return text[:m.start()] if m else text


ITEM = re.compile(r'^\s*(?:[-•*]|\d+[a-z]?\.|\|)\s+')


def _items(text):
    """a doc's bullets and table rows as whole items (a wrapped bullet is one item, not three fragments)"""
    items, cur = [], None
    for ln in text.splitlines():
        if ITEM.match(ln):
            if cur:
                items.append(cur)
            cur = ITEM.sub('', ln).strip()
        elif ln.strip() and cur is not None and ln.startswith(' '):
            cur += ' ' + ln.strip()
        else:
            if cur:
                items.append(cur)
            cur = None
    if cur:
        items.append(cur)
    return [re.sub(r'\s+', ' ', i).strip(' |') for i in items]


def _corpus():
    """every thing the brain can say about a task: {kind, id, title, text, show}"""
    docs = []
    for m in re.finditer(r'^(\d+)\. \*\*(.+?)\*\*(.*?)(?=^\d+\. \*\*|\Z)', _read('docs/lessons.md'), re.S | re.M):
        body = ' '.join(m.group(3).split())
        rule = body.split('→', 1)[1].strip() if '→' in body else body[-240:]
        docs.append(dict(kind='lesson', id=m.group(1), title=m.group(2).strip(), text=m.group(2) + ' ' + body,
                         show=f'lesson {m.group(1)}: {m.group(2).strip()} → {rule}'))
    for f in sorted((REPO / '.claude' / 'skills').glob('*/SKILL.md')):
        fm = re.search(r'^name:\s*(.+)$', f.read_text(encoding='utf-8'), re.M)
        ds = re.search(r'^description:\s*(.+?)(?=^\w+:|^---)', f.read_text(encoding='utf-8'), re.M | re.S)
        if fm and ds:
            d = ' '.join(ds.group(1).split())
            docs.append(dict(kind='skill', id=fm.group(1).strip(), title=fm.group(1).strip(), text=fm.group(1) + ' ' + d,
                             show=f'skill {fm.group(1).strip()}: {d.split(" - ")[0][:90]} (.claude/skills/{f.parent.name}/SKILL.md)'))
    try:
        for e in json.loads(_read('library/catalog.json')):
            if e.get('status') == 'retired':
                continue
            txt = ' '.join(str(e.get(k, '')) for k in ('id', 'name', 'what', 'when', 'for', 'function', 'domain', 'avoid'))
            av = f' · avoid: {str(e["avoid"])[:90]}' if e.get('avoid') else ''
            used = f' · used {len(e["used_in"])}x (vary it: library/README.md → anti-template)' if len(e.get('used_in') or []) >= 2 else ''
            docs.append(dict(kind='library', id=e['id'], title=e.get('name', e['id']), text=txt,
                             show=f"library {e['id']} [{e.get('status')}]: {str(e.get('what', ''))[:110]}{av}{used}"))
    except Exception:
        pass
    for row in re.finditer(r'^\|\s*(".+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$', _read('docs/direction.md'), re.M):
        says, means, moves = (re.sub(r'\s+', ' ', x).strip() for x in row.groups())
        docs.append(dict(kind='direction', id='docs/direction.md', title='', text=f'{says} {means} {moves}',
                         show=f'client says {says} = {means} → first moves: {moves}'))
    for f in sorted((REPO / 'channels').glob('*/bible.md')):
        for s in _items(_above_history(f.read_text(encoding='utf-8'))):
            if len(s) >= 50 and not s.startswith('inherits'):
                docs.append(dict(kind='bible', id=f.parent.name, title='', text=s,
                                 show=f'bible ({f.parent.name}): {s[:220]}'))
    for s in _items(_above_history(_read('docs/user-profile.md'))):
        if len(s) >= 50 and not s.startswith('---'):
            docs.append(dict(kind='profile', id='', title='', text=s, show=f'user: {s[:220]}'))
    for m in re.finditer(r'^\|\s*((?:`[^`|]+`[,\s]*)+)\|\s*(.+?)\s*\|\s*$', _read('AGENTS.md').split('## Map', 1)[-1].split('\n## ', 1)[0], re.M):
        paths = re.findall(r'`([^`|]+)`', m.group(1))             # one row naming several docs is one thing to read, said once
        if paths:
            docs.append(dict(kind='doc', id=paths[0], title=' '.join(paths), text=' '.join(paths) + ' ' + m.group(2),
                             show=f"read {', '.join(paths)}: {m.group(2)[:150]}"))
    try:
        for b in json.loads(_read('improve/backlog.json')):
            if b.get('status') in ('idea', 'trying', 'ask-user'):
                docs.append(dict(kind='improve', id=b['id'], title=b['id'], text=b['id'] + ' ' + b.get('idea', '') + ' '
                                 + ' '.join(b.get('try_when', [])),
                                 show=f"improve {b['id']} [{b.get('kind')}, {b.get('status')}]: {b.get('idea', '')[:130]}"))
    except Exception:
        pass
    return docs


QUOTA = {'lesson': 3, 'skill': 2, 'library': 3, 'bible': 3, 'profile': 2, 'improve': 2, 'doc': 2, 'direction': 2}


def find(query, quota=None, floor=1.0):
    """the best matches for a task's words, a few of each kind (BM25-like; synonyms count half)"""
    q = {}
    for w in re.findall(r"[a-z][a-z0-9']{2,}", query.lower()):
        if w in STOP:
            continue
        q[stem(w)] = max(q.get(stem(w), 0), 1.0)
        for s in SYN.get(w, '').split():
            q[stem(s)] = max(q.get(stem(s), 0), 0.45)
    if not q:
        return []
    direct = sum(1 for v in q.values() if v >= 1)                 # the ask's own words, not their synonyms
    docs = _corpus()
    toks = [tokens(d['text']) for d in docs]
    n = len(docs); avg = sum(map(len, toks)) / max(n, 1)
    df = {}
    for t in toks:
        for w in set(t):
            df[w] = df.get(w, 0) + 1
    scored = []
    for d, t in zip(docs, toks):
        tf = {}
        for w in t:
            tf[w] = tf.get(w, 0) + 1
        title = set(tokens(d['title']))
        s, hit = 0.0, 0
        for w, wt in q.items():
            if w in tf:
                idf = math.log(1 + n / df[w])
                s += wt * idf * (tf[w] * 2.2) / (tf[w] + 1.2 * (0.25 + 0.75 * len(t) / avg)) * (1.6 if w in title else 1)
                hit += wt >= 1
        if s >= floor and (hit >= 2 or direct <= 3 and hit >= 1):
            scored.append((s, d))
    scored.sort(key=lambda x: -x[0])
    out, per = [], dict(quota or QUOTA)
    for s, d in scored:
        if per.get(d['kind'], 0) > 0:
            per[d['kind']] -= 1; out.append((s, d))
    return out


def brief_text(query, limit=2400, quota=None, floor=1.0):
    rows = find(query, quota, floor)
    if not rows:
        return ''
    lines, used = [], 0
    for _, d in rows:
        line = '  · ' + d['show'][:330]
        if used + len(line) > limit:
            break
        lines.append(line); used += len(line)
    return '\n'.join(lines)


# ---------------------------------------------------------------- state: where we are (no network)

def _git(*a, env=None):
    try:
        return subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True, timeout=20, env=env).stdout
    except Exception:
        return ''


def content_sig():
    """a fingerprint of the repo as it is on disk (tracked and untracked files, not the ignored ones): the same before
    and after a commit. `checkpoint` stores it, and the gate asks whether the checkpoint saw exactly this"""
    h = hashlib.sha1()
    for f in sorted(_git('ls-files', '-co', '--exclude-standard', '-z').split('\0')):
        if not f:
            continue
        try:
            st = os.stat(REPO / f)
            h.update(f'{f}\0{st.st_size}\0{st.st_mtime_ns}\n'.encode())
        except OSError:
            h.update(f'{f}\0gone\n'.encode())
    return h.hexdigest()[:20]


def unpushed():
    """commits on this branch that the remote does not have (lost when a cloud container ends)"""
    up = _git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}').strip()
    base = up or 'origin/main'
    n = _git('rev-list', '--count', f'{base}..HEAD').strip()
    return int(n) if n.isdigit() else 0


def agent_name(agent=None):
    if agent:
        return {'claude': 'Claude Code', 'antigravity': 'Antigravity'}.get(agent, agent)
    return 'Claude Code' if os.environ.get('CLAUDE_CODE_REMOTE') or os.environ.get('CLAUDECODE') else 'an agent'


def ready_state():
    """None: `ready` has not run on this machine; else {time, project, code (None while it runs)}"""
    try:
        return json.loads(READY.read_text())
    except Exception:
        return None


def ready_note():
    r = ready_state()
    if r is None:
        return ('`python -m editor ready` has NOT run on this machine yet: run it first, and give the user every '
                'sign-in link it prints in your first reply (lesson 57), before reading notes or building.')
    if r.get('code') == 0 or time.time() - r.get('time', 0) < 3 * 3600:
        return ''                                     # ready, or it ran and waits on the user's sign-in or a download
    return '`python -m editor ready` ran a while ago and did not finish: run it again before building.'


def active_channel():
    """the channel of the project this chat holds (its claim, cached by `ready`), else of the newest project in work"""
    try:
        mine = json.loads((STATE / 'claims.json').read_text()).get('mine') or []
        for p in mine or []:
            return json.loads((REPO / 'projects' / p / 'project.json').read_text(encoding='utf-8')).get('channel')
    except Exception:
        pass
    return None


def claims_note():
    try:
        c = json.loads((STATE / 'claims.json').read_text())
    except Exception:
        return ''
    mine = c.get('session')
    rows = [f"{k}: {v['agent']} on {v['machine']} since {v['since'][11:16]} UTC (seen {v['age_min']} min ago)"
            for k, v in c.get('claims', {}).items() if v.get('session') != mine and v.get('live')]
    return ('Another agent holds: ' + '; '.join(rows) + ' - never work on the same project at the same time; ask the user '
            '(`python -m editor claim`).') if rows else ''


def checkout_note(sess):
    """two chats in ONE folder share a working tree and a git index: say so when another chat used this checkout in the last
    half hour (a claim cannot tell them apart: same machine, same path). Claude cloud chats each have their own checkout."""
    if not sess or sess == 'x':
        return ''
    f = STATE / f'checkout_{hashlib.sha1(str(REPO).encode()).hexdigest()[:8]}.json'
    now = time.time()
    try:
        c = json.loads(f.read_text())
    except Exception:
        c = {}
    try:
        STATE.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({'session': sess, 'time': now}))
    except OSError:
        pass
    if c.get('session') and c['session'] != sess and now - c.get('time', 0) < 1800:
        return (f"another chat ({str(c['session'])[:6]}) used this folder {int((now - c['time']) / 60)} min ago. Two chats in one folder share "
                "one working tree and one git index: give one its own, `git worktree add ../claudeEditor-b -b <branch> origin/main`, and "
                'open that folder (ask the user which chat moves).')
    return ''


def behind_note(repo=None, force=False):
    """one line when the brain on GitHub is ahead of this checkout, else ''. A persistent clone (the user's Antigravity)
    can fall behind main without anyone noticing, and then works with old rules; Claude's container is cloned fresh.
    One quick fetch (8 s cap, at most every 10 minutes), nothing is pulled here: that is the agent's job (the user,
    2026-12-04: "every change or update to the machinery, it does enforce it for both ... right when necessary")."""
    repo = str(repo or REPO)

    def g(*a, t=10):
        try:
            r = subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, timeout=t)
            return r.stdout.strip() if r.returncode == 0 else ''
        except Exception:                                              # noqa: BLE001
            return ''
    if not g('remote'):
        return ''
    stamp = STATE / 'fetched.txt'
    try:
        fresh = not force and time.time() - float(stamp.read_text()) < 600
    except Exception:                                                  # noqa: BLE001
        fresh = False
    if not fresh:
        g('fetch', 'origin', 'main', '--quiet', t=8)
        try:
            STATE.mkdir(parents=True, exist_ok=True); stamp.write_text(str(time.time()))
        except OSError:
            pass
    n = g('rev-list', '--count', 'HEAD..origin/main')
    if not n.isdigit() or int(n) == 0:
        return ''
    subj = '; '.join(s[:70] for s in g('log', '--format=%s', '-2', 'HEAD..origin/main').splitlines())
    return (f'origin/main is {n} commit(s) ahead of this checkout (latest: {subj}). Bring it up to date before you work '
            '(`git pull --ff-only`, or start a branch from origin/main): the rules, tools or skills may have changed since.')


# ---------------------------------------------------------------- which model and effort run this chat (lesson 84)
# The user (2026-12-04): "the machinery deep review and improvements is opus 5.5 max's job not sonnet". A chat they
# opened with Sonnet selected ran a deep review and five follow-ups for six hours, and nothing said so. Claude Code gives
# hooks `effort` always and `model` at SessionStart (a later switch shows in the transcript); Antigravity gives `modelName`.
HEAVY = re.compile(r'deep review|review the (?:last|previous) chat|\baudit\b|review the (?:repo|brain|machinery)|'
                   r'(?:fix|improve|change|rewrite|update)\s+(?:the\s+)?(?:brain|machinery|rules?|skills?|engine)', re.I)


def model_of(d, sess):
    """(model, effort) of this chat: the hook's own fields, else the transcript's latest switch or answer, else what the
    chat started with (saved at SessionStart)"""
    model, effort = d.get('model') or d.get('modelName'), d.get('effort')
    if isinstance(effort, dict):                                       # Claude Code sends {"level": "max"}
        effort = effort.get('level')
    f = STATE / f'model_{re.sub(r"[^A-Za-z0-9_-]", "", str(sess))[:40] or "x"}.json'
    if not model and d.get('transcript_path'):
        try:
            with open(d['transcript_path'], 'rb') as fh:
                fh.seek(0, 2); fh.seek(max(0, fh.tell() - 3_000_000))
                lines = fh.read().decode('utf-8', 'ignore').splitlines()
            for ln in reversed(lines):
                if '"model"' not in ln and '/model<' not in ln:
                    continue
                e = json.loads(ln)
                m = (e.get('message') or {}).get('model') if e.get('type') == 'assistant' else None
                if not m and e.get('type') == 'user':
                    c = (e.get('message') or {}).get('content')
                    c = c if isinstance(c, str) else json.dumps(c)
                    sw = re.search(r'<command-name>/model</command-name>.*?<command-args>([^<]+)</command-args>', c, re.S)
                    m = sw.group(1).strip() if sw else None
                if m and not m.startswith('<'):
                    model = m; break
        except Exception:                                              # noqa: BLE001
            pass
    try:
        old = json.loads(f.read_text())
    except Exception:                                                  # noqa: BLE001
        old = {}
    model, effort = model or old.get('model'), effort or old.get('effort')
    if model or effort:
        try:
            STATE.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({'model': model, 'effort': effort}))
        except OSError:
            pass
    return model, effort


def model_line(model, effort):
    """what the first reply says about the model, and the warning when the chat is not the one deep work needs"""
    if not model and not effort:
        return ''
    m = (model or 'unknown').replace('claude-', '')
    line = (f'This chat runs on {m}' + (f' at {effort} effort' if effort else '') + '. Say it in your first reply, in one line '
            '(the user, 2026-12-04: a deep review ran on Sonnet for six hours and nobody knew).')
    if 'opus' not in (model or '').lower() or (effort and effort not in ('max', 'xhigh', 'high')):
        line += (' Not Opus at high or max: rounds, builds and the inbox are fine here; a deep review, "review the last chat" or '
                 'a change to the brain\'s rules, skills, engines or checks is Opus-at-max work: tell the user before starting it.')
    return line


def heavy_note(prompt, model, effort):
    if not HEAVY.search(prompt or ''):
        return ''
    if 'opus' in (model or '').lower() and (effort in (None, 'max', 'xhigh')):
        return ''
    return (f'! This asks for a deep review or a change to the brain, which the user keeps for Opus at max effort; this chat runs on '
            f'{(model or "an unknown model").replace("claude-", "")}' + (f' at {effort}' if effort else '') + '. Say so in one line first, '
            'and go on only if the user confirms (or switches the model: the model menu, or /model).')


def rule_titles():
    """the bold lead of each 'How we work' rule in AGENTS.md: the rules are said once, there"""
    t = _read('AGENTS.md')
    sec = t.split('## How we work', 1)[-1].split('\n## ', 1)[0]
    return [re.sub(r'\s+', ' ', m.group(1)).rstrip('.') for m in re.finditer(r'^\d+\.\s+\*\*(.+?)\*\*', sec, re.M | re.S)]


def project_lines():
    """the projects still in work, newest first, and what is due (read from the files: no network)"""
    rows = []
    for f in (REPO / 'projects').glob('*/project.json'):
        try:
            m = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        st = m.get('status') or {}
        if str(st.get('stage', '')).lower().startswith('done'):
            continue
        rows.append((st.get('updated', ''), f.parent.name, st))
    out = []
    from editor import claims
    for upd, name, st in sorted(rows, key=lambda r: claims.rank(r[0], r[1]), reverse=True):
        out.append(f"  ■ {name} ({upd}): {str(st.get('stage', '-'))[:150]}")
        out.append(f"      next: {str(st.get('next', '-'))[:190]}")
    if not rows:
        out.append('  no project in work: "new project" starts one (skill voiceover-intake)')
    try:
        from editor import doctor
        dr = doctor.deep_review_due()
        if 'due' in dr:
            out.append('  ■ ' + dr)
    except Exception:
        pass
    try:
        from editor.improve import due
        if due():
            out.append('  ■ speed items due before the next round: ' + ', '.join(b['id'] for b in due()))
    except Exception:
        pass
    return out


EDITOR = ('You are the editor, the user is the client: a seasoned editor with strong craft in any genre. They bring '
          'feelings, references and verdicts; you bring the ideas, the craft and the polish, and you aim past the brief. Read a '
          'note for the feeling behind it and sweep the cut for its kind, in every craft (pacing, picture, type, animation, '
          'sound, music, structure); never ship a stock default (a plain dissolve, a stock track or whoosh, a default font, '
          'every shot one length, footage in a window over a flat map); watch your work back once before the desk; each '
          'video finds its own look from its topic (docs/direction.md).')


def session_text(agent='claude', source='startup', model_ln=''):
    out = ['THE STUDIO BRAIN IS ACTIVE: this repo\'s hooks load it; the user does not have to ask for it, and a plain '
           'message like "continue" or a question needs no mention of it. (AGENTS.md is the entry point.)', EDITOR]
    try:
        from editor import doctor
        where = doctor.machine()
    except Exception:
        where = 'unknown'
    branch = _git('rev-parse', '--abbrev-ref', 'HEAD').strip()
    out.append(f'You are {agent_name(agent)} on a {where} machine, branch {branch}. Today: {time.strftime("%Y-%m-%d")}.')
    if model_ln:
        out.append(model_ln)
    if source in ('compact', 'resume', 'clear'):
        out.append(f"This chat was {dict(compact='compacted', resume='resumed', clear='cleared').get(source, source)}: what you "
                   'remember of the brain may have been lost; the rules below are current.')
    note = ready_note()
    out.append('FIRST: ' + (note or '`python -m editor ready` has run; do not skip its sign-in links if it printed any.'))
    out.extend(project_lines())
    cn = claims_note()
    if cn:
        out.append('! ' + cn)
    bn = behind_note()
    if bn:
        out.append('! ' + bn)
    titles = rule_titles()
    if titles:
        out.append('How we work (AGENTS.md → How we work; each rule has its reasons there): ' + ' | '.join(
            f'{i}. {t[:70]}' for i, t in enumerate(titles, 1)))
    out.append('Consult before acting: `python -m editor brain brief "<what you are about to do>"` gives the lessons, '
               'the channel\'s Don\'ts, the library and the skills that apply; each message you get is briefed below '
               'automatically. Fastest route by default for machines and renders, never a cheaper look (docs/speed.md); times you '
               'report come from the ledger.')
    out.append('Learn before you stop: a decision, a reaction or a mistake goes to the brain in the same change (rounds, '
               'lessons, bible evidence, library status, ledger, backlog); `python -m editor checkpoint` before every '
               'merge. A turn that changed files and ends without a checkpoint is asked to run it.')
    out.append('Several projects and agents: one agent per project (`python -m editor claim`); a project another agent '
               'holds is not yours to edit. Your model and effort decide what you may rewrite: any level runs recipes, '
               'builds and rounds and appends evidence; only Opus at high or max rewrites rules, skills, engines or checks '
               '(a deep review: Opus at max), otherwise leave a breadcrumb under docs/health.md → For the next deep review.')
    return '\n'.join(out)


FEEL = {'immersive', 'boring', 'goofy', 'powerpoint', 'smooth', 'frantic', 'dull', 'basic', 'lazy', 'cheap', 'premium',
        'cinematic', 'polish', 'generic', 'stock', 'flat', 'fading', 'transitions', 'transition', 'pro'}
MACHINE = ('this session\'s worker process', '<system-reminder', '[request interrupted', 'caveat:', '<command-name>', '<local-command',
           'the user sent a new message', '<task-notification')          # text the harness sends as a "prompt": nothing to brief
TRIVIAL = re.compile(r'^\W*(ok(ay)?|yes|yep|no|nope|thanks?|thank you|cool|nice|great|good|sure|go|go on|do it|continue|'
                     r'proceed|fine|perfect|done|stop|wait)\W*$', re.I)


def _shown(sess, lines, window=12):
    """drop what this chat was already told in the last `window` messages (a rule repeated every message becomes noise)"""
    f = STATE / f'shown_{re.sub(r"[^A-Za-z0-9_-]", "", str(sess))[:40] or "x"}.json'
    try:
        st = json.loads(f.read_text())
    except Exception:
        st = {'n': 0, 'seen': {}}
    st['n'] += 1
    fresh = []
    for ln in lines:
        h = hashlib.sha1(ln.encode()).hexdigest()[:12]
        last = st['seen'].get(h)
        if last is None or st['n'] - last > window:
            fresh.append(ln); st['seen'][h] = st['n']
    st['seen'] = {h: n for h, n in st['seen'].items() if st['n'] - n <= 4 * window}
    try:
        STATE.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(st))
    except Exception:
        pass
    return fresh


def prompt_text(prompt, sess='x'):
    """what a message gets before the agent sees it: the notices, then the rules that apply to the message"""
    out = []
    note = ready_note()
    if note:
        out.append('! ' + note)
    cn = claims_note()
    if cn:
        out.append('! ' + cn)
    ck = checkout_note(sess)
    if ck:
        out.append('! ' + ck)
    p = (prompt or '').strip()
    feel = FEEL & set(re.findall(r'[a-z]+', p.lower()))                 # "make it immersive" is two words and a whole note
    if (len(tokens(p)) >= 3 or feel) and not TRIVIAL.match(p) and not p.lower().startswith(MACHINE):
        rows = find(p, quota={'lesson': 3, 'skill': 1, 'library': 2, 'bible': 2, 'profile': 1, 'improve': 1, 'doc': 2, 'direction': 2})
        ch = active_channel()                                  # another channel's rules are not this video's rules
        rows = [(sc, d) for sc, d in rows if not (d['kind'] == 'bible' and ch and d['id'] != ch)]
        top = rows[0][0] if rows else 0
        rows = [(sc, d) for sc, d in rows if sc >= max(7.5, 0.45 * top) and not (d['kind'] == 'profile' and sc < 9)]   # weak matches are noise
        lines = _shown(sess, ['  · ' + d['show'][:300] for _, d in rows])
        keep, used = [], 0
        for ln in lines:
            if used + len(ln) > 1500:
                break
            keep.append(ln); used += len(ln)
        if keep:
            out.append('The brain, on what was just asked (consult before acting; `python -m editor brain brief "<words>"` for more):')
            out.extend(keep)
    return '\n'.join(out)


# ---------------------------------------------------------------- the closeout gate (before stopping)

def _turn_file(sess):
    return STATE / f'turn_{re.sub(r"[^A-Za-z0-9_-]", "", str(sess))[:40] or "x"}.json'


def mark_turn_start(sess):
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        _turn_file(sess).write_text(json.dumps(dict(sig=content_sig(), time=time.time())))
    except Exception:
        pass


def closeout_reason(sess):
    """why this turn may not end yet, or '' (only when the turn changed files that no checkpoint has seen). Asked ONCE per turn:
    Antigravity's payload did not say it was continuing (it blocked five times in the 2026-12-04 test), so the brain remembers."""
    try:
        t = json.loads(_turn_file(sess).read_text()); start = t.get('sig'); turn_at = t.get('time')
    except Exception:
        return ''
    asked = STATE / f'asked_{re.sub(r"[^A-Za-z0-9_-]", "", str(sess))[:40] or "x"}.txt'
    try:
        if asked.read_text() == str(turn_at):
            return ''                                      # already asked in this turn
    except OSError:
        pass
    sig = content_sig()
    if not sig or sig == start:
        return ''                                      # nothing changed during this turn
    try:
        stamp = json.loads((STATE / 'checkpoint.json').read_text())
    except Exception:
        stamp = {}
    n_un = unpushed()
    dirty = [l[3:] for l in _git('status', '--porcelain').splitlines()]
    seen = stamp.get('sig') == sig
    if seen and not n_un:
        return ''
    why = []
    if not seen:
        why.append(f'{len(dirty) or "some"} changed file(s) (e.g. {", ".join(dirty[:3])}) have not been through `python -m editor checkpoint`')
    if n_un:
        why.append(f'{n_un} commit(s) are not pushed (a cloud machine is reclaimed after a while, and what is not pushed is lost)')
    try:
        STATE.mkdir(parents=True, exist_ok=True); asked.write_text(str(turn_at))
    except OSError:
        pass
    return ('Before you end this turn: ' + '; '.join(why) + '. Run `python -m editor checkpoint` (health, the docs that describe '
            'what you changed, the closeout questions), answer its questions in one line each, commit and push the session '
            'branch (at a checkpoint: pull request into main and merge: AGENTS.md → who does what). If you are in the '
            'middle of a task and will continue on the next message, say so in one line and stop: this gate asks once per turn.')


# ---------------------------------------------------------------- the hooks

def _out_claude(event, text):
    if text:
        sys.stdout.write(text + '\n')


def _heartbeat():
    try:
        from editor import claims
        claims.heartbeat()
    except Exception:
        pass


def hook(agent, event, raw):
    try:
        d = json.loads(raw) if raw and raw.strip() else {}
    except Exception:
        d = {}
    sess = d.get('session_id') or d.get('conversationId') or 'x'
    if agent == 'claude':
        if event == 'SessionStart':
            _out_claude(event, session_text('claude', d.get('source', 'startup'), model_line(*model_of(d, sess))))
        elif event == 'UserPromptSubmit':
            mark_turn_start(sess)
            hn = heavy_note(d.get('prompt', ''), *model_of(d, sess))
            _out_claude(event, '\n'.join(x for x in (hn, prompt_text(d.get('prompt', ''), sess)) if x))
        elif event == 'Stop':
            _heartbeat()
            if not d.get('stop_hook_active'):
                why = closeout_reason(sess)
                if why:
                    sys.stdout.write(json.dumps({'decision': 'block', 'reason': why}))
    else:                                              # antigravity: JSON in, JSON out, always an object
        res = {}
        if event == 'SessionStart':
            res = {'injectSteps': [{'systemMessage': {'systemMessage': session_text('antigravity', model_ln=model_line(d.get('modelName'), None))}}]}
        elif event == 'PreInvocation':
            last = d.get('lastUserInput') or ''
            seen = STATE / f'last_{re.sub(r"[^A-Za-z0-9_-]", "", str(sess))[:40]}.txt'
            h = hashlib.sha1(last.encode()).hexdigest()
            if last and (not seen.exists() or seen.read_text() != h):      # one briefing per user message, not per model call
                STATE.mkdir(parents=True, exist_ok=True); seen.write_text(h)
                mark_turn_start(sess)
                t = '\n'.join(x for x in (heavy_note(last, d.get('modelName'), None), prompt_text(last, sess)) if x)
                if t:
                    res = {'injectSteps': [{'systemMessage': {'systemMessage': t}}]}
        elif event == 'Stop':
            _heartbeat()
            if not d.get('continuationActive'):
                why = closeout_reason(sess)
                if why:
                    res = {'decision': 'continue', 'reason': why}
        sys.stdout.write(json.dumps(res))


def main(argv=None):
    a = list(sys.argv[2:] if argv is None else argv)
    if not a or a[0] not in ('brief', 'hook', 'check'):
        print(__doc__); return 0
    if a[0] == 'brief':
        q = ' '.join(a[1:])
        b = brief_text(q, limit=6000, quota={'lesson': 5, 'skill': 3, 'library': 4, 'bible': 4, 'profile': 3, 'improve': 3, 'direction': 2}, floor=0.8)
        print(f'The brain, on: {q}\n' + (b or '  (nothing in the brain matches those words: say what you are doing in other words, '
                                          'or read AGENTS.md → Map)'))
        return 0
    if a[0] == 'check':
        probs = check()
        for p in probs:
            print('✗', p)
        print('brain wiring: ' + ('ok' if not probs else f'{len(probs)} problem(s)'))
        return 1 if probs else 0
    try:                                               # a hook never fails a turn
        import signal
        signal.signal(signal.SIGALRM, lambda *_: os._exit(0)); signal.alarm(25)
    except Exception:
        pass
    try:
        hook(a[1] if len(a) > 1 else 'claude', a[2] if len(a) > 2 else '', sys.stdin.read() if not sys.stdin.isatty() else '')
    except Exception:
        if len(a) > 1 and a[1] == 'antigravity':
            sys.stdout.write('{}')
    return 0


# ---------------------------------------------------------------- is it wired? (selftest and the doctor ask)

CLAUDE_EVENTS = ('SessionStart', 'UserPromptSubmit', 'Stop')
AGY_EVENTS = ('SessionStart', 'PreInvocation', 'Stop')


def check(run=True):
    probs = []
    try:
        cs = json.loads(_read('.claude/settings.json'))
        hooks = cs.get('hooks', {})
        for ev in CLAUDE_EVENTS:
            cmds = [h.get('command', '') for g in hooks.get(ev, []) for h in g.get('hooks', [])]
            if not any(f'brain hook claude {ev}' in c for c in cmds):
                probs.append(f'.claude/settings.json has no `brain hook claude {ev}` hook: Claude Code would not load the brain by itself')
    except Exception as e:
        probs.append(f'.claude/settings.json: {e}')
    try:
        ag = json.loads(_read('.agents/hooks.json'))
        for ev in AGY_EVENTS:
            cmds = [h.get('command', '') for grp in ag.values() if isinstance(grp, dict) for blk in grp.get(ev, [])
                    for h in ([blk] if 'command' in blk else blk.get('hooks', []))]
            if not any(f'brain hook antigravity {ev}' in c for c in cmds):
                probs.append(f'.agents/hooks.json has no `brain hook antigravity {ev}` hook: Antigravity would not load the brain by itself')
    except Exception as e:
        probs.append(f'.agents/hooks.json: {e}')
    if run and not probs:
        import shutil, tempfile
        state = tempfile.mkdtemp(prefix='brain-selftest-')     # a fresh state each time: the per-chat dedupe must not hide the lessons
        for agent, ev, payload in (('claude', 'UserPromptSubmit', {'prompt': 'how fast do we render a preview on colab'}),
                                   ('claude', 'SessionStart', {'source': 'startup'}),
                                   ('antigravity', 'PreInvocation', {'lastUserInput': 'render a draft preview', 'conversationId': 'selftest'}),
                                   ('antigravity', 'Stop', {})):
            t0 = time.time()
            try:
                p = subprocess.run([sys.executable, '-m', 'editor', 'brain', 'hook', agent, ev], input=json.dumps(payload),
                                   capture_output=True, text=True, cwd=str(REPO), timeout=40,
                                   env=dict(os.environ, CLAUDE_BRAIN_STATE=state))
            except Exception as e:
                probs.append(f'brain hook {agent} {ev} did not run: {e}'); continue
            if p.returncode != 0:
                probs.append(f'brain hook {agent} {ev} exited {p.returncode}')
            if agent == 'antigravity':
                try:
                    json.loads(p.stdout)
                except Exception:
                    probs.append(f'brain hook antigravity {ev} did not answer with JSON (Antigravity needs an object)')
            elif ev == 'UserPromptSubmit' and 'lesson' not in p.stdout:
                probs.append('brain hook claude UserPromptSubmit found no lesson for a question about rendering a preview '
                             '(the index is broken: python -m editor brain brief "render preview")')
            if time.time() - t0 > 8:
                probs.append(f'brain hook {agent} {ev} took {time.time() - t0:.0f} s (a hook must stay quick)')
        def hook_out(agent, ev, payload):
            return subprocess.run([sys.executable, '-m', 'editor', 'brain', 'hook', agent, ev], input=json.dumps(payload), capture_output=True,
                                  text=True, cwd=str(REPO), timeout=40, env=dict(os.environ, CLAUDE_BRAIN_STATE=state)).stdout
        start = hook_out('claude', 'SessionStart', {'session_id': 'mg', 'source': 'startup', 'model': 'claude-sonnet', 'effort': {'level': 'max'}})
        ask = hook_out('claude', 'UserPromptSubmit', {'session_id': 'mg', 'prompt': 'NOW run the deep review process', 'effort': {'level': 'max'}})
        if 'You are the editor' not in start:
            probs.append('brain hook claude SessionStart does not open with the editor\'s stance (lesson 83)')
        if 'runs on sonnet' not in start or 'Opus-at-max work' not in start or 'deep review' not in ask.split('\n')[0]:
            probs.append('brain hook claude: a chat on Sonnet is not named in its first reply, or a deep review asked of it is not '
                         'flagged (lesson 84: the model guard)')
        probe = REPO / '.brain-probe'                          # the end-of-turn gate: a file changed in the turn is asked about, once
        try:
            hook_out('claude', 'UserPromptSubmit', {'session_id': 'probe', 'prompt': 'a probe of the gate'})
            probe.write_text('x')
            first, second = hook_out('claude', 'Stop', {'session_id': 'probe'}), hook_out('claude', 'Stop', {'session_id': 'probe'})
            if '"block"' not in first:
                probs.append('brain hook claude Stop did not ask for a checkpoint after a file changed in the turn (the closeout gate is broken)')
            if second.strip():
                probs.append('brain hook claude Stop asked twice in one turn (it must ask once, or an agent loops)')
        except Exception as e:                                 # noqa: BLE001
            probs.append(f'the closeout gate could not be tested: {str(e)[:60]}')
        finally:
            probe.unlink(missing_ok=True)
        shutil.rmtree(state, ignore_errors=True)
    return probs


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
