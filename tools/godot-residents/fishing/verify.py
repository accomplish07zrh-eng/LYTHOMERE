"""Verify published resident action frames and build an offline review index."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from functools import partial
from hashlib import file_digest, sha256
from itertools import product
from inspect import getsource
import json
from pathlib import Path
from time import perf_counter, sleep

from verify_frames import CHECKS, METRICS, official_paths, verify_clip
from verify_visual import choose_frames, contact_sheet, film_path, html_index, make_film, replace_file, review_row, save_png
from install import ACTORS, FARM_ACTIONS, FISHING_ACTIONS, lossless_webp, validate_clip
from motion_io import read_json
from sources import DIRECTIONS

from cv2 import setNumThreads

GROUPS = {'fishing': FISHING_ACTIONS, 'farm': FARM_ACTIONS}
HERE = Path(__file__).resolve().parent
FIELDS = ('character_id', 'action', 'direction', 'automated', *CHECKS, *METRICS, 'fingerprint', 'visual_status',
          'visual_frame_indices', 'visual_note', 'contact', 'film', 'details')
CHANGES = ('group', 'character_id', 'action', 'direction', 'before_fingerprint', 'after_fingerprint',
           'before_automated', 'after_automated', 'before_visual_status', 'after_visual_status',
           'before_visual_note', 'after_visual_note', 'content_sha256', 'frames_sha256', 'before_film', 'after_film')


def files_signature(sequence, runtime):
    # Enumerate published leaf files so same-path replacement also invalidates
    # results when the manifests themselves happen to be byte-identical.
    digest = sha256()
    for folder in (sequence, runtime):
        for path in sorted(p for p in folder.rglob('*') if p.is_file()):
            stat = path.stat()
            digest.update(f'{path.relative_to(folder).as_posix()}\0{stat.st_size}\0{stat.st_mtime_ns}\n'.encode())
            if path.suffix == '.json':
                digest.update(path.read_bytes())
    return digest.hexdigest()


def content_signatures(sequence, runtime):
    """Hash the sorted published member names and file bytes, independent of mtime."""
    delivered = sha256()
    frames = sha256()
    for plane, folder in (('sequences', sequence), ('runtime', runtime)):
        for path in sorted(p for p in folder.rglob('*') if p.is_file()):
            name = path.relative_to(folder).as_posix()
            with path.open('rb') as stream:
                digest = file_digest(stream, 'sha256').digest()
            entry = f'{plane}/{name}\0'.encode('utf-8') + digest
            delivered.update(entry)
            if plane == 'sequences' and path.parent == sequence/'frames' and path.suffix == '.png':
                frames.update(entry)
    return delivered.hexdigest(), frames.hexdigest()


def read_record(path):
    return read_json(path) if path.is_file() else {}


def row_image(review, group, key):
    return review / '.state' / group / 'rows' / Path(*key[:-1]) / f'{key[-1]}.png'


def record_file(review, group, key):
    return review / '.state' / group / 'clips' / Path(*key[:-1]) / f'{key[-1]}.json'


def fingerprint_version(group):
    files = [HERE/'verify_frames.py', HERE/'performance.py']
    if group == 'farm':
        files.append(HERE/'fieldwork.py')
    digest = sha256()
    for path in files:
        if path.is_file():
            digest.update(path.read_bytes())
    for rule in (validate_clip, lossless_webp, choose_frames, review_row):
        digest.update(getsource(rule).encode('utf-8'))
    return digest.hexdigest()


def verify_job(job, *, release, review, versions, force):
    group, key = job
    sequence, runtime = official_paths(release, key)
    if not (sequence/'sequence.json').is_file() or not (runtime/'clip.json').is_file():
        return job, {'status': 'PENDING'}, False
    try:
        signature = files_signature(sequence, runtime)
        record = record_file(review, group, key)
        row = row_image(review, group, key)
        saved = read_record(record)
        version = versions[group]
        if not force and saved.get('fingerprint') == signature and saved.get('version') == version:
            if not saved.get('row') or row.is_file():
                return job, saved, True
        try:
            outcome, seq, samples = verify_clip(release, key, choose_frames)
            status = 'FAIL' if 'FAIL' in outcome['checks'].values() else 'PASS'
        except (OSError, ValueError, ArithmeticError, KeyError, IndexError, TypeError, SyntaxError) as error:
            outcome = {'details': {'input': [f'{type(error).__name__}: {error}']}}
            status = 'FAIL'
            seq = None
        content_sha, frames_sha = content_signatures(sequence, runtime)
        if files_signature(sequence, runtime) != signature:
            return job, {'status': 'PENDING', 'details': {'input': ['Published files changed during scan']}}, False
        outcome.update(fingerprint=signature, version=version, status=status, row=seq is not None,
                       content_sha256=content_sha, frames_sha256=frames_sha)
        if seq is not None:
            save_png(review_row(key[-1], seq, samples), row)
        replace_file(record, lambda tmp: tmp.write_text(json.dumps(outcome, ensure_ascii=False), encoding='utf-8'))
        return job, outcome, False
    except OSError as error:
        return job, {'status': 'PENDING', 'details': {'input': [str(error)]}}, False


def add_result(rows, group, key, record, review, notes):
    detail = record.get('details', {})
    automatic = record.get('status', 'PENDING')
    fingerprint = record.get('fingerprint', '')
    saved_note = notes.get('/'.join((group, *key)), {})
    valid_note = bool(fingerprint) and fingerprint == saved_note.get('fingerprint')
    film = film_path(review, group, key)
    film_signature = film.with_suffix('.sha256')
    valid_film = film.is_file() and film_signature.is_file() and film_signature.read_text(encoding='ascii') == fingerprint
    row = dict(zip(('character_id', 'action', 'direction'), key))
    row.update(record.get('checks', {}))
    row.update(record.get('metrics', {}))
    row.update(automated=automatic, fingerprint=fingerprint, visual_status=saved_note.get('status') if valid_note else '',
               visual_note=saved_note.get('note') if valid_note else '',
               visual_frame_indices=saved_note.get('indices') if valid_note else '',
               contact=f'{group}/contacts/{key[0]}/{key[1]}.png' if record.get('row') else '',
               film=film.relative_to(review).as_posix() if valid_film else '',
               details=' | '.join(f'{test}: {"; ".join(messages)}' for test, messages in detail.items()))
    rows[group, *key] = row


def fail_row(row, check, message):
    row[check] = 'FAIL'
    row['automated'] = 'FAIL'
    row['details'] = ' | '.join(filter(None, (row['details'], f'{check}: {message}')))


def compare_clips(rows, records, review_actors):
    for actor, direction in product(review_actors, DIRECTIONS):
        def entry(action):
            group = 'fishing' if action in FISHING_ACTIONS else 'farm'
            return group, (actor, action, direction)

        jobs = [entry(action) for action in (*FISHING_ACTIONS, *FARM_ACTIONS)]
        examined = [job for job in jobs if 'evidence' in records.get(job, {})]
        if examined:
            expected = records[examined[0]]['evidence']['registration']
            for g, k in examined[1:]:
                if records[g, k]['evidence']['registration'] != expected:
                    fail_row(rows[g, *k], 'foot_anchor', 'Registration changes between actions for this character and direction')
        for action, edge, other, other_edge in (
            ('fishing-cast', 'end', 'fishing-wait', 'start'),
            ('fishing-wait', 'start', 'fishing-reel', 'start'),
            ('fishing-reel', 'end', 'fishing-cast', 'start'),
        ):
            a, b = entry(action), entry(other)
            if a not in records or b not in records:
                continue
            x, y = records[a].get('evidence'), records[b].get('evidence')
            arow, brow = rows[a[0], *a[1]], rows[b[0], *b[1]]
            if x is None or y is None:
                for row in (arow, brow):
                    if row.get('endpoints') == 'PASS':
                        row['endpoints'] = 'PENDING'
                        if row['automated'] == 'PASS':
                            row['automated'] = 'PENDING'
                continue
            if x['pose_'+edge] != y['pose_'+other_edge] or x['tip_'+edge] != y['tip_'+other_edge]:
                message = f'{action} {edge} differs from {other} {other_edge} (pose or tip)'
                fail_row(arow, 'endpoints', message)
                fail_row(brow, 'endpoints', message)


def csv_write(path, data, columns=FIELDS):
    def write(temp):
        with temp.open('w', encoding='utf-8-sig', newline='') as stream:
            out = csv.DictWriter(stream, columns)
            out.writeheader()
            out.writerows(data)
    replace_file(path, write)


def publish_changes(review, records, rows):
    baseline = review/'before-revisions'
    if not baseline.is_dir():
        return
    changes = []
    for group in GROUPS:
        with (baseline/group/'coverage.csv').open(encoding='utf-8-sig', newline='') as stream:
            for before in csv.DictReader(stream):
                key = tuple(before[field] for field in ('character_id', 'action', 'direction'))
                if (group, *key) not in rows:
                    continue
                after = rows[group, *key]
                if before['fingerprint'] == after['fingerprint']:
                    continue
                record = records.get((group, key), {})
                data = {'group': group, **dict(zip(('character_id', 'action', 'direction'), key))}
                for field in ('fingerprint', 'automated', 'visual_status', 'visual_note', 'film'):
                    data['before_'+field] = before[field]
                    data['after_'+field] = after[field]
                for field in ('content_sha256', 'frames_sha256'):
                    data[field] = record.get(field, '')
                changes.append(data)
    csv_write(review/'revision-changes.csv', changes, CHANGES)


def render_reports(review, actors, records):
    notes = read_record(review/'visual-notes.json')
    rows = {}
    for group, actions in GROUPS.items():
        for key in product(actors, actions, DIRECTIONS):
            add_result(rows, group, key, records.get((group, key), {}), review, notes)
    compare_clips(rows, records, actors)
    summaries, per_group = {}, {}
    for group, actions in GROUPS.items():
        group_rows = [row for (g, *_), row in rows.items() if g == group]
        csv_write(review/group/'coverage.csv', group_rows)
        counts = Counter(row['automated'] for row in group_rows)
        per_group[group] = dict(clips=len(group_rows), pass_clips=counts['PASS'], fail_clips=counts['FAIL'],
                                pending_clips=counts['PENDING'], frames=sum(row.get('frames', 0) for row in group_rows),
                                visual_clips=sum(bool(row.get('visual_status')) for row in group_rows),
                                visual_frames=sum(len(row['visual_frame_indices'].split(',')) for row in group_rows
                                                  if row.get('visual_frame_indices')),
                                contact_sheets=len({row['contact'] for row in group_rows if row['contact']}),
                                films=sum(bool(row['film']) for row in group_rows),
                                visual_film_clips=sum(row.get('visual_status') in ('filmstrip', 'filmstrip-issue') for row in group_rows),
                                visual_findings=sum((row.get('visual_status') or '').endswith('-issue') for row in group_rows))
        for actor, action in product(actors, actions):
            subset = [rows[group, actor, action, d] for d in DIRECTIONS]
            present = {d: row_image(review, group, (actor, action, d)) for d, row in zip(DIRECTIONS, subset) if row['contact']}
            summaries[group, actor, action] = (sum(r['automated']=='PASS' for r in subset), len(present),
                                                sum(bool(r['visual_status']) for r in subset))
            if present:
                contact = review/group/'contacts'/actor/f'{action}.png'
                thumb = review/group/'thumbs'/actor/f'{action}.webp'
                time = max(path.stat().st_mtime_ns for path in present.values())
                if not contact.is_file() or not thumb.is_file() or contact.stat().st_mtime_ns < time:
                    contact_sheet(contact, thumb, actor, action, present)
    publish_changes(review, records, rows)
    html_index(review, GROUPS, actors, summaries, rows, per_group)
    replace_file(review/'summary.json', lambda tmp: tmp.write_text(json.dumps(per_group, indent=2)+'\n', encoding='utf-8'))
    return per_group


def load_records(review, actors, *, release=None):
    records = {}
    for group, actions in GROUPS.items():
        for key in product(actors, actions, DIRECTIONS):
            record = read_record(record_file(review, group, key))
            if release is not None and record:
                sequence, runtime = official_paths(release, key)
                try:
                    current = files_signature(sequence, runtime)
                except OSError:
                    current = None
                if not current or current != record.get('fingerprint'):
                    record = {'status': 'PENDING', 'details': {'input': ['Published files changed since verification']}}
            records[group, key] = record
    return records


def write_films(release, review, records, jobs, selection):
    written = 0
    for group, key in jobs:
        actor, action, direction = key
        record = records[group, key]
        selected = selection == 'all' or (selection == 'focus' and (
            bool(record.get('content_sha256')) or
            actor in ('wenxin-wheelchair', 'doubao') or
            action in ('fishing-cast', 'farm-harvest') and direction in ('front-right', 'right', 'back-left') or
            actor == 'whale-maid' and direction in ('front-right', 'right', 'back-left')
        ))
        if selected and record.get('row'):
            film = film_path(review, group, key)
            marker = film.with_suffix('.sha256')
            signature = record['fingerprint']
            if film.is_file() and marker.is_file() and marker.read_text(encoding='ascii') == signature:
                continue
            files = official_paths(release, key)
            if files_signature(*files) != signature:
                continue
            make_film(release, film, key)
            if files_signature(*files) != signature:
                continue
            replace_file(marker, lambda tmp: tmp.write_text(signature, encoding='ascii'))
            written += 1
    print(f'{written} new filmstrips', flush=True)


def run(args):
    actors = tuple(ACTORS) if not args.actors else tuple(a for a in ACTORS if a in args.actors)
    report_actors = tuple(ACTORS)
    selected = (args.group,) if args.group != 'both' else tuple(GROUPS)
    jobs = [(g, key) for g in selected for key in product(actors, GROUPS[g], args.views) if key[1] in args.actions]
    if not jobs:
        raise SystemExit('No clips match the selected group, actions and directions')
    records = load_records(args.review, report_actors, release=args.release)
    versions = {group: fingerprint_version(group) for group in selected}
    verify = partial(verify_job, release=args.release, review=args.review, versions=versions, force=args.force)
    setNumThreads(1)
    start = perf_counter()
    while True:
        counts = Counter()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for done, (job, outcome, cached) in enumerate(pool.map(verify, jobs), 1):
                records[job] = outcome
                status = outcome.get('status', 'PENDING')
                counts[status] += 1
                counts['cached'] += cached
                if status == 'FAIL' and not cached:
                    print('/'.join(job[1]), 'FAIL', json.dumps(outcome.get('details'), ensure_ascii=False), flush=True)
                if done % 24 == 0 or done == len(jobs):
                    print(f'{done}/{len(jobs)} checked | {counts["PASS"]} pass | {counts["FAIL"]} fail | '
                          f'{counts["PENDING"]} pending | {counts["cached"]} cached', flush=True)
        render_reports(args.review, report_actors, records)
        if not args.wait or not counts['PENDING']:
            break
        pause = min(args.wait, max(args.timeout - (perf_counter()-start), 0))
        if not pause:
            break
        sleep(pause)
    if args.films != 'none':
        write_films(args.release, args.review, records, jobs, args.films)
    summary = render_reports(args.review, report_actors, records)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 1 if counts['FAIL'] or any(summary[g]['fail_clips'] for g in selected) else 2 if counts['PENDING'] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path, required=True, help='Folder containing official sequences and runtime/clips')
    parser.add_argument('--review', type=Path, help='Defaults to RELEASE/review')
    parser.add_argument('--group', choices=(*GROUPS, 'both'), default='both')
    parser.add_argument('--actors', nargs='+', choices=ACTORS)
    parser.add_argument('--actions', nargs='+', choices=(*FISHING_ACTIONS, *FARM_ACTIONS), default=(*FISHING_ACTIONS, *FARM_ACTIONS))
    parser.add_argument('--views', nargs='+', choices=DIRECTIONS, default=DIRECTIONS)
    parser.add_argument('--workers', type=int, choices=(1, 2), default=1)
    parser.add_argument('--force', action='store_true', help='Ignore saved verification results')
    parser.add_argument('--films', choices=('none', 'focus', 'all'), default='focus')
    parser.add_argument('--wait', type=int, default=0, metavar='SECONDS', help='Rescan while official clips are still publishing')
    parser.add_argument('--timeout', type=int, default=1800, metavar='SECONDS')
    parser.add_argument('--reports-only', action='store_true', help='Refresh coverage and index from verified results and visual-notes.json')
    args = parser.parse_args()
    args.release = args.release.resolve()
    args.review = (args.review or args.release/'review').resolve()
    if args.reports_only:
        records = load_records(args.review, ACTORS, release=args.release)
        print(json.dumps(render_reports(args.review, ACTORS, records), ensure_ascii=False))
        return 0
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
