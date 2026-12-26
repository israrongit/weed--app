r"""Set (or change) the web app's password (lesson 22).

From the weed-app folder:
    .venv\Scripts\python.exe web\set_password.py

It saves only a HASH of the password in web/password_hash.txt, never the password itself.
"""

from getpass import getpass          # like input(), but doesn't show what you type
from pathlib import Path

from werkzeug.security import generate_password_hash

PASSWORD_FILE = Path(__file__).parent / "password_hash.txt"
MIN_LENGTH = 8

password = getpass(f"New password (at least {MIN_LENGTH} characters, nothing is shown while typing): ")
again = getpass("Type it again: ")

if password != again:
    print("The two passwords are different. Nothing was changed.")
elif len(password) < MIN_LENGTH:
    print(f"Too short: use at least {MIN_LENGTH} characters. Nothing was changed.")
else:
    # generate_password_hash adds random "salt", so two people with the same password still
    # get different hashes, and it's deliberately slow, so guessing millions of passwords is hard.
    PASSWORD_FILE.write_text(generate_password_hash(password))
    print(f"Password saved (as a hash) in {PASSWORD_FILE}. It works right away, no restart needed.")
