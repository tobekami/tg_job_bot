import csv
import os
import tempfile
import time
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / 'data'
CACHE_TTL_SECONDS = 3600


class ContactManager:
    """Who we know about (contacts) and who we already messaged (messaged_users).

    Use ONE instance per process. Two instances each hold their own copy of the
    sets and overwrite each other's CSV files on save.
    """

    def __init__(self, data_dir=DEFAULT_DATA_DIR):
        self.data_dir = Path(data_dir)
        self.contacts_csv = self.data_dir / 'contacts.csv'
        self.messaged_users_csv = self.data_dir / 'messaged_users.csv'
        self.contact_cache = {}
        self.messaged_users = set()
        self.processing_users = set()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.load_from_disk()

    # ---- persistence -------------------------------------------------
    def load_from_disk(self):
        try:
            if self.contacts_csv.exists():
                with open(self.contacts_csv, 'r', encoding='utf-8') as f:
                    for row in csv.DictReader(f):
                        self.contact_cache[int(row['user_id'])] = {
                            'username': row['username'],
                            'full_name': row['full_name'],
                            'timestamp': float(row['timestamp']),
                        }
            if self.messaged_users_csv.exists():
                with open(self.messaged_users_csv, 'r', encoding='utf-8') as f:
                    self.messaged_users = {int(row[0]) for row in csv.reader(f) if row}
            print("✅ Loaded contact data")
        except Exception as e:
            print(f"⚠️ Error loading contact data: {e}")

    @staticmethod
    def _atomic_write(path: Path, write_rows):
        """Write to a temp file, then rename. A crash mid-write can't truncate the real file."""
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
                write_rows(f)
            os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    def save_to_disk(self):
        try:
            def contacts(f):
                writer = csv.DictWriter(f, fieldnames=['user_id', 'username', 'full_name', 'timestamp'])
                writer.writeheader()
                for uid, info in self.contact_cache.items():
                    writer.writerow({'user_id': uid, **info})

            def messaged(f):
                writer = csv.writer(f)
                for uid in sorted(self.messaged_users):
                    writer.writerow([uid])

            self._atomic_write(self.contacts_csv, contacts)
            self._atomic_write(self.messaged_users_csv, messaged)
        except Exception as e:
            print(f"⚠️ Error saving contact data: {e}")

    # ---- state -------------------------------------------------------
    def is_known(self, user_id) -> bool:
        return user_id in self.messaged_users or user_id in self.processing_users

    async def get_or_cache_user(self, client, user_id, sender=None):
        cached = self.contact_cache.get(user_id)
        if cached and time.time() - cached["timestamp"] < CACHE_TTL_SECONDS:
            return cached
        if sender is None:
            return None
        self.contact_cache[user_id] = {
            'username': getattr(sender, 'username', None) or '',
            'full_name': f"{getattr(sender, 'first_name', '') or ''} {getattr(sender, 'last_name', '') or ''}".strip(),
            'timestamp': time.time(),
        }
        self.save_to_disk()
        return self.contact_cache[user_id]

    def add_messaged_user(self, user_id):
        self.messaged_users.add(user_id)
        self.save_to_disk()
