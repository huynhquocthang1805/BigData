"""Initialize or rotate the single local admin account from a trusted terminal."""
import getpass
import hashlib
import json
import secrets
import threading
import time
from collections import deque

from wq.tuning import ROOT, publish

CREDENTIAL = ROOT / "private" / "admin.json"
_attempts = deque()
_lock = threading.Lock()


def derive(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=3,
                          maxmem=64 * 1024 * 1024).hex()


def provision(password, path=CREDENTIAL):
    if not 14 <= len(password) <= 256:
        raise ValueError("Mật khẩu cần từ 14 đến 256 ký tự.")
    salt = secrets.token_hex(16)
    publish(path, json.dumps(dict(salt=salt, digest=derive(password, salt))))


def authenticate(user, password, path=CREDENTIAL):
    if not path.is_file() or len(password) > 256:
        return None
    with _lock:
        now = time.monotonic()
        while _attempts and now - _attempts[0] >= 60:
            _attempts.popleft()
        if len(_attempts) >= 8:
            return None
        _attempts.append(now)
    record = json.loads(path.read_bytes())
    if secrets.compare_digest(derive(password, record["salt"]), record["digest"]) and user == "admin":
        return (now + 900, record["salt"])
    return None


def valid(session, path=CREDENTIAL):
    return bool(session and time.monotonic() < session[0] and path.is_file()
                and session[1] == json.loads(path.read_bytes())["salt"])


if __name__ == "__main__":
    first = getpass.getpass("Mật khẩu mới cho admin (14–256 ký tự): ")
    if first != getpass.getpass("Nhập lại mật khẩu: "):
        raise SystemExit("Mật khẩu không khớp.")
    provision(first)
    (CREDENTIAL.parent / "initial.dpapi").unlink(missing_ok=True)
    print("Đã đặt mật khẩu cho admin. Các phiên đăng nhập cũ đã hết hiệu lực.")
