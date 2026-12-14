"""Verify the archive and optionally expand shader includes for import."""

import hashlib
import json
from pathlib import Path
import re
import sys

base = Path(__file__).resolve().parent
folder = base / 'shaders'


def normal_bytes(path):
    return path.read_text(encoding='utf8').encode('utf8')


def expand(path, parents=()):
    if path in parents:
        raise ValueError('Recursive include ' + path.name)

    def include(match):
        return expand(folder / match.group(1), parents + (path,))

    code = re.sub(r'^#include "res://assets/world/shaders/([\w.]+)"\s*$', include,
                  path.read_text(encoding='utf8'), flags=re.M)
    if '#include' in code:
        raise ValueError('Unresolved dependency in ' + path.name)
    return code


def main():
    paths = sorted(folder.glob('*.gdshader'))
    meta = json.loads((base / 'asset.json').read_text('utf8'))
    actual = {
        p.name: hashlib.sha256(normal_bytes(p)).hexdigest()
        for p in folder.glob('*.gdshader*')
        if p.suffix in {'.gdshader', '.gdshaderinc'}
    }
    if actual != meta['sha256LF']:
        raise ValueError('Shader archive differs from asset.json')
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if target is not None:
        if target.resolve() == folder.resolve():
            raise ValueError('Use a separate output directory')
        target.mkdir(parents=True, exist_ok=True)
    for path in paths:
        code = expand(path)
        if code.count('shader_type spatial;') != 1 or 'void fragment()' not in code:
            raise ValueError(path.name)
        if target is not None:
            (target / path.name).write_bytes(code.encode('utf8'))
    print(f'{len(actual)} source files verified, {len(paths)} spatial shaders expanded')


if __name__ == '__main__':
    main()
