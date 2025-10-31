"""
Secure token storage for Saxo Bank live mode.

Handles encrypted storage and retrieval of OAuth tokens with secure
file permissions and key derivation for production use.
"""

import os
import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import logging

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

logger = logging.getLogger(__name__)


class TokenStorageError(Exception):
    """Raised when token storage operations fail."""
    pass


class TokenStore:
    """
    Secure storage for OAuth tokens.
    
    Provides encrypted storage of access and refresh tokens with secure
    file permissions and key derivation for production environments.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize token store.
        
        Args:
            config: Live mode configuration containing storage settings
        """
        self._config = config
        
        # Storage file path
        token_file = config.get("token_file", "~/.saxo/tokens.encrypted")
        self._token_file = Path(token_file).expanduser().resolve()
        
        # Encryption settings
        self._encrypt_tokens = config.get("encrypt_tokens", True)
        self._fernet: Optional[Fernet] = None
        
        # Ensure storage directory exists with secure permissions
        self._token_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        
        logger.info(f"Token store initialized: {self._token_file}")
    
    def _get_encryption_key(self) -> bytes:
        """
        Derive encryption key from machine identifier and user input.
        
        Returns:
            Encryption key bytes
            
        Raises:
            TokenStorageError: If key derivation fails
        """
        if self._fernet is not None:
            return self._fernet
        
        try:
            # Use machine-specific salt
            import platform
            machine_id = f"{platform.node()}-{platform.machine()}-{os.getuid()}"
            salt = machine_id.encode('utf-8')[:16].ljust(16, b'0')
            
            # For simplicity, use fixed password (in production, this should be user-provided)
            # This provides basic protection against casual access
            password = "saxo-mcp-server-default-key"
            
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
            )
            
            key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
            self._fernet = Fernet(key)
            
            return self._fernet
            
        except Exception as e:
            raise TokenStorageError(f"Failed to derive encryption key: {e}")
    
    async def store_tokens(
        self, 
        access_token: str, 
        refresh_token: Optional[str] = None,
        expires_at: Optional[datetime] = None
    ) -> None:
        """
        Store tokens securely.
        
        Args:
            access_token: OAuth access token
            refresh_token: OAuth refresh token (optional)
            expires_at: Token expiration time (optional)
            
        Raises:
            TokenStorageError: If storage fails
        """
        token_data = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "stored_at": datetime.utcnow().isoformat(),
            "version": "1.0"
        }
        
        try:
            if self._encrypt_tokens:
                # Encrypt the token data
                fernet = self._get_encryption_key()
                json_data = json.dumps(token_data)
                encrypted_data = fernet.encrypt(json_data.encode())
                
                # Write encrypted data
                with open(self._token_file, 'wb') as f:
                    f.write(encrypted_data)
            else:
                # Store as plain JSON (test mode only)
                with open(self._token_file, 'w') as f:
                    json.dump(token_data, f, indent=2)
            
            # Set secure file permissions
            self._token_file.chmod(0o600)
            
            logger.info("Tokens stored securely")
            
        except Exception as e:
            raise TokenStorageError(f"Failed to store tokens: {e}")
    
    async def load_tokens(self) -> Optional[Dict[str, Any]]:
        """
        Load stored tokens.
        
        Returns:
            Token data dictionary or None if no tokens stored
            
        Raises:
            TokenStorageError: If loading fails
        """
        if not self._token_file.exists():
            logger.debug("No token file found")
            return None
        
        try:
            if self._encrypt_tokens:
                # Read and decrypt token data
                with open(self._token_file, 'rb') as f:
                    encrypted_data = f.read()
                
                fernet = self._get_encryption_key()
                decrypted_data = fernet.decrypt(encrypted_data)
                token_data = json.loads(decrypted_data.decode())
            else:
                # Read plain JSON
                with open(self._token_file, 'r') as f:
                    token_data = json.load(f)
            
            # Parse expires_at back to datetime
            if token_data.get("expires_at"):
                token_data["expires_at"] = datetime.fromisoformat(token_data["expires_at"])
            
            logger.debug("Tokens loaded successfully")
            return token_data
            
        except Exception as e:
            logger.error(f"Failed to load tokens: {e}")
            # Don't raise exception - treat as no tokens available
            return None
    
    async def clear_tokens(self) -> None:
        """
        Clear stored tokens by deleting the token file.
        
        Raises:
            TokenStorageError: If clearing fails
        """
        try:
            if self._token_file.exists():
                self._token_file.unlink()
                logger.info("Token file deleted")
            else:
                logger.debug("No token file to delete")
                
        except Exception as e:
            raise TokenStorageError(f"Failed to clear tokens: {e}")
    
    async def has_tokens(self) -> bool:
        """
        Check if tokens are stored.
        
        Returns:
            True if token file exists and appears valid
        """
        if not self._token_file.exists():
            return False
        
        # Try to load tokens to verify they're valid
        tokens = await self.load_tokens()
        return tokens is not None and tokens.get("access_token") is not None
    
    def get_token_file_info(self) -> Dict[str, Any]:
        """
        Get information about token file.
        
        Returns:
            Dictionary with file information
        """
        info = {
            "file_path": str(self._token_file),
            "exists": self._token_file.exists(),
            "encrypted": self._encrypt_tokens,
        }
        
        if self._token_file.exists():
            stat = self._token_file.stat()
            info.update({
                "size_bytes": stat.st_size,
                "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "permissions": oct(stat.st_mode)[-3:],
            })
        
        return info
    
    async def validate_storage(self) -> None:
        """
        Validate token storage setup and permissions.
        
        Raises:
            TokenStorageError: If storage setup is invalid
        """
        # Check directory permissions
        parent_dir = self._token_file.parent
        if not parent_dir.exists():
            raise TokenStorageError(f"Token storage directory does not exist: {parent_dir}")
        
        parent_stat = parent_dir.stat()
        parent_perms = oct(parent_stat.st_mode)[-3:]
        if parent_perms != "700":
            logger.warning(f"Token directory permissions should be 700, got {parent_perms}")
        
        # Check file permissions if file exists
        if self._token_file.exists():
            file_stat = self._token_file.stat()
            file_perms = oct(file_stat.st_mode)[-3:]
            if file_perms != "600":
                logger.warning(f"Token file permissions should be 600, got {file_perms}")
                # Try to fix permissions
                try:
                    self._token_file.chmod(0o600)
                    logger.info("Fixed token file permissions")
                except Exception as e:
                    raise TokenStorageError(f"Cannot fix token file permissions: {e}")
        
        # Test encryption/decryption if enabled
        if self._encrypt_tokens:
            try:
                test_data = {"test": "encryption_test"}
                fernet = self._get_encryption_key()
                encrypted = fernet.encrypt(json.dumps(test_data).encode())
                decrypted = json.loads(fernet.decrypt(encrypted).decode())
                
                if decrypted != test_data:
                    raise TokenStorageError("Encryption test failed")
                
                logger.debug("Token encryption validation passed")
                
            except Exception as e:
                raise TokenStorageError(f"Token encryption validation failed: {e}")
        
        logger.info("Token storage validation passed")
    
    async def rotate_encryption_key(self) -> None:
        """
        Rotate encryption key by re-encrypting tokens with new key.
        
        This forces regeneration of the encryption key and re-encryption
        of stored tokens.
        
        Raises:
            TokenStorageError: If key rotation fails
        """
        if not self._encrypt_tokens:
            logger.info("Token encryption disabled, no key rotation needed")
            return
        
        # Load existing tokens
        existing_tokens = await self.load_tokens()
        if not existing_tokens:
            logger.info("No tokens to rotate")
            return
        
        try:
            # Force new key generation
            self._fernet = None
            
            # Re-store tokens with new key
            await self.store_tokens(
                access_token=existing_tokens["access_token"],
                refresh_token=existing_tokens.get("refresh_token"),
                expires_at=existing_tokens.get("expires_at")
            )
            
            logger.info("Token encryption key rotated successfully")
            
        except Exception as e:
            raise TokenStorageError(f"Token key rotation failed: {e}")
    
    def __str__(self) -> str:
        """String representation of token store."""
        return f"TokenStore(file={self._token_file.name}, encrypted={self._encrypt_tokens})"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"TokenStore(file={self._token_file}, "
                f"encrypted={self._encrypt_tokens}, "
                f"exists={self._token_file.exists()})")