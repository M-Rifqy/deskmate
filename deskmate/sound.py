"""Suara kucing (opsional). Taruh file .wav di folder sounds/: meow*.wav, purr*.wav, pop*.wav."""
import random

from .paths import SOUNDS_DIR

try:
    import winsound
except ImportError:          # pragma: no cover - bukan Windows
    winsound = None


class Sound:
    def __init__(self, folder=SOUNDS_DIR):
        self.files = {}
        if folder.exists():
            for f in sorted(folder.glob("*.wav")):
                kind = f.stem.rstrip("0123456789_-").lower()
                self.files.setdefault(kind, []).append(f)

    @property
    def available(self):
        return bool(self.files)

    def play(self, kind):
        files = self.files.get(kind)
        if not files or winsound is None:
            return
        try:
            winsound.PlaySound(str(random.choice(files)),
                               winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError:
            pass
