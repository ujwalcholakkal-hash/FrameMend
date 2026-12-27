"""FrameMend: resume interrupted Blender PNG sequences."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import zlib


def intact(path):
    """Check PNG framing and CRCs without decoding or loading entire images."""
    with path.open('rb') as f:
        if f.read(8) != b'\x89PNG\r\n\x1a\n':
            return False
        first, pixels = True, False
        while True:
            header = f.read(8)
            if len(header) != 8:
                return False
            size, kind = int.from_bytes(header[:4], 'big'), header[4:]
            if first and (kind != b'IHDR' or size != 13):
                return False
            first = False
            crc = zlib.crc32(kind)
            left = size
            while left:
                block = f.read(min(left, 65536))
                if not block:
                    return False
                crc = zlib.crc32(block, crc)
                left -= len(block)
            if f.read(4) != crc.to_bytes(4, 'big'):
                return False
            if kind == b'IDAT' and size:
                pixels = True
            if kind == b'IEND':
                return pixels and size == 0 and not f.read(1)


def scan(folder, start, end):
    for n in range(start, end + 1):
        path = folder / f'{n:04d}.png'
        if not path.exists():
            yield n, 'missing'
        elif not intact(path):
            yield n, 'damaged'


def repair(blender, scene, folder, frames):
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder, prefix='.framemend-') as tmp:
        for n, reason in frames:
            name = f'{n:04d}.png'
            target = folder / name
            if target.is_symlink() or (target.exists() and intact(target)):
                raise RuntimeError(f'{name} changed or is a symlink. Scan again.')
            subprocess.run([blender, '--background', '--factory-startup',
                            '--disable-autoexec', str(scene), '-o',
                            str(Path(tmp) / '####'), '-F', 'PNG', '-x', '1',
                            '-f', str(n)], check=True)
            result = Path(tmp) / name
            if not result.is_file() or not intact(result):
                raise RuntimeError(f'No intact output for {name}')
            if target.exists():
                if reason != 'damaged' or target.is_symlink() or intact(target):
                    raise RuntimeError(f'{name} changed while rendering')
                with tempfile.NamedTemporaryFile(dir=folder, prefix=name+'.',
                                                 suffix='.bak', delete=False) as backup:
                    saved = backup.name
                os.replace(target, saved)
                print('Original saved:', saved)
            # Hard link installs a complete frame without overwriting a concurrent write.
            os.link(result, target)
            result.unlink()
            print('Recovered', name, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('start', type=int)
    parser.add_argument('end', type=int)
    parser.add_argument('--repair', type=Path, metavar='SCENE.blend')
    parser.add_argument('--blender', default='blender')
    args = parser.parse_args()
    if not 0 <= args.start <= args.end <= 1048574:
        parser.error('Expected 0 <= start <= end <= 1048574')
    folder = args.folder.resolve()
    if not folder.is_dir() or '#' in str(folder):
        parser.error('Choose an existing directory without # in its path')
    jobs = list(scan(folder, args.start, args.end))
    for n, reason in jobs:
        print(f'{n:04d}.png {reason}')
    print(f'{len(jobs)} of {args.end - args.start + 1} frames need attention', flush=True)
    if jobs and args.repair:
        scene = args.repair.resolve()
        if not scene.is_file() or scene.suffix.lower() != '.blend':
            parser.error('Choose an existing .blend file')
        repair(args.blender, scene, folder, jobs)
        jobs = list(scan(folder, args.start, args.end))
    return int(bool(jobs))


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'FrameMend stopped: {error}')
