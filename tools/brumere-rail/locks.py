"""Read-only release locks. Nothing here imports the engine or the numerical stack."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from rail import BRIDGE, GLB, MAN, RAIL as MAP, TILES

HERE = Path(__file__).resolve().parent
MODELS = 'models/buildings/'
LAYERS = ('garden246', 'bridge', 'seats')
LOCKS = {
    'locks/base.json': '1a42f0604985209fa401715c9c7998fcb213ca63bdb097a4f4d30985d6c33593',
    'awning/recipes.json': 'cce89d1727b84e742e4dcee11f36c3eb29ef00800da47f9b6489adb19251517c',
    'locks/garden246.json': '7a1642cdd0cb40865f408993bb5b8dc3b7aed677f9daee53a39d7a362abbe072',
    'locks/bridge.json': '9d86254d0c40c103853e2626179da8f09daced73991c200236a713f551fc55db',
    'locks/seats.json': '110458ecaa56e3746c9e96ffecf6a8a226e36247b05710702161e30f60d2eb1d',
}
DIGESTS = {
    'all': '871be40654865664a657aa2feb1b9d4ac43188c22ab0f1bc0e7032bb2371a1f4',
    'awning': 'b9269425a0a6fafa38034bc01b00fcf44da28ffc5f36578cbf51a66d120e9917',
    'rail': '5060f8ac6f033569ca4f730e9da6111b3506f959cc8cc239c3deae00087ccb55',
}
RAIL_ONLY = {GLB, BRIDGE, 'rail_survey.gd', 'rail_transit.gd'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(65536):
            h.update(chunk)
    return h.hexdigest()


def locked(name):
    # Accept CRLF in the distributed text only. All user assets are hashed verbatim.
    data = (HERE / name).read_text('utf8').encode('utf8')
    need(hashlib.sha256(data).hexdigest() == LOCKS[name], '公开校验文件已改变 ' + name)
    return json.loads(data)


def fold(state, rows):
    """Require exact before hashes. The last writer owns each output path."""
    targets = {}
    for row in rows:
        key = row['path']
        need(key not in targets, '同层重复 ' + key)
        need(key in (MAN, MAP) or re.fullmatch(r'baked/tile_-?\d+_-?\d+(?:_lod[123])?\.res', key),
             '意外的相对路径 ' + key)
        before = row.get('before', row.get('before_sha256'))
        after = row.get('after', row.get('after_sha256'))
        need(key in state and state[key] == before, '前序 SHA 不符 ' + key)
        need(before != after and re.fullmatch('[a-f0-9]{64}', after), '无效成品 SHA ' + key)
        targets[key] = after
    state.update(targets)
    return targets


class Release:
    def __init__(self, part='all'):
        source = locked('locks/base.json')
        base = source['inputs']
        need(source['version'] == 'f679091' and len(base) == 358, '基准版本错误')
        models = {}
        for model in locked('awning/recipes.json')['buildings']:
            name = model['file']
            need(re.fullmatch(r'lot-\d+-[a-z-]+\.glb', name), '模型名不合法')
            base[MODELS + name] = model['source_sha256']
            models[name] = model['target_sha256']
        need(len(models) == 10 and len(base) == 368, '模型数量错误')
        state = base | {MODELS + k: v for k, v in models.items()}
        layers = {}
        for label, count in zip(LAYERS, (29, 17, 32)):
            layer = fold(state, locked('locks/' + label + '.json'))
            need(len(layer) == count and MAN in layer and MAP in layer, '修订层缺损 ' + label)
            layers[label] = layer
            if label == 'garden246':
                garden = state.copy()

        # The independent railway pass needs only its own 34 meshes and seven companions.
        self.part = part
        self.models = {} if part == 'rail' else models
        if part == 'rail':
            keys = RAIL_ONLY | {MAN, MAP, 'town_layout.gd'}
            keys.update(k for k in base if k.endswith('.res') and Path(k).stem.split('_lod')[0] in TILES)
            self.base = {k: garden[k] for k in sorted(keys)}
            self.layers = {label: layers[label] for label in ('bridge', 'seats')}
        elif part == 'awning':
            self.base = {k: v for k, v in base.items() if k not in RAIL_ONLY}
            self.layers = {'garden246': layers['garden246']}
        else:
            self.base, self.layers = base, layers
        need(len(self.base) == {'all': 368, 'awning': 364, 'rail': 41}[part], '锁定输入数量不符')
        self.owner = {MODELS + name: 'models' for name in self.models}
        for label, layer in self.layers.items():
            self.owner.update(dict.fromkeys(layer, label))
        target = garden if part == 'awning' else state
        self.installed = {k: target[k] for k in self.base}
        self.patch = {k: self.installed[k] for k in sorted(self.owner)}
        self.digest = hashlib.sha256(json.dumps(self.patch, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        need(self.digest == DIGESTS[part], '最终叠加摘要不符')
        if part == 'all':
            need(Counter(self.owner.values()) == {'models': 10, 'garden246': 15, 'bridge': 2, 'seats': 32},
                 '叠加顺序错误')

    def inventory(self):
        return [dict(path=k, before=self.base[k], after=v, layer=self.owner[k])
                for k, v in self.patch.items()]


def verify_files(root, expected, *, exact=True):
    need(root.is_dir(), '缺目录 ' + str(root))
    if exact:
        actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
        diff = sorted(actual.symmetric_difference(expected))
        need(not diff, '目录缺文件或有多余文件 ' + ', '.join(diff[:4]))
    for key, target in expected.items():
        p = root / key
        need(p.is_file(), '缺文件 ' + key)
        need(sha(p) == target, 'SHA-256 不符 ' + key)


def verify_run(run, release, label):
    need(sha(run / 'install.json') == LOCKS['locks/' + label + '.json'], '安装清单不符 ' + label)
    verify_files(run / 'stage', release.layers[label])


def verify_build(out, release):
    if release.models:
        verify_files(out / 'models', release.models)
    for label in release.layers:
        verify_run(out / 'runs' / label, release, label)
    verify_files(out / 'patch', release.patch)
    need(json.loads((out / 'install.json').read_bytes()) == release.inventory(), '合并清单不符')
