"""claudeEditor toolkit: `python -m editor <cmd> <project>`.

Projects live in projects/<name>/ (project.json, rounds/, edits, data). Media (renders, previews, footage) never goes
into git: renders/ and .cache/ are ignored and the user's copies live in Google Drive.
"""
import json, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Project:
    def __init__(self, name):
        self.name = name                     # 'practice' is the practice drills' folder (practice/README.md)
        self.dir = os.path.join(REPO, 'practice') if name == 'practice' else os.path.join(REPO, 'projects', name)
        if not os.path.isdir(self.dir):
            raise SystemExit(f'no project folder {self.dir}')
        pj = os.path.join(self.dir, 'project.json')
        self.meta = json.load(open(pj, encoding='utf-8')) if os.path.exists(pj) else {}

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def cache(self, *parts):
        d = os.path.join(self.dir, '.cache', *parts)
        os.makedirs(d, exist_ok=True)
        return d

    def save_meta(self):
        json.dump(self.meta, open(self.p('project.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
