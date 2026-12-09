"""Journal and switch only the verified files of a resident resource revision."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile

from install import atomic_write, json_bytes, require


def file_hash(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def current_hash(path):
    return file_hash(path) if path.is_file() else None


def write_json(path, data):
    atomic_write(path, json_bytes(data, pretty=True, newline=True))


def under(root, relative):
    part = Path(relative)
    require(not part.anchor and bool(part.parts) and '..' not in part.parts, f'Invalid relative file: {relative}')
    path = (root / part).resolve()
    require(path.is_relative_to(root.resolve()), f'File escapes its root: {relative}')
    return path


def replace_from(source, target, expected):
    target.parent.mkdir(parents=True, exist_ok=True)
    handle = NamedTemporaryFile(dir=target.parent, prefix='.revision-', delete=False)
    temp = Path(handle.name)
    try:
        with handle, source.open('rb') as stream:
            shutil.copyfileobj(stream, handle, 1024 * 1024)
        require(file_hash(temp) == expected, f'Copy hash differs: {source}')
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


class Changes:
    def __init__(self, roots, ready):
        self.roots = roots
        self.ready = ready
        self.rows = []

    def add(self, scope, rel, source, *, before=...):
        dest = under(self.roots[scope], rel)
        old = current_hash(dest)
        require(before is ... or before == old, f'Baseline changed during preparation: {dest}')
        new = file_hash(under(self.ready, source)) if source is not None else None
        if new == old:
            return
        require(scope != 'town' or new is not None, f'Cannot remove existing town assets: {rel}')
        if old is not None:
            backup = under(self.ready / 'previous' / scope, rel)
            replace_from(dest, backup, old)
        self.rows.append({'scope': scope, 'path': Path(rel).as_posix(), 'before': old, 'after': new,
                          'source': Path(source).as_posix() if source is not None else None})

    def seal(self):
        keys = [(row['scope'], row['path']) for row in self.rows]
        require(len(keys) == len(set(keys)), 'A destination occurs twice in the switch plan')
        # Stage immutable bytes before any metadata pointing at them. The top-level
        # pack indexes become active last. Reversing this order also supports undo.
        def priority(row):
            path = Path(row['path'])
            if row['after'] is None:
                return 4
            if path.name in ('index.json', 'archives.json', 'SHA256SUMS.txt'):
                return 3
            if path.suffix in ('.json', '.tsv'):
                return 2
            return 1
        self.rows.sort(key=priority)
        path = self.ready / 'switch-plan.json'
        write_json(path, {'format': 'lythomere.resident-revision-switch/1', 'files': self.rows})
        return file_hash(path)


def switch(roots, ready, *, rollback=False):
    plan = ready / 'switch-plan.json'
    report = json.loads((ready / 'pack-check.json').read_bytes())
    require(report.get('status') == 'passed' and file_hash(plan) == report['switch_plan_sha256'], 'No matching verified switch plan')
    rows = json.loads(plan.read_bytes())['files']
    if rollback:
        rows.reverse()
    tasks, retained = [], []
    for row in rows:
        scope, rel = row['scope'], row['path']
        target = under(roots[scope], rel)
        old, new = row['before'], row['after']
        previous = under(ready / 'previous' / scope, rel) if old else None
        candidate = under(ready, row['source']) if new else None
        if rollback:
            old, new, previous, candidate = new, old, candidate, previous
        actual = current_hash(target)
        require(actual in (old, new), f'Live file differs from both recorded revisions: {target}')
        if actual == new:
            continue
        # Published immutable town URLs may already have readers with the newer
        # index. Retain their bytes on undo and list each path for the owner.
        if rollback and scope == 'town' and new is None and ('pages' in Path(rel).parts or 'clips' in Path(rel).parts):
            retained.append(rel)
            continue
        for src, expected in ((previous, old), (candidate, new)):
            if src is not None:
                require(file_hash(src) == expected, f'Recorded file changed: {src}')
        tasks.append((target, previous, candidate, old, new))
    done = []
    try:
        for target, previous, candidate, old, new in tasks:
            require(current_hash(target) == old, f'File changed during the switch: {target}')
            if candidate is None:
                target.unlink()
            else:
                replace_from(candidate, target, new)
            done.append((target, previous, old, new))
    except (OSError, ValueError, KeyboardInterrupt):
        for target, previous, old, new in reversed(done):
            require(current_hash(target) == new, f'File changed during recovery: {target}')
            if previous is None:
                target.unlink()
            else:
                replace_from(previous, target, old)
        raise
    return {'operation': 'rollback' if rollback else 'apply', 'files_switched': len(done), 'retained_town_files': retained}
