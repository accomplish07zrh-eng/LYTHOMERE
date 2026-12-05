"""Workspace defaults and file-by-file publishing for painted loops."""
from __future__ import annotations

import json
import os
from pathlib import Path, PureWindowsPath
import re
from tempfile import TemporaryDirectory
from time import sleep

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE / '.work'
LOCAL_PATH = re.compile(r'\b[a-z]:[\\/]|file:[\\/]|\\\\|(?<![\w:/])/(?![\s/])|(?<!:)//[^\s/]', re.I)
FRAME_FILES = r'[0-9]+\.png'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def config_path(workspace, name):
    local = workspace / name
    return local if local.is_file() else HERE / name


def select_ids(records, requested):
    if not isinstance(records, dict) or not records:
        raise ValueError('Expected a nonempty JSON object keyed by character ID')
    ids = list(dict.fromkeys(requested or records))
    unknown = set(ids) - records.keys()
    if unknown:
        raise ValueError(f'Unknown characters: {", ".join(sorted(unknown))}')
    for key in ids:
        if not re.fullmatch(r'[\w-][\w.-]*', key) or key.endswith('.'):
            raise ValueError('Character IDs must be single folder names made of letters, digits, _, - or .')
    return ids


def portable_provenance(data):
    """Keep the established source fields without copying local paths or raw metadata."""
    result = {}
    if isinstance(data, dict):
        for key, value in data.items():
            if key in ('file', 'originalFilename') and isinstance(value, str):
                result[key] = PureWindowsPath(value).name
            elif key == 'sizePx' and isinstance(value, list) and all(type(n) is int for n in value):
                result[key] = value
            elif key == 'sha256' and isinstance(value, str) and re.fullmatch(r'[a-fA-F0-9]{64}', value):
                result[key] = value
            elif key in ('method', 'note', 'review') and isinstance(value, str) and not LOCAL_PATH.search(value):
                result[key] = value
    return result


def public_error(error):
    text = str(error)
    if isinstance(error, OSError) and error.filename is not None:
        return error.strerror or type(error).__name__
    return type(error).__name__ if LOCAL_PATH.search(text) else text


def file_operation(operation, *paths):
    # Windows may briefly deny replace or unlink while another program has the file open.
    for attempt in range(4):
        try:
            operation(*paths)
            return
        except PermissionError:
            if attempt == 3:
                raise
            sleep(.05 * 2**attempt)


def publish_files(staged, destination, obsolete=None):
    """Replace complete files on one filesystem and prune obsolete tool-owned files."""
    files = [p for p in staged.iterdir() if p.is_file()] if staged.is_dir() else []
    if not files and not destination.exists():
        return
    destination.mkdir(parents=True, exist_ok=True)
    for path in sorted(files, key=lambda p: (p.suffix == '.json', p.name)):
        file_operation(os.replace, path, destination / path.name)
    if obsolete:
        produced = {p.name for p in files}
        for path in sorted(destination.iterdir()):
            if path.is_file() and path.name not in produced and re.fullmatch(obsolete, path.name):
                file_operation(path.unlink)


def write_atomic(path, data):
    with TemporaryDirectory(prefix='.manifest-', dir=path.parent) as temporary:
        staged = Path(temporary) / path.name
        write(staged, data)
        file_operation(os.replace, staged, path)
