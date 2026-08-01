"""
Encryption stub for the QR Transfer protocol.

The encryption pipeline slot is fully wired into the architecture so that
adding real encryption later requires only implementing this module — no
other files need modification.

Current state:
    Only ``EncryptionMethod.NONE`` is functional.
    ``EncryptionMethod.AES256`` raises ``NotImplementedError`` with a clear
    message indicating it is planned for a future release.

Future implementation note:
    When AES-256-GCM is implemented, ``encrypt`` should prepend a random
    12-byte IV to the ciphertext so ``decrypt`` can extract it.  The
    encryption key should be derived using PBKDF2-HMAC-SHA256 from a
    user-provided passphrase.
"""

from enum import Enum


class EncryptionMethod(Enum):
    """Supported encryption algorithms."""
    NONE   = "none"    # No encryption — passthrough
    AES256 = "aes256"  # AES-256-GCM (planned — not yet implemented)


class EncryptionError(Exception):
    """Raised when encryption or decryption fails."""


class Encryptor:
    """
    Encrypt and decrypt byte payloads.

    Only ``NONE`` is currently functional.  The class is intentionally
    designed to be a drop-in replacement once AES-256 is implemented.

    Usage::

        enc = Encryptor()
        ciphertext = enc.encrypt(data, EncryptionMethod.NONE, key=b"")
        plaintext  = enc.decrypt(ciphertext, EncryptionMethod.NONE, key=b"")
    """

    # ------------------------------------------------------------------
    def encrypt(
        self,
        data: bytes,
        method: EncryptionMethod,
        key: bytes = b"",
    ) -> bytes:
        """
        Encrypt *data* with *method* using *key*.

        Args:
            data:   Plaintext bytes to encrypt.
            method: Encryption algorithm.
            key:    Encryption key bytes (ignored for ``NONE``).

        Returns:
            Ciphertext bytes.  For ``NONE``, returns *data* unchanged.

        Raises:
            NotImplementedError: For ``AES256`` (planned, not yet available).
            EncryptionError:     For unknown methods.
        """
        if method == EncryptionMethod.NONE:
            return data
        if method == EncryptionMethod.AES256:
            raise NotImplementedError(
                "AES-256-GCM encryption is planned for a future release. "
                "Use EncryptionMethod.NONE for now."
            )
        raise EncryptionError(f"Unknown encryption method: {method}")

    # ------------------------------------------------------------------
    def decrypt(
        self,
        data: bytes,
        method: EncryptionMethod,
        key: bytes = b"",
    ) -> bytes:
        """
        Decrypt *data* with *method* using *key*.

        Args:
            data:   Ciphertext bytes to decrypt.
            method: Encryption algorithm (must match the one used to encrypt).
            key:    Decryption key bytes (ignored for ``NONE``).

        Returns:
            Plaintext bytes.  For ``NONE``, returns *data* unchanged.

        Raises:
            NotImplementedError: For ``AES256`` (planned, not yet available).
            EncryptionError:     For unknown methods.
        """
        if method == EncryptionMethod.NONE:
            return data
        if method == EncryptionMethod.AES256:
            raise NotImplementedError(
                "AES-256-GCM decryption is planned for a future release. "
                "Use EncryptionMethod.NONE for now."
            )
        raise EncryptionError(f"Unknown encryption method: {method}")

    # ------------------------------------------------------------------
    def is_available(self, method: EncryptionMethod) -> bool:
        """
        Check whether *method* is currently implemented.

        Args:
            method: Encryption algorithm to check.

        Returns:
            ``True`` if the method is functional, ``False`` otherwise.
        """
        return method == EncryptionMethod.NONE
