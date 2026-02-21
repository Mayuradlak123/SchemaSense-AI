import os
import json
import base64
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend

def get_aes_key():
    """Derive a 32-byte AES key from the ENCRYPTION_KEY."""
    key = os.getenv("ENCRYPTION_KEY", "")
    if not key:
        return b"0" * 32 # Fallback (should not happen in production)
    # If it's a Fernet key (base64), decode it. 
    try:
        raw_key = base64.urlsafe_b64decode(key)
        if len(raw_key) >= 32:
            return raw_key[:32]
        return raw_key.ljust(32, b"0")
    except:
        return key.encode().ljust(32, b"0")[:32]

def encrypt_data(data: dict) -> dict:
    """Encrypt a dictionary into a cipher/iv wrapper."""
    key = get_aes_key()
    iv = os.urandom(16)
    
    # Padding
    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(json.dumps(data).encode()) + padder.finalize()
    
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()
    
    return {
        "cipher": base64.b64encode(ciphertext).decode(),
        "iv": base64.b64encode(iv).decode()
    }

def decrypt_data(encrypted_wrapper: dict) -> dict:
    """Decrypt a cipher/iv wrapper back into a dictionary."""
    key = get_aes_key()
    ciphertext = base64.b64decode(encrypted_wrapper["cipher"])
    iv = base64.b64decode(encrypted_wrapper["iv"])
    
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded_data = decryptor.update(ciphertext) + decryptor.finalize()
    
    # Unpadding
    unpadder = padding.PKCS7(128).unpadder()
    data = unpadder.update(padded_data) + unpadder.finalize()
    
    return json.loads(data.decode())
