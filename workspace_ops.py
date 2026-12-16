"""Restricted flat text workspace. Not a general OS sandbox."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent / 'workspace'
MAX_BYTES = 16_000

class Workspace:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()

    def path(self, name):
        if not isinstance(name, str) or not name or len(name) > 120 or '/' in name or '\\' in name or name.startswith('.') or Path(name).suffix.lower() not in {'.txt', '.md'}:
            raise ValueError('Use a plain .txt or .md filename inside the workspace.')
        p = self.root / name
        if p.is_symlink() or p.resolve().parent != self.root:
            raise ValueError('Links and paths outside the workspace are forbidden.')
        return p

    def list(self):
        return sorted(p.name for p in self.root.iterdir() if p.is_file() and not p.is_symlink() and not p.name.startswith('.') and p.suffix.lower() in {'.txt', '.md'})[:100]

    def read(self, name):
        p = self.path(name)
        if not p.is_file():
            raise ValueError('File not found.')
        with p.open('rb') as f:
            data = f.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError('File exceeds the 16 KB limit.')
        return data.decode('utf-8')

    def write_summary(self, content):
        if not isinstance(content, str) or not content.strip() or len(content.encode('utf-8')) > MAX_BYTES:
            raise ValueError('Summary must contain 1–16000 UTF-8 bytes.')
        p = self.path('summary.md')
        # Exclusive creation: never overwrite existing work, including links.
        with p.open('x', encoding='utf-8') as f:
            f.write(content)
        return {'file': p.name, 'bytes': len(content.encode('utf-8')), 'status': 'created'}
