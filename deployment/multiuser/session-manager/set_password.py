"""Ask for the shared sign-in password and store only its scrypt hash in secrets/password_hash."""

import getpass
import os
from pathlib import Path

from werkzeug.security import generate_password_hash

SECRET_FILE = Path(__file__).resolve().parent.parent / "secrets" / "password_hash"
MINIMUM_LENGTH = 12

password = getpass.getpass("Shared password: ")
if len(password) < MINIMUM_LENGTH:
    raise SystemExit(f"Use at least {MINIMUM_LENGTH} characters.")
if getpass.getpass("Repeat it: ") != password:
    raise SystemExit("The passwords differ.")

SECRET_FILE.parent.mkdir(exist_ok=True)
SECRET_FILE.write_text(generate_password_hash(password) + "\n", encoding="ascii")
# Readable by the session manager's own user inside its container; it holds a hash, not the password.
os.chmod(SECRET_FILE, 0o644)
print(f"Wrote {SECRET_FILE}")
