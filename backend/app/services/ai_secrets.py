"""Server-side encryption for Admin-managed AI provider API keys.

Plaintext provider keys are accepted only in the create-config request. They
are encrypted with a server-held Fernet key before storage and are never
returned by the API, written to audit metadata, or copied into an operation
snapshot. Only a boolean and a short display hint leave the backend.
"""
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


class AISecretError(ValueError):
    """The supplied API key, or its stored ciphertext, is unusable."""


class AISecretConfigurationError(AISecretError):
    """The server-side encryption key is missing or invalid."""


def _fernet() -> Fernet:
    key = (settings.AI_CONFIG_ENCRYPTION_KEY or "").strip()
    if not key:
        raise AISecretConfigurationError(
            "Server chưa cấu hình AI_CONFIG_ENCRYPTION_KEY để lưu API key."
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        raise AISecretConfigurationError(
            "AI_CONFIG_ENCRYPTION_KEY không phải là khóa Fernet hợp lệ."
        ) from None


def encryption_ready() -> bool:
    try:
        _fernet()
    except AISecretError:
        return False
    return True


def normalize_api_key(value: str) -> str:
    normalized = value.strip() if isinstance(value, str) else ""
    if (
        not 8 <= len(normalized) <= 500
        or not normalized.isascii()
        or any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in normalized)
    ):
        raise AISecretError(
            "API key không hợp lệ; nhập khóa ASCII không chứa khoảng trắng, dài 8–500 ký tự."
        )
    return normalized


def encrypt_api_key(value: str) -> str:
    normalized = normalize_api_key(value)
    return _fernet().encrypt(normalized.encode("ascii")).decode("ascii")


def encrypt_api_keys(values: list[str]) -> list[str]:
    """Mã hoá từng khóa trong danh sách, giữ đúng thứ tự xoay vòng."""
    if not values:
        raise AISecretError("Cần ít nhất một API key.")
    if len(values) > MAX_API_KEYS:
        raise AISecretError("Mỗi nhà cung cấp chỉ lưu tối đa 10 API key.")
    return [encrypt_api_key(value) for value in values]


MAX_API_KEYS = 10


def clean_key_label(value: str | None) -> str | None:
    """Ghi chú ngắn cho một khóa, không chứa ký tự điều khiển."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise AISecretError("Ghi chú API key không hợp lệ.")
    label = value.strip()
    if not label:
        return None
    if len(label) > 120 or any(ord(character) < 32 or ord(character) == 127 for character in label):
        raise AISecretError(
            "Ghi chú API key không hợp lệ; tối đa 120 ký tự, không chứa ký tự điều khiển."
        )
    return label


def key_slot_entries(entries) -> list[dict]:
    """Chuẩn hoá danh sách đã lưu thành slot có ghi chú/trạng thái.

    Phiên bản tạo trước khi có quản lý từng khóa lưu mỗi phần tử là một chuỗi
    ciphertext; chúng là khóa đang bật, không có ghi chú.
    """
    if not isinstance(entries, list):
        raise AISecretError("Danh sách API key đã lưu không hợp lệ.")
    slots = []
    for entry in entries:
        if isinstance(entry, str):
            if not entry:
                raise AISecretError("Danh sách API key đã lưu không hợp lệ.")
            slots.append({"ciphertext": entry, "hint": None, "label": None, "enabled": True})
            continue
        if not isinstance(entry, dict):
            raise AISecretError("Danh sách API key đã lưu không hợp lệ.")
        ciphertext = entry.get("ciphertext")
        if not isinstance(ciphertext, str) or not ciphertext:
            raise AISecretError("Danh sách API key đã lưu không hợp lệ.")
        enabled = entry.get("enabled", True)
        if not isinstance(enabled, bool):
            raise AISecretError("Danh sách API key đã lưu không hợp lệ.")
        hint = entry.get("hint")
        slots.append({"ciphertext": ciphertext, "hint": hint if isinstance(hint, str) else None,
                      "label": clean_key_label(entry.get("label")), "enabled": enabled})
    return slots


def encrypt_key_slot(value: str, *, label: str | None, enabled: bool) -> dict:
    """Một khóa mới thành slot đã mã hoá, kèm ghi chú và trạng thái bật/tắt."""
    normalized = normalize_api_key(value)
    return {"ciphertext": encrypt_api_key(normalized), "hint": api_key_hint(normalized),
            "label": clean_key_label(label), "enabled": bool(enabled)}


def public_key_slots(entries) -> list[dict]:
    """Metadata của từng khóa để hiển thị; không có ciphertext hay plaintext."""
    return [{"hint": slot["hint"], "label": slot["label"], "enabled": slot["enabled"]}
            for slot in key_slot_entries(entries)]


def decrypt_api_keys(entries) -> list[str]:
    """Giải mã mọi slot theo thứ tự; khóa đầu tiên là khóa dùng trước."""
    return [decrypt_api_key(slot["ciphertext"]) for slot in key_slot_entries(entries)]


def enabled_api_keys(entries) -> list[str]:
    """Giải mã các khóa đang bật, giữ thứ tự để xoay vòng; bỏ khóa tắt."""
    return [decrypt_api_key(slot["ciphertext"])
            for slot in key_slot_entries(entries) if slot["enabled"]]


def decrypt_api_key(ciphertext: str) -> str:
    fernet = _fernet()
    try:
        return fernet.decrypt(ciphertext.encode("ascii")).decode("ascii")
    except (InvalidToken, UnicodeEncodeError, ValueError):
        raise AISecretError(
            "Không thể giải mã API key đã lưu; hãy tạo phiên bản cấu hình mới với API key hợp lệ."
        ) from None


def api_key_hint(value: str) -> str:
    normalized = normalize_api_key(value)
    return f"••••{normalized[-4:]}"
