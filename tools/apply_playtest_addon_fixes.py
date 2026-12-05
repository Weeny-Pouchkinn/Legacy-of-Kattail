"""Preview/apply the reviewed external-addon repairs; dry run is the default.

External Workshop files are not writable from the agent workspace. Run this
locally with --apply to install the prepared patch set. Every input is verified
before any source write; originals are backed up and repeated runs are safe.
Workshop updates may require regenerating/reviewing the hash-locked patch set.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT/'modding_documentation/agent_memory/katzenursk_log_audit_20261203/addon_fixes/manifest.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def patched_bytes(data, record):
    assert digest(data) == record['before_sha256'], f"Source changed: {record['path']}"
    for edit in reversed(record['edits']):
        data = data[:edit['start']] + base64.b64decode(edit['replacement']) + data[edit['end']:]
    assert digest(data) == record['after_sha256'], record['path']
    return data


def vorbis_rate(data):
    offset = data.find(b'\x01vorbis')
    assert offset >= 0, 'Expected a Vorbis identification packet'
    return struct.unpack_from('<I', data, offset+12)[0]


def find_ffmpeg(explicit=None):
    if explicit:
        return str(Path(explicit).resolve(strict=True))
    if found := shutil.which('ffmpeg'):
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError('Audio repair requires FFmpeg or the local imageio-ffmpeg package') from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--validate-audio', action='store_true', help='Convert into temporary files without changing addon sources')
    parser.add_argument('--ffmpeg', type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    prepared = {}
    originals = {}
    unchanged = 0
    roots = [Path(p).resolve() for p in manifest['allowed_roots']]
    for record in manifest['files']:
        path = Path(record['path']).resolve()
        assert any(path.is_relative_to(root) for root in roots), path
        raw = path.read_bytes() if path.exists() else b''
        if digest(raw) == record['after_sha256']:
            unchanged += 1
            continue
        originals[path] = raw
        prepared[path] = patched_bytes(raw, record)
    audio = []
    for record in manifest['audio']:
        path = Path(record['path']).resolve()
        assert any(path.is_relative_to(root) for root in roots), path
        raw = path.read_bytes()
        if vorbis_rate(raw) == 44100:
            unchanged += 1
            continue
        assert digest(raw) == record['before_sha256'], f'Audio source changed: {path}'
        audio.append((path, raw))
    print(f'{len(prepared)} text/GUI files and {len(audio)} music tracks pending; {unchanged} already repaired')
    for path in prepared:
        print(path)
    # Conversion is always staged outside the source folders, even for --apply.
    if audio and (args.apply or args.validate_audio):
        ffmpeg = find_ffmpeg(args.ffmpeg)
        with tempfile.TemporaryDirectory(prefix='lok-addon-audio-') as scratch:
            for index, (path, raw) in enumerate(audio):
                target = Path(scratch)/f'{index}.ogg'
                subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-i', str(path),
                                '-map_metadata', '0', '-ar', '44100', '-c:a', 'libvorbis',
                                '-q:a', '6', str(target)], check=True)
                data = target.read_bytes()
                assert vorbis_rate(data) == 44100
                originals[path], prepared[path] = raw, data
                print('Validated 44.1 kHz conversion:', path.name)
    if not args.apply:
        print('Preview only; no installed files changed')
        return
    # Fail before any mutation if an input changed while conversion was running.
    for path, before in originals.items():
        assert (path.read_bytes() if path.exists() else b'') == before, f'Concurrent change: {path}'
        backup = path.with_name(path.name+'.lok-20261203.bak')
        if backup.exists():
            assert backup.read_bytes() == before, f'Existing backup differs: {backup}'
    for path, before in originals.items():
        backup = path.with_name(path.name+'.lok-20261203.bak')
        if not backup.exists():
            backup.write_bytes(before)
    for path, data in prepared.items():
        path.write_bytes(data)
    print(f'Applied {len(prepared)} repairs; original .lok-20261203.bak files retained')


if __name__ == '__main__':
    main()
