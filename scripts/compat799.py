"""Offline, fail-closed builder for the observed PLF02WH stock build 799.

No USB, flash or erase commands. The caller supplies backups of the target unit.
"""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding

from fetch_799_tools import verify_tools, digest
from stock_super799 import inspect_stock_super, read_layout

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / '.tools/compat799'
STOCK = {
    'super': (2147483648, 'db3fcba684cc1061025ac847b2c0577f788ae1a54d173d04c84daa3e99a0d7d8'),
    'boot': (41943040, '66b188d03b1751d50699139ed2c8359363d001e7229f4208e9df00b37e2fa35a'),
    'vbmeta': (1048576, 'ca1a128fe94b8f1b95dc1bf2ad5011c14823a06150c3fef78bd7fea9344aaa4e'),
    'uboot': (4194304, 'd5ec0fdc7ccf45322cee9ec20a84db8636e9442728fa32fd5e449dd65c14b219'),
    'trust': (4194304, '1a4c99c548110cbe6c1708a47951e66c5834aa4fe55ad2145a55e375ad2312c8'),
}
EXTENTS = {
    'security': (0x2000, 0x2000), 'uboot': (0x4000, 0x2000),
    'trust': (0x6000, 0x2000), 'misc': (0x8000, 0x2000),
    'dtbo': (0xa000, 0x2000), 'vbmeta': (0xc000, 0x800),
    'boot': (0xc800, 0x14000), 'recovery': (0x20800, 0x3c000),
    'backup': (0x5c800, 0xc0000), 'cache': (0x11c800, 0xc0000),
    'metadata': (0x1dc800, 0x8000), 'baseparameter': (0x1e4800, 0x800),
    'super': (0x1e5000, 0x400000), 'userdata': (0x5e5000, 0x173afc0),
}
IMAGES = {'super': 'super-lineage18.1-799.img', 'boot': 'boot-lineage18.1-799.img',
          'vbmeta': 'vbmeta-lineage18.1-799.img', 'uboot': 'uboot-signed-673.img'}
LOGICAL = {'system': 1879732224, 'vendor': 262877184, 'odm': 679936}
GSI_SHA = 'ee126763ee3a03518d829c9ae08204a535342c062936b3124bd0e93e623ff941'
GAPPS_SHA = '11c4ff4db8ce7a7876f7d30bec46d853e52b82cc702aa717b421a2602988112b'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def file_info(path):
    return {'bytes': path.stat().st_size, 'sha256': digest(path)}


def load_verifier():
    verify_tools(TOOLS)  # Check downloaded code before importing it.
    spec = importlib.util.spec_from_file_location('plf_image_pinned', TOOLS / 'plf_image.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inspect_backup(backup, verifier, report=None):
    if report is None:
        report = {}
    files = report.setdefault('source_files', {})
    report['stage'] = 'source_files'
    for name, (size, expected) in STOCK.items():
        path = backup / (name + '.img')
        require(path.is_file(), f'Missing backup: {path}')
        require(path.stat().st_size == size, f'Wrong size: {name}.img')
        files[name] = file_info(path)
        if name != 'super':
            require(files[name]['sha256'] == expected, f'Unsupported stock profile: {name}.img')
    report['stage'] = 'super_components'
    report['stock_super'] = {'whole_image_matches_reference': files['super']['sha256'] == STOCK['super'][1]}
    with work_directory() as temp:
        inspect_stock_super(backup / 'super.img', backup / 'vbmeta.img', TOOLS,
                            Path(temp), native_tool, report['stock_super'])
    report['stage'] = 'bootchain'
    chain = backup / 'bootchain.img'
    require(chain.is_file() and chain.stat().st_size == 16777216,
            'Export bootchain.img from THIS target: Start=0, Count=0x8000 (16 MiB)')
    layout = verifier.layout(chain)
    require(layout['sector_bytes'] == 512 and layout['total_sectors'] == 30539776,
            'Unsupported storage geometry')
    require(set(layout['partitions']) == set(EXTENTS), 'Unexpected partition names')
    for name, (start, count) in EXTENTS.items():
        part = layout['partitions'][name]
        require((part['start_lba'], part['sectors']) == (start, count), f'Partition extent differs: {name}')
    for name in ('uboot', 'trust'):
        start, count = EXTENTS[name]
        require(verifier.read_at(chain, start * 512, count * 512) == (backup / (name + '.img')).read_bytes(),
                f'{name}.img disagrees with bootchain.img')
    proof = verifier.verify_uboot(SimpleNamespace(target=chain, candidate=TOOLS / IMAGES['uboot']))
    # Keep unit identifiers out of the generated public-facing installation table.
    report.update({'status': 'OFFLINE_COMPATIBLE_RUNTIME_UNTESTED', 'profile': 'PLF02WH-799',
            'checked_at_utc': datetime.now(timezone.utc).isoformat(),
            'device_writes_performed': False, 'device_boot_tested': False,
            'source_files': files, 'bootchain': file_info(chain), 'uboot_signature': proof,
            'initial_loader_restore_needed': False,
            'partitions': {name: {'start_lba': start, 'sectors': count, 'bytes': count * 512}
                           for name, (start, count) in EXTENTS.items()},
            'not_validated': ['Hardware rollback fuses', 'Secondary GPT', 'Runtime and camera',
                              'Whether supplied backups still reflect the connected device']})
    report['stage'] = 'backup_verified'
    return report


def read_cpio(data):
    entries, pos = [], 0
    while pos + 110 <= len(data):
        header = data[pos:pos + 110]
        require(header[:6] == b'070701', 'Unexpected CPIO format')
        fields = [int(header[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        encoded = data[pos + 110:pos + 110 + fields[11]]
        require(len(encoded) == fields[11] and encoded.endswith(b'\0'), 'Invalid CPIO name')
        name = encoded[:-1].decode()
        pos = (pos + 110 + fields[11] + 3) & ~3
        body = data[pos:pos + fields[6]]
        require(len(body) == fields[6], 'Truncated CPIO body')
        pos = (pos + fields[6] + 3) & ~3
        entries.append((name, header, encoded, body))
        if name == 'TRAILER!!!':
            require(not any(data[pos:]), 'Nonzero CPIO trailer padding')
            return entries
    raise ValueError('Missing CPIO trailer')


def patch_ramdisk(data, fstab):
    result, count = bytearray(), 0
    for name, header, encoded, body in read_cpio(gzip.decompress(data)):
        if name == 'fstab.rk30board':
            count += 1
            body = fstab
            header = bytearray(header)
            header[54:62] = f'{len(body):08x}'.encode()
        result.extend(header)
        result.extend(encoded)
        result.extend(bytes(-len(result) % 4))
        result.extend(body)
        result.extend(bytes(-len(result) % 4))
    require(count == 1, 'Expected exactly one boot fstab')
    result.extend(bytes(-len(result) % 512))
    return gzip.compress(bytes(result), compresslevel=9, mtime=0)


def fstab_bytes():
    data = (ROOT / 'patches/fstab.rk30board').read_bytes().replace(b'\r\n', b'\n')
    require(hashlib.sha256(data).hexdigest() == '6a9d9a7e920725fd40dc5e3bc74de24f1347194cc2624e4ea53ea8688c0f5804',
            'Fstab differs from the tested 799 profile')
    lines = [line.split() for line in data.splitlines() if line.strip() and not line.lstrip().startswith(b'#')]
    require({row[0] for row in lines if b'logical' in row[-1].split(b',')} == {b'system', b'vendor', b'odm'},
            'Expected system/vendor/odm logical mounts')
    require(all(len(row) == 5 and b'avb' not in row[-1] and b'fileencryption=' not in b' '.join(row)
                and b'dirsync' not in row[3] for row in lines), 'Unsupported fstab options')
    require(sum(row[1] == b'/data' and row[0] == b'/dev/block/by-name/userdata' for row in lines) == 1,
            'Missing userdata mount')
    return data


def run_aosp(script, *args, capture=False):
    result = subprocess.run([sys.executable, str(TOOLS / script), *map(str, args)],
                            check=True, stdout=subprocess.PIPE)
    return result.stdout if capture else None


def check_boot(stock_image, image, work, fstab):
    original, changed = work / 'original', work / 'changed'
    for source, dest in ((stock_image, original), (image, changed)):
        run_aosp('unpack_bootimg.py', '--boot_img', source, '--out', dest)
    preserved = {}
    for name in ('kernel', 'second', 'dtb', 'recovery_dtbo'):
        require((original / name).exists() == (changed / name).exists(), f'{name} presence changed')
        if (original / name).exists():
            preserved[name] = digest(original / name)
            require(preserved[name] == digest(changed / name), f'{name} changed')
    before = read_cpio(gzip.decompress((original / 'ramdisk').read_bytes()))
    after = read_cpio(gzip.decompress((changed / 'ramdisk').read_bytes()))
    require(len(before) == len(after), 'Ramdisk entry count changed')
    count = 0
    for a, b in zip(before, after):
        if a[0] == 'fstab.rk30board':
            count += 1
            require(a[0:1] == b[0:1] and a[2] == b[2] and b[3] == fstab, 'Boot fstab differs')
            require(a[1][:54] == b[1][:54] and a[1][62:] == b[1][62:], 'CPIO metadata changed')
        else:
            require(a == b, 'Unexpected ramdisk change')
    require(count == 1, 'Expected one fstab')
    before, after = stock_image.read_bytes()[:1660], image.read_bytes()[:1660]
    for start, end in ((0, 16), (20, 576), (608, 1632), (1640, 1660)):
        require(before[start:end] == after[start:end], 'Unexpected boot header change')
    return preserved


def check_vbmeta(image, public_path):
    data = image.read_bytes()
    require(len(data) == 1048576 and data[:4] == b'AVB0', 'Vbmeta size/magic')
    u64 = lambda n: struct.unpack_from('>Q', data, n)[0]
    auth_size, aux_size = u64(12), u64(20)
    require(auth_size == 576 and aux_size == 1088, 'Unexpected vbmeta block lengths')
    require(struct.unpack_from('>I', data, 28)[0] == 2, 'Expected SHA256_RSA4096')
    require(struct.unpack_from('>I', data, 120)[0] == 2, 'Expected flags=2')
    require(u64(112) == 0 and u64(104) == 0, 'Unexpected rollback index/descriptors')
    auth = data[256:256 + auth_size]
    aux = data[256 + auth_size:256 + auth_size + aux_size]
    signed = data[:256] + aux
    require((u64(32), u64(40), u64(48), u64(56), u64(64), u64(72)) == (0, 32, 32, 512, 0, 1032),
            'Unexpected vbmeta digest/signature/key ranges')
    require(auth[:32] == hashlib.sha256(signed).digest(), 'AVB digest mismatch')
    public = serialization.load_pem_public_key(public_path.read_bytes())
    require(isinstance(public, rsa.RSAPublicKey) and public.key_size == 4096, 'Expected RSA4096 key')
    public.verify(auth[32:544], signed, padding.PKCS1v15(), hashes.SHA256())
    key_blob = aux[:1032]
    bits, inv = struct.unpack_from('>II', key_blob)
    n = public.public_numbers().n
    require(bits == 4096 and public.public_numbers().e == 65537, 'RSA parameters')
    require(int.from_bytes(key_blob[8:520], 'big') == n, 'Embedded public key differs')
    require(inv == (-pow(n, -1, 1 << 32)) % (1 << 32), 'RSA n0inv')
    require(int.from_bytes(key_blob[520:], 'big') == pow(2, 8192, n), 'RSA Montgomery value')
    require(not any(data[256 + auth_size + aux_size:]), 'Vbmeta padding')
    return {'algorithm': 'SHA256_RSA4096', 'flags': 2, 'signature_verified': True,
            'manufacturer_signed': False, 'verification_disabled': True}


def native_tool(path, *args, cwd):
    process = subprocess.run([str(path), *map(str, args)], cwd=cwd,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    require(process.returncode == 0,
            f'{path.name} failed ({process.returncode}): {process.stdout.decode(errors="replace")}')
    return process.stdout


def check_super(image, manifest_path, work, fstab, expected_stock_sha, expected_odm_sha):
    manifest = load_json(manifest_path)
    require(image.stat().st_size == 2147483648, 'Super partition size mismatch')
    require(manifest['Output']['Size'] == image.stat().st_size and
            manifest['Output']['Sha256'].lower() == digest(image), 'Super manifest does not match image')
    for label, expected in [('StockSuper', expected_stock_sha), ('Lineage', GSI_SHA), ('OpenGApps', GAPPS_SHA)]:
        require(manifest['Inputs'][label]['Sha256'].lower() == expected, f'Unexpected super input: {label}')
    require(set(manifest['LogicalPartitions']) == set(LOGICAL), 'Unexpected logical partition manifest')
    # Use ASCII native-tool paths even when the user's backup folder has Korean characters.
    require(set(read_layout(image)['partitions']) == set(LOGICAL), 'Unexpected generated super layout')
    shutil.copyfile(image, work / 'super.img')
    parts = work / 'parts'
    parts.mkdir()
    native_tool(ROOT / '.tools/lp-tools-win/lpunpack.exe', 'super.img', 'parts', cwd=work)
    require({p.name for p in parts.iterdir()} == {n + '.img' for n in LOGICAL}, 'Unexpected super contents')
    for name, size in LOGICAL.items():
        path = parts / (name + '.img')
        item = manifest['LogicalPartitions'][name]
        require(path.stat().st_size == size == item['Size'] and digest(path) == item['Sha256'].lower(),
                f'Logical partition differs: {name}')
        native_tool(ROOT / '.tools/cygwin/usr/sbin/e2fsck.exe', '-fn', 'parts/' + name + '.img', cwd=work)
    require(digest(parts / 'odm.img') == expected_odm_sha,
            'Stock ODM differs')
    native_tool(ROOT / '.tools/cygwin/usr/sbin/debugfs.exe', '-R',
                'dump /etc/fstab.rk30board vendor-fstab.txt', 'parts/vendor.img', cwd=work)
    require((work / 'vendor-fstab.txt').is_file() and (work / 'vendor-fstab.txt').read_bytes() == fstab,
            'Vendor fstab differs from boot fstab')
    return manifest


def work_directory():
    require(str(ROOT).isascii(), 'For the 799 workflow, extract this project to an ASCII-only path (e.g. D:\\toss-builder).')
    parent = ROOT / '.work'
    parent.mkdir(exist_ok=True)
    return tempfile.TemporaryDirectory(prefix='compat799-', dir=parent)


def flashing_text(report, plan):
    lines = ['# PLF02WH / 순정 799 설치', '',
             '이 단말의 백업 파일에 대한 오프라인 검사를 통과했습니다. 실기 부팅 검증을 뜻하지 않습니다.', '',
             'RKDevTool v2.96 → Download Image → Write by Address를 체크하고 아래 네 행만 선택합니다.',
             'Loader 행은 해제합니다. Dev Partition에서 실제 주소가 아래와 일치하는지 확인한 뒤 Run을 누릅니다.', '',
             '| 파티션 | 파일 | Address (512-byte LBA) |', '|---|---|---|']
    lines += [f"| {p['partition']} | `{p['file']}` | `{p['start_lba_hex']}` |" for p in plan]
    part = report['partitions']['userdata']
    lines += ['', '## 사용자 데이터 초기화', '',
              '앱·계정·파일이 모두 삭제됩니다. 필요한 데이터를 별도로 백업한 뒤 진행합니다.',
              '플래싱 후 자동 재부팅됐다면 전원을 끄고 Loader 모드로 다시 연결합니다.',
              'Dev Partition의 userdata 주소/크기를 재확인하고 Advanced Function에서 다음 값을 사용합니다.', '',
              f"- Start: `0x{part['start_lba']:08X}`",
              f"- Count: `0x{part['sectors']:08X}`", '',
              '**EraseLBA**를 실행하고 성공 로그를 확인합니다. EraseAll은 사용하지 않습니다.',
              '실패 로그가 나오면 지워진 것으로 간주하지 말고 연결 모드와 로그를 확인합니다.', '',
              '## 복원 및 검증', '',
              '복원에는 이 단말의 순정 super.img와 rollback 폴더의 boot/vbmeta/uboot를 같은 주소에 사용합니다.',
              '초기 로더·GPT·security·trust를 다른 단말에서 복사하지 않습니다.',
              '부팅·재부팅·화면·터치·네트워크·오디오·카메라를 직접 확인합니다. 기존 성공 사례도 카메라는 미검증입니다.',
              '이 구성은 AVB 검증을 끄며 userdata 암호화를 사용하지 않습니다.', '']
    return '\n'.join(lines)


def prepare(args, report):
    report['stage'] = 'prepare_bundle'
    output = args.output.resolve()
    require(not output.exists(), 'Output already exists; choose a new directory')
    fstab = fstab_bytes()
    # Stage everything; publish the completed directory only after all checks pass.
    output.parent.mkdir(parents=True, exist_ok=True)
    with work_directory() as temp, tempfile.TemporaryDirectory(prefix='.799-staging-', dir=output.parent) as staging:
        work, stage = Path(temp), Path(staging)
        super_work = work / 'super-check'
        super_work.mkdir()
        super_manifest = check_super(args.super_image, Path(str(args.super_image) + '.manifest.json'), super_work, fstab,
                                     report['source_files']['super']['sha256'],
                                     report['stock_super']['layout']['partitions']['odm']['sha256'])
        unpacked = work / 'unpacked'
        flags = run_aosp('unpack_bootimg.py', '--boot_img', args.backup / 'boot.img', '--out', unpacked,
                         '--format', 'mkbootimg', '-0', capture=True)
        require(flags.endswith(b'\0'), 'Unpack argument format')
        flags = flags.decode().split('\0')[:-1]
        ramdisk = work / 'ramdisk.cpio.gz'
        ramdisk.write_bytes(patch_ramdisk((unpacked / 'ramdisk').read_bytes(), fstab))
        flags[flags.index('--ramdisk') + 1] = str(ramdisk)
        boot = stage / IMAGES['boot']
        run_aosp('mkbootimg.py', *flags, '--output', boot)
        require(boot.stat().st_size <= STOCK['boot'][0], 'Boot exceeds partition')
        with boot.open('ab') as stream:
            stream.write(bytes(STOCK['boot'][0] - boot.stat().st_size))
        preserved = check_boot(args.backup / 'boot.img', boot, work / 'boot-check', fstab)
        key = rsa.generate_private_key(public_exponent=65537, key_size=4096)
        # Temporary signing key; never copied into a deliverable or repository.
        private = work / 'vbmeta-private.pem'
        private.write_bytes(key.private_bytes(serialization.Encoding.PEM,
                            serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
        public = stage / 'vbmeta-public.pem'
        public.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,
                           serialization.PublicFormat.SubjectPublicKeyInfo))
        vbmeta = stage / IMAGES['vbmeta']
        # avbtool's OpenSSL invocation needs ASCII paths on Windows/Cygwin.
        temporary_vbmeta = work / 'vbmeta.img'
        run_aosp('avbtool.py', 'make_vbmeta_image', '--output', temporary_vbmeta,
                 '--algorithm', 'SHA256_RSA4096', '--key', private, '--flags', '2',
                 '--rollback_index', '0', '--padding_size', '1048576')
        shutil.copyfile(temporary_vbmeta, vbmeta)
        vbmeta_proof = check_vbmeta(vbmeta, public)
        shutil.copyfile(TOOLS / IMAGES['uboot'], stage / IMAGES['uboot'])
        shutil.copyfile(args.super_image, stage / IMAGES['super'])
        require(digest(stage / IMAGES['super']) == super_manifest['Output']['Sha256'].lower(), 'Super changed during copy')
        write_json(stage / 'super-build-manifest.json', super_manifest)
        (stage / 'rollback').mkdir()
        for name in ('boot', 'vbmeta', 'uboot'):
            path = stage / 'rollback' / (name + '-stock799.img')
            shutil.copyfile(args.backup / (name + '.img'), path)
            require(digest(path) == STOCK[name][1], 'Rollback copy differs')
        plan = []
        for name, filename in IMAGES.items():
            start, sectors = EXTENTS[name]
            info = file_info(stage / filename)
            require(info['bytes'] == sectors * 512, f'Wrong output size: {name}')
            plan.append({'partition': name, 'file': filename, 'start_lba_hex': f'0x{start:08X}',
                         'sector_count_hex': f'0x{sectors:08X}', **info})
        report.update({'schema_version': 2, 'images': plan, 'boot_preserved_components': preserved,
                       'boot_change': 'fstab only', 'vbmeta': vbmeta_proof,
                       'userdata_encrypted': False, 'fstab_sha256': hashlib.sha256(fstab).hexdigest()})
        report['stage'] = 'bundle_verified'
        (stage / 'FLASHING.md').write_text(flashing_text(report, plan), encoding='utf-8')
        write_json(stage / 'manifest.json', report)
        stage.rename(output)
    print(f'OFFLINE_COMPATIBLE_RUNTIME_UNTESTED: {output}')


def inspect_bundle(bundle, backup, report):
    manifest = load_json(bundle / 'manifest.json')
    require(manifest['schema_version'] in (1, 2) and manifest['profile'] == 'PLF02WH-799', 'Unknown bundle schema/profile')
    require(len(manifest['images']) == 4, 'Expected four images')
    require({row['partition'] for row in manifest['images']} == set(IMAGES), 'Unexpected image list')
    for row in manifest['images']:
        name = row['partition']
        start, count = EXTENTS[name]
        require(row['file'] == IMAGES[name] and row['start_lba_hex'] == f'0x{start:08X}' and
                row['sector_count_hex'] == f'0x{count:08X}', 'Unexpected image name/address')
        info = file_info(bundle / IMAGES[name])
        require(info['bytes'] == row['bytes'] == count * 512 and info['sha256'] == row['sha256'],
                f'Bundle image changed: {name}')
    require(digest(bundle / IMAGES['uboot']) == digest(TOOLS / IMAGES['uboot']), 'U-Boot differs')
    fstab = fstab_bytes()
    require(manifest['fstab_sha256'] == hashlib.sha256(fstab).hexdigest(), 'Fstab profile differs')
    if manifest['schema_version'] == 2:
        for name in ('vendor', 'odm'):
            require(manifest['stock_super']['retained'][name]['data_sha256'] ==
                    report['stock_super']['retained'][name]['data_sha256'], 'Bundle retained component differs: ' + name)
        source_sha = manifest['source_files']['super']['sha256']
        odm_sha = manifest['stock_super']['layout']['partitions']['odm']['sha256']
    else:
        source_sha = STOCK['super'][1]
        odm_sha = '8aacb996439f1f5dbc7f014fafb942f8d4908f228d8eeceb5aaf698e661a15b0'
    with work_directory() as temp:
        work = Path(temp)
        check_boot(backup / 'boot.img', bundle / IMAGES['boot'], work / 'boot-check', fstab)
        check_vbmeta(bundle / IMAGES['vbmeta'], bundle / 'vbmeta-public.pem')
        super_work = work / 'super-check'
        super_work.mkdir()
        check_super(bundle / IMAGES['super'], bundle / 'super-build-manifest.json', super_work, fstab, source_sha, odm_sha)
    for name in ('boot', 'vbmeta', 'uboot'):
        require(digest(bundle / 'rollback' / (name + '-stock799.img')) == STOCK[name][1], 'Rollback file differs')
    report['bundle_verified'] = True
    report['images'] = manifest['images']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    inspect = sub.add_parser('inspect', help='Validate target backups and optionally a prepared bundle')
    build = sub.add_parser('prepare', help='Create four images without writing to a device')
    for command in (inspect, build):
        command.add_argument('--backup', type=Path, required=True)
        command.add_argument('--report', type=Path)
    inspect.add_argument('--bundle', type=Path)
    build.add_argument('--super', dest='super_image', type=Path, required=True)
    build.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report_path = (args.report or ROOT / 'output' / ('compatibility-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')).resolve()
    if report_path.exists():
        parser.exit(1, f'ERROR: Report already exists: {report_path}\n')
    report = {'status': 'CHECKING', 'stage': 'tools', 'device_writes_performed': False,
              'checked_at_utc': datetime.now(timezone.utc).isoformat()}
    failure = None
    try:
        args.backup = args.backup.resolve()
        os.environ['PATH'] = str(ROOT / '.tools/cygwin/bin') + os.pathsep + os.environ['PATH']
        verifier = load_verifier()
        print('[799] Checking the target stock backups and initial loader...', flush=True)
        inspect_backup(args.backup, verifier, report)
        if args.command == 'prepare':
            args.super_image = args.super_image.resolve()
            prepare(args, report)
        else:
            if args.bundle:
                report['stage'] = 'bundle_inspection'
                inspect_bundle(args.bundle.resolve(), args.backup, report)
                report['stage'] = 'bundle_verified'
            print(json.dumps({'status': report['status'], 'profile': report['profile'],
                              'super_hash_matches_reference': report['stock_super']['whole_image_matches_reference'],
                              'vendor_and_odm_verified': True,
                              'bundle_verified': report.get('bundle_verified', False)}, indent=2))
    except Exception as exc:
        failure = f'{type(exc).__name__}: {exc}'
        report.update({'status': 'REJECTED_DO_NOT_FLASH', 'error': failure})
    try:
        write_json(report_path, report)
    except OSError as exc:
        parser.exit(1, f'ERROR: Could not save report: {exc}\nOriginal error: {failure}\n')
    print(f'Compatibility report: {report_path}', flush=True)
    if failure:
        parser.exit(1, f'ERROR: {failure}\n')


if __name__ == '__main__':
    main()
