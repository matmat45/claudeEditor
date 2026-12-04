"""Run research jobs on Antigravity (Gemini 4 Hydrogen) in parallel on the Studio, one `agy -p` per job.

    python3 agy_research.py JOBS.json --out research [--model gemini-4-hydrogen-high] [--parallel 3]

JOBS.json: [{"name": "...", "prompt": "...", "allow": ["command(yt-dlp)", ...] (optional), "cwd": "..." (optional)}]
Each job writes research/<name>.md (the answer) and research/<name>.json (envelope: usage, time). Jobs already answered
are skipped. Antigravity owns YouTube and tedious research (the user, 2026-12-01); the orchestrating agent reads the
answers, checks them, and keeps the taste calls. When research_media.py sits beside this script, each job ends by making
its clips ready (proxy, contact sheet, facts in <cwd>/_ready/): the editor fetches the sheets first, then only what it picks.
"""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGY = os.path.expanduser('~/.local/bin/agy')


def run(job, out, model):
    md = os.path.join(out, job['name'] + '.md')
    if os.path.exists(md):
        return job['name'], 'skip'
    cmd = [AGY, '--model', model, '-p', job['prompt'], '--output-format', 'json', '--print-timeout', job.get('timeout', '40m')]
    if job.get('allow'):
        cmd += ['--settings', json.dumps({'permissions': {'allow': job['allow']}})]
    cwd = os.path.expanduser(job.get('cwd') or out)
    os.makedirs(cwd, exist_ok=True)
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    try:
        env = json.loads(p.stdout)
    except Exception:
        open(md + '.err', 'w').write(p.stdout[-8000:] + '\n---\n' + p.stderr[-8000:])
        return job['name'], 'error'
    open(md, 'w').write(env.get('response') or '')
    json.dump({k: env.get(k) for k in ('status', 'usage', 'duration_seconds', 'num_turns', 'conversation_id')} |
              {'stderr_tail': p.stderr[-2000:]}, open(os.path.join(out, job['name'] + '.json'), 'w'), indent=1)
    rm = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'research_media.py')
    if os.path.exists(rm):              # the job's own last step: its clips get proxies, sheets and facts where they landed,
        subprocess.run([sys.executable, rm, 'prep', cwd], capture_output=True)   # so the editor fetches sheets first
    return job['name'], env.get('status')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('jobs'); ap.add_argument('--out', default='research'); ap.add_argument('--model', default='gemini-4-hydrogen-high')
    ap.add_argument("--parallel", type=int, default=3)
    # never more jobs than the machine's cores minus one: six on the Studio's four cores stalled its bridge for 35 min and
    # the restart lost every report (Ma-Indar whole video, 2026-12-04; docs/lessons.md 65)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    jobs = json.load(open(a.jobs))
    n = max(1, min(a.parallel, (os.cpu_count() or 2) - 1))
    if n < a.parallel:
        print(f"--parallel {a.parallel} capped at {n} (cores - 1)", flush=True)
    with ThreadPoolExecutor(n) as ex:
        for name, st in ex.map(lambda j: run(j, os.path.abspath(a.out), a.model), jobs):
            print(st, name, flush=True)
    print('RESEARCH_DONE', flush=True)
