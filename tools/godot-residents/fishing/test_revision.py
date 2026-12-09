"""Regression coverage for exact artist handoffs and a reversible pack switch."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import revision
import revision_files as files

FIRST = 'glm/fishing-cast/back'
SECOND = 'grok/farm-harvest/front-left'


class RevisionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.roots = {scope: self.base / scope for scope in ('art', 'town', 'release')}
        self.ready = self.base / 'ready'
        self.changes = files.Changes(self.roots, self.ready)

    def write(self, root, name, raw):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return path

    def add(self, scope, name, old, new):
        if old is not None:
            self.write(self.roots[scope], name, old)
        if new is not None:
            self.write(self.ready, name, new)
        self.changes.add(scope, name, name if new is not None else None)

    def seal(self):
        digest = self.changes.seal()
        files.write_json(self.ready / 'pack-check.json', {'status': 'passed', 'switch_plan_sha256': digest})

    def test_inventory_keeps_partial_and_duplicate_keys_separate_from_confirmed(self):
        release = self.roots['release']
        files.write_json(release / 'review/before-revisions/visual-notes.json', {
            'fishing/' + FIRST: {'status': 'filmstrip-issue'}, 'farm/' + SECOND: {'status': 'filmstrip-issue'}})
        for team, prefix, key, name in [('A', 'sequences', FIRST, 'sequence.json'), ('A', 'runtime/clips', FIRST, 'clip.json'),
                                       ('B', 'runtime/clips', FIRST, 'clip.json'), ('B', 'sequences', SECOND, 'sequence.json')]:
            self.write(revision.drop(release, team), f'{prefix}/{key}/{name}', b'{}')
        info = revision.intake(release)
        self.assertEqual(info['observed_in_both_drops'], [FIRST])
        self.assertEqual(info['drops']['A']['paired'], [FIRST])
        self.assertEqual(info['drops']['B']['partial'], [FIRST, SECOND])
        with self.assertRaisesRegex(ValueError, 'assigned twice'):
            revision.confirmed(release, [FIRST], [FIRST, SECOND])
        with self.assertRaisesRegex(ValueError, 'missing='):
            revision.confirmed(release, [], [SECOND])
        owners = revision.confirmed(release, [FIRST], [SECOND])
        self.assertEqual(owners, {tuple(FIRST.split('/')): 'A', tuple(SECOND.split('/')): 'B'})

    def test_apply_retry_and_rollback_retain_cached_town_urls(self):
        cas = 'godot/resident-runtime-web/pages/0123456789abcdef.webp'
        self.add('town', cas, None, b'new page')
        self.add('town', 'godot/resident-runtime-web/index.json', b'old index', b'new index')
        self.add('release', 'runtime/old-page.webp', b'obsolete atlas', None)
        self.add('release', 'packages/glm.zip', b'former ZIP', b'new ZIP')
        historic = self.write(self.roots['town'], 'godot/resident-runtime-web/pages/historical.webp', b'old page')
        self.seal()
        self.assertEqual(files.switch(self.roots, self.ready)['files_switched'], 4)
        self.assertEqual(files.switch(self.roots, self.ready)['files_switched'], 0)
        result = files.switch(self.roots, self.ready, rollback=True)
        self.assertEqual(result['retained_town_files'], [cas])
        self.assertEqual((self.roots['release'] / 'packages/glm.zip').read_bytes(), b'former ZIP')
        self.assertEqual((self.roots['release'] / 'runtime/old-page.webp').read_bytes(), b'obsolete atlas')
        self.assertEqual(historic.read_bytes(), b'old page')
        self.assertEqual(files.switch(self.roots, self.ready)['files_switched'], 3)

    def test_locked_index_restores_written_files_and_external_edit_aborts_before_writes(self):
        self.add('release', 'a.png', b'old png', b'new png')
        self.add('art', 'index.json', b'old index', b'new index')
        self.seal()
        target = self.roots['art'] / 'index.json'
        original = files.replace_from
        def locked(src, dest, digest):
            if dest == target:
                raise PermissionError('locked index')
            original(src, dest, digest)
        with patch.object(files, 'replace_from', side_effect=locked):
            with self.assertRaisesRegex(PermissionError, 'locked index'):
                files.switch(self.roots, self.ready)
        self.assertEqual((self.roots['release'] / 'a.png').read_bytes(), b'old png')
        target.write_bytes(b'teammate index')
        with self.assertRaisesRegex(ValueError, 'differs from both'):
            files.switch(self.roots, self.ready)
        self.assertEqual((self.roots['release'] / 'a.png').read_bytes(), b'old png')
        self.assertEqual(target.read_bytes(), b'teammate index')

    def test_modified_candidate_or_plan_cannot_be_published(self):
        self.add('release', 'packages/glm.zip', b'old zip', b'new zip')
        self.seal()
        (self.ready / 'packages/glm.zip').write_bytes(b'changed after validation')
        with self.assertRaisesRegex(ValueError, 'Recorded file changed'):
            files.switch(self.roots, self.ready)
        (self.ready / 'switch-plan.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'matching verified switch plan'):
            files.switch(self.roots, self.ready)
        self.assertEqual((self.roots['release'] / 'packages/glm.zip').read_bytes(), b'old zip')

    def test_changed_archive_must_preserve_other_directions_and_source_metadata(self):
        import json
        def build(name, other):
            path = self.base / name
            with ZipFile(path, 'w') as z:
                z.writestr(f'runtime/clips/{FIRST}/clip.json', name)
                z.writestr('source/anchors/glm.json', other)
                z.writestr('index.json', json.dumps({'clips': {'fishing-cast': {'back': name, 'front': 'old'}}}))
            return path
        old = build('old.zip', 'same source')
        key = [tuple(FIRST.split('/'))]
        revision.compare_archive(old, build('new.zip', 'same source'), key)
        with self.assertRaisesRegex(ValueError, 'Unrelated ZIP member'):
            revision.compare_archive(old, build('bad.zip', 'different source'), key)


if __name__ == '__main__':
    unittest.main()
