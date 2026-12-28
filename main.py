"""Build a local dialogue viewer from Steam screenshots."""
import argparse
import base64
import io
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from PIL import Image

ROOT = Path(__file__).resolve().parent
DEFAULT_REGION = (320/1920, 830/1080, 1600/1920, 930/1080)


def crop(image, region):
    x, y, right, bottom = region
    if not (0 <= x < right <= 1 and 0 <= y < bottom <= 1):
        raise ValueError("Region must be left top right bottom in [0,1]")
    w, h = image.size
    return image.crop((round(x*w), round(y*h), round(right*w), round(bottom*h)))


def scan(args, manifest):
    if manifest.exists():
        raise FileExistsError("기존 교정본 보호를 위해 다른 작업 폴더를 사용하세요.")
    files = sorted(p for p in args.source.resolve().iterdir()
                   if p.is_file() and p.suffix.lower() in {'.jpg', '.jpeg', '.png'}
                   and p.name.startswith(args.date))
    if not files:
        raise ValueError("대상 사진이 없습니다.")
    project = dict(game=args.game, session=uuid4().hex, region=args.region, frames=[])
    with TemporaryDirectory(dir=manifest.parent) as temp:
        for i, path in enumerate(files):
            with Image.open(path) as im:
                band = crop(im, args.region).convert('L')
                band.thumbnail((4096, 4096))
                band.point(lambda v: 255 if v < args.threshold else 0).save(Path(temp)/f'{i}.png')
        subprocess.run(['powershell.exe', '-NoProfile', '-File', str(ROOT/'ocr.ps1'),
                        temp, args.lang], check=True)
        for i, path in enumerate(files):
            text = (Path(temp)/f'{i}.png.txt').read_text(encoding='utf-8-sig').strip()
            project['frames'].append(dict(path=str(path), text=text, scene='기본'))
    with manifest.open('x', encoding='utf8') as f:
        json.dump(project, f, ensure_ascii=False, indent=2)


def encode(image, fmt):
    buf = io.BytesIO()
    image.save(buf, fmt, quality=88)
    return base64.b64encode(buf.getvalue()).decode('ascii')


def build(manifest):
    config = json.loads(manifest.read_text(encoding='utf-8-sig'))
    dest = manifest.parent
    assets = dest/'photo-data'
    assets.mkdir(exist_ok=True)
    rows, photos, scenes, lines = [], [], [], []
    for i, frame in enumerate(config['frames']):
        path = Path(frame['path']).resolve()
        text = frame['text'].strip()
        scene = frame['scene'].strip() or '기본'
        if not scenes or scenes[-1] != scene:
            if scene in scenes:
                raise ValueError('떨어진 장면은 서로 다른 이름을 사용하세요. ' + scene)
            scenes.append(scene)
            lines.append(f'\n〔{scene}〕')
        kind = frame.get('kind', '대사') if text else '사진'
        if kind not in ('대사', '사진', '편지', '안내', '장 제목'):
            raise ValueError(kind)
        stamp = re.match(r'^\d{8}(\d\d)(\d\d)(\d\d)', path.name)
        time = ':'.join(stamp.groups()) if stamp else f'#{i+1}'
        asset = assets/f'{i}.js'
        if path.is_file():
            raw = path.read_bytes()
        else:
            stored = asset.read_text(encoding='ascii').split('base64,', 1)[1].split('"')[0]
            raw = base64.b64decode(stored, validate=True)
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('JPEG', 'PNG'):
                raise ValueError(path)
            mime = Image.MIME[im.format]
            thumb = im.convert('RGB')
            thumb.thumbnail((400, 225))
            photos.append(dict(url=path.as_uri() if path.is_file() else None, img=encode(thumb, 'JPEG'), name=path.name, time=time))
            data = base64.b64encode(raw).decode('ascii')
            (assets/f'{i}.js').write_text(
                f'document.currentScript.dataset.image="data:{mime};base64,{data}";', encoding='ascii')
            if text and rows and (rows[-1]['g'], rows[-1]['l'], rows[-1]['k']) == (scene, text, kind):
                rows[-1]['ids'].append(i)
                continue
            strip = encode(crop(im, frame.get('region', config['region'])), 'WEBP') if text else ''
        rows.append(dict(i=i, ids=[i], g=scene, k=kind, t=time, l=text, c=strip))
        if text:
            lines.append(text)
    payload = dict(game=config['game'], session=config['session'], rows=rows, photos=photos, sc=scenes)
    template = (ROOT/'viewer.html').read_text(encoding='utf8')
    safe = json.dumps(payload, ensure_ascii=False).replace('<', r'\u003c')
    (dest/'index.html').write_text(template.replace('DATA_HERE', safe), encoding='utf8')
    (dest/'dialogue.txt').write_text('\n'.join(lines).strip(), encoding='utf-8-sig')
    print(dest/'index.html', len(photos), len(rows), len(scenes))


def main():
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest='command', required=True)
    new = commands.add_parser('scan')
    new.add_argument('source', type=Path)
    new.add_argument('output', type=Path)
    new.add_argument('--game', required=True)
    new.add_argument('--date', default='', help='YYYYMMDD')
    new.add_argument('--region', type=float, nargs=4, default=DEFAULT_REGION)
    new.add_argument('--lang', default='ko')
    new.add_argument('--threshold', type=int, default=145)
    commands.add_parser('build').add_argument('output', type=Path)
    args = cli.parse_args()
    manifest = args.output.resolve()/'dialogue.json'
    if args.command == 'scan':
        manifest.parent.mkdir(parents=True, exist_ok=True)
        scan(args, manifest)
    build(manifest)


if __name__ == '__main__':
    main()
