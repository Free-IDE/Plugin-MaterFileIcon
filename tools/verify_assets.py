#!/usr/bin/env python3
"""Validate the vendored Material Icon Theme export without network access."""
import argparse
import binascii
import json
from pathlib import Path
import re
import struct
import zlib

SELECTORS = {
    'file-name', 'file-ext', 'language', 'folder', 'folder-open', 'root',
    'root-open', 'default-file', 'default-folder', 'default-folder-open',
    'default-root', 'default-root-open',
}
ENTRY = re.compile(r'(\S+)\s+("(?:[^"\\]|\\.)*")\s+("(?:[^"\\]|\\.)*")\s*')


def check_png(data, pixels):
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('invalid PNG signature')
    offset, chunks, image = 8, [], bytearray()
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError('truncated PNG chunk')
        length = struct.unpack_from('>I', data, offset)[0]
        end = offset + 12 + length
        if end > len(data):
            raise ValueError('truncated PNG data')
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:end - 4]
        crc = struct.unpack_from('>I', data, end - 4)[0]
        if binascii.crc32(kind + payload) & 0xffffffff != crc:
            raise ValueError('PNG CRC mismatch')
        if kind == b'IHDR':
            if chunks or length != 13:
                raise ValueError('invalid PNG header')
            width, height, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', payload)
            if (width, height) != (pixels, pixels):
                raise ValueError('unexpected PNG dimensions')
            if depth != 8 or color != 6 or compression or filtering or interlace:
                raise ValueError('expected non-interlaced 8-bit RGBA export')
        if kind == b'IDAT':
            image.extend(payload)
        chunks.append(kind)
        offset = end
        if kind == b'IEND':
            if length or offset != len(data):
                raise ValueError('invalid PNG end')
            break
    if not chunks or chunks[0] != b'IHDR' or chunks[-1] != b'IEND' or chunks.count(b'IHDR') != 1:
        raise ValueError('incomplete PNG')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(image, pixels * (pixels * 4 + 1) + 1)
    if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail or len(raw) != pixels * (pixels * 4 + 1):
        raise ValueError('invalid PNG pixel stream')
    if any(raw[row * (pixels * 4 + 1)] > 4 for row in range(pixels)):
        raise ValueError('invalid PNG row filter')


def parse_map(text):
    lines = text.splitlines()
    if not lines or lines[0] != 'xide-icon-theme 1':
        raise ValueError('unsupported map header')
    assets, associations, seen = {}, [], set()
    for number, line in enumerate(lines[1:], 2):
        if not line or line.startswith('#'):
            continue
        match = ENTRY.fullmatch(line)
        if not match:
            raise ValueError(f'malformed map entry at line {number}')
        kind, key, value = match.groups()
        key, value = json.loads(key), json.loads(value)
        if not key or not value:
            raise ValueError('empty map key or value')
        if kind == 'asset':
            if key in assets or not re.fullmatch(r'icons/[A-Za-z0-9_.-]+\.png', value) or value in assets.values():
                raise ValueError('duplicate asset or unsafe asset path')
            assets[key] = value
        else:
            selector = kind.removeprefix('light-')
            identity = (kind, key.lower().replace('\\', '/'))
            if selector not in SELECTORS or identity in seen:
                raise ValueError('unknown or duplicate selector')
            seen.add(identity)
            associations.append((kind, key, value))
    for _, _, value in associations:
        if value not in assets:
            raise ValueError(f'missing referenced asset: {value}')
    for selector in SELECTORS:
        if selector.startswith('default-') and (selector, '*') not in seen:
            raise ValueError(f'missing default: {selector}')
    return assets, associations


def verify(root):
    raw = Path(root) / 'resources' / 'raw'
    provenance = json.loads((raw / 'upstream.json').read_text(encoding='utf-8'))
    if (provenance['name'], provenance['version'], provenance['commit'], provenance['license'],
        provenance['iconPack'], provenance['renderer'], provenance['pixels'], provenance['icons'],
        provenance['associations']) != ('material-icon-theme', '5.39.0',
        'a7ffd480d308a153b95cf241999dbaaa58bf4992', 'MIT', 'angular', 'resvg 0.45.1', 64, 1192, 13323):
        raise ValueError('unexpected upstream provenance; review export changes explicitly')
    assets, associations = parse_map((raw / 'icon-theme.map').read_text(encoding='utf-8'))
    actual = {p.relative_to(raw).as_posix() for p in (raw / 'icons').rglob('*') if p.is_file()}
    if actual != set(assets.values()):
        raise ValueError('PNG files and mapped asset paths differ')
    if len(assets) != provenance['icons'] or len(associations) != provenance['associations']:
        raise ValueError('map counts differ from provenance')
    for name in sorted(actual):
        path = raw / name
        if path.is_symlink() or not path.resolve().is_relative_to(raw.resolve()):
            raise ValueError(f'asset escapes resource tree: {name}')
        try:
            check_png(path.read_bytes(), provenance['pixels'])
        except (ValueError, zlib.error) as error:
            raise ValueError(f'{name}: {error}') from error
    for name in ('LICENSE', 'LICENSE-Lib-PluginKit.txt'):
        license_text = (raw / name).read_text(encoding='utf-8')
        if 'MIT' not in license_text or 'Permission is hereby granted' not in license_text or 'Copyright' not in license_text:
            raise ValueError(f'missing MIT attribution: {name}')
    return {'pngs': len(actual), 'associations': len(associations), 'pixels': provenance['pixels'],
            'upstream_version': provenance['version'], 'upstream_commit': provenance['commit']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.root), indent=2))
    except (OSError, ValueError, KeyError, zlib.error) as error:
        parser.exit(1, f'asset verification failed: {error}\n')


if __name__ == '__main__':
    main()
