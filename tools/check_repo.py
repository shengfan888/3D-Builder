"""Check tracked sources, navigation, sample hashes and optional iPhone ZIP. No writes."""
import argparse
import ast
import base64
import csv
import hashlib
import json
from pathlib import Path
import plistlib
import posixpath
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
APP = 'iPhone试拍18/FrameKit/'
LINK = re.compile(r'!?\[[^\]\n]*\]\(([^)\n]+)\)')
# Only check standalone pages, not incomplete source templates.
PAGES = {
    '实验结果.html', '固体外显研究/固体外显特征手册.html', '开源验证03/开源策略手册.html',
    '流程设计04/工作流程设计.html', 'production06/示例/viewer.html',
    'figure07/交付/打开三维预览.html', 'figure08/交付/打开三维预览.html',
    '拍摄与转译09/随身手册.html', '拍摄与转译09/补拍机位.html',
    '采样规划14/打开采样设计.html', '通用取景15/打开取景练习.html',
    '通用取景15/看重建对照.html', '照片归档16/取景与照片归档.html',
    '随拍归档17/取景与随拍归档.html', APP + '先打开我.html'
}
UNSAFE_PATH = re.compile(
    r'(?:^|/)(?:node_modules|__pycache__|private-input|06-原始资料|xcuserdata|DerivedData|\.env)(?:/|$)'
    r'|\.(?:p8|p12|mobileprovision|pem|ipa|heic|dng|zip)$', re.I)
SENSITIVE = re.compile(
    rb'(?i)[a-z]:[\\/]+Users[\\/]+(?!username\b)[^\\/\s]+[\\/]|[\\/]WXWork[\\/]\d+'
    rb'|github_pat_[A-Za-z0-9_]{30,}|\bgh[pousr]_[A-Za-z0-9]{34,}'
    rb'|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|x-amz-signature=[a-f0-9]{32,}')
EXT = {'.md', '.json', '.jsonl', '.html', '.mjs', '.py', '.js', '.csv', '.swift',
       '.txt', '.plist', '.xcscheme', '.pbxproj', '.log', '.sh', '.yaml', '.ps1', '.css'}


def normalized(name):
    return unicodedata.normalize('NFC', name)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ios-zip', type=Path, help='FrameKit18-iPhone.zip')
    args = parser.parse_args()
    raw = subprocess.check_output(['git', '-C', str(ROOT), 'ls-files', '-z'])
    names = [normalized(n.decode('utf-8')) for n in raw.split(b'\0') if n]
    require(len(names) == len(set(n.casefold() for n in names)), '文件名在大小写不敏感系统上有冲突')
    targets = set(names)
    for n in names:
        targets.update(p.as_posix() for p in Path(n).parents)
    require(PAGES <= targets, f'缺少页面 {PAGES - targets}')
    counts = dict(files=len(names), markdown=0, links=0, pages=len(PAGES), python=0, json=0)
    errors = []

    def check_link(source, url):
        if url.startswith(('#', 'https://', 'http://', 'mailto:', 'data:', 'blob:')):
            return
        local = unquote(urlsplit(url).path)
        key = posixpath.normpath(posixpath.join(posixpath.dirname(source), local))
        require(normalized(key) in targets, '文件链接无目标 '+url[:160])
        counts['links'] += 1

    for n in names:
        try:
            path = ROOT / n
            require(not UNSAFE_PATH.search(n), '不应跟踪的文件类型')
            require(path.is_file() and not path.is_symlink(), '缺少文件或存在符号链接')
            require(path.stat().st_size < 100 * 1024**2, '文件过大，请用 Release')
            ext = path.suffix.lower()
            if ext not in EXT:
                if ext in ('.jpg', '.png', '.webp'):
                    require(not SENSITIVE.search(path.read_bytes()[:65536]), '请复核图像元数据')
                continue
            blob = path.read_bytes()
            if n != 'tools/check_repo.py':
                require(not SENSITIVE.search(blob), '请复核本机路径或凭据特征')
            s = blob.decode('utf-8-sig')
            if ext == '.md':
                counts['markdown'] += 1
                for link in LINK.findall(s):
                    check_link(n, link)
            elif ext == '.py':
                ast.parse(s, filename=n)
                counts['python'] += 1
            elif ext == '.json':
                json.loads(s)
                counts['json'] += 1
            elif ext == '.jsonl':
                for line in s.splitlines():
                    if line.strip():
                        json.loads(line)
            elif ext == '.plist':
                plistlib.loads(blob)
            elif ext == '.xcscheme':
                ET.fromstring(blob)
            elif n in PAGES:
                for url in re.findall(r'(?:src|href)="([^"\n]{1,240})"', s):
                    if "'" not in url and not url.startswith(('@@', '{')):
                        check_link(n, url)
                for image in re.finditer(rb'data:image/[\w+.-]+;base64,([a-zA-Z0-9+/=]+)', blob):
                    header = base64.b64decode(image[1][:8192])
                    require(not SENSITIVE.search(header), '请复核内嵌图片元数据')
        except Exception as exc:
            errors.append(f'{n}  {exc}')

    for n, size in [('开源验证03/特征反查.csv', 169), ('开源验证03/策略索引.csv', 92),
                    ('采样规划14/02-产品/移动提示逐条对照.csv', 111)]:
        with (ROOT / n).open(encoding='utf-8-sig', newline='') as fp:
            if len(list(csv.DictReader(fp))) != size:
                errors.append(n + '  历史索引行数异常')

    shots = ROOT / '通用取景15/画面'
    for name, pair in json.loads((shots/'公开版摘要.json').read_text('utf-8')).items():
        file = shots / name
        receipt = json.loads((file.parent/'seal.json').read_text('utf-8'))
        if pair['original'] != receipt['outputs'][file.name] or digest(file) != pair['public']:
            errors.append(name + '  渲染图与公开版记录不匹配')

    if args.ios_zip:
        reference = ROOT / 'iPhone试拍18/检查/工程与交付检查.json'
        check = json.loads(reference.read_text('utf-8'))
        require(digest(args.ios_zip) == check['zip'], 'iPhone ZIP 摘要不匹配')
        with zipfile.ZipFile(args.ios_zip) as z:
            items = [i for i in z.infolist() if not i.is_dir()]
            expected = {'FrameKit/'+n[len(APP):]: ROOT/n for n in names if n.startswith(APP)}
            require(len(items) == len(expected) == check['files'], 'iPhone ZIP 文件数不匹配')
            require({i.filename for i in items} == set(expected), 'iPhone ZIP 文件名不匹配')
            for item in items:
                require(z.read(item) == expected[item.filename].read_bytes(), item.filename)
            counts['iosZipFiles'] = len(items)
    print(json.dumps(counts, ensure_ascii=False))
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
