import base64
import json
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_SALT = b"form-enc-v1"


def _derive_key(secret: str) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=_SALT, iterations=100_000)
    return kdf.derive(secret.encode())


def get_form_key_b64(secret: str) -> str:
    return base64.b64encode(_derive_key(secret)).decode()


def decrypt_form_payload(ciphertext_b64: str, iv_b64: str, secret: str) -> dict:
    key = _derive_key(secret)
    aesgcm = AESGCM(key)
    ct = base64.b64decode(ciphertext_b64)
    iv = base64.b64decode(iv_b64)
    plaintext = aesgcm.decrypt(iv, ct, None)
    return json.loads(plaintext)
