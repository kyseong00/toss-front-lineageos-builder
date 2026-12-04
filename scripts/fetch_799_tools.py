"""Fetch the exact offline tools used for the PLF02WH/799 profile."""
import argparse
import base64
import hashlib
from pathlib import Path
import re
import urllib.request

MKBOOT = 'https://android.googlesource.com/platform/system/tools/mkbootimg/+/d2bb0af5ba6d3198a3e99529c97eda1be0b5a093/'
AVB = 'https://android.googlesource.com/platform/external/avb/+/761178607206f4cb2af79ed9eec52d8cbd814adb/'
GIST = 'https://gist.githubusercontent.com/luftaquila/f15c2db7a4a81bde3f6d7ba9b983d71c/raw/'
FILES = {
    'mkbootimg.py': (MKBOOT + 'mkbootimg.py?format=TEXT', '37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948c', 'base64'),
    'unpack_bootimg.py': (MKBOOT + 'unpack_bootimg.py?format=TEXT', 'a9d260978a63bd06a24b6347e7dee8a28ff96639793caea15dff6aa491316308', 'base64'),
    'gki/generate_gki_certificate.py': (MKBOOT + 'gki/generate_gki_certificate.py?format=TEXT', '1bb1feec68a13da18d581aa2c631798f86f6bc10b55d587b2dd31446a0f8a203', 'base64'),
    'avbtool.py': (AVB + 'avbtool.py?format=TEXT', 'e5a664a38db623da00f080219bc0ee60a640a9dc4a872803616fae4938ac749b', 'base64'),
    'plf_image.py': (GIST + 'c1340a0646bdda5f14b2aeaa3f4f94a7cdfd4b5f/PLF00WH-PLF02WH-Android15-Debian.md', '9e1ff352fadd5105c0f8876e517ff9fd12188adab406ed4884d0cdd1b6535dac', 'embedded'),
    'uboot-signed-673.img': (GIST + '2c108d5e389ac922c474a178f95e1f9ea367062e/uboot-673-signed.img', '73002a889406dcb9876d1b978dbd76fcb9fd7cdf32a3b6810a06f4b9b1280555', 'raw'),
}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_tools(root):
    for name, (_, expected, _) in FILES.items():
        path = root / name
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f'Missing or changed pinned tool: {path}. Run Setup-799.ps1.')


def fetch(root):
    for name, (url, expected, encoding) in FILES.items():
        path = root / name
        if path.exists():
            if digest(path) != expected:
                raise ValueError(f'Existing file has unexpected hash; inspect it before replacing: {path}')
            print(f'[tools] verified {name}', flush=True)
            continue
        print(f'[tools] downloading {name}', flush=True)
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(8 * 1024 * 1024 + 1)
        if len(data) > 8 * 1024 * 1024:
            raise ValueError(f'Oversized download: {name}')
        if encoding == 'base64':
            data = base64.b64decode(data)
        elif encoding == 'embedded':
            pattern = rb'<!-- plf-file:debian/plf_image.py sha256:' + expected.encode() + rb' -->\r?\n```python\r?\n(.*?)\r?\n```'
            match = re.search(pattern, data, re.DOTALL)
            if not match:
                raise ValueError('Pinned verifier block not found in upstream guide')
            data = match[1].replace(b'\r\n', b'\n') + b'\n'
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f'Download hash mismatch: {name}')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(data)
    verify_tools(root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tools', type=Path, required=True)
    args = parser.parse_args()
    try:
        fetch(args.tools.resolve())
    except (ValueError, OSError) as exc:
        parser.exit(1, f'ERROR: {exc}\n')
