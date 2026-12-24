"""Install Bilingual Paper for the current Codex user."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--demo', action='store_true', help='Start a fresh cat paper on localhost')
    args.add_argument('--agent', action='store_true', help='Enable Codex chat and one-click sync for this demo')
    options = args.parse_args()
    if sys.version_info < (3, 10) or os.name != 'posix':
        raise SystemExit('Use Python 3.10+ on Linux, macOS or WSL.')
    home = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex').expanduser()
    src = Path(__file__).resolve().parent / 'skills' / 'bilingual-paper'
    dst = home / 'skills' / 'bilingual-paper'
    files = ['SKILL.md', 'agents/openai.yaml', 'assets/index.html',
             'assets/icon.svg', 'assets/icon.png',
             'assets/example/main.tex', 'assets/example/pairs.json', 'scripts/paper.py', 'scripts/alignment.py',
             'scripts/codex_server.py']
    for name in files:
        if not (src / name).is_file():
            raise SystemExit(f'Missing package file: {name}')
    if dst.exists():
        for name in files:
            if not (dst / name).is_file() or (src / name).read_bytes() != (dst / name).read_bytes():
                raise SystemExit(f'Another version exists at {dst}. Move that folder aside before installing.')
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dst.parent) as td:
            stage = Path(td) / dst.name
            for name in files:
                (stage / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src / name, stage / name)
            stage.rename(dst)
    print('Installed · $bilingual-paper', flush=True)
    if options.demo:
        tools = ['pdflatex', 'xelatex', 'pdfinfo', 'pdftoppm', 'pdftotext', 'synctex']
        missing = [x for x in tools if not shutil.which(x)]
        if missing:
            raise SystemExit('Install TeX Live and Poppler. Missing commands: ' + ', '.join(missing))
        cache = Path.home() / '.cache' / 'bilingual-paper'
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        work = tempfile.mkdtemp(prefix='demo-', dir=cache)
        cmd = [sys.executable, str(dst / 'scripts' / 'paper.py')]
        print('Demo directory:', work, flush=True)
        subprocess.run(cmd + ['demo', '--work', work, '--limit', '1'], check=True)
        os.execv(sys.executable, cmd + ['serve', '--work', work] + (['--agent'] if options.agent else []))


if __name__ == '__main__':
    main()
