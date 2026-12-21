"""OWNER ONLY. Makes license keys. Needs private.key next to this file. Never share private.key."""
import sys, os, json, time, base64
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def b64e(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")
def b64d(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

here = os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))
try:
    key = Ed25519PrivateKey.from_private_bytes(b64d(open(os.path.join(here, "private.key")).read().strip()))
except Exception:
    input("private.key not found next to keygen. Press Enter to exit."); sys.exit(1)

while True:
    hwid = input("\nCustomer HWID (blank to quit): ").strip().upper()
    if not hwid: break
    days = input("Days valid (0 = lifetime): ").strip() or "0"
    exp = int(time.time() + int(days) * 86400) if int(days) > 0 else 0
    payload = b64e(json.dumps({"hwid": hwid, "exp": exp}, separators=(",", ":")).encode())
    lic = payload + "." + b64e(key.sign(payload.encode()))
    print("\nLICENSE KEY:\n" + lic)
    try:
        open(os.path.join(here, "issued.txt"), "a").write("%s  %s  days=%s\n" % (time.strftime("%Y-%m-%d"), hwid, days))
    except Exception: pass
