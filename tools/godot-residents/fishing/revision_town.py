"""Build resident tiers in an isolated Godot asset tree using the town compilers."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys

import install
from revision_files import current_hash, file_hash, under

read, require = install.document, install.require
TIERS = {'low': 'resident-runtime-web', 'medium': 'resident-runtime-web-medium', 'high': 'resident-runtime-web-high'}
ROLE_FIELDS = ('variant_of', 'variants', 'ambient_actions')


def tracked(town, dirname):
    prefix = f'godot/{dirname}/'
    raw = subprocess.check_output(['git', '-C', str(town), 'ls-files', '-z', '--', prefix])
    return {Path(name.removeprefix(prefix)) for name in raw.decode('utf-8').split('\0') if name}


def active_files(root, *, master=False):
    paths = {Path('index.json'), Path('bindings.json')}
    for name in ('.gdignore', 'assembly.json' if master else 'compression_report.json'):
        if (root / name).is_file():
            paths.add(Path(name))
    for cid, entry in read(root / 'index.json')['characters'].items():
        if master:
            for directions in entry['clips'].values():
                for name in directions.values():
                    rel = Path(name)
                    clip = read(under(root, rel))
                    paths.add(rel)
                    paths.update(rel.parent / p['file'] for p in clip['atlases'])
        else:
            rel = Path(entry['bundle'])
            paths.add(rel)
            raw = under(root, rel).read_bytes()
            require(install.digest(raw, 12) == entry['bundle_sha256'] and len(raw) == entry['bundle_bytes'], f'Bundle hash differs: {cid}')
            bundle = json.loads(raw)
            require(bundle['character_id'] == cid and install.bundle_paths(bundle, rel.as_posix()) == entry['clips'], f'Bundle index differs: {cid}')
            for group in bundle['clips'].values():
                for clip in group.values():
                    paths.update(Path(p['file']) for p in install.pages_for_low_clip(clip))
    return paths


def snapshot(source, destination, paths):
    for rel in sorted(paths):
        target = under(destination, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(under(source, rel), target)


def clone_master(town, godot, keys):
    name = 'resident-runtime'
    src, dest = town / 'godot' / name, godot / name
    names = active_files(src, master=True) | tracked(town, name)
    for key in keys:
        canonical = Path('clips', *key, 'clip.json')
        if (src / canonical).is_file():
            # An earlier URL may still occupy the canonical slot in the live checkout.
            names.add(canonical)
            names.update(canonical.parent / p['file'] for p in read(src / canonical)['atlases'])
    snapshot(src, dest, names)
    return dest


def master_comparison(old, new, keys):
    baseline, updated = deepcopy(old), deepcopy(new)
    for cid, action, direction in keys:
        del baseline['characters'][cid]['clips'][action][direction], updated['characters'][cid]['clips'][action][direction]
    require(baseline == updated, 'Master index changed outside the approved clips')


def update_medium(godot, master, dest, keys, workers):
    index, web_index, bundles = install.load_packs(master, dest)
    selected = {}
    for cid, action, direction in keys:
        selected.setdefault(cid, {}).setdefault(action, {})[direction] = index['characters'][cid]['clips'][action][direction]
    assets = {}
    install.compile_updates(godot, master, dest, web_index, bundles, selected, assets, workers)
    report_path = dest / 'compression_report.json'
    if report_path.is_file():
        report = read(report_path)
    else:
        report = {k: web_index[k] for k in ('target_ppm', 'quality', 'alpha_quality', 'tier', 'lossless')}
        report['fidelity_scope'] = 'Incremental compile from the shipped tier. No previous fidelity report accompanied this export.'
    docs = install.read_master_clips(master, master, index)
    install.refresh_reports(index, docs, web_index, bundles, {}, report)
    install.publish(assets, [])
    install.atomic_write(report_path, install.json_bytes(report, pretty=True))
    install.atomic_write(dest / 'index.json', install.json_bytes(web_index))


def check_tier(tier, baseline, root, master_index, docs, keys):
    old, index = read(baseline / 'index.json'), read(root / 'index.json')
    require(old['characters'].keys() == index['characters'].keys() == master_index['characters'].keys(), f'{tier} roster changed')
    require(all(old.get(k) == index.get(k) for k in ('target_ppm', 'quality', 'alpha_quality', 'lossless', 'tier')), f'{tier} preset changed')
    require((baseline / 'bindings.json').read_bytes() == (root / 'bindings.json').read_bytes(), f'{tier} bindings changed')
    pages = {}
    count = frames = json_size = 0
    for cid, actor in index['characters'].items():
        master = master_index['characters'][cid]
        before = old['characters'][cid]
        raw = under(root, actor['bundle']).read_bytes()
        require(len(raw) == actor['bundle_bytes'] and install.digest(raw, 12) == actor['bundle_sha256'] and
                actor['bundle'] == f"clips/{cid}.{actor['bundle_sha256']}.json", f'{tier} bundle hash differs: {cid}')
        bundle = json.loads(raw)
        old_clips = read(under(baseline, before['bundle']))['clips']
        require(actor['clips'] == install.bundle_paths(bundle, actor['bundle']), f'{tier} bundle index differs: {cid}')
        require(bundle['clips'].keys() == old_clips.keys() == master['clips'].keys() and
                all(actor.get(k) == master.get(k) for k in ROLE_FIELDS), f'{tier} actor fields or actions differ: {cid}')
        json_size += len(raw)
        for action, directions in master['clips'].items():
            require(directions.keys() == old_clips[action].keys() == bundle['clips'][action].keys(), f'{tier} directions differ: {cid}/{action}')
            for direction, rel in directions.items():
                clip = bundle['clips'][action][direction]
                native = docs[cid][action][direction]
                key = (cid, action, direction)
                require((clip['character_id'], clip['action'], clip['direction']) == key, f'{tier} clip identity differs: {key}')
                if key not in keys:
                    require(clip == old_clips[action][direction], f'{tier} unrelated clip changed: {key}')
                if tier == 'high':
                    expected = dict(native)
                    expected.pop('hd_meta', None)
                    expected['atlases'] = [dict(p, file=f"pages/{p['sha256'][:16]}.webp", sha256=p['sha256'][:16]) for p in native['atlases']]
                    require(clip == expected, f'High tier differs from its master: {key}')
                else:
                    require(install.matches_master(clip, native, rel, index['target_ppm']), f'{tier} resolution, timing or HD URL differs: {key}')
                for i, page in enumerate(install.pages_for_low_clip(clip)):
                    name = page['file']
                    if name not in pages:
                        path = under(root, name)
                        data = path.read_bytes()
                        if tier == 'high':
                            require(len(data) == page['bytes'] and install.digest(data) == native['atlases'][i]['sha256'], f'High atlas differs: {path}')
                        else:
                            install.verify_page(data, page, path)
                        pages[name] = page
                    require(page == pages[name], f'{tier} conflicting page info: {name}')
                count += 1
                frames += len(clip['frames'])
    size = sum(p['bytes'] for p in pages.values())
    return {'target_ppm': index['target_ppm'], 'index_sha256': file_hash(root / 'index.json'), 'clips': count, 'frames': frames,
            'unique_atlases': len(pages), 'atlas_bytes': size, 'active_runtime_bytes': size + json_size + (root / 'index.json').stat().st_size}


def town_packs(release, town, ready, keys, changes, workers):
    godot = ready / 'godot'
    tools = godot / 'tools'
    tools.mkdir(parents=True)
    compiler = town / 'godot/tools/compile_resident_web_pack.py'
    shutil.copyfile(compiler, tools / compiler.name)
    master = clone_master(town, godot, keys)
    before = read(master / 'index.json')
    sources = {}
    baseline_hashes = {}
    for name in ['resident-runtime', *TIERS.values()]:
        live = town / 'godot' / name
        for meta in ('index.json', 'assembly.json', 'compression_report.json'):
            baseline_hashes[Path('godot', name, meta)] = current_hash(live / meta)
    for tier, name in TIERS.items():
        src = town / 'godot' / name
        if not (src / 'index.json').is_file():
            require(tier != 'low', 'Town low tier is missing')
            src = release / 'packages/pack-check/web' / f'resident-runtime-{tier}'
        sources[tier] = src
        if tier != 'high':
            paths = active_files(src) | tracked(town, name)
            snapshot(src, godot / name, paths)
            (godot / name / '.gdignore').touch(exist_ok=True)
    install.install_selected(ready / 'runtime', godot, keys, workers, False)
    master_index = read(master / 'index.json')
    master_comparison(before, master_index, keys)
    docs = install.read_master_clips(master, master, master_index)
    manifest_bytes = (master / 'index.json').stat().st_size
    master_bytes = master_pages = frame_count = clip_count = 0
    for cid, actions in docs.items():
        for action, directions in actions.items():
            for direction, clip in directions.items():
                key = (cid, action, direction)
                rel = Path(master_index['characters'][cid]['clips'][action][direction])
                manifest_bytes += (master / rel).stat().st_size
                if key in keys:
                    require(clip == read(ready / 'runtime/clips' / Path(*key) / 'clip.json'), f'Town master disagrees with the revised clip: {key}')
                for p in clip['atlases']:
                    path = under(master / rel.parent, p['file'])
                    install.verify_page(path.read_bytes(), p, path, master=True)
                    master_bytes += p['bytes']
                    master_pages += 1
                frame_count += len(clip['frames'])
                clip_count += 1
    results = {'master': {'index_sha256': file_hash(master / 'index.json'), 'clips': clip_count, 'frames': frame_count,
                          'atlas_pages': master_pages, 'atlas_bytes': master_bytes, 'active_runtime_bytes': master_bytes + manifest_bytes}}
    update_medium(godot, master, godot / TIERS['medium'], keys, workers)
    high = godot / TIERS['high']
    require(not high.exists(), 'High repacker needs a fresh isolated output directory')
    subprocess.run([sys.executable, '-B', str(town / 'godot/tools/repack_resident_web_tier.py'),
                    '--src', str(master), '--out', str(high), '--tier', 'high'], check=True)
    (high / '.gdignore').touch()
    native = {Path('index.json'), Path('assembly.json')}
    for cid, action, direction in keys:
        rel = Path(master_index['characters'][cid]['clips'][action][direction])
        native.add(rel)
        native.update(rel.parent / a['file'] for a in docs[cid][action][direction]['atlases'])
    published = {'resident-runtime': native}
    for tier, dirname in TIERS.items():
        root = godot / dirname
        results[tier] = check_tier(tier, sources[tier], root, master_index, docs, keys)
        published[dirname] = active_files(root)
    for dirname, files in published.items():
        for name in sorted(files):
            rel = Path('godot', dirname, name)
            changes.add('town', rel, rel, before=baseline_hashes.get(rel, ...))
    return results
