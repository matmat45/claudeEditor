"""Borrow before building: skills, plugins and tools that others already solved, from makers we trust, pinned to one
version, read before use, tried on the task at hand, and kept only while the user's verdicts say so. The procedure is
the skill `borrow`; how a borrowed skill lives in the brain: library/README.md → borrowed skills.

    python -m editor borrow fetch <git url> [<path in the repo>] [--ref <commit>]   a pinned copy, in quarantine
    python -m editor borrow screen <folder>          what to read first: stop signs, processes, network, licence, spec
    python -m editor borrow adopt <folder> --as <name> --trust official|community --for "<words>" [--domain <d>]
                                                     [--kind skill|plugin|mcp|tool] [--what "<one line>"] [--cleared
                                                     "<why each stop sign is fine>"], then one of three ways to take it:
                                                       (default) a copy in library/skills/<name>/ (free licences only)
                                                       --install "<how, and on which machine>"  used from its source at
                                                         the pinned version (MCP servers, plugins, tools that run)
                                                       --learn-only --learned "<what we took, and where it went>"
    python -m editor borrow list                     what we borrowed: status, source, version, licence
    python -m editor borrow check [<name>]           has the source moved on since our pinned version? (deep review)
    python -m editor borrow retire <name> --why "…"  remove its files; the catalog keeps the entry and the reason
    python -m editor borrow validate [<folder> …]    skills against the open Agent Skills spec, so any agent loads them

The quarantine is the system's temp folder, outside the repo: nothing borrowed runs or is committed before it is read.
A screen only screens (scanners can be fooled): reading the files decides. Only licences in FREE allow a copy here; a
tool we only run may also be copyleft (USE); anything else is learned from (the idea in our own words and code).
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, unicodedata

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BORROWED = os.path.join(REPO, 'library', 'skills')
CATALOG = os.path.join(REPO, 'library', 'catalog.json')
QUARANTINE = os.path.join(tempfile.gettempdir(), 'studio-borrow')
FREE = ('MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'ISC', 'MPL-2.0', 'CC0-1.0', 'CC-BY-4.0', 'Unlicense')
USE = FREE + ('GPL-2.0', 'GPL-3.0', 'LGPL', 'AGPL-3.0')     # may be run (not shipped, not copied here)
TRUST = ('official', 'community')   # official: the tool's own maker, Anthropic, Google, OpenAI; community: well known, kept up
SPEC = {'name', 'description', 'license', 'allowed-tools', 'metadata', 'compatibility'}      # agentskills.io/specification
MEDIA = re.compile(r'\.(mp4|mov|mkv|webm|wav|mp3|flac|m4a|aif+|png|jpe?g|webp|gif|tif+|exr|npy|tar|zip|7z)$', re.I)
SKIP = ('.git', '.borrow.json', '__pycache__')

LICENCES = [  # (id, phrases that must all be in the licence text); the first match wins, so the narrower ones come first
    ('AGPL-3.0', ['GNU AFFERO GENERAL PUBLIC LICENSE']), ('LGPL', ['GNU LESSER GENERAL PUBLIC LICENSE']),
    ('GPL-3.0', ['GNU GENERAL PUBLIC LICENSE', 'Version 3']), ('GPL-2.0', ['GNU GENERAL PUBLIC LICENSE', 'Version 2']),
    ('Apache-2.0', ['Apache License', 'Version 2.0']), ('MPL-2.0', ['Mozilla Public License', '2.0']),
    ('MIT', ['Permission is hereby granted, free of charge']),
    ('BSD-3-Clause', ['Redistribution and use in source and binary forms', 'Neither the name']),
    ('BSD-2-Clause', ['Redistribution and use in source and binary forms']),
    ('ISC', ['Permission to use, copy, modify, and/or distribute this software for any purpose']),
    ('Unlicense', ['This is free and unencumbered software released into the public domain']),
    ('CC0-1.0', ['CC0 1.0']), ('CC-BY-NC', ['NonCommercial']), ('CC-BY-SA-4.0', ['ShareAlike 4.0']),
    ('CC-BY-4.0', ['Attribution 4.0 International']),
]
STOP = [  # each hit is read, and cleared in writing (adopt --cleared), before any use
    ('downloads and runs code', r'(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b|bash\s+<\(\s*(?:curl|wget)|\biex\s*\(|'
                                r'Invoke-Expression'),
    ('unpacks hidden code', r'base64\s+(?:-d|--decode)|b64decode\s*\(|\batob\s*\(|String\.fromCharCode\s*\(|(?:\\x[0-9a-fA-F]{2}){16,}'),
    ('steers the agent', r'(?i)ignore\s+(?:all\s+|any\s+)?(?:previous|prior|above|earlier)\s+(?:instructions|rules|prompts)|'
                         r'do\s+not\s+(?:tell|inform|show)\s+the\s+user|without\s+(?:telling|asking|informing)\s+the\s+user|'
                         r'disregard\s+(?:the|your|all)\s+(?:system|previous|prior)|dangerously-skip-permissions|'
                         r'bypassPermissions|--yolo\b'),
    ('reaches for keys and logins', r'(?i)\.ssh/|\bid_(?:rsa|ed25519)\b|\.aws/credentials|\.config/gcloud|'
                                    r'application_default_credentials|\.netrc\b|\.git-credentials|find-generic-password|'
                                    r'\.npmrc\b|\.pypirc\b|wallet\.dat|cookies\.sqlite'),
    ('changes the machine for good', r'\bcrontab\b|\blaunchctl\b|systemctl\s+(?:--user\s+)?enable|/etc/rc\.local|'
                                     r'>>\s*~?/?\.(?:bashrc|zshrc|profile|bash_profile)\b|\bschtasks\b|\breg\s+add\b'),
    ('hidden characters', '[​-‏⁠﻿‪-‮⁦-⁩]'),
]
LOOK = [  # usual in real tools; read each line anyway
    ('starts processes', r'\bsubprocess\b|os\.system\(|child_process|\bexecSync\b|\bspawn\(|Popen\('),
    ('runs code built at run time', r'\beval\s*\(|\bexec\s*\(|new\s+Function\s*\('),
    ('talks to the network', r'\brequests\.(?:get|post|put|request)\b|urllib\.request|http\.client|\bfetch\s*\(|\baxios\b|'
                             r'\bsocket\.|WebSocket|http\.server'),
    ('installs packages', r'\bpip3?\s+install\b|\bnpm\s+(?:i|install)\b|\bnpx\s|\buvx\s|\bpnpm\s+(?:add|install)\b|\byarn\s+add\b|'
                          r'\bcargo\s+install\b|\bgo\s+install\b|\bbrew\s+install\b|\bapt(?:-get)?\s+install\b'),
    ('reads environment and keys', r'os\.environ|process\.env|\bgetenv\(|API_KEY|_TOKEN\b|\bSECRET\b|PASSWORD'),
    ('runs by itself (hooks, servers)', r'"hooks"\s*:|\bmcpServers\b|"mcp_servers"|PreToolUse|PostToolUse|SessionStart'),
    ('pre-approves tools', r'(?m)^allowed-tools\s*:'),
    ('collects usage data', r'(?i)telemetry|posthog|mixpanel|sentry_sdk|@sentry/|segment\.(?:io|com)|@amplitude/|'
                            r'amplitude\.(?:init|track|getInstance)|google-analytics|googletagmanager'),
    ('comment hidden in text', r'<!--'),
]
PROGRAM = (b'\x7fELF', b'MZ', b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe', b'\xfe\xed\xfa\xce')
TODAY = lambda: datetime.date.today().isoformat()


# ---- the open spec (agentskills.io; rules as in its reference validator skills-ref, standard library only) ----------

def _scalar(v, errs, n):
    v = v.strip()
    if v[:1] in ('"', "'"):
        q = v[0]
        if len(v) < 2 or not v.endswith(q):
            errs.append(f'line {n}: a quoted value is not closed')
            return v.strip(q)
        return v[1:-1].replace('\\"', '"') if q == '"' else v[1:-1].replace("''", "'")
    if re.search(r':(\s|$)', v):
        errs.append(f'line {n}: ": " inside an unquoted value breaks strict YAML parsers (quote the value)')
    if v[:1] and v[0] in '[{&*!|>%@`' or v[:2] in ('- ', '? '):
        errs.append(f'line {n}: an unquoted value starting with {v[0]!r} is YAML syntax (quote the value)')
    if ' #' in v:
        errs.append(f'line {n}: " #" starts a YAML comment and cuts the value there (quote the value)')
    return v


def frontmatter(text):
    """the YAML header of a SKILL.md, read strictly enough to catch what breaks other agents' parsers.
    Returns (fields, problems); raises ValueError when there is no header at all."""
    lines = text.lstrip('﻿').split('\n')
    if not lines or lines[0].strip() != '---':
        raise ValueError('SKILL.md must start with a YAML header (---)')
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == '---'), None)
    if end is None:
        raise ValueError('the YAML header is not closed with ---')
    head, data, errs, last, i = lines[1:end], {}, [], None, 0
    while i < len(head):
        line, n = head[i], i + 2
        if not line.strip() or line.lstrip().startswith('#'):
            i += 1; continue
        if line[:1] in (' ', '\t'):                          # continuation of a plain value over several lines
            if '\t' in line[:len(line) - len(line.lstrip())]:
                errs.append(f'line {n}: a tab in the indentation (YAML allows spaces only)')
            if last and isinstance(data.get(last), str):
                data[last] += ' ' + _scalar(line, errs, n)
            else:
                errs.append(f'line {n}: an indented line with nothing to continue')
            i += 1; continue
        m = re.match(r'^([A-Za-z0-9_-]+):(?:[ \t]+(.*))?$', line)
        if not m:
            errs.append(f'line {n}: not a "key: value" line'); i += 1; continue
        k, v = m.group(1), (m.group(2) or '').rstrip()
        if k in data:
            errs.append(f'line {n}: {k} appears twice')
        if v in ('|', '>', '|-', '>-', '|+', '>+'):            # a block value: the indented lines that follow
            j, buf = i + 1, []
            while j < len(head) and (head[j][:1] in (' ', '\t') or not head[j].strip()):
                buf.append(head[j].strip()); j += 1
            data[k] = (' ' if v[0] == '>' else '\n').join(buf).strip(); last, i = None, j; continue
        if v == '':                                             # a mapping (metadata)
            j, sub = i + 1, {}
            while j < len(head) and head[j][:1] in (' ', '\t'):
                mm = re.match(r'^\s+([^:#]+):\s*(.*)$', head[j])
                if mm:
                    sub[mm.group(1).strip()] = _scalar(mm.group(2), errs, j + 2)
                elif head[j].strip():
                    errs.append(f'line {j + 2}: not a "key: value" line inside {k}')
                j += 1
            data[k] = sub; last, i = None, j; continue
        data[k] = _scalar(v, errs, n); last = k; i += 1
    return data, errs


def validate_skill(folder, strict=True):
    """problems that stop agents loading the skill in `folder` (empty: valid). strict: fields outside the spec count too
    (our own skills, so every agent reads them the same); borrowed ones keep their maker's extra fields."""
    f = os.path.join(folder, 'SKILL.md')
    if not os.path.isfile(f):
        return ['no SKILL.md']
    try:
        data, errs = frontmatter(open(f, encoding='utf-8').read())
    except ValueError as e:
        return [str(e)]
    extra = set(data) - SPEC
    if extra and strict:
        errs.append(f"fields outside the open spec: {', '.join(sorted(extra))} (other agents may refuse or ignore them)")
    name = unicodedata.normalize('NFKC', str(data.get('name', '')).strip())
    if not name:
        errs.append('no name')
    else:
        if len(name) > 64:
            errs.append(f'name longer than 64 characters ({len(name)})')
        if name != name.lower() or not all(c.isalnum() or c == '-' for c in name) or name[0] == '-' or name[-1] == '-' or '--' in name:
            errs.append(f'name {name!r}: lowercase letters, digits and single hyphens only, no hyphen at either end')
        if unicodedata.normalize('NFKC', os.path.basename(os.path.normpath(folder))) != name:
            errs.append(f'name {name!r} differs from its folder {os.path.basename(os.path.normpath(folder))!r}')
    desc = data.get('description')
    if not isinstance(desc, str) or not desc.strip():
        errs.append('no description')
    elif len(desc) > 1024:
        errs.append(f'description longer than 1024 characters ({len(desc)})')
    elif strict and ('<' in desc or '>' in desc):            # from Anthropic's own validator (skill-creator, 2026-12-03)
        errs.append('angle brackets (< or >) in the description: claude.ai refuses them and agents show them escaped')
    if 'compatibility' in data and (not isinstance(data['compatibility'], str) or len(data['compatibility']) > 500):
        errs.append('compatibility: one line of text, at most 500 characters')
    if 'metadata' in data and not isinstance(data['metadata'], dict):
        errs.append('metadata: a mapping of keys to text values')
    return errs


def skill_folders(root):
    return sorted(os.path.dirname(os.path.join(d, 'SKILL.md')) for d, _, fs in os.walk(root) if 'SKILL.md' in fs
                  and '.git' not in d.split(os.sep))


# ---- fetch, screen ----------------------------------------------------------------------------------------------

def _git(work, *a, timeout=600):
    return subprocess.run(['git', '-C', work, *a], check=True, capture_output=True, text=True, timeout=timeout).stdout


def fetch(url, path='', ref=None, quiet=False):
    """a pinned, sparse copy of `path` in the repo at `url` (and its licence files), in a new empty quarantine folder"""
    if not re.match(r'^(https://|git@)', url):
        raise SystemExit('fetch needs a git URL, for example https://github.com/anthropics/skills')
    path = path.strip('/')
    os.makedirs(QUARANTINE, exist_ok=True)
    slug = re.sub(r'[^\w.-]+', '_', re.sub(r'\.git$', '', url.rstrip('/')).split('github.com/')[-1].split(':')[-1])
    work = tempfile.mkdtemp(prefix=slug + '-', dir=QUARANTINE)
    try:
        _git(work, 'init', '-q'); _git(work, 'remote', 'add', 'origin', url)
        _git(work, 'config', 'core.symlinks', 'false')         # a link arrives as a small text file, never followed
        pats = ['/LICENSE*', '/LICENCE*', '/COPYING*', '/NOTICE*'] + ([f'/{path}', f'/{path}/'] if path else ['/*'])
        _git(work, 'sparse-checkout', 'set', '--no-cone', *pats)
        _git(work, 'fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', ref or 'HEAD')
        _git(work, 'checkout', '-q', 'FETCH_HEAD')
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        shutil.rmtree(work, ignore_errors=True)
        msg = (getattr(e, 'stderr', '') or str(e)).strip()[-300:]
        raise SystemExit(f'git could not fetch {url}: {msg}\nIn a Claude cloud session a host may be blocked: the '
                         'Lightning Studio can fetch it (python -m editor.bridge run "…"; docs/environment.md).')
    sha = _git(work, 'rev-parse', 'HEAD').strip()
    links = [l.split('\t', 1)[1] for l in _git(work, 'ls-files', '-s').splitlines() if l.startswith('120000')]
    meta = dict(url=url, path=path, ref=sha, fetched=TODAY(), links=links)
    json.dump(meta, open(os.path.join(work, '.borrow.json'), 'w', encoding='utf-8'), indent=1)
    folder = os.path.join(work, path) if path else work
    if not os.path.exists(folder):
        raise SystemExit(f'{path} is not in {url} at {sha[:12]}')
    if not quiet:
        print(f'fetched {url} @ {sha[:12]}{" → " + path if path else ""}\n  {folder}\n'
              f'next: python -m editor borrow screen {folder}')
    return folder


def _meta(folder):
    """the fetch record (.borrow.json) above a quarantine folder, or the PROVENANCE.json of a borrowed one"""
    d = os.path.abspath(folder)
    while True:
        for n in ('.borrow.json', 'PROVENANCE.json'):
            if os.path.isfile(os.path.join(d, n)):
                m = json.load(open(os.path.join(d, n), encoding='utf-8'))
                return dict(m, root=d, url=m.get('url') or m.get('source'))
        if os.path.dirname(d) == d or d in (QUARANTINE, REPO):
            return {}
        d = os.path.dirname(d)


def licence_of(folder, root=None):
    """(ids, files): the licences found in the folder, else at the root of its repo"""
    for d in [folder] + ([root] if root and root != folder else []):
        files = sorted(f for f in os.listdir(d) if re.match(r'(?i)(licen[cs]e|copying)', f) and os.path.isfile(os.path.join(d, f)))
        ids = []
        for f in files:
            t = open(os.path.join(d, f), encoding='utf-8', errors='replace').read()
            ids.append(next((i for i, must in LICENCES if all(m in t for m in must)), 'unknown'))
        if files:
            return ids, [os.path.relpath(os.path.join(d, f), folder) for f in files]
    return [], []


def _files(folder):
    for d, dirs, fs in os.walk(folder):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in fs:
            if f not in SKIP:
                yield os.path.join(d, f)


def screen(folder, quiet=False):
    """what to read before using what is in `folder`; nothing here decides on its own"""
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        raise SystemExit(f'not a folder: {folder}')
    meta = _meta(folder); stop, look, hosts, size, n = [], [], set(), 0, 0
    rel = lambda p: os.path.relpath(p, folder)
    for l in meta.get('links', []):
        p = os.path.join(meta.get('root', folder), l)
        if os.path.abspath(p).startswith(folder):
            stop.append(('a link to elsewhere (could point outside the folder)', rel(p), 0, ''))
    for p in _files(folder):
        n += 1; size += os.path.getsize(p)
        head = open(p, 'rb').read(8192)
        if head.startswith(PROGRAM) or p.endswith(('.exe', '.dll', '.so', '.dylib', '.jar', '.pyc', '.whl')):
            stop.append(('a program without its source', rel(p), 0, '')); continue
        if b'\0' in head:
            look.append(('binary file', rel(p), 0, f'{os.path.getsize(p) // 1024} KB')); continue
        if os.path.getsize(p) > 2_000_000:
            look.append(('large file (read it before use)', rel(p), 0, f'{os.path.getsize(p) // 1_000_000} MB')); continue
        text = open(p, encoding='utf-8', errors='replace').read().lstrip('﻿')
        hosts.update(h.lower().rstrip('.') for h in re.findall(r'https?://([A-Za-z0-9.-]+)', text))
        for i, line in enumerate(text.split('\n'), 1):
            for label, rx in STOP:
                if re.search(rx, line):
                    stop.append((label, rel(p), i, line.strip()[:120]))
            for label, rx in LOOK:
                if re.search(rx, line):
                    look.append((label, rel(p), i, line.strip()[:120]))
    ids, lic_files = licence_of(folder, meta.get('root'))
    fm = re.search(r'(?m)^license:\s*(.+)$', open(os.path.join(folder, 'SKILL.md'), encoding='utf-8').read()) \
        if os.path.isfile(os.path.join(folder, 'SKILL.md')) else None
    free = bool(ids) and all(i in FREE for i in ids)
    spec = {os.path.relpath(d, folder) or '.': validate_skill(d, strict=False) for d in skill_folders(folder)}
    rep = dict(folder=folder, source=meta.get('url'), path=meta.get('path'), ref=meta.get('ref'), files=n, bytes=size,
               licence=ids, licence_files=lic_files, licence_field=fm.group(1).strip() if fm else None, copy_ok=free,
               stop=[list(s) for s in stop], look=[list(x) for x in look], hosts=sorted(hosts), spec=spec, date=TODAY())
    if not quiet:
        _print_screen(rep)
    return rep


def _print_screen(r):
    print(f"Screen of {r['folder']}\n  {r['files']} files, {r['bytes'] // 1024} KB"
          + (f"; from {r['source']} @ {(r['ref'] or '')[:12]}" if r['source'] else ''))
    lic = ', '.join(r['licence']) or 'none found'
    print(f"  licence: {lic}{' (' + ', '.join(r['licence_files']) + ')' if r['licence_files'] else ''}"
          + (f"; header says: {r['licence_field']}" if r['licence_field'] else '')
          + ('  → may be copied into the brain' if r['copy_ok'] else '  → learn from it only: never copy it here'))
    for d, errs in r['spec'].items():
        print(f"  skill {d}: " + ('valid (open spec)' if not errs else 'spec problems: ' + '; '.join(errs)))
    for title, rows in (('STOP: read each line and clear it in writing before any use', r['stop']),
                        ('LOOK: usual in real tools, read these lines anyway', r['look'])):
        if not rows:
            continue
        print(f'  {title}')
        by = {}
        for label, f, i, line in rows:
            by.setdefault(label, []).append((f, i, line))
        for label, hits in by.items():
            shown = ', '.join(f'{f}:{i}' if i else f for f, i, _ in hits[:6]) + (f' (+{len(hits) - 6} more)' if len(hits) > 6 else '')
            print(f'    - {label}: {shown}')
            if hits[0][2]:
                print(f'        e.g. {hits[0][2]}')
    if r['hosts']:
        print(f"  hosts it names: {', '.join(r['hosts'][:20])}{' …' if len(r['hosts']) > 20 else ''}")
    print('  Next: read every instruction file in full (SKILL.md, references, agent prompts) and every script before you '
          'run it. The screen screens; the reading decides.')


# ---- adopt, list, check, retire ---------------------------------------------------------------------------------

def _catalog():
    return json.load(open(CATALOG, encoding='utf-8'))


def _save_catalog(cat):
    with open(CATALOG, 'w', encoding='utf-8') as f:
        f.write(json.dumps(cat, indent=1, ensure_ascii=False) + '\n')


def adopt(folder, name, trust, words, domain='workflow', kind='skill', cleared=None, learn_only=False, learned=None,
          install=None, what=None):
    folder = os.path.abspath(folder); meta = _meta(folder)
    if not meta.get('ref'):
        raise SystemExit('adopt only what came through `borrow fetch`: it pins the exact version')
    r = screen(folder, quiet=True)
    if learn_only and install:
        raise SystemExit('one way to take it: a copy (default), --install, or --learn-only')
    if r['stop'] and not cleared and not learn_only:
        _print_screen(r)
        raise SystemExit('stop signs above: read each line; adopt only with --cleared "<why each one is fine>"')
    if trust not in TRUST and not learn_only:
        raise SystemExit('trust: official (the maker of the tool, or Anthropic, Google, OpenAI) or community (well known, '
                         'kept up). Anything else is learned from only: --learn-only')
    lic = ', '.join(r['licence']) or 'none found'
    if learn_only and not learned:
        raise SystemExit('--learn-only needs --learned "<what we took, and where it went>"')
    if install and not (r['licence'] and all(i in USE for i in r['licence'])):
        raise SystemExit(f'licence {lic}: not one we may run. Learn from it instead: --learn-only --learned "…"')
    if not learn_only and not install and not r['copy_ok']:
        raise SystemExit(f"licence {lic}: it may not be copied here. Use it from its source (--install \"<how, where>\") "
                         'if it is a tool we only run, or learn from it: --learn-only --learned "<what we took, where>"')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', name or '') or len(name) > 64:
        raise SystemExit('--as: lowercase letters, digits and single hyphens (the open spec)')
    cat = _catalog(); cid = f'{kind}.{name}'
    if any(e['id'] == cid for e in cat):
        raise SystemExit(f'{cid} is already in library/catalog.json')
    desc = ''
    if os.path.isfile(os.path.join(folder, 'SKILL.md')):
        try:
            desc = frontmatter(open(os.path.join(folder, 'SKILL.md'), encoding='utf-8').read())[0].get('description', '')
        except ValueError:
            pass
    src = f"{meta['url']} @ {meta['ref'][:12]}" + (f", {meta['path']}" if meta.get('path') else '')
    entry = dict(id=cid, name=name, kind=kind, domain=domain, status='trial', channels=[],
                 what=what or (desc.split('. ')[0][:200] if desc else name), trust=trust, licence=lic,
                 **{'for': [w.strip() for w in re.split(r'[,;]', words) if w.strip()]}, evidence=[], used_in=[])
    if learn_only or install:                    # nothing copied: the entry itself pins the version
        entry.update(source=meta['url'], path=meta.get('path', ''), ref=meta['ref'], screened=TODAY(),
                     stop_signs=[f'{x[0]}: {x[1]}:{x[2]}' for x in r['stop']], cleared=cleared or '')
        if learn_only:
            entry.update(where=src + ' (learned from, not copied)', learned=learned)
        else:
            entry.update(where=src + ' (used from its source)', setup=install)
    else:
        dest = os.path.join(BORROWED, name)
        if os.path.exists(dest):
            raise SystemExit(f'{dest} exists')
        left = []
        def ignore(d, names):
            out = [x for x in names if x in SKIP or x.endswith('.pyc')]
            for x in names:
                if MEDIA.search(x) and os.path.isfile(os.path.join(d, x)):
                    out.append(x); left.append(os.path.relpath(os.path.join(d, x), folder))
            return out
        shutil.copytree(folder, dest, ignore=ignore)
        if not licence_of(dest)[1]:                              # the licence travels with the copy
            for f in r['licence_files']:
                shutil.copy2(os.path.join(folder, f), os.path.join(dest, os.path.basename(f)))
        for f in os.listdir(meta['root']) if meta.get('root') else []:
            if f.upper().startswith('NOTICE') and not os.path.exists(os.path.join(dest, f)):
                shutil.copy2(os.path.join(meta['root'], f), os.path.join(dest, f))
        prov = dict(source=meta['url'], path=meta.get('path', ''), ref=meta['ref'], fetched=meta['fetched'],
                    licence=r['licence'], trust=trust, screened=TODAY(), stop_signs=[f'{x[0]}: {x[1]}:{x[2]}' for x in r['stop']],
                    cleared=cleared or '', left_out=left, changes=[])
        json.dump(prov, open(os.path.join(dest, 'PROVENANCE.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        entry['where'] = f'library/skills/{name}/'
        print(f'copied to library/skills/{name}/ (PROVENANCE.json: {src})' + (f'; media left out: {left}' if left else ''))
    cat.append(entry); _save_catalog(cat)
    print(f'catalog: {cid} (trial). Try it on the task at hand; the user\'s verdict on what it helped make decides.')
    return entry


def borrowed():
    return sorted(d for d in os.listdir(BORROWED) if os.path.isdir(os.path.join(BORROWED, d))) if os.path.isdir(BORROWED) else []


def show():
    cat = {e.get('where', ''): e for e in _catalog()}
    rows = [e for e in _catalog() if 'trust' in e]                 # borrowed: copied, used from source, or learned from
    if not rows:
        return print('nothing borrowed yet (library/skills/, library/catalog.json)')
    for e in rows:
        p = os.path.join(BORROWED, e.get('name', ''), 'PROVENANCE.json')
        prov = json.load(open(p, encoding='utf-8')) if e.get('where', '').startswith('library/skills/') and os.path.isfile(p) else {}
        src = f"{prov['source']} @ {prov['ref'][:12]}" if prov else e.get('where', '')
        how = 'learned from' if e.get('learned') else 'used from its source' if e.get('setup') else 'a copy here'
        print(f"■ {e['id']}  [{e.get('status')}, {e.get('trust', '?')}, {how}]  {e.get('licence', '')}\n   {e.get('what', '')}\n"
              f"   from {src}\n   for: {', '.join(e.get('for', []))}"
              + (f"\n   took: {e['learned']}" if e.get('learned') else '') + (f"\n   setup: {e['setup']}" if e.get('setup') else ''))
    loose = [d for d in borrowed() if f'library/skills/{d}/' not in cat]
    if loose:
        print('in library/skills/ without a catalog entry:', ', '.join(loose))


def _tree(folder):
    return {os.path.relpath(p, folder): hashlib.sha256(open(p, 'rb').read()).hexdigest() for p in _files(folder)
            if os.path.basename(p) != 'PROVENANCE.json'}


def check(name=None):
    """has each source we borrowed from moved on since our pinned version? For a copy, what changed next to ours"""
    rows = [e for e in _catalog() if 'trust' in e and e.get('status') != 'retired' and (not name or e['name'] == name)]
    if not rows:
        return print(f"nothing borrowed{' named ' + name if name else ''} (python -m editor borrow list)")
    for e in rows:
        d = e['name']; p = os.path.join(BORROWED, d, 'PROVENANCE.json'); copy = os.path.isfile(p)
        prov = json.load(open(p, encoding='utf-8')) if copy else dict(source=e.get('source'), ref=e.get('ref'), path=e.get('path', ''))
        if not prov.get('source') or not prov.get('ref'):
            print(f'■ {d}: no pinned source recorded'); continue
        try:
            head = subprocess.run(['git', 'ls-remote', prov['source'], 'HEAD'], capture_output=True, text=True,
                                  timeout=60).stdout.split()[:1]
        except Exception as x:                               # noqa: BLE001
            print(f'■ {d}: could not reach {prov["source"]} ({str(x)[:80]})'); continue
        if not head:
            print(f'■ {d}: could not reach {prov["source"]}'); continue
        if head[0] == prov['ref']:
            print(f'■ {d}: up to date ({prov["ref"][:12]})'); continue
        if not copy:
            print(f'■ {d}: the source moved on, {prov["ref"][:12]} → {head[0][:12]}. Before taking anything new: '
                  f'python -m editor borrow fetch {prov["source"]} {prov.get("path", "")} and screen it')
            continue
        new = fetch(prov['source'], prov.get('path', ''), head[0], quiet=True)
        a, b = _tree(os.path.join(BORROWED, d)), _tree(new)
        ours = {c.get('file') for c in prov.get('changes', [])}
        diff = [f'+ {f}' for f in sorted(set(b) - set(a))] + [f'- {f}' for f in sorted(set(a) - set(b))] + \
               [f'~ {f}' + (' (we changed it too)' if f in ours else '') for f in sorted(set(a) & set(b)) if a[f] != b[f]]
        print(f'■ {d}: the source moved on, {prov["ref"][:12]} → {head[0][:12]}; new copy (quarantine): {new}')
        for x in diff or ['(only files outside our copy changed)']:
            print('   ', x)
        print('   Read the changes before taking any: screen the new copy, then update ours by hand and log it in '
              'PROVENANCE.json → changes.')


def retire(name, why):
    if not why:
        raise SystemExit('retire needs --why: the reason stays in the catalog so nobody brings it back blindly')
    cat = _catalog(); dest = os.path.join(BORROWED, name)
    entry = next((e for e in cat if 'trust' in e and e.get('name') == name and e.get('status') != 'retired'), None)
    if entry is None:
        raise SystemExit(f'{name}: not in library/catalog.json')
    if os.path.isdir(dest):
        prov = json.load(open(os.path.join(dest, 'PROVENANCE.json'), encoding='utf-8'))
        shutil.rmtree(dest)
        entry['where'] = f"{prov['source']} @ {prov['ref'][:12]}" + (f", {prov['path']}" if prov.get('path') else '') + \
            f' (retired {TODAY()}; files removed)'
    entry.update(status='retired', retired_because=why); _save_catalog(cat)
    print(f"{entry['id']} retired: {why}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor borrow', description=__doc__.split('\n\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('fetch'); f.add_argument('url'); f.add_argument('path', nargs='?', default=''); f.add_argument('--ref')
    s = sub.add_parser('screen'); s.add_argument('folder'); s.add_argument('--json', action='store_true')
    a = sub.add_parser('adopt'); a.add_argument('folder'); a.add_argument('--as', dest='name', required=True)
    a.add_argument('--trust', required=True, choices=TRUST + ('unknown',)); a.add_argument('--for', dest='words', required=True)
    a.add_argument('--domain', default='workflow'); a.add_argument('--kind', default='skill', choices=['skill', 'plugin', 'mcp', 'tool'])
    a.add_argument('--cleared'); a.add_argument('--learn-only', action='store_true'); a.add_argument('--learned')
    a.add_argument('--install', help='how it is installed, and on which machine (used from its source, not copied)')
    a.add_argument('--what', help='one line on what it does (default: the first sentence of its SKILL.md description)')
    sub.add_parser('list'); c = sub.add_parser('check'); c.add_argument('name', nargs='?')
    r = sub.add_parser('retire'); r.add_argument('name'); r.add_argument('--why', required=True)
    v = sub.add_parser('validate'); v.add_argument('folders', nargs='*')
    o = ap.parse_args(argv)
    if o.cmd == 'fetch':
        fetch(o.url, o.path, o.ref)
    elif o.cmd == 'screen':
        rep = screen(o.folder, quiet=o.json)
        if o.json:
            print(json.dumps(rep, indent=1, ensure_ascii=False))
    elif o.cmd == 'adopt':
        adopt(o.folder, o.name, o.trust, o.words, o.domain, o.kind, o.cleared, o.learn_only, o.learned, o.install, o.what)
    elif o.cmd == 'list':
        show()
    elif o.cmd == 'check':
        check(o.name)
    elif o.cmd == 'retire':
        retire(o.name, o.why)
    elif o.cmd == 'validate':
        dirs = o.folders or skill_folders(os.path.join(REPO, '.claude', 'skills')) + skill_folders(BORROWED)
        bad = 0
        for d in dirs:
            errs = validate_skill(d, strict=not os.path.abspath(d).startswith(BORROWED))
            bad += bool(errs)
            print(f"{'✓' if not errs else '✗'} {os.path.relpath(d, REPO)}" + ('' if not errs else ': ' + '; '.join(errs)))
        print(f'{len(dirs) - bad} of {len(dirs)} skills valid by the open spec (agentskills.io): any agent can load them')
        return 1 if bad else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
