import os
import secrets
import subprocess
import sys
from pathlib import Path

if not os.environ.get("JWT_SECRET"):
    secret_file = Path("/app/data/jwt_secret")
    if not secret_file.exists():
        secret_file.write_text(secrets.token_hex(32))
    os.environ["JWT_SECRET"] = secret_file.read_text().strip()

command = sys.argv[1:]

if command[0] == "uvicorn":
    subprocess.run(["alembic", "upgrade", "head"], check=True)

    port = os.environ.get("PORT", "8000")

    for i, arg in enumerate(command):
        if arg == "--port" and i + 1 < len(command):
            command[i + 1] = port

os.execvp(command[0], command)
