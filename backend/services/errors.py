"""Exception domain dengan kode yang stabil agar frontend bisa menampilkan pesan yang tepat."""


class CryptoGuardError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code


class ValidationFailed(CryptoGuardError):
    code = "validation_error"
    status_code = 422


class InvalidFormat(CryptoGuardError):
    """Ciphertext/container rusak atau bukan format CryptoGuard."""
    code = "invalid_format"
    status_code = 400


class AuthenticationFailed(CryptoGuardError):
    """Tag GCM tidak cocok: password salah ATAU data dimodifikasi (keduanya tak dapat dibedakan)."""
    code = "authentication_failed"
    status_code = 400

    def __init__(self, message: str = "Decryption failed: wrong password or the data has been modified."):
        super().__init__(message)


class PayloadTooLarge(CryptoGuardError):
    code = "payload_too_large"
    status_code = 413


class UnsupportedMedia(CryptoGuardError):
    code = "unsupported_media_type"
    status_code = 415
