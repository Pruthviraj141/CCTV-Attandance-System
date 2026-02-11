import os
import pickle
import threading
from typing import Dict, List

DB_PATH = os.path.join("data", "embeddings.pkl")
_lock = threading.Lock()


def load_db() -> Dict[str, List[object]]:
    if not os.path.exists(DB_PATH):
        return {}
    with _lock, open(DB_PATH, "rb") as f:
        return pickle.load(f)


def save_db(db: Dict[str, List[object]]) -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with _lock, open(DB_PATH, "wb") as f:
        pickle.dump(db, f)
