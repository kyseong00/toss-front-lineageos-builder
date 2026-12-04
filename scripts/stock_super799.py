"""Read-only inspection of raw, single-device PLF02WH super images.

LP layout follows AOSP liblp/metadata_format.h. Retained vendor/odm data is
verified against descriptors in the hash-pinned stock vbmeta, using avbtool.
"""
import hashlib
import importlib.util
from pathlib import Path
import re
import struct

from fetch_799_tools import digest, verify_tools

VBMETA_SHA = 'ca1a128fe94b8f1b95dc1bf2ad5011c14823a06150c3fef78bd7fea9344aaa4e'
RETAINED = {'vendor': 262877184, 'odm': 679936}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_at(stream, offset, size):
    stream.seek(offset)
    data = stream.read(size)
    require(len(data) == size, 'Truncated super metadata/data')
    return data


def checked_digest(data, offset, message):
    expected = data[offset:offset + 32]
    cleared = data[:offset] + bytes(32) + data[offset + 32:]
    require(hashlib.sha256(cleared).digest() == expected, message)


def name_of(data):
    name = data.rstrip(b'\0').decode('ascii')
    require(re.fullmatch(r'[A-Za-z0-9_]+', name), 'Invalid LP name')
    return name


def read_layout(image):
    """Validate slot 0 and its backup before extracting any image paths."""
    size = image.stat().st_size
    with image.open('rb') as stream:
        geometry = read_at(stream, 4096, 52)
        require(struct.unpack_from('<II', geometry) == (0x616c4467, 52),
                'Expected a raw super image with LP geometry (not sparse/full-disk)')
        checked_digest(geometry, 8, 'LP geometry checksum mismatch')
        require(geometry == read_at(stream, 8192, 52), 'LP geometry copies disagree')
        maximum, slots, block = struct.unpack_from('<III', geometry, 40)
        require(512 <= maximum <= 1024 * 1024 and maximum % 512 == 0 and
                1 <= slots <= 4 and block == 4096, 'Unsupported LP geometry')
        metadata_end = 12288 + 2 * maximum * slots
        header = read_at(stream, 12288, 128)
        magic, major, minor, header_size = struct.unpack_from('<IHHI', header)
        require(magic == 0x414c5030 and major == 10 and minor in (0, 1, 2), 'Unsupported LP header')
        require(header_size == (256 if minor == 2 else 128), 'Unexpected LP header length')
        header = read_at(stream, 12288, header_size)
        checked_digest(header, 12, 'LP header checksum mismatch')
        if minor == 2:
            require(not any(header[128:]), 'Snapshot/overlay LP metadata is unsupported')
        table_size = struct.unpack_from('<I', header, 44)[0]
        require(header_size + table_size <= maximum, 'LP tables exceed metadata allocation')
        tables = read_at(stream, 12288 + header_size, table_size)
        require(hashlib.sha256(tables).digest() == header[48:80], 'LP table checksum mismatch')
        require(header + tables == read_at(stream, 12288 + maximum * slots, header_size + table_size),
                'LP slot 0 primary/backup metadata disagree')
    parsed, spans = [], []
    for offset, width in ((80, 52), (92, 24), (104, 48), (116, 64)):
        start, count, actual_width = struct.unpack_from('<III', header, offset)
        end = start + count * width
        require(actual_width == width and 0 < count <= 4096 and end <= len(tables), 'Invalid LP table bounds')
        spans.append((start, end))
        parsed.append([tables[p:p + width] for p in range(start, end, width)])
    spans.sort()
    require(spans[0][0] == 0 and spans[-1][1] == len(tables) and
            all(a[1] == b[0] for a, b in zip(spans, spans[1:])), 'Overlapping/gapped LP tables')
    rows, extents, groups, devices = parsed
    require(len(devices) == 1, 'Only a single super block device is supported')
    first, alignment, alignment_offset, disk_size, disk_name, flags = struct.unpack('<QIIQ36sI', devices[0])
    require(disk_size == size and name_of(disk_name) == 'super' and flags == 0 and
            first * 512 >= metadata_end and first * 512 < size, 'Invalid super block device bounds')
    require(alignment % 512 == 0 and alignment_offset % 512 == 0, 'Invalid LP alignment')
    group_sizes = []
    for row in groups:
        name_of(row[:36])
        group_flags, limit = struct.unpack_from('<IQ', row, 36)
        require(group_flags == 0 and limit <= size, 'Unsupported LP group')
        group_sizes.append(limit)
    partitions, ranges, used_extents = {}, [], set()
    group_used = [0] * len(groups)
    for row in rows:
        name = name_of(row[:36])
        attrs, start, count, group = struct.unpack_from('<4I', row, 36)
        require(name not in partitions and attrs in (0, 1) and group < len(groups) and
                count > 0 and start + count <= len(extents), 'Invalid LP partition attributes/extents')
        pieces = []
        for index in range(start, start + count):
            require(index not in used_extents, 'Shared LP extent entry')
            used_extents.add(index)
            sectors, kind, sector, device = struct.unpack('<QIQI', extents[index])
            require(kind == 0 and device == 0 and sectors > 0 and sector >= first and
                    (sector + sectors) * 512 <= size, 'Unsupported or out-of-bounds LP extent')
            pieces.append((sector * 512, sectors * 512))
            ranges.append((sector, sector + sectors))
        length = sum(length for _, length in pieces)
        group_used[group] += length
        partitions[name] = {'bytes': length, 'extents': pieces}
    ranges.sort()
    require(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), 'Overlapping LP data extents')
    require(len(used_extents) == len(extents), 'Unreferenced LP extents')
    require(all(limit == 0 or used <= limit for used, limit in zip(group_used, group_sizes)), 'LP group exceeds limit')
    require({'system', 'vendor', 'odm'} <= set(partitions) <= {'system', 'vendor', 'odm', 'product', 'system_ext'},
            'Unsupported logical partition set')
    return {'slot': 0, 'metadata_copies_match': True, 'geometry_checksum_verified': True,
            'metadata_checksum_verified': True, 'metadata_sha256': hashlib.sha256(header + tables).hexdigest(),
            'partitions': partitions}


def extract_and_hash(image, layout, destination):
    """Hash every logical partition; extract only components reused by the build."""
    with image.open('rb') as stream:
        for name, part in layout['partitions'].items():
            hasher = hashlib.sha256()
            target = (destination / (name + '.img')).open('xb') if name in RETAINED else None
            try:
                for offset, length in part['extents']:
                    stream.seek(offset)
                    remaining = length
                    while remaining:
                        data = stream.read(min(remaining, 8 * 1024 * 1024))
                        require(data, 'Truncated logical partition')
                        hasher.update(data)
                        if target:
                            target.write(data)
                        remaining -= len(data)
            finally:
                if target:
                    target.close()
            part['sha256'] = hasher.hexdigest()


def verify_retained(image, descriptor, avb):
    """Verify data + on-disk Merkle tree, not just a claimed footer digest."""
    size = image.stat().st_size
    require(descriptor.data_block_size == descriptor.hash_block_size == 4096 and
            descriptor.hash_algorithm in ('sha1', 'sha256') and descriptor.root_digest and
            0 < descriptor.image_size <= descriptor.tree_offset and
            descriptor.image_size % 4096 == 0 and descriptor.tree_offset + descriptor.tree_size <= size,
            'Invalid retained partition AVB ranges')
    digest_size = hashlib.new(descriptor.hash_algorithm).digest_size
    padded = avb.round_to_pow2(digest_size)
    offsets, tree_size = avb.calc_hash_level_offsets(descriptor.image_size, 4096, padded)
    require(tree_size == descriptor.tree_size, 'AVB tree size mismatch')
    with image.open('rb') as stream:
        root, tree = avb.generate_hash_tree(stream, descriptor.image_size, 4096,
                                           descriptor.hash_algorithm, descriptor.salt,
                                           padded - digest_size, offsets, tree_size)
        require(root == descriptor.root_digest, f'{image.stem}: data differs from verified stock vbmeta')
        require(read_at(stream, descriptor.tree_offset, tree_size) == tree,
                f'{image.stem}: stored AVB hash tree is corrupt')
        stream.seek(0)
        hasher = hashlib.sha256()
        remaining = descriptor.image_size
        while remaining:
            chunk = stream.read(min(remaining, 8 * 1024 * 1024))
            require(chunk, 'Truncated AVB data')
            hasher.update(chunk)
            remaining -= len(chunk)
    return {'data_bytes': descriptor.image_size, 'data_sha256': hasher.hexdigest(),
            'avb_root_digest': root.hex(), 'data_and_stored_tree_verified': True,
            'fec_and_padding_verified': False}


def inspect_stock_super(image, vbmeta, tools, work, native_tool, evidence):
    require(image.stat().st_size == 2147483648, 'Stock super must be a raw 2 GiB partition export')
    require(digest(vbmeta) == VBMETA_SHA, 'Unsupported stock vbmeta for component verification')
    verify_tools(tools)
    spec = importlib.util.spec_from_file_location('avbtool_stock799', tools / 'avbtool.py')
    avb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(avb)
    evidence['layout'] = read_layout(image)
    extract_and_hash(image, evidence['layout'], work)
    data = vbmeta.read_bytes()
    header = avb.AvbVBMetaHeader(data[:256])
    start = 256 + header.authentication_data_block_size + header.descriptors_offset
    descriptors = avb.parse_descriptors(data[start:start + header.descriptors_size])
    evidence['retained'] = {}
    for name, expected_size in RETAINED.items():
        require(evidence['layout']['partitions'][name]['bytes'] == expected_size, f'Unsupported {name} size')
        matches = [d for d in descriptors if isinstance(d, avb.AvbHashtreeDescriptor) and d.partition_name == name]
        require(len(matches) == 1, f'Expected one stock vbmeta descriptor for {name}')
        evidence['retained'][name] = verify_retained(work / (name + '.img'), matches[0], avb)
        native_tool(tools.parent / 'cygwin/usr/sbin/e2fsck.exe', '-fn', name + '.img', cwd=work)
        evidence['retained'][name]['filesystem_clean'] = True
    native_tool(tools.parent / 'cygwin/usr/sbin/debugfs.exe', '-R',
                'dump /build.prop vendor-build.prop', 'vendor.img', cwd=work)
    props = {}
    for line in (work / 'vendor-build.prop').read_text(encoding='utf-8').splitlines():
        if '=' in line and not line.startswith('#'):
            key, value = line.split('=', 1)
            props[key.strip()] = value.strip()
    evidence['vendor_identity'] = {key: props.get(key) for key in
                                   ('ro.product.vendor.device', 'ro.vendor.build.fingerprint', 'ro.vendor.build.version.release')}
    require(props.get('ro.product.vendor.device') == 'TOSS_Front' and
            props.get('ro.vendor.build.fingerprint') == 'SUNMI/p681x/p681x:11/799/799:user/release-keys',
            'Vendor is not the verified PLF02WH/799 firmware')
    evidence['replaced_partitions'] = sorted(set(evidence['layout']['partitions']) - set(RETAINED))
    evidence['policy'] = 'Stock vbmeta authenticates retained vendor/odm data; replaced OS partitions and unused super bytes may differ'
    return evidence
