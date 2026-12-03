"""Org-wide HR thresholds that HR may tune without a deploy.

Everything here is a product decision, not a technical constant. Each setting has
a named default, a sane range and a plain-language meaning, so a bad value fails
loudly at the API instead of silently producing an odd screen.

Reads are fail-soft: if the settings table is unreachable the shipped default is
used, because a missing row must never stop HR from seeing their work queue.
Writes are strict: an unknown key, a non-integer or an out-of-range value is a
400 with a message that names the setting.

Một dòng ở đây là tiền, không phải ngày (ngân sách LLM). Đơn vị nằm trong
`unit`, và giá trị vẫn là số nguyên — xu cho tiền — nên cột `value_int` không
phải đổi kiểu và không cần migration mới; tên khóa cũng ghi rõ đơn vị để không
ai đọc 2500 thành 2500 USD.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text

from app.core.logging import get_logger


@dataclass(frozen=True)
class SettingSpec:
    key: str
    default: int
    minimum: int
    maximum: int
    label: str
    description: str
    #: "days" hoặc "usd_cents" — quyết định câu khoảng và cách giao diện hiển thị.
    unit: str = "days"


SETTINGS: dict[str, SettingSpec] = {
    "deadline_soon_days": SettingSpec(
        key="deadline_soon_days",
        default=7,
        minimum=1,
        maximum=60,
        label="Số ngày báo trước khi hết hạn ứng tuyển",
        description=(
            "Vị trí còn ít hơn hoặc bằng số ngày này sẽ hiện việc "
            "\"Vị trí sắp hết hạn ứng tuyển\" trên Dashboard."
        ),
    ),
    "waiting_attention_days": SettingSpec(
        key="waiting_attention_days",
        default=7,
        minimum=1,
        maximum=90,
        label="Số ngày hồ sơ được tính là chờ lâu",
        description=(
            "Hồ sơ đang sàng lọc lâu hơn số ngày này được đếm vào dòng "
            "\"hồ sơ chờ quá N ngày\" trên Dashboard và được tô đậm trong danh sách ứng viên."
        ),
    ),
    # Chi phí LLM là số tiền chứ không phải số ngày, và cột `value_int` chỉ có
    # số nguyên: lưu bằng xu (1 USD = 100 xu) thay vì thêm cột NUMERIC và một
    # migration mới. Đơn vị nằm ngay trong tên khóa và trong `unit`, nên không
    # ai đọc 2500 thành 2500 USD.
    "llm_monthly_budget_usd_cents": SettingSpec(
        key="llm_monthly_budget_usd_cents",
        default=0,
        minimum=0,
        maximum=1_000_000,
        unit="usd_cents",
        label="Ngân sách LLM hằng tháng (USD)",
        description=(
            "Chi phí ước tính của tháng hiện tại (theo giờ máy chủ cơ sở dữ liệu); "
            "vượt mức này thì tab LLM chính hiện cảnh báo. 0 = tắt cảnh báo. "
            "Chỉ là cảnh báo: lời gọi LLM không bị chặn."
        ),
    ),
}


class SettingError(ValueError):
    """A setting key or value the API refuses to store."""

logger = get_logger(__name__)


def load_settings(db) -> dict[str, int]:
    """Every known threshold, with defaults filling any row that is missing."""
    values = {spec.key: spec.default for spec in SETTINGS.values()}
    try:
        rows = db.execute(
            text("SELECT setting_key, value_int FROM app_private.app_settings")
        ).all()
    except Exception as exc:  # noqa: BLE001
        # Vẫn chạy tiếp bằng giá trị mặc định (docstring: reads are fail-soft),
        # nhưng phải log: nếu bảng cài đặt hỏng thì HR sửa cấu hình mà không thấy
        # tác dụng, và không có gì chỉ ra vì sao.
        logger.warning("app_settings unreadable; using defaults", error_type=type(exc).__name__)
        return values
    for key, value in rows:
        spec = SETTINGS.get(key)
        if spec is not None and value is not None and spec.minimum <= value <= spec.maximum:
            values[key] = int(value)
    return values


def get_setting(db, key: str) -> int:
    return load_settings(db)[key]


def _range_text(spec: SettingSpec) -> str:
    """Câu khoảng theo đúng đơn vị: ngày, hoặc USD đọc từ xu."""
    if spec.unit == "usd_cents":
        return f"{spec.minimum / 100:.2f}–{spec.maximum / 100:.2f} USD"
    return f"{spec.minimum}–{spec.maximum} ngày"


def validated_value(key: str, value: object) -> int:
    """Return the value as an int, or raise with a message HR can act on."""
    spec = SETTINGS.get(key)
    if spec is None:
        raise SettingError(f"Không có cài đặt nào tên \"{key}\"")
    # bool is an int in Python; True would otherwise become 1 day.
    if isinstance(value, bool) or not isinstance(value, int):
        if spec.unit == "usd_cents":
            raise SettingError(f"\"{spec.label}\" phải là số nguyên xu (1 USD = 100 xu)")
        raise SettingError(f"\"{spec.label}\" phải là một số nguyên")
    if not spec.minimum <= value <= spec.maximum:
        raise SettingError(f"\"{spec.label}\" phải nằm trong khoảng {_range_text(spec)}")
    return value


def save_setting(db, key: str, value: object, user_id: str) -> int:
    """Validate then upsert one setting; the caller commits and audits."""
    number = validated_value(key, value)
    db.execute(
        text(
            """
            INSERT INTO app_private.app_settings (setting_key, value_int, updated_at, updated_by)
            VALUES (:key, :value, now(), :user)
            ON CONFLICT (setting_key) DO UPDATE
            SET value_int = EXCLUDED.value_int,
                updated_at = EXCLUDED.updated_at,
                updated_by = EXCLUDED.updated_by
            """
        ),
        {"key": key, "value": number, "user": user_id},
    )
    return number


def public_payload(values: dict[str, int]) -> list[dict]:
    """Shape the settings screen renders: value, range and what it changes."""
    return [
        {
            "key": spec.key,
            "value": values[spec.key],
            "default": spec.default,
            "min": spec.minimum,
            "max": spec.maximum,
            "label": spec.label,
            "description": spec.description,
            # Giao diện cần biết đơn vị để hiện "ngày" hay "$"; giá trị vẫn
            # là số nguyên như trong cột `value_int`.
            "unit": spec.unit,
        }
        for spec in SETTINGS.values()
    ]
