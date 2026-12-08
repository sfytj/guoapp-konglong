#!/usr/bin/env python3
"""打包并签名红果站源热更新包。

用法（在项目根目录）：
    python scripts/publish_source.py                 # 版本号自动 +1
    python scripts/publish_source.py --version 1.2.0
    python scripts/publish_source.py --notes "适配新接口"

产物：
    dist/v1/modules/hongguo/latest.json
    dist/v1/modules/hongguo/hongguo-<version>.zip

把 dist/v1 整个目录上传到 GitHub 仓库根目录（保持 v1/modules/hongguo 结构）。
私钥默认在 ~/.guoapp-source-signing.json，请离线备份，泄露后需要重新打包 App。
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import sys
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT / 'native' / 'core' / 'bundled' / 'hongguo'
DEFAULT_OUT = ROOT / 'dist'
DEFAULT_KEY = Path.home() / '.guoapp-source-signing.json'
MODULE_ID = 'hongguo'
API_VERSION = 1
REPO = 'https://github.com/sfytj/hongguo'
RAW = 'https://raw.githubusercontent.com/sfytj/hongguo/main'
MIRRORS = [
    f'https://gh-proxy.com/{RAW}',
    f'https://ghfast.top/{RAW}',
]


def bump(version: str) -> str:
    parts = version.strip().split('.')
    while len(parts) < 3:
        parts.append('0')
    try:
        parts = [int(part) for part in parts[:3]]
    except ValueError:
        raise SystemExit(f'版本号格式不正确：{version}')
    parts[2] += 1
    return '.'.join(str(part) for part in parts)


def load_key(path: Path) -> tuple[Ed25519PrivateKey, Ed25519PublicKey]:
    if not path.exists():
        raise SystemExit(f'找不到签名私钥：{path}')
    raw = json.loads(path.read_text(encoding='utf-8'))
    seed = base64.b64decode(raw['privateKey'])
    key = Ed25519PrivateKey.from_private_bytes(seed)
    return key, key.public_key()


def current_version(src: Path, out: Path) -> str:
    source = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))['version']
    latest = out / 'v1' / 'modules' / MODULE_ID / 'latest.json'
    remote = '0.0.0'
    if latest.exists():
        try:
            remote = json.loads(latest.read_text(encoding='utf-8'))['apis'][str(API_VERSION)]['version']
        except (KeyError, ValueError):
            remote = '0.0.0'

    def parts(value: str) -> tuple[int, ...]:
        return tuple(int(part) for part in value.split('.')[:3])

    return source if parts(source) >= parts(remote) else remote


def build_zip(src: Path, version: str) -> bytes:
    manifest = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('id') != MODULE_ID:
        raise SystemExit(f'清单 id 不是 {MODULE_ID}：{manifest.get("id")}')
    if manifest.get('api') != API_VERSION:
        raise SystemExit(f'清单 api 不是 {API_VERSION}：{manifest.get("api")}')
    manifest['version'] = version
    body = json.dumps(manifest, ensure_ascii=False, indent=2) + '\n'
    code = (src / 'main.js').read_bytes()

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in (('manifest.json', body.encode('utf-8')), ('main.js', code)):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def verify(package: bytes, release: dict, public_key: Ed25519PublicKey, version: str) -> None:
    if hashlib.sha256(package).hexdigest() != release['sha256']:
        raise SystemExit('自检失败：zip 的 sha256 不一致')
    signature = base64.b64decode(release['sig'])
    public_key.verify(signature, package)
    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        manifest = json.loads(archive.read('manifest.json').decode('utf-8'))
        if manifest.get('version') != version:
            raise SystemExit('自检失败：包内版本号不一致')
        if manifest.get('id') != MODULE_ID:
            raise SystemExit('自检失败：包内 id 不一致')
        archive.read('main.js')


def main() -> None:
    parser = argparse.ArgumentParser(description='打包并签名红果站源热更新包')
    parser.add_argument('--version', help='发布版本号，例如 1.1.0；默认在当前版本上 +1')
    parser.add_argument('--src', type=Path, default=DEFAULT_SRC, help='模块源码目录（含 manifest.json 与 main.js）')
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT, help='产物目录，默认 dist')
    parser.add_argument('--key', type=Path, default=DEFAULT_KEY, help='签名私钥 JSON')
    parser.add_argument('--notes', default='', help='发布说明，仅打印，不写入清单')
    args = parser.parse_args()

    version = args.version or bump(current_version(args.src, args.out))
    if not all(part.isdigit() for part in version.split('.')):
        raise SystemExit(f'版本号格式不正确：{version}')

    private_key, public_key = load_key(args.key)
    package = build_zip(args.src, version)
    digest = hashlib.sha256(package).hexdigest()
    release = {
        'version': version,
        'sha256': digest,
        'sig': base64.b64encode(private_key.sign(package)).decode('ascii'),
        'path': f'{MODULE_ID}-{version}.zip',
    }
    verify(package, release, public_key, version)

    target = args.out / 'v1' / 'modules' / MODULE_ID
    target.mkdir(parents=True, exist_ok=True)
    (target / release['path']).write_bytes(package)
    manifest = {
        'format': 1,
        'apis': {str(API_VERSION): release},
    }
    (target / 'latest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )

    if args.notes:
        print(f'发布说明：{args.notes}')
    print()
    print(f'已生成版本 {version}')
    print(f'  {target / "latest.json"}')
    print(f'  {target / release["path"]}')
    print()
    print('下一步：把 dist/v1 整个目录上传到仓库根目录，保持 v1/modules/hongguo 结构。')
    print(f'仓库：{REPO}')
    print('上传后公网地址应能直接打开：')
    print(f'  {RAW}/v1/modules/{MODULE_ID}/latest.json')
    for mirror in MIRRORS:
        print(f'  {mirror}/v1/modules/{MODULE_ID}/latest.json')
    print()
    print('注意：私钥文件不要上传、不要提交到仓库；App 内置的是对应公钥。')


if __name__ == '__main__':
    sys.exit(main())
