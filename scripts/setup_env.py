"""Create an ignored local environment with a random secret; never overwrite."""
from pathlib import Path
from secrets import token_urlsafe
root = Path(__file__).resolve().parents[1]
target = root / ".env"
if target.exists():
    print(".env already exists; left unchanged.")
else:
    data = (root / ".env.example").read_text()
    data = data.replace("JWT_SECRET=\n", f"JWT_SECRET={token_urlsafe(48)}\n")
    try:
        with target.open("x", encoding="utf-8") as handle:
            handle.write(data)
        target.chmod(0o600)
        print("Created .env with a random secret. Set GEMINI_API_KEY locally when needed.")
    except FileExistsError:
        print(".env already exists; left unchanged.")
