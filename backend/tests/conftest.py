import os
import tempfile

from cryptography.fernet import Fernet

# Set before the app is imported so tests never touch the real .env values.
os.environ.update(
    ATLASSIAN_CLIENT_ID="test-client",
    ATLASSIAN_CLIENT_SECRET="test-secret",
    TOKEN_ENCRYPTION_KEY=Fernet.generate_key().decode(),
    APP_URL="http://localhost:3000",
    DATABASE_URL=f"sqlite:///{tempfile.mkdtemp()}/test.db",
    LLM_MODEL="",
    ALLOWED_CLOUD_IDS="",
)
