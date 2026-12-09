"""Inspect, prepare, publish or roll back the six reviewed river-and-field clips.

inventory only inspects artist drops. prepare accepts confirmed --a / --b
actor/action/direction keys (repeatable), or --list-a / --list-b text files,
one key per line. All candidates live under work/revision2-exports/ready.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import install
import package_work as packages
from revision_files import Changes, file_hash, write_json, switch

read = install.document
require = install.require
HERE = Path(__file__).resolve().parent
CATALOG = HERE.parents[2]
COLLECTION = Path('collection/characters/resident-river-and-field')
TIERS = {'low': 'resident-runtime-web', 'medium': 'resident-runtime-web-medium', 'high': 'resident-runtime-web-high'}


def review_keys(release):
    saved = release / 'review/before-revisions/visual-notes.json'
    notes = read(saved if saved.is_file() else release / 'review/visual-notes.json')
    return {install.clip_key(k.split('/', 1)[1]) for k, note in notes.items() if note['status'] == 'filmstrip-issue'}


def drop(release, team):
    return release / 'work' / f'art-fixes-{team}'


def intake(release):
    expected = review_keys(release)
    groups = {}
    discovered = {}
    for team in ('A', 'B'):
        root = drop(release, team)
        sequences = root / 'sequences'
        clips = root / 'runtime/clips'
        seqs = {p.parent.relative_to(sequences).parts for p in sequences.glob('*/*/*/sequence.json')}
        runs = {p.parent.relative_to(clips).parts for p in clips.glob('*/*/*/clip.json')}
        discovered[team] = (seqs | runs) & expected
        groups[team] = {'path': root.relative_to(release).as_posix(), 'directory_exists': root.is_dir(),
                        'paired': sorted('/'.join(k) for k in expected & seqs & runs),
                        'partial': sorted('/'.join(k) for k in expected & (seqs ^ runs)),
                        'other_keys_on_disk': len((seqs | runs) - expected)}
    return {'format': 'lythomere.resident-revision-intake/1', 'expected': sorted('/'.join(k) for k in expected),
            'drops': groups, 'observed_in_both_drops': sorted('/'.join(k) for k in discovered['A'] & discovered['B'])}


def confirmed(release, group_a, group_b):
    owners = {}
    for team, names in [('A', group_a), ('B', group_b)]:
        for name in names:
            key = install.clip_key(name)
            require(key not in owners, f'{name} was assigned twice ({owners.get(key)} and {team})')
            owners[key] = team
    expected = review_keys(release)
    require(expected and set(owners) == expected,
            f'Confirmed keys differ from the review: missing={sorted(expected - owners.keys())}, extra={sorted(owners.keys() - expected)}')
    return owners


def named_files(root, key):
    leaf = Path(*key)
    seq = Path('sequences') / leaf
    run = Path('runtime/clips') / leaf
    meta = read(root / seq / 'sequence.json')
    clip = read(root / run / 'clip.json')
    names = [Path('frames') / f'{i:03d}.png' for i in range(len(meta['frames']))]
    require([f['file'] for f in meta['frames']] == [n.as_posix() for n in names], f'Invalid sequence members: {leaf}')
    require(meta['sheet']['file'] == 'sheet.png' and meta['preview'] == 'preview.png', f'Invalid preview paths: {leaf}')
    atlases = [p['file'] for p in clip['atlases']]
    require(atlases and len(atlases) == len(set(atlases)) and all(packages.re.fullmatch(r'atlas-[A-Za-z0-9_-]+\.webp', n) for n in atlases), f'Invalid atlas names: {leaf}')
    return {seq / n for n in ['sequence.json', 'sheet.png', 'preview.png', *names]} | {run / n for n in ['clip.json', *atlases]}


def copy_file(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def copy_selection(release, ready, owners, changes):
    from verify_frames import verify_clip
    # The full runtime is compared byte for byte by the existing handoff verifier.
    # Only the four rebuilt archives need the high-resolution sequences.
    selected = {release / prefix / Path(*key) for key in owners for prefix in ('sequences', 'runtime/clips')}
    def skip_selected(folder, children):
        return children if Path(folder) in selected else ()
    shutil.copytree(release / 'runtime', ready / 'runtime', ignore=skip_selected)
    for actor in sorted({k[0] for k in owners}):
        shutil.copytree(release / 'sequences' / actor, ready / 'sequences' / actor, ignore=skip_selected)
    results = {}
    for key, team in sorted(owners.items()):
        source = drop(release, team)
        old, new = named_files(release, key), named_files(source, key)
        for rel in sorted(new):
            copy_file(source / rel, ready / rel)
        detail, _, _ = verify_clip(ready, key, lambda action, count: ())
        require(all(v in ('PASS', 'N/A') for v in detail['checks'].values()), f'{key}: {detail["details"]}')
        path = Path('runtime/clips', *key, 'clip.json')
        old_pages = [p['sha256'] for p in read(release / path)['atlases']]
        new_pages = [p['sha256'] for p in read(ready / path)['atlases']]
        require(old_pages != new_pages, f'No revised atlas pixels supplied: {key}')
        for rel in sorted(old | new):
            changes.add('release', rel, rel if rel in new else None)
        results['/'.join(key)] = {'team': team, 'source_atlases': old_pages, 'revised_atlases': new_pages,
                                  'checks': detail['checks'], 'frames': detail['metrics']['frames']}
    return results


def compare_archive(before, after, keys):
    changed_prefixes = tuple(f'{prefix}/{"/".join(key)}/' for key in keys for prefix in ('sequences', 'runtime/clips'))
    with ZipFile(before) as old, ZipFile(after) as new:
        def unaffected(archive):
            return {name for name in archive.namelist() if name != 'index.json' and not name.startswith(changed_prefixes)}
        same = unaffected(old)
        require(same == unaffected(new), f'Unrelated ZIP members changed: {before.name}')
        for name in same:
            require(old.read(name) == new.read(name), f'Unrelated ZIP member differs: {before.name}/{name}')
        old_index, new_index = [json.loads(z.read('index.json')) for z in (old, new)]
        for _, action, direction in keys:
            del old_index['clips'][action][direction], new_index['clips'][action][direction]
        require(old_index == new_index, f'Unrelated ZIP index metadata changed: {before.name}')


def checksum_entries(path):
    return {name: digest for digest, name in (line.split('  ', 1) for line in path.read_text(encoding='ascii').splitlines())}


def build_packages(release, ready, owners, changes, workers):
    old, new = release / 'packages', ready / 'packages'
    new.mkdir()
    manifest = read(old / 'archives.json')
    sums = checksum_entries(old / 'SHA256SUMS.txt')
    records = {r['id']: r for r in read(install.REGISTER)['characters']}
    require(len(manifest['archives']) == manifest['archive_count'] and set(sums) == {r['file'] for r in manifest['archives']}, 'Archive roster differs')
    rebuilt = {}
    for i, row in enumerate(manifest['archives']):
        actor, name = row['actor_id'], row['file']
        require(name == f'{actor}.zip' and actor in records and row['sha256'] == sums[name], f'Invalid archive entry: {row}')
        keys = [key for key in owners if key[0] == actor]
        if keys:
            require(file_hash(old / name) == row['sha256'], f'Original ZIP hash differs: {name}')
            record = records[actor]
            updated = packages.package_actor(ready, new, record, records[record.get('variantOf', actor)])
            compare_archive(old / name, new / name, keys)
            manifest['archives'][i] = {**row, **updated}
            changes.add('release', Path('packages', name), Path('packages', name), before=row['sha256'])
            rebuilt[name] = updated['sha256']
        else:
            copy_file(old / name, new / name)
    for field in ('clips', 'frames', 'atlas_pages', 'entries', 'bytes'):
        manifest['totals'][field] = sum(r[field] for r in manifest['archives'])
    write_json(new / 'archives.json', manifest)
    (new / 'SHA256SUMS.txt').write_bytes(''.join(f"{r['sha256']}  {r['file']}\n" for r in manifest['archives']).encode('ascii'))
    for name in ('archives.json', 'SHA256SUMS.txt'):
        rel = Path('packages', name)
        changes.add('release', rel, rel)
        require((old / name).read_bytes() == (CATALOG / COLLECTION / name).read_bytes(), f'Catalogue differs from the original {name}')
        changes.add('art', COLLECTION / name, rel)
    handoff = ready / 'handoff'
    subprocess.run([sys.executable, '-B', str(release / 'handoff/build_handoff.py'), '--packages', str(new),
                    '--output', str(handoff), '--workers', str(min(workers, 3)), '--frozen-runtime', str(ready / 'runtime')], check=True)
    previous_sums = checksum_entries(release / 'handoff/SHA256SUMS.txt')
    for name, previous in previous_sums.items():
        old_file = release / 'handoff' / name
        require(file_hash(old_file) == previous, f'Original handoff file changed: {name}')
        if not (handoff / name).is_file():
            copy_file(old_file, handoff / name)
    (handoff / 'SHA256SUMS.txt').write_bytes(''.join(f'{file_hash(handoff / name)}  {name}\n' for name in sorted(previous_sums)).encode('ascii'))
    for name in [*previous_sums, 'SHA256SUMS.txt']:
        rel = Path('handoff', name)
        changes.add('release', rel, rel)
    return rebuilt
