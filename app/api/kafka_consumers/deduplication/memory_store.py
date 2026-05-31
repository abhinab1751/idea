import time
from threading import Lock


DEFAULT_TTL_SECONDS = 3600
MAX_STORE_SIZE = 10000


class MemoryStore:
    def __init__(self, ttl_seconds: int = DEFAULT_TTL_SECONDS):
        self._ttl = ttl_seconds
        self._hash_store: dict[str, float] = {}
        self._fingerprint_store: dict[str, float] = {}
        self._lock = Lock()

    def has_event_hash(self, event_hash: str) -> bool:
        with self._lock:
            expiry = self._hash_store.get(event_hash)
            if expiry is None:
                return False
            if time.monotonic() > expiry:
                del self._hash_store[event_hash]
                return False
            return True

    def register_event_hash(self, event_hash: str) -> None:
        with self._lock:
            self._evict_if_full(self._hash_store)
            self._hash_store[event_hash] = time.monotonic() + self._ttl

    def has_content_fingerprint(self, fingerprint: str) -> bool:
        with self._lock:
            expiry = self._fingerprint_store.get(fingerprint)
            if expiry is None:
                return False
            if time.monotonic() > expiry:
                del self._fingerprint_store[fingerprint]
                return False
            return True

    def register_content_fingerprint(self, fingerprint: str) -> None:
        with self._lock:
            self._evict_if_full(self._fingerprint_store)
            self._fingerprint_store[fingerprint] = time.monotonic() + self._ttl

    def _evict_if_full(self, store: dict) -> None:
        if len(store) < MAX_STORE_SIZE:
            return
        now = time.monotonic()
        expired_keys = [k for k, expiry in store.items() if now > expiry]
        for k in expired_keys:
            del store[k]
        if len(store) >= MAX_STORE_SIZE:
            oldest_key = min(store, key=lambda k: store[k])
            del store[oldest_key]

    def get_hash_store_size(self) -> int:
        with self._lock:
            return len(self._hash_store)

    def get_fingerprint_store_size(self) -> int:
        with self._lock:
            return len(self._fingerprint_store)

    def flush(self) -> None:
        with self._lock:
            self._hash_store.clear()
            self._fingerprint_store.clear()


memory_store = MemoryStore()
