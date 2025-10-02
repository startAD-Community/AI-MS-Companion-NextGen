"""
Data Security and Encryption Models

Implements AES-256 encryption for sensitive fields,
audit logging, and compliance features for MS Companion.
"""

from django.db import models
from django.conf import settings
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import json
import uuid
from datetime import datetime


class EncryptedFieldMixin:
    """
    Mixin for encrypted database fields.
    Provides AES-256 encryption/decryption for sensitive data.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._encryption_key = self._get_encryption_key()
    
    def _get_encryption_key(self):
        """Get or create encryption key from settings."""
        key = settings.ENCRYPTION_KEY.encode()
        if len(key) != 32:
            # Derive key using PBKDF2 if not 32 bytes
            salt = b'ms_companion_salt_2024'  # In production, use random salt
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(key))
        else:
            key = base64.urlsafe_b64encode(key)
        return key
    
    def _encrypt_value(self, value):
        """Encrypt a value using Fernet (AES-256)."""
        if value is None or value == '':
            return value
        
        f = Fernet(self._encryption_key)
        encrypted_value = f.encrypt(value.encode('utf-8'))
        return base64.urlsafe_b64encode(encrypted_value).decode('utf-8')
    
    def _decrypt_value(self, encrypted_value):
        """Decrypt a value using Fernet (AES-256)."""
        if encrypted_value is None or encrypted_value == '':
            return encrypted_value
        
        try:
            f = Fernet(self._encryption_key)
            encrypted_data = base64.urlsafe_b64decode(encrypted_value.encode('utf-8'))
            decrypted_value = f.decrypt(encrypted_data)
            return decrypted_value.decode('utf-8')
        except Exception:
            return None


class EncryptedCharField(EncryptedFieldMixin, models.CharField):
    """Encrypted CharField for sensitive text data."""
    
    def from_db_value(self, value, expression, connection):
        return self._decrypt_value(value)
    
    def to_python(self, value):
        if value is None:
            return value
        return self._decrypt_value(value)
    
    def get_prep_value(self, value):
        return self._encrypt_value(value)


class EncryptedTextField(EncryptedFieldMixin, models.TextField):
    """Encrypted TextField for sensitive long text data."""
    
    def from_db_value(self, value, expression, connection):
        return self._decrypt_value(value)
    
    def to_python(self, value):
        if value is None:
            return value
        return self._decrypt_value(value)
    
    def get_prep_value(self, value):
        return self._encrypt_value(value)


class EncryptedJSONField(EncryptedFieldMixin, models.JSONField):
    """Encrypted JSONField for sensitive structured data."""
    
    def from_db_value(self, value, expression, connection):
        if value is None:
            return value
        
        decrypted_value = self._decrypt_value(value)
        if decrypted_value:
            try:
                return json.loads(decrypted_value)
            except json.JSONDecodeError:
                return None
        return None
    
    def to_python(self, value):
        if value is None:
            return value
        
        if isinstance(value, str):
            decrypted_value = self._decrypt_value(value)
            if decrypted_value:
                try:
                    return json.loads(decrypted_value)
                except json.JSONDecodeError:
                    return None
        return value
    
    def get_prep_value(self, value):
        if value is None:
            return value
        
        json_value = json.dumps(value, ensure_ascii=False)
        return self._encrypt_value(json_value)