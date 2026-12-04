"""The improvement loop (docs/improve.md): the backlog of better methods and the ledger of how long jobs take.

    python -m editor improve [--for score]       what the library already has for the task (methods, recipes, borrowed
                                                 skills and tools), then open items, best value first (impact x freq / cost)
    python -m editor improve ledger [--for build] time per job, oldest to newest, with the slowest steps
    python -m editor improve all                 every item, closed ones too (adopted / dropped, with results)
    python -m editor improve scoreboard          are we getting faster? per job: runs, median, best, trend, regressions

In code: `from editor.improve import log; log('picture.build', 'ma-indar', 'minute_r7 draft', 189.5, {...})`.
"""
import datetime, json, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKLOG = os.path.join(REPO, 'improve', 'backlog.json')
CATALOG = os.path.join(REPO, 'library', 'catalog.json')
LEDGER = os.path.join(REPO, 'improve', 'ledger.jsonl')
COST = {'S': 1, 'M': 2, 'L': 3}
OPEN = ('idea', 'trying', 'ask-user')


def items():
    return json.load(open(BACKLOG, encoding='utf-8')) if os.path.exists(BACKLOG) else []


def value(b):
    return b.get('impact', 1) * b.get('freq', 1) / COST.get(b.get('cost', 'M'), 2)


def matches(b, word):
    if not word:
        return True
    w = word.lower()
    return any(w in t.lower() for t in b.get('try_when', [])) or w in b['id'].lower() or w in b.get('kind', '')


def ready(word):
    """what the library already holds for a task: methods, recipes, borrowed skills and tools (retired ones left out)"""
    if not word or not os.path.exists(CATALOG):
        return []
    w = word.lower(); keys = ('id', 'name', 'what', 'for', 'domain', 'function', 'when')
    return [e for e in json.load(open(CATALOG, encoding='utf-8'))
            if e.get('status') != 'retired' and any(w in json.dumps(e.get(k, ''), ensure_ascii=False).lower() for k in keys)]


def due():
    """speed ideas that cost the user waiting (impact 3): built before the next round, never left filed (lesson 70)"""
    return [b for b in items() if b.get('kind') == 'speed' and b.get('status') == 'idea' and b.get('impact', 0) >= 3]


def show(word=None, every=False):
    rows = [b for b in items() if (every or b.get('status') in OPEN) and matches(b, word)]
    rows.sort(key=lambda b: (b not in due(), b.get('status') != 'trying', -value(b)))
    lib = sorted(ready(word), key=lambda e: e.get('status') != 'proven')
    if lib:
        print(f"In the library for '{word}' (library/catalog.json):")
        for e in lib[:10]:
            print(f"  · {e['id']}  [{e.get('status')}]  {e.get('what', '')[:100]}  → {e.get('where', '')[:60]}")
        print()
    if word:                                    # borrow before building (docs/improve.md → triage; skill borrow)
        print("No method here, or a weak one? Look for a ready-made skill, plugin or tool first (skill borrow), then engineer.\n")
    if not rows:
        return print(f"no open items{' for ' + word if word else ''} (improve/backlog.json)")
    for b in rows:
        tag = {'trying': '▶ trying', 'ask-user': '? ask the user'}.get(b['status'], b['status'])
        tag = '▶ DUE before the next round (lesson 70)' if b in due() else tag
        print(f"■ {b['id']}  [{b.get('kind')}, {tag}]  value {value(b):.1f}  (impact {b.get('impact')}, freq {b.get('freq')}, cost {b.get('cost')})")
        print(f"   seen: {b['seen']['what']}")
        print(f"   idea: {b['idea']}")
        print(f"   gain: {b.get('gain', '')}")
        if b.get('result'):
            print(f"   result: {b['result']}")
    print(f"\n{len(rows)} item(s). Pick at most one or two on the path of this task (docs/improve.md → triage).")


def log(job, project, what, seconds, detail=None):
    """append one finished job to the ledger (never raises: the ledger must not break a build)"""
    try:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        row = dict(date=datetime.date.today().isoformat(), project=project, job=job, what=what,
                   seconds=round(float(seconds), 1), detail=detail or {})
        with open(LEDGER, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    except Exception as e:                          # noqa: BLE001
        print('improve.log skipped:', e)


def _ratio(r):
    """seconds of work per second of picture, when the row says how long the picture was"""
    import re
    d = r.get('detail') or {}
    if d.get('ratio_to_picture'):
        return float(d['ratio_to_picture'])
    m = re.search(r'(\d+(?:\.\d+)?) s\b', r.get('what', ''))
    return r['seconds'] / float(m.group(1)) if m and float(m.group(1)) > 5 and r.get('job', '').startswith('picture') else None


def scoreboard(quiet=False):
    """the trend per job (docs/improve.md → the scoreboard): is each kind of job getting faster, and did the last one regress?
    Returns the regressions: a run more than 1.5x its kind's median over earlier runs (at least four)."""
    import statistics
    if not os.path.exists(LEDGER):
        return []
    rows = [json.loads(l) for l in open(LEDGER, encoding='utf-8') if l.strip()]
    by = {}
    for r in rows:
        by.setdefault(r['job'], []).append(r)
    regress = []
    if not quiet:
        print(f"{'job':<24}{'runs':>5}  {'median':>8}  {'best':>8}  {'first→last 5':>14}  latest")
    for job, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        key = [(_ratio(r) if any(_ratio(x) for x in rs) else r['seconds']) for r in rs]
        unit = 'x real time' if any(_ratio(x) for x in rs) else 's'
        vals = [v for v in key if v]
        if len(vals) < 2:
            continue
        med = statistics.median(vals); first = statistics.median(vals[:5]); last = statistics.median(vals[-5:])
        d_last = rs[-1].get('detail') or {}
        in_budget = bool(d_last.get('budget_s')) and rs[-1]['seconds'] <= d_last['budget_s']   # inside its time budget: not a regression
        bad = len(vals) >= 5 and vals[-1] > 1.5 * statistics.median(vals[:-1]) and not in_budget
        if bad:
            regress.append((job, vals[-1], statistics.median(vals[:-1]), unit))
        if not quiet:
            print(f"{job:<24}{len(rs):>5}  {med:>7.1f}  {min(vals):>8.1f}  {first:>6.1f} → {last:<5.1f}  {vals[-1]:.1f} {unit}" + ('   ! regression' if bad else ''))
    if regress and not quiet:
        print('\n! a run that is 1.5x slower than its kind\'s median is a lesson in the making: find out why before the next round (docs/speed.md).')
    return regress


def headline():
    """one line for `status`: how fast are builds now against their first runs, and does anything regress"""
    import statistics
    rows = [json.loads(l) for l in open(LEDGER, encoding='utf-8') if l.strip()] if os.path.exists(LEDGER) else []
    v = [x for x in (_ratio(r) for r in rows if r['job'] == 'picture.build') if x]
    if len(v) < 10:
        return ''
    reg = scoreboard(quiet=True)
    return (f"speed: a minute of picture builds in {statistics.median(v[-5:]):.1f} min now, {statistics.median(v[:5]):.1f} at first "
            f"({len(v)} builds)" + (f"  ! slower than usual: {', '.join(j for j, *_ in reg)} (python -m editor improve scoreboard)" if reg else ''))


def ledger(word=None):
    if not os.path.exists(LEDGER):
        return print('ledger empty (improve/ledger.jsonl)')
    rows = [json.loads(l) for l in open(LEDGER, encoding='utf-8') if l.strip()]
    rows = [r for r in rows if not word or word.lower() in (r['job'] + ' ' + r['what']).lower()]
    by = {}
    for r in rows:
        by.setdefault(r['job'], []).append(r)
    for job, rs in by.items():
        print(f"■ {job}")
        for r in rs:
            d = {k: v for k, v in r.get('detail', {}).items() if isinstance(v, (int, float))}
            top = sorted(d.items(), key=lambda kv: -kv[1])[:3]
            share = ', '.join(f"{k} {v:g}s ({100 * v / r['seconds']:.0f}%)" for k, v in top) if r['seconds'] else ''
            print(f"   {r['date']}  {r['seconds']:>7.1f}s  {r['what']}" + (f"   slowest: {share}" if share else ''))
