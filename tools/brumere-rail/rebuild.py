"""雾汀门棚与铁路的离线重建和独立核对。唯一写入命令是 build。"""
import argparse
import gc
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
from locks import (DIGESTS, LAYERS, MODELS, Release, need, verify_build, verify_files,
                   verify_run)


def destination(world, out):
    world, out = world.resolve(), out.resolve()
    project = world
    if world.parent.name == 'assets' and (world.parent.parent / 'project.godot').is_file():
        project = world.parent.parent
    tools = HERE.parents[1] if HERE.parent.name == 'tools' else HERE
    for source in (tools, project):
        need(not out.is_relative_to(source) and not source.is_relative_to(out),
             '输出必须与输入工程和工具库分开')
    need(not out.exists(), '输出路径已存在，请指定新的目录名')
    return out


def setup(out):
    out.mkdir(parents=True)
    engine = out / 'engine'
    engine.mkdir()
    for name in ('project.godot', 'tiles.gd', 'packed.gd', 'check.gd'):
        shutil.copyfile(HERE / 'engine' / name, engine / name)
    for folder, variables in (
        ('tmp', ('TMP', 'TEMP', 'TMPDIR')),
        ('home', ('HOME', 'USERPROFILE')),
        ('data', ('APPDATA', 'XDG_DATA_HOME')),
        ('cache', ('LOCALAPPDATA', 'XDG_CACHE_HOME')),
        ('config', ('XDG_CONFIG_HOME',)),
    ):
        target = out / 'runtime' / folder
        target.mkdir(parents=True)
        for name in variables:
            os.environ[name] = str(target)


def worker(godot, run, mode):
    """Only the copied, empty project may be opened by the engine."""
    gc.collect()
    engine = run.parents[1] / 'engine'
    script = 'check.gd' if mode == 'native' else 'tiles.gd'
    log = run / (mode + '.log')
    cmd = [str(godot), '--headless', '--quit-after', '1', '--single-threaded-scene',
           '--max-threads', '1', '--audio-driver', 'Dummy', '--path', str(engine),
           '--log-file', str(log), '--script', 'res://' + script, '--', mode, run.name]
    result = subprocess.run(cmd, cwd=engine, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    text = log.read_text('utf8', errors='replace') if log.is_file() else ''
    need(result.returncode == 0 and any(line.startswith('PASS ' + mode + ' ') for line in text.splitlines())
         and 'ERROR:' not in text and 'FAIL ' not in text, '引擎读回失败，请检查 ' + str(log))


def assemble(out, release):
    """Make one patch from the final owner of each path. No writes to any input."""
    patch = out / 'patch'
    patch.mkdir()
    for key, owner in release.owner.items():
        if owner == 'models':
            source = out / 'models' / key.removeprefix(MODELS)
        else:
            source = out / 'runs' / owner / 'stage' / key
        target = patch / key
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst)
    verify_files(patch, release.patch)
    with (out / 'install.json').open('xb') as f:
        f.write((json.dumps(release.inventory(), indent=2) + '\n').encode())


def build(world, output, godot, release):
    from awning import workspace, select_points, verify
    from importlib.util import find_spec

    world, godot = world.resolve(), godot.resolve()
    out = destination(world, output)
    need(godot.is_file(), '需指定本机 Godot 4.7.2 可执行文件')
    if release.part != 'awning':
        for name in ('numpy', 'scipy', 'zstandard'):
            need(find_spec(name) is not None, '当前 Python 缺少 ' + name)
    verify_files(world, release.base, exact=False)
    setup(out)
    garden, bridge, seats = [out / 'runs' / label for label in LAYERS]
    roots = [world]
    if release.models:
        workspace.prepare(garden, world, out / 'models')
        verify_files(out / 'models', release.models)
        worker(godot, garden, 'scan')
        job = workspace.load(garden / 'job.json')
        workspace.frozen(job)
        select_points.make_plan(garden, job, workspace.load(garden / 'scan.json'))
        worker(godot, garden, 'apply')
        worker(godot, garden, 'audit')
        verify.verify(garden, emit=True)
        verify_run(garden, release, 'garden246')
        roots.append(garden / 'stage')
    if 'bridge' in release.layers:
        from rail.build import prepare, metadata
        from rail.seats import prepare_seats
        prepare(bridge, roots)
        worker(godot, bridge, 'native')
        metadata(bridge)
        verify_run(bridge, release, 'bridge')
        prepare_seats(seats, bridge)
        worker(godot, seats, 'native')
        metadata(seats)
        verify_run(seats, release, 'seats')
    verify_files(world, release.base, exact=False)
    assemble(out, release)
    verify_build(out, release)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='command', required=True)
    commands.add_parser('check', help='仅检查公开配方、语法和三层 SHA 链')
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument('--part', choices=tuple(DIGESTS), default='all', help='整套或独立修订')
    for name, desc in [('preflight', '核对所选版本的原始输入'), ('installed', '核对叠加后的完整输入')]:
        commands.add_parser(name, parents=[options], help=desc).add_argument('--world', type=Path, required=True)
    cmd = commands.add_parser('build', parents=[options], help='串行重建并核对全部文件，只写新目录')
    for name in ('world', 'out', 'godot'):
        cmd.add_argument('--' + name, type=Path, required=True)
    cmd = commands.add_parser('verify', parents=[options], help='复查完整输出目录或只验最终补丁')
    choice = cmd.add_mutually_exclusive_group(required=True)
    choice.add_argument('--out', type=Path)
    choice.add_argument('--patch', type=Path)
    cmd = commands.add_parser('verify-layers', help='只读核对已保留的十栋成品及三个独立覆盖层')
    for name in ('models', *LAYERS):
        cmd.add_argument('--' + name, type=Path, required=True)
    return p


def main():
    args = parser().parse_args()
    release = Release(getattr(args, 'part', 'all'))
    if args.command == 'check':
        for module in HERE.rglob('*.py'):
            compile(module.read_bytes(), module.name, 'exec')
        print('f679091 -> garden246 -> bridge -> seats')
        for part in ('awning', 'rail'):
            subset = Release(part)
            print(part, len(subset.base), '->', len(subset.patch), subset.digest)
    elif args.command == 'preflight':
        verify_files(args.world, release.base, exact=False)
    elif args.command == 'installed':
        verify_files(args.world, release.installed, exact=False)
    elif args.command == 'build':
        build(args.world, args.out, args.godot, release)
    elif args.command == 'verify':
        if args.patch:
            verify_files(args.patch, release.patch)
        else:
            verify_build(args.out, release)
    elif args.command == 'verify-layers':
        verify_files(args.models, release.models)
        for label in LAYERS:
            verify_files(getattr(args, label), release.layers[label])
    print('PASS', args.command, '| input records', len(release.base), '| patch records',
          len(release.patch), '| expected digest', release.digest)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, ImportError) as exc:
        raise SystemExit('STOP ' + str(exc))
