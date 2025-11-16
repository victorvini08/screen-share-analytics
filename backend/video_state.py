# Simple shared state for the latest shared-screen frame
from typing import Optional
from threading import RLock

_latest_frame_jpeg: Optional[bytes] = None
_lock = RLock()

def set_latest_frame_jpeg(frame_bytes: bytes) -> None:
    with _lock:
        global _latest_frame_jpeg
        _latest_frame_jpeg = frame_bytes

def get_latest_frame_jpeg() -> Optional[bytes]:
    with _lock:
        return _latest_frame_jpeg
