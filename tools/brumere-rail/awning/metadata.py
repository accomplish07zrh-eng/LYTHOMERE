"""Generate small text-only sidecar changes against the effective input layer."""
import json
import re
from .art import need
from .workspace import res_file, rail_table


def substitute(text, pattern, value):
    result, count = re.subn(pattern, lambda m: m[1]+str(value), text)
    need(count==1, 'missing or ambiguous metadata field: '+pattern)
    return result


def patch_metadata(manifest_bytes, rail_bytes, records):
    text = manifest_bytes.decode('utf8')
    rail = rail_bytes.decode('utf8')
    expected = json.loads(text)
    table = rail_table(rail)
    changed = {r['file']:r for r in records if r['state']=='old'}
    need(len(changed)==sum(r['state']=='old' for r in records),'duplicate physical file')
    delta = sum(r['bytes_after']-r['bytes_before'] for r in changed.values())
    before = expected['total_bytes']
    expected['total_bytes'] += delta
    if delta:
        text = substitute(text, rf'("total_bytes"\s*:\s*){before}\b',expected['total_bytes'])
    cells,rail_rows = [],[]
    for tile in expected['tiles']:
        name = res_file(tile['path'])
        if name not in changed:
            continue
        info = changed[name]
        key = tile['key']
        need(info['level']==0 and tile['bytes']==info['bytes_before'], 'manifest base size '+name)
        old = tile['bytes']
        tile['bytes'] = info['bytes_after']
        # The target vertices are well inside current bounds. No culling changes allowed.
        need(not info['bounds_changed'], 'unexpected bounds expansion '+name)
        if tile['bytes'] != old:
            pattern = r'\{[^{}]*"key"\s*:\s*"'+re.escape(key)+r'"[^{}]*\}'
            matches = list(re.finditer(pattern,text))
            need(len(matches)==1,'tile metadata '+key)
            m = matches[0]
            patch = substitute(m[0],rf'("bytes"\s*:\s*){old}\b',tile['bytes'])
            text = text[:m.start()]+patch+text[m.end():]
        cells.append(dict(key=key,before=old,after=tile['bytes']))
    need(len(cells)==sum(r['level']==0 for r in changed.values()),'LOD0 coverage')
    for name,info in changed.items():
        key = name[:-4]
        if key not in table:
            continue
        old,new = info['hash_before'],info['hash_after']
        need(table[key][:2]==[old,info['surface_vertices']], 'rail signature '+name)
        need(old!=new, 'expected changed hash '+name)
        table[key][0] = new
        pattern = r'("'+re.escape(key)+r'"\s*:\s*\[\s*)'+str(old)+r'(?=\s*,)'
        rail = substitute(rail,pattern,new)
        rail_rows.append(dict(key=key,before=old,after=new,protected=info['protected']))
    need(json.loads(text)==expected and rail_table(rail)==table,'unexpected sidecar change')
    # No line-ending conversions, reformatting or rewriting of unrelated fields.
    return text.encode('utf8'),rail.encode('utf8'),dict(total_before=before,total_after=before+delta,
        delta=delta, primary_tiles=cells, rail_hashes=rail_rows, aabb_changes=0)
