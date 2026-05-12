"""
Quick script to seed the generated poster images as promotions
Run: python seed_posters.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from utils.aws_helpers import upload_photo, add_promotion, get_all_promotions

POSTERS = [
    ('static/poster_summer_festival.png', 'Summer Music Festival 2026'),
    ('static/poster_neon_rave.png', 'Neon Rave Night 2026'),
    ('static/poster_acoustic_serenade.png', 'Acoustic Serenade — An Evening of Music'),
]

class FakeFile:
    """Wraps a file path to mimic a Werkzeug FileStorage object."""
    def __init__(self, path):
        self.path = path
        self.filename = os.path.basename(path)
        self._f = open(path, 'rb')

    def seek(self, pos):
        self._f.seek(pos)

    def save(self, dest):
        import shutil
        shutil.copy2(self.path, dest)

    def read(self, *args):
        return self._f.read(*args)

    def close(self):
        self._f.close()

existing = get_all_promotions()
existing_titles = {p['title'] for p in existing}

for poster_path, title in POSTERS:
    if title in existing_titles:
        print(f"  SKIP (already exists): {title}")
        continue
    if not os.path.exists(poster_path):
        print(f"  MISSING FILE: {poster_path}")
        continue
    ff = FakeFile(poster_path)
    key = f"promo_seed_{ff.filename}"
    url = upload_photo(ff, key)
    ff.close()
    add_promotion(title, url)
    print(f"  ADDED: {title} -> {url}")

print("\nDone! Seeded posters as banner promotions.")
