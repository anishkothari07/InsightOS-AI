import base64
import hashlib
from cryptography.fernet import Fernet
from app.config import settings

def get_fernet_key(secret: str) -> bytes:
    """
    Derives a consistent 32-byte Fernet key from settings.SECRET_KEY.
    """
    key_hash = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(key_hash)

# Initialize Fernet encryptor
fernet_key = get_fernet_key(settings.SECRET_KEY)
fernet = Fernet(fernet_key)

def encrypt_password(plain_text: str) -> str:
    """
    Encrypts a database credential password.
    """
    if not plain_text:
        return ""
    try:
        return fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")
    except Exception as e:
        raise ValueError(f"Password encryption failed: {str(e)}")

def decrypt_password(cipher_text: str) -> str:
    """
    Decrypts an encrypted database credential password.
    """
    if not cipher_text:
        return ""
    try:
        return fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
    except Exception:
        # Fallback to plain text if the saved record is not encrypted
        return cipher_text
