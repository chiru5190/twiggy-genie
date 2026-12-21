from uuid import uuid4
from app.core.config import get_settings
from app.core.security import issue_probe_token

if __name__ == "__main__":
    print(issue_probe_token(get_settings(), uuid4()))
