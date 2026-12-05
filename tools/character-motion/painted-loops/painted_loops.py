"""Locally produce an editable rig and portable RGBA loops from independent painted views."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PureWindowsPath
import sys
from tempfile import TemporaryDirectory

import cv2

from local_files import (FRAME_FILES, WORKSPACE, config_path, portable_provenance,
                         public_error, publish_files, read, select_ids, write_atomic)
from package_frames import export, unpack
from rigging import ACTIONS, YAWS, Actor, make_layers, select_source

INPUT_ERRORS = (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError, cv2.error)
MISSING_ART = 'No independent drawing in the selected input folders.'


def build_view(key, profile, view, source, character, args):
    dest = character / view
    with TemporaryDirectory(prefix='.render-', dir=character) as temp:
        stage = Path(temp)
        rig_folder = stage / 'editable'
        rig_path = dest / 'editable/rig.json'
        if not args.reuse_layers or not rig_path.is_file():
            rig_path = rig_folder / 'rig.json'
            make_layers(key, profile, view, source, rig_folder)
        actor = Actor(rig_path, profile)
        rig = actor.rig
        clips = {}
        for action in args.action:
            duration, frames = actor.loop(action)
            speed = 0
            if action != 'idle':
                seconds, stride, _, duty, _ = profile[action]
                speed = round(2 * stride * rig['scalePx'] / seconds / duty, 2)
            clips[action] = export(stage / action, frames, duration, action, view, rig, args.pack, speed)

        if rig_folder.is_dir():
            publish_files(rig_folder, dest / 'editable', r'leg-[0-9]+\.png|eyelids\.png')
        for action in args.action:
            publish_files(stage / action / 'frames', dest / action / 'frames', FRAME_FILES)
            publish_files(stage / action, dest / action, r'atlas-[0-9]+\.png')

    source_info = dict(rig['source'])
    source_info['basename'] = PureWindowsPath(source_info['basename']).name
    source_info['provenance'] = portable_provenance(source_info.get('provenance'))
    return {'state': 'rendered', 'yawDegrees': rig['yaw'], 'source': source_info,
            'farLeg': rig['farLeg'], 'clips': clips}


def incomplete(previous, state, actions=(), reason=None):
    entry = previous | {'state': state}
    entry.pop('reason', None)
    if 'clips' in entry:
        entry['clips'] = {key: clip for key, clip in entry['clips'].items() if key not in actions}
    if reason:
        entry['reason'] = reason
    return entry


def run(args):
    profiles = read(args.profiles or config_path(args.workspace, 'actors.json'))
    ids = select_ids(profiles, args.ids)
    args.design = args.design or args.workspace / 'design'
    args.turns = args.turns or args.workspace / 'turns'
    args.rgba = args.rgba or args.workspace / 'rgba'
    args.output = args.output or args.workspace / 'delivery'
    args.action = tuple(dict.fromkeys(args.action or ACTIONS))
    default_views = [name for name in YAWS if name not in ('side', 'three-quarter')]
    views = tuple(dict.fromkeys(args.view or default_views))
    failed = False
    cv2.setNumThreads(1)
    for key in ids:
        profile = profiles[key]
        character = args.output / key
        character.mkdir(parents=True, exist_ok=True)
        manifest = character / 'delivery.json'
        info = read(manifest) if manifest.is_file() else {'character': key, 'views': {}}
        info['name'], info['motionStyle'] = profile['name'], profile['style']
        info['coordinateSystem'] = 'Top left origin. Positive Y down. Positive yaw faces screen right. Back is 180 degrees.'
        if info.get('review') == 'QA.md' and not (character / 'QA.md').is_file():
            del info['review']

        entries = info['views']
        previous = {view: entries.get(view, {}) for view in views}
        sources = {}
        for view in views:
            try:
                source = select_source(key, view, args.design, args.turns, args.override, args.rgba)
            except INPUT_ERRORS as error:
                print(f'{key}/{view}: {error}', file=sys.stderr, flush=True)
                entries[view] = incomplete(previous[view], 'blocked', reason=public_error(error))
                failed = True
                continue
            if source is None:
                entries[view] = incomplete(previous[view], 'missing-art', reason=MISSING_ART)
                if args.view:
                    print(f'{key}/{view}: {MISSING_ART}', file=sys.stderr, flush=True)
                    failed = True
                continue
            sources[view] = source
            entries[view] = incomplete(previous[view], 'building', args.action)

        # A failed or interrupted file replacement leaves a retryable state, not a rendered clip entry.
        write_atomic(manifest, info)
        if not sources:
            print(f'{key}: no views to build', file=sys.stderr, flush=True)
            failed = True
            continue
        with ThreadPoolExecutor(max_workers=args.jobs) as queue:
            queued = {view: queue.submit(build_view, key, profile, view, source, character, args)
                      for view, source in sources.items()}
            for view, job in queued.items():
                try:
                    entry = job.result()
                except INPUT_ERRORS as error:
                    print(f'{key}/{view}: {error}', file=sys.stderr, flush=True)
                    entries[view].update(state='blocked', reason=public_error(error))
                    failed = True
                    continue
                old = previous[view]
                if old.get('source', {}).get('sha256') == entry['source']['sha256']:
                    entry['clips'] = old.get('clips', {}) | entry['clips']
                entries[view] = entry
        write_atomic(manifest, info)
        for view in sources:
            if entries[view]['state'] == 'rendered':
                for action in args.action:
                    count = entries[view]['clips'][action]['frames']
                    print(f'{key}/{view}/{action}: {count} RGBA frames validated and published', flush=True)
        print(f'{key}: {manifest}', flush=True)
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    build = commands.add_parser('build', help='Render selected actors, yaws and actions')
    build.add_argument('ids', nargs='*')
    build.add_argument('--view', choices=YAWS, action='append')
    build.add_argument('--action', choices=ACTIONS, action='append')
    build.add_argument('--workspace', type=Path, default=WORKSPACE, help='Workspace for profiles, input folders and delivery')
    build.add_argument('--profiles', type=Path, help='JSON object keyed by character ID')
    build.add_argument('--design', type=Path, help='Override the workspace design folder')
    build.add_argument('--turns', type=Path, help='Override the workspace turns folder')
    build.add_argument('--override', type=Path, help='Additional views with the highest priority')
    build.add_argument('--rgba', type=Path, help='Override the workspace RGBA board cache')
    build.add_argument('--output', type=Path, help='Override the workspace delivery folder')
    build.add_argument('--pack', choices=['sheet', 'png'], default='sheet',
                       help='Write sheets and atlases, or also write individual PNGs')
    build.add_argument('--reuse-layers', action='store_true', help='Use editable layers already in the output folder')
    build.add_argument('--jobs', type=int, default=2)
    extract = commands.add_parser('unpack', help='Materialize individual RGBA PNGs when needed')
    extract.add_argument('clip_folder', type=Path)
    extract.add_argument('--from', dest='source', choices=['atlas', 'sheet'], default='sheet')
    args = parser.parse_args()
    try:
        if args.command == 'build':
            if args.jobs < 1:
                parser.error('--jobs must be at least 1')
            return run(args)
        unpack(args.clip_folder, args.source)
    except INPUT_ERRORS as error:
        print(f'{args.command}: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
