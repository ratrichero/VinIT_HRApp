import json
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import text

from app.core.config import settings
from app.core.permissions import require_admin_role
from app.db.database import SessionLocal
from app.services.ai_config import (
    AIConfigError,
    allowed_endpoints,
    allowed_models,
    canonical_endpoint,
    get_active_runtime,
    get_runtime_by_id,
    public_runtime,
    validate_runtime,
)
from app.services.ai_runtime_controls import (
    lock_service_for_update,
    service_enabled,
    set_service_enabled,
)
from app.services.ai_secrets import (
    AISecretConfigurationError,
    AISecretError,
    api_key_hint,
    clean_key_label,
    decrypt_api_key,
    decrypt_api_keys,
    encrypt_api_key,
    encrypt_key_slot,
    encryption_ready,
    key_slot_entries,
    normalize_api_key,
    public_key_slots,
)
from app.services.app_settings import (
    SettingError,
    load_settings,
    public_payload,
    save_setting,
)
from app.services.audit_integrity import verify_audit_chain
from app.services.bge_routes import (
    load_active_bge_chain,
    load_bge_route,
    provider_for_pinned_route,
)
from app.services.embedding import EmbeddingError
from app.services.langfuse_observability import get_observability_status
from app.services.ai_anomaly_read import read_anomalies as read_ai_anomalies
from app.services.ai_quality_breakdown import read_breakdown as read_ai_quality_breakdown
from app.services.langfuse_reader import read_summary as read_langfuse_summary
from app.services.langfuse_reader import trace_url as langfuse_trace_url
from app.services.llm_client import LLMError, llm_client
from app.services.ltr import LTRError, LTRModel, artifact_sha256
from app.services.ltr_managed import approved_model, current_selection
from app.services.reranker import MODEL as RERANKER_MODEL
from app.services.reranker import (
    RerankerError,
    cloudflare_rerank_endpoint,
    current_reranker,
)
from app.services.semantic_diagnostics import get_semantic_counters

router = APIRouter()


class APIKeySlotInput(BaseModel):
    """Một dòng khóa trong danh sách gửi lên: khóa mới hoặc khóa đã lưu dùng lại.

    Khóa đã lưu được tham chiếu bằng vị trí trong phiên bản nguồn nên không
    phải gõ lại cả danh sách chỉ để bỏ, đổi thứ tự hay tắt một khóa.
    """

    model_config = ConfigDict(extra="forbid")
    reuse_index: int | None = Field(default=None, ge=0, le=9)
    value: str | None = Field(default=None, max_length=500, repr=False)
    label: str | None = Field(default=None, max_length=120)
    enabled: bool = True

    @model_validator(mode="after")
    def _one_source(self):
        has_value = bool(self.value and self.value.strip())
        if (self.reuse_index is None) == (not has_value):
            raise ValueError("Mỗi dòng API key cần đúng một nguồn: khóa mới hoặc khóa đã lưu.")
        return self


class AIConfigUpdateRequest(BaseModel):
    # api_key is write-only: it is encrypted before storage and is never
    # returned by any endpoint, audit record or operation snapshot.
    model_config = ConfigDict(extra="forbid")
    provider: Literal["local", "openai", "azure", "compatible"]
    provider_name: str | None = Field(default=None, max_length=120)
    model_name: str = Field(min_length=1, max_length=200)
    api_base: str = Field(min_length=1, max_length=500)
    api_key: str | None = Field(default=None, max_length=500, repr=False)
    # Nhiều khóa của cùng một nhà cung cấp: mỗi dòng một khóa, khóa đầu dùng
    # trước, các khóa sau xoay vòng khi khóa trước bị từ chối.
    api_keys: list[str] | None = Field(default=None, max_length=10)
    api_key_slots: list[APIKeySlotInput] | None = Field(default=None, max_length=10)
    temperature_default: float = Field(default=0.1, ge=0, le=1)
    input_price_per_million_usd: Decimal | None = Field(default=None, ge=0, le=1000000, max_digits=18, decimal_places=6, allow_inf_nan=False)
    output_price_per_million_usd: Decimal | None = Field(default=None, ge=0, le=1000000, max_digits=18, decimal_places=6, allow_inf_nan=False)
    reuse_config_id: UUID | None = None
    fallback_config_ids: list[UUID] = Field(default_factory=list, max_length=3)
    fallback_destinations_approved: bool = False

    @field_validator("api_keys")
    @classmethod
    def _clean_api_keys(cls, values):
        if values is None:
            return None
        cleaned = []
        for value in values:
            if not isinstance(value, str) or not value.strip():
                continue
            if len(value.strip()) > 500:
                raise ValueError("API key không hợp lệ")
            cleaned.append(value)
        if not cleaned:
            return None
        return cleaned

    @field_validator("fallback_config_ids")
    @classmethod
    def _unique_fallbacks(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Duplicate LLM fallback configuration")
        return value

    @field_validator("provider_name", "model_name", "api_base", mode="before")
    @classmethod
    def _strip_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("api_key", mode="before")
    @classmethod
    def _empty_api_key_is_omitted(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class BGEDraftRequest(BaseModel):
    """Write-only credentials for a non-active embedding configuration draft."""
    model_config = ConfigDict(extra="forbid")
    provider_name: str = Field(min_length=1, max_length=120)
    model_name: str = Field(min_length=1, max_length=200)
    api_base: str = Field(min_length=1, max_length=500)
    api_key: str | None = Field(default=None, max_length=500, repr=False)
    dimension: Literal[1024] = 1024
    index_version: str = Field(min_length=1, max_length=120)
    top_k: int = Field(default=5, ge=1, le=5)
    min_similarity: float = Field(default=0.35, ge=0, le=1)

    @field_validator("provider_name", "model_name", "api_base", "index_version", mode="before")
    @classmethod
    def _strip_and_validate(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if any(ord(character) < 32 or ord(character) == 127 for character in value):
                raise ValueError("Control characters are not allowed")
        return value


class BGERouteSetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    route_config_ids: list[UUID] = Field(min_length=1, max_length=4)
    destinations_approved: bool = False

    @field_validator("route_config_ids")
    @classmethod
    def _unique_routes(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Duplicate BGE route")
        return value


class RerankerEnableRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bge_config_id: UUID
    destinations_approved: bool = False


class LTRDraftRequest(BaseModel):
    """LTR is a registry model, not a chat or embedding endpoint."""
    model_config = ConfigDict(extra="forbid")
    mode: Literal["OFF", "SHADOW", "ACTIVE"] = "OFF"
    model_version: str | None = Field(default=None, max_length=200)

    @field_validator("model_version", mode="before")
    @classmethod
    def _clean_version(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if any(ord(character) < 32 or ord(character) == 127 for character in value):
                raise ValueError("Control characters are not allowed")
            return value or None
        return value


class LTRSelectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["OFF", "SHADOW", "ACTIVE"]
    draft_config_id: UUID | None = None
    model_version: str | None = Field(default=None, min_length=1, max_length=200)
    reason: str = Field(min_length=1, max_length=1000)
    shadow_approved: bool = False
    active_approved: bool = False

    @field_validator("reason", "model_version", mode="before")
    @classmethod
    def _strip_reason(cls, value):
        return value.strip() if isinstance(value, str) else value


class LTRModelReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1, max_length=1000)

    @field_validator("reason", mode="before")
    @classmethod
    def _strip_reason(cls, value):
        return value.strip() if isinstance(value, str) else value


def _lock_active_admin(db, user_id: str) -> None:
    """Keep account/role revocation from racing a configuration write."""
    account = db.execute(text("SELECT account_status FROM app_private.user_profiles WHERE user_id=:user FOR SHARE"),
                         {"user": user_id}).scalar_one_or_none()
    roles = db.execute(text("""
        SELECT role_code FROM app_private.user_role_assignments
        WHERE user_id=:user AND role_code='ADMIN' AND revoked_at IS NULL FOR SHARE
    """), {"user": user_id}).scalars().all()
    if account != "ACTIVE" or not roles:
        raise HTTPException(status_code=403, detail="Admin role required for this endpoint")


def _validate_choice(runtime: dict, *, require_provider_name: bool = False) -> dict:
    try:
        normalized = validate_runtime(runtime, require_provider_name=require_provider_name)
        # The database/UI cannot override the environment's egress decision.
        llm_client._check_endpoint_policy(normalized["api_base"])
        return normalized
    except (AIConfigError, LLMError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


def _stored_key_config_id_for_endpoint(db, runtime: dict, reuse_config_id: str | None = None) -> str | None:
    """Reuse a selected version (or ACTIVE) only for its exact canonical URL."""
    active = db.execute(text("""
        SELECT config_id, api_base, api_key_ciphertext, api_key_ciphertexts
        FROM app_private.ai_configuration_versions
        WHERE provider = 'compatible' AND ((CAST(:id AS uuid) IS NOT NULL AND config_id = CAST(:id AS uuid))
           OR (CAST(:id AS uuid) IS NULL AND status = 'ACTIVE')) LIMIT 1
    """), {"id": reuse_config_id}).mappings().first()
    if not active or not active["api_base"]:
        return None
    if not active["api_key_ciphertexts"] and not active["api_key_ciphertext"]:
        return None
    try:
        same_endpoint = canonical_endpoint(active["api_base"]) == runtime["api_base"]
    except AIConfigError:
        return None
    return str(active["config_id"]) if same_endpoint else None


def _source_key_entries(db, runtime: dict, reuse_config_id: str | None) -> list[dict]:
    """Slot đã mã hoá của phiên bản nguồn; chỉ dùng được cho cùng endpoint."""
    reusable_id = _stored_key_config_id_for_endpoint(db, runtime, reuse_config_id)
    if not reusable_id:
        raise HTTPException(status_code=400, detail="Không thể dùng lại khóa cho Base URL này")
    row = db.execute(text("""
        SELECT api_key_ciphertext, api_key_ciphertexts
        FROM app_private.ai_configuration_versions WHERE config_id = :id
    """), {"id": reusable_id}).mappings().one()
    entries = key_slot_entries(row["api_key_ciphertexts"] or [])
    if not entries and row["api_key_ciphertext"]:
        entries = key_slot_entries([row["api_key_ciphertext"]])
    return entries


def _submitted_key_entries(db, runtime: dict, *, api_key: str | None, api_keys: list[str],
                           slots: list[APIKeySlotInput], reuse_config_id: str | None) -> list[dict]:
    """Slot đã mã hoá theo đúng thứ tự gửi lên; khóa cũ chép nguyên ciphertext."""
    sources = [name for name, sent in (("api_key", api_key is not None), ("api_keys", bool(api_keys)),
                                       ("api_key_slots", bool(slots))) if sent]
    if len(sources) > 1:
        raise HTTPException(
            status_code=400,
            detail="Chỉ gửi một trong api_keys, api_key hoặc api_key_slots, không gửi cùng lúc.",
        )
    if api_key is not None:
        api_keys = [api_key]
    if slots:
        entries = []
        source: list[dict] = []
        if any(slot.reuse_index is not None for slot in slots):
            if not reuse_config_id:
                raise HTTPException(status_code=400, detail="Cần chọn phiên bản nguồn để dùng lại khóa")
            source = _source_key_entries(db, runtime, reuse_config_id)
        for slot in slots:
            if slot.reuse_index is not None:
                if slot.reuse_index >= len(source):
                    raise HTTPException(
                        status_code=400,
                        detail="Dòng khóa dùng lại không tồn tại trong phiên bản nguồn",
                    )
                reused = source[slot.reuse_index]
                entries.append({"ciphertext": reused["ciphertext"], "hint": reused["hint"],
                                "label": clean_key_label(slot.label), "enabled": slot.enabled})
            else:
                entries.append(encrypt_key_slot(slot.value or "", label=slot.label, enabled=slot.enabled))
    elif api_keys:
        entries = [encrypt_key_slot(value, label=None, enabled=True) for value in api_keys]
    elif reuse_config_id and runtime["provider"] == "compatible":
        # Không gửi khóa: dùng lại nguyên danh sách của phiên bản nguồn (hành vi cũ).
        entries = _source_key_entries(db, runtime, reuse_config_id)
    else:
        entries = []
    if len(entries) > 10:
        raise HTTPException(status_code=400, detail="Mỗi nhà cung cấp chỉ lưu tối đa 10 API key.")
    if entries and not any(entry["enabled"] for entry in entries):
        raise HTTPException(status_code=400, detail="Cần ít nhất một API key đang bật.")
    return entries


def _plaintext_key_inputs(db, runtime: dict, *, api_key: str | None, api_keys: list[str],
                          slots: list[APIKeySlotInput], reuse_config_id: str | None) -> dict:
    """Khóa plaintext đang bật để test kết nối; không lưu và không trả ra API."""
    if api_key is not None:
        api_keys = [api_key]
    keys: list[str] = []
    if slots:
        source = _source_key_entries(db, runtime, reuse_config_id) if any(
            slot.reuse_index is not None for slot in slots) else []
        for slot in slots:
            if not slot.enabled:
                continue
            if slot.reuse_index is not None:
                if slot.reuse_index >= len(source):
                    raise HTTPException(
                        status_code=400,
                        detail="Dòng khóa dùng lại không tồn tại trong phiên bản nguồn",
                    )
                keys.append(decrypt_api_key(source[slot.reuse_index]["ciphertext"]))
            else:
                keys.append(normalize_api_key(slot.value or ""))
        if not keys:
            raise HTTPException(status_code=400, detail="Cần ít nhất một API key đang bật.")
    elif api_keys:
        keys = [normalize_api_key(value) for value in api_keys]
    if not keys:
        return {}
    return {"api_keys": keys, "api_key": keys[0], "api_key_configured": True}


def _validate_llm_fallbacks(db, fallback_ids: list[str], *, primary_id: str | None = None) -> None:
    if len(fallback_ids) > 3 or len(set(fallback_ids)) != len(fallback_ids):
        raise HTTPException(status_code=400, detail="Danh sách LLM dự phòng không hợp lệ")
    for fallback_id in fallback_ids:
        if fallback_id == primary_id:
            raise HTTPException(status_code=400, detail="LLM chính không thể là dự phòng của chính nó")
        try:
            route = get_runtime_by_id(db, fallback_id, include_secret=True)
        except AIConfigError:
            raise HTTPException(status_code=503, detail="Không thể đọc cấu hình LLM dự phòng") from None
        if not route:
            raise HTTPException(status_code=400, detail="Không tìm thấy cấu hình LLM dự phòng")
        _validate_choice(route, require_provider_name=route["provider"] == "compatible")


@router.get("/ai/options")
async def get_ai_options(current_user: dict = Depends(require_admin_role)):
    try:
        return {"models": allowed_models(), "endpoints": allowed_endpoints(),
                "external_api_allowed": settings.ALLOW_EXTERNAL_API,
                "custom_openai_compatible": {
                    "api_key_encryption_configured": encryption_ready(),
                }}
    except AIConfigError:
        raise HTTPException(status_code=503, detail="Danh sách endpoint của môi trường không hợp lệ") from None


@router.get("/ai/config")
async def list_ai_configs(current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        rows = db.execute(text("""
            SELECT config_id, provider, provider_name, model_name, deployment_mode, api_base,
                   temperature_default, status, created_by, created_at, enabled_at, disabled_at,
                   input_price_per_million_usd, output_price_per_million_usd, fallback_config_ids,
                   (
                       (api_key_ciphertext IS NOT NULL)
                       OR jsonb_array_length(api_key_ciphertexts) > 0
                   ) AS api_key_configured,
                   jsonb_array_length(api_key_ciphertexts) AS api_key_count,
                   (
                       SELECT count(*) FROM jsonb_array_elements(api_key_ciphertexts) AS item(slot)
                       WHERE COALESCE((slot->>'enabled')::boolean, true)
                   ) AS api_key_enabled_count,
                   COALESCE((
                       SELECT jsonb_agg(jsonb_build_object(
                           'hint', COALESCE(slot->>'hint',
                                            CASE WHEN item.ordinality = 1 THEN api_key_hint END),
                           'label', slot->>'label',
                           'enabled', COALESCE((slot->>'enabled')::boolean, true)
                       ) ORDER BY item.ordinality)
                       FROM jsonb_array_elements(api_key_ciphertexts) WITH ORDINALITY AS item(slot, ordinality)
                   ), '[]'::jsonb) AS api_key_slots,
                   api_key_hint
            FROM app_private.ai_configuration_versions ORDER BY created_at DESC, config_id DESC LIMIT 100
        """)).mappings().all()
        return [dict(row) for row in rows]
    finally:
        db.close()


@router.get("/ai/usage-summary")
async def get_llm_usage_summary(current_user: dict = Depends(require_admin_role)):
    """Tổng chi phí ước tính, và chi phí tháng này so với ngân sách Admin đặt.

    Mốc "tháng" là `date_trunc('month', NOW())` của máy chủ cơ sở dữ liệu, không
    phải múi giờ của người xem: hai người ở hai múi giờ phải thấy cùng một con số.
    Ngân sách chỉ là cảnh báo, không chặn lời gọi LLM.
    """
    db = SessionLocal()
    try:
        row = db.execute(text("""
            SELECT count(*) AS attempts, count(estimated_cost_usd) AS priced_attempts,
                   count(*) FILTER (WHERE estimated_cost_usd IS NULL) AS unpriced_attempts,
                   sum(estimated_cost_usd) AS estimated_usd,
                   sum(estimated_cost_usd) FILTER (WHERE created_at >= date_trunc('month', NOW()))
                       AS month_estimated_usd,
                   count(*) FILTER (WHERE created_at >= date_trunc('month', NOW())
                                      AND estimated_cost_usd IS NOT NULL) AS month_priced_attempts,
                   count(*) FILTER (WHERE created_at >= date_trunc('month', NOW())
                                      AND estimated_cost_usd IS NULL) AS month_unpriced_attempts,
                   date_trunc('month', NOW()) AS month_started_at,
                   min(created_at) AS first_observed_at, max(created_at) AS last_observed_at
            FROM app_private.llm_usage_attempts
        """)).mappings().one()
        grouped = db.execute(text("""
            SELECT config_id, provider, model_name, count(*) AS attempts,
                   count(estimated_cost_usd) AS priced_attempts,
                   count(*) FILTER (WHERE estimated_cost_usd IS NULL) AS unpriced_attempts,
                   sum(estimated_cost_usd) AS estimated_usd
            FROM app_private.llm_usage_attempts
            GROUP BY config_id, provider, model_name
            ORDER BY max(created_at) DESC LIMIT 50
        """)).mappings().all()
        # Xu trong cơ sở dữ liệu, USD trong phản hồi: so sánh bằng Decimal để
        # 0.45 không thành 0.44999999999999996 ở đúng mốc vượt ngân sách.
        budget_cents = load_settings(db)["llm_monthly_budget_usd_cents"]
        month_spent = row["month_estimated_usd"]
        budget_exceeded = bool(
            budget_cents > 0 and month_spent is not None
            and Decimal(month_spent) * 100 > Decimal(budget_cents)
        )
        return {
            **dict(row),
            "budget_usd_cents": budget_cents,
            "budget_usd": float(Decimal(budget_cents) / 100),
            "budget_exceeded": budget_exceeded,
            "by_config": [dict(item) for item in grouped],
        }
    finally:
        db.close()


# --- Lịch sử thay đổi AI ------------------------------------------------------
# Câu hỏi cần trả lời: "ai đổi cái gì, khi nào". Dùng đúng `audit_events` — nguồn
# đã có chuỗi hash — chứ không dựng bảng lịch sử thứ hai để hai nơi lệch nhau.

_AI_AUDIT_OBJECT_TYPES = (
    "AI_CONFIG", "AI_AUXILIARY_CONFIG", "BGE_ROUTE_SET",
    "RERANKER_SELECTION", "LTR_SELECTION", "LTR_MODEL",
)
# Đổi ngân sách LLM nằm trong bảng cài đặt chung, nên chỉ lấy đúng khóa đó;
# ngưỡng ngày của HR không phải thay đổi AI.
_AI_AUDIT_BUDGET_KEY = "llm_monthly_budget_usd_cents"
# Chỉ những khóa này được trả ra: metadata là JSONB tự do, trả nguyên là mở
# đường cho một khóa bí mật lọt ra giao diện sau này.
_AI_AUDIT_METADATA_KEYS = (
    "provider_name", "model_name", "model_version", "artifact_sha256",
    "key", "from", "to", "reason", "mode", "bge_config_id",
)


def _ai_audit_details(metadata: Any) -> dict:
    if not isinstance(metadata, dict):
        return {}
    return {
        key: metadata[key]
        for key in _AI_AUDIT_METADATA_KEYS
        if metadata.get(key) is not None
    }


@router.get("/ai/audit")
def list_ai_audit_events(
    action: str | None = Query(default=None, max_length=64),
    object_type: str | None = Query(default=None, max_length=64),
    actor_id: UUID | None = None,
    days: int = Query(default=90, ge=1, le=3650),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=1_000_000),
    current_user: dict = Depends(require_admin_role),
):
    """Lịch sử thay đổi cấu hình AI, mới nhất trước, có lọc và phân trang.

    Bộ lọc chỉ thu hẹp trong phạm vi thay đổi AI: sự kiện của vị trí, hồ sơ hay
    ngưỡng ngày của HR không lọt vào đây dù cùng bảng. `filters` trả danh sách
    thao tác và người thực hiện đang có để giao diện khỏi ghi cứng mã thao tác —
    mã mới thêm sau này vẫn chọn được.
    """
    db = SessionLocal()
    try:
        # Hai chuỗi điều kiện: `scope` là phạm vi AI + cửa sổ thời gian + lọc
        # object_type (đúng cái mà danh sách lựa chọn cần), `conditions` thêm
        # lọc thao tác và người thực hiện (chỉ dùng cho trang đang xem). Nếu
        # danh sách lựa chọn cũng lọc theo `action` thì chọn xong một thao tác
        # là ô chọn còn đúng một dòng.
        scope = """
            e.created_at > NOW() - make_interval(days => :days)
              AND ((e.object_type = ANY(:object_types))
                   OR (e.object_type = 'APP_SETTING' AND e.metadata->>'key' = :budget_key))
              AND (:object_type IS NULL OR e.object_type = :object_type)
        """
        conditions = scope + """
              AND (:action IS NULL OR e.action_type = :action)
              AND (:actor_id IS NULL OR e.actor_user_id = CAST(:actor_id AS uuid))
        """
        params = {
            "object_types": list(_AI_AUDIT_OBJECT_TYPES),
            "budget_key": _AI_AUDIT_BUDGET_KEY,
            "days": days,
            "object_type": object_type,
            "action": action,
            "actor_id": str(actor_id) if actor_id else None,
            "limit": limit,
            "offset": offset,
        }
        total = db.execute(
            text(f"SELECT count(*) FROM app_private.audit_events e WHERE {conditions}"), params
        ).scalar_one()
        rows = db.execute(text(f"""
            SELECT e.event_id, e.created_at, e.action_type, e.object_type, e.object_id,
                   e.outcome, e.actor_user_id, p.display_name AS actor_name, e.metadata
            FROM app_private.audit_events e
            LEFT JOIN app_private.user_profiles p ON p.user_id = e.actor_user_id
            WHERE {conditions}
            ORDER BY e.created_at DESC, e.event_id DESC
            LIMIT :limit OFFSET :offset
        """), params).mappings().all()
        actions = db.execute(text(f"""
            SELECT DISTINCT e.action_type
            FROM app_private.audit_events e
            WHERE {scope}
            ORDER BY 1
        """), params).scalars().all()
        actors = db.execute(text(f"""
            SELECT e.actor_user_id, p.display_name AS actor_name
            FROM app_private.audit_events e
            LEFT JOIN app_private.user_profiles p ON p.user_id = e.actor_user_id
            WHERE {scope} AND e.actor_user_id IS NOT NULL
            GROUP BY e.actor_user_id, p.display_name
            ORDER BY p.display_name NULLS LAST, e.actor_user_id
        """), params).mappings().all()
        return {
            "events": [
                {
                    "event_id": str(row["event_id"]),
                    "created_at": row["created_at"],
                    "action_type": row["action_type"],
                    "object_type": row["object_type"],
                    "object_id": str(row["object_id"]) if row["object_id"] else None,
                    "outcome": row["outcome"],
                    "actor_user_id": str(row["actor_user_id"]) if row["actor_user_id"] else None,
                    "actor_name": row["actor_name"],
                    "details": _ai_audit_details(row["metadata"]),
                }
                for row in rows
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
            "filters": {
                "actions": list(actions),
                "actors": [
                    {"actor_user_id": str(row["actor_user_id"]),
                     "actor_name": row["actor_name"]}
                    for row in actors
                ],
            },
        }
    finally:
        db.close()


@router.get("/ai/quota-health")
async def get_llm_quota_health(
    hours: int = Query(default=24, ge=1, le=720),
    current_user: dict = Depends(require_admin_role),
):
    """Nhà cung cấp AI có đang hết quota không — hỏi TRƯỚC khi chấm.

    Vì sao cần: đo trên production 2026-12-01, route chính trả 402 chín lần
    trong im lặng rồi hệ thống chấm bằng model khác. Cách duy nhất phát hiện là
    nhìn vào một hồ sơ có điểm thấp bất thường — tức là sau khi HR đã đọc nó.

    Một ô đếm thì rẻ hơn nhiều so với một lần xếp hạng sai, và nó nói được câu
    mà một hồ sơ đơn lẻ không nói được: "hệ thống đang hết quota" khác với
    "ứng viên này yếu".
    """
    db = SessionLocal()
    try:
        # Gom theo (provider, model) chứ không chỉ theo provider: một cấu hình
        # có nhiều route, và "route chính hết quota, route phụ còn" là tình
        # huống mà một con số tổng sẽ che mất.
        rows = db.execute(text("""
            SELECT provider, model_name,
                   count(*) FILTER (WHERE http_status = 402) AS quota_failures,
                   count(*) FILTER (WHERE http_success) AS successes,
                   count(*) AS attempts,
                   max(created_at) FILTER (WHERE http_status = 402) AS last_quota_at
            FROM app_private.llm_usage_attempts
            WHERE created_at > NOW() - make_interval(hours => :hours)
            GROUP BY provider, model_name
            ORDER BY quota_failures DESC, attempts DESC
        """), {"hours": hours}).mappings().all()
        routes = [dict(row) for row in rows]

        # Hồ sơ đang chờ quota, và hồ sơ đã chờ quá ngưỡng. Hai con số này là thứ
        # phân biệt "hệ thống đang chờ tiền" với "hệ thống đang hỏng".
        deferred = db.execute(text("""
            SELECT count(*) FILTER (WHERE status = 'DEFERRED') AS waiting,
                   count(*) FILTER (WHERE error_code = :exhausted) AS gave_up,
                   min(deferred_until) FILTER (WHERE status = 'DEFERRED') AS next_retry_at
            FROM app_private.operations
            WHERE capability = 'ASSESSMENT'
              AND (status = 'DEFERRED' OR error_code = :exhausted)
        """), {"exhausted": "LLM_QUOTA_DEFER_EXHAUSTED"}).mappings().one()

        failing = [route for route in routes if route["quota_failures"] > 0]
        return {
            "window_hours": hours,
            "routes": routes,
            # Tổng hợp một câu để giao diện khỏi phải tự suy ra từ bảng.
            "state": "QUOTA_EXHAUSTED" if failing else "OK",
            "failing_route_count": len(failing),
            "deferred_operations": dict(deferred),
            # Fallback đang tắt: hồ sơ phải chờ chứ không được chấm bằng model
            # khác. Hiển thị để người vận hành hiểu vì sao hồ sơ nằm chờ.
            "fallback_on_quota": settings.LLM_FALLBACK_ON_QUOTA,
        }
    finally:
        db.close()


@router.get("/ai/operations")
async def llm_operations_dashboard(
    days: int = Query(default=30, ge=1, le=90),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
    current_user: dict = Depends(require_admin_role),
):
    """Admin-only operational telemetry, not a billing or complete audit log."""
    db = SessionLocal()
    try:
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
        params = {"days": days, "limit": limit, "offset": offset}
        summary = db.execute(text("""
            SELECT count(*) AS attempts,
                   count(*) FILTER (WHERE http_success) AS http_ok,
                   count(*) FILTER (WHERE NOT http_success) AS http_failed,
                   count(*) FILTER (WHERE failure_category IS NOT NULL) AS errors_observed,
                   count(estimated_cost_usd) AS priced_attempts,
                   count(*) FILTER (WHERE estimated_cost_usd IS NULL) AS unpriced_attempts,
                   count(input_tokens) AS input_known_attempts, sum(input_tokens) AS input_tokens,
                   count(output_tokens) AS output_known_attempts, sum(output_tokens) AS output_tokens,
                   count(duration_ms) AS latency_samples, round(avg(duration_ms)) AS avg_latency_ms,
                   percentile_cont(0.95) WITHIN GROUP (ORDER BY duration_ms) AS p95_latency_ms,
                   sum(estimated_cost_usd) AS estimated_usd
            FROM app_private.llm_usage_attempts
            WHERE created_at >= now() - make_interval(days => :days)
        """), params).mappings().one()
        daily = db.execute(text("""
            SELECT (created_at AT TIME ZONE 'UTC')::date AS day, count(*) AS attempts,
                   count(*) FILTER (WHERE NOT http_success) AS http_failed,
                   count(*) FILTER (WHERE estimated_cost_usd IS NULL) AS unpriced_attempts,
                   sum(estimated_cost_usd) AS estimated_usd
            FROM app_private.llm_usage_attempts
            WHERE created_at >= now() - make_interval(days => :days)
            GROUP BY 1 ORDER BY 1
        """), params).mappings().all()
        models = db.execute(text("""
            SELECT u.config_id, u.provider, u.model_name, u.returned_model,
                   max(c.provider_name) AS provider_name, count(*) AS attempts,
                   count(*) FILTER (WHERE NOT u.http_success) AS http_failed,
                   count(*) FILTER (WHERE u.estimated_cost_usd IS NULL) AS unpriced_attempts,
                   sum(u.estimated_cost_usd) AS estimated_usd
            FROM app_private.llm_usage_attempts u
            LEFT JOIN app_private.ai_configuration_versions c ON c.config_id = u.config_id
            WHERE u.created_at >= now() - make_interval(days => :days)
            GROUP BY u.config_id, u.provider, u.model_name, u.returned_model
            ORDER BY count(*) DESC, u.model_name, u.returned_model NULLS LAST LIMIT 20
        """), params).mappings().all()
        events = db.execute(text("""
            SELECT u.attempt_id, u.created_at, u.provider, u.model_name, u.returned_model,
                   c.provider_name, u.task_name, u.http_success, u.http_status, u.failure_category,
                   u.duration_ms, u.input_tokens, u.output_tokens, u.estimated_cost_usd,
                   u.input_price_per_million_usd, u.output_price_per_million_usd
            FROM app_private.llm_usage_attempts u
            LEFT JOIN app_private.ai_configuration_versions c ON c.config_id = u.config_id
            WHERE u.created_at >= now() - make_interval(days => :days)
            ORDER BY u.created_at DESC, u.attempt_id DESC LIMIT :limit OFFSET :offset
        """), params).mappings().all()
        return {"days": days, "limit": limit, "offset": offset,
                "summary": dict(summary), "daily": [dict(row) for row in daily],
                "models": [dict(row) for row in models], "events": [dict(row) for row in events]}
    finally:
        db.close()


@router.post("/ai/config", status_code=201)
async def create_ai_config(request: AIConfigUpdateRequest, current_user: dict = Depends(require_admin_role)):
    submitted = request.model_dump()
    api_key = submitted.pop("api_key")
    api_keys = submitted.pop("api_keys") or []
    submitted.pop("api_key_slots")
    key_slots = request.api_key_slots or []
    reuse_config_id = submitted.pop("reuse_config_id")
    fallback_ids = [str(value) for value in submitted.pop("fallback_config_ids")]
    approved = submitted.pop("fallback_destinations_approved")
    if fallback_ids and not approved:
        raise HTTPException(status_code=400, detail="Cần xác nhận từng nhà cung cấp dự phòng đã được phê duyệt xử lý dữ liệu")
    runtime = _validate_choice(
        submitted,
        require_provider_name=submitted["provider"] == "compatible",
    )
    if (api_key is not None or api_keys or key_slots) and runtime["provider"] != "compatible":
        raise HTTPException(
            status_code=400,
            detail="API key chỉ áp dụng cho nhà cung cấp OpenAI Compatible.",
        )

    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        _validate_llm_fallbacks(db, fallback_ids)
        try:
            api_key_entries = _submitted_key_entries(
                db, runtime, api_key=api_key, api_keys=api_keys, slots=key_slots,
                reuse_config_id=str(reuse_config_id) if reuse_config_id else None,
            )
        except AISecretConfigurationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from None
        except AISecretError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from None
        stored_hint = next((entry["hint"] for entry in api_key_entries if entry["enabled"]), None)
        if stored_hint is None and api_key_entries:
            stored_hint = api_key_entries[0]["hint"]
        row = db.execute(text("""
            INSERT INTO app_private.ai_configuration_versions
                (provider, provider_name, model_name, deployment_mode, api_base,
                 temperature_default, input_price_per_million_usd, output_price_per_million_usd,
                 api_key_ciphertext, api_key_ciphertexts, api_key_hint, fallback_config_ids, created_by, status)
            VALUES (:provider, :provider_name, :model_name, :provider, :api_base,
                    :temperature_default, :input_price_per_million_usd, :output_price_per_million_usd,
                    NULL, CAST(:api_key_ciphertexts AS jsonb), :api_key_hint,
                    CAST(:fallback_ids AS jsonb), :user_id, 'DRAFT')
            RETURNING config_id, provider, provider_name, model_name, api_base,
                      temperature_default, input_price_per_million_usd, output_price_per_million_usd, status, created_at, fallback_config_ids,
                      (jsonb_array_length(api_key_ciphertexts) > 0) AS api_key_configured,
                      jsonb_array_length(api_key_ciphertexts) AS api_key_count, api_key_hint
        """), {**runtime, "api_key_ciphertexts": json.dumps(api_key_entries),
               "api_key_hint": stored_hint, "fallback_ids": json.dumps(fallback_ids),
               "user_id": current_user["user_id"]}).mappings().one()
        db.execute(text("""
            INSERT INTO app_private.audit_events (actor_user_id, action_type, object_type, object_id, outcome)
            VALUES (:user_id, 'CREATE_AI_CONFIG', 'AI_CONFIG', :id, 'DRAFT')
        """), {"user_id": current_user["user_id"], "id": row["config_id"]})
        db.commit()
        body = dict(row)
        body["api_key_slots"] = public_key_slots(api_key_entries)
        body["api_key_enabled_count"] = sum(1 for entry in api_key_entries if entry["enabled"])
        return body
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/ai/test-connection")
async def test_ai_connection(request: AIConfigUpdateRequest, current_user: dict = Depends(require_admin_role)):
    """Test the entered provider values without creating a config version."""
    submitted = request.model_dump()
    api_key = submitted.pop("api_key")
    api_keys = submitted.pop("api_keys") or []
    submitted.pop("api_key_slots")
    key_slots = request.api_key_slots or []
    if sum(1 for sent in (api_key is not None, bool(api_keys), bool(key_slots)) if sent) > 1:
        raise HTTPException(
            status_code=400,
            detail="Chỉ gửi một trong api_keys, api_key hoặc api_key_slots, không gửi cùng lúc.",
        )
    submitted.pop("fallback_config_ids")
    submitted.pop("fallback_destinations_approved")
    reuse_config_id = submitted.pop("reuse_config_id")
    runtime = _validate_choice(
        submitted,
        require_provider_name=submitted["provider"] == "compatible",
    )
    if (api_key is not None or api_keys or key_slots) and runtime["provider"] != "compatible":
        raise HTTPException(
            status_code=400,
            detail="API key chỉ áp dụng cho nhà cung cấp OpenAI Compatible.",
        )
    runtime["source"] = "connection_test"

    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        if api_key is not None or api_keys or key_slots:
            try:
                runtime.update(_plaintext_key_inputs(
                    db, runtime, api_key=api_key, api_keys=api_keys, slots=key_slots,
                    reuse_config_id=str(reuse_config_id) if reuse_config_id else None,
                ))
            except AISecretConfigurationError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from None
            except AISecretError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from None
        elif runtime["provider"] == "compatible" and reuse_config_id:
            reusable_config_id = _stored_key_config_id_for_endpoint(db, runtime, str(reuse_config_id))
            if not reusable_config_id:
                raise HTTPException(status_code=400, detail="Không thể dùng lại khóa cho Base URL này")
            try:
                stored = get_runtime_by_id(db, reusable_config_id, include_secret=True)
            except AIConfigError:
                raise HTTPException(status_code=503, detail="Không thể đọc khóa API đã lưu") from None
            if not stored or not stored.get("api_key"):
                raise HTTPException(status_code=503, detail="Không thể đọc khóa API đã lưu")
            # A connection test may try a new model at the same endpoint;
            # use the endpoint-bound key without presenting it as a pinned
            # snapshot of the old model.
            runtime["api_key"] = stored["api_key"]
            runtime["api_key_configured"] = True
    finally:
        db.close()

    try:
        return await llm_client.test_provider_connection(runtime)
    except LLMError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@router.post("/ai/config/{config_id}/enable")
async def enable_ai_config(config_id: UUID, current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        # Serialize activations across all API instances and make the switch
        # atomic. Existing worker attempts keep their already-pinned snapshot.
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('hra-ai-activation', 418630021))"))
        row = db.execute(text("""
            SELECT config_id, provider, provider_name, model_name, api_base,
                   temperature_default, status, api_key_ciphertext, api_key_ciphertexts, fallback_config_ids
            FROM app_private.ai_configuration_versions WHERE config_id = :id FOR UPDATE
        """), {"id": str(config_id)}).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên bản cấu hình AI")
        _validate_choice(
            dict(row),
            require_provider_name=row["provider"] == "compatible",
        )
        _validate_llm_fallbacks(db, row["fallback_config_ids"] or [], primary_id=str(config_id))
        entries = key_slot_entries(list(row["api_key_ciphertexts"] or []))
        if not entries and row["api_key_ciphertext"]:
            entries = key_slot_entries([row["api_key_ciphertext"]])
        if entries:
            if not any(entry["enabled"] for entry in entries):
                raise HTTPException(status_code=400, detail="Cần ít nhất một API key đang bật.")
            try:
                decrypt_api_keys(entries)
            except AISecretError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from None
        db.execute(text("""
            UPDATE app_private.ai_configuration_versions SET status = 'DISABLED', disabled_at = NOW()
            WHERE status = 'ACTIVE' AND config_id != :id
        """), {"id": str(config_id)})
        db.execute(text("""
            UPDATE app_private.ai_configuration_versions SET status = 'ACTIVE', enabled_at = NOW(), disabled_at = NULL
            WHERE config_id = :id
        """), {"id": str(config_id)})
        db.execute(text("""
            INSERT INTO app_private.audit_events (actor_user_id, action_type, object_type, object_id, outcome)
            VALUES (:user_id, 'ENABLE_AI_CONFIG', 'AI_CONFIG', :id, 'ACTIVE')
        """), {"user_id": current_user["user_id"], "id": str(config_id)})
        db.commit()
        return {"config_id": str(config_id), "status": "ACTIVE"}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


class AIChainUpdateRequest(BaseModel):
    """Chỉ đổi danh sách route dự phòng của chuỗi đang chạy, không sửa nội dung
    phiên bản (model/khóa vẫn bất biến, tác vụ đã ghim giữ nguyên snapshot)."""

    model_config = ConfigDict(extra="forbid")
    fallback_config_ids: list[UUID] = Field(default_factory=list, max_length=3)

    @field_validator("fallback_config_ids")
    @classmethod
    def _unique_chain(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Duplicate LLM fallback configuration")
        return value


@router.post("/ai/chain")
def update_active_chain(request: AIChainUpdateRequest, current_user: dict = Depends(require_admin_role)):
    """Bật/tắt hoặc đổi thứ tự từng route dự phòng của chuỗi đang chạy.

    Thẻ route trên giao diện gọi endpoint này khi người dùng gạt công tắc hoặc đổi
    thứ tự. Chỉ mảng tham chiếu trên phiên bản ACTIVE thay đổi; nội dung model,
    Base URL và khóa của phiên bản vẫn bất biến, nên tác vụ đã ghim cấu hình cũ
    không bị ảnh hưởng.
    """
    fallback_ids = [str(value) for value in request.fallback_config_ids]
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        active = db.execute(text("""
            SELECT config_id FROM app_private.ai_configuration_versions
            WHERE status = 'ACTIVE' FOR UPDATE
        """)).mappings().first()
        if not active:
            raise HTTPException(status_code=409, detail="Chưa có cấu hình LLM đang hoạt động")
        _validate_llm_fallbacks(db, fallback_ids, primary_id=str(active["config_id"]))
        db.execute(text("""
            UPDATE app_private.ai_configuration_versions
            SET fallback_config_ids = CAST(:ids AS jsonb)
            WHERE config_id = :id
        """), {"ids": json.dumps(fallback_ids), "id": str(active["config_id"])})
        db.execute(text("""
            INSERT INTO app_private.audit_events (actor_user_id, action_type, object_type, object_id, outcome)
            VALUES (:user_id, 'UPDATE_AI_CHAIN', 'AI_CONFIG', :id, 'ACTIVE')
        """), {"user_id": current_user["user_id"], "id": str(active["config_id"])})
        db.commit()
        return {"config_id": str(active["config_id"]), "fallback_config_ids": fallback_ids}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.get("/ai/active-config")
async def get_active_ai_config(current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        runtime = get_active_runtime(db, include_secret=False)
    finally:
        db.close()
    try:
        validate_runtime(
            runtime,
            require_provider_name=(
                runtime.get("source") == "database" and runtime.get("provider") == "compatible"
            ),
        )
        llm_client._check_endpoint_policy(runtime["api_base"])
        allowed = True
    except (AIConfigError, LLMError):
        allowed = False
    return {"active": True, "source": runtime["source"], "allowed_by_this_process": allowed,
            "config": {**public_runtime(runtime), "external_api_allowed": settings.ALLOW_EXTERNAL_API}}


@router.get("/langfuse/health")
async def get_langfuse_health(current_user: dict = Depends(require_admin_role)):
    """Safe Langfuse configuration state; never returns keys or host."""
    return get_observability_status()


@router.get("/ai-observability/summary")
def get_ai_observability_summary(
    days: int = Query(7, ge=1, le=90),
    current_user: dict = Depends(require_admin_role),
):
    """Số tổng hợp chất lượng AI đọc từ Langfuse Metrics API v2.

    Cố ý là ``def`` chứ không phải ``async def``: phần đọc là HTTP đồng bộ tới
    3 giây mỗi truy vấn, nên FastAPI phải chạy nó trong threadpool. Để ``async def``
    gọi thẳng hàm này sẽ chặn event loop của cả API trong lúc chờ Langfuse.

    Chỉ đọc; không ghi lên Langfuse, không trả khoá/host, không chứa nội dung CV/JD.
    Langfuse tắt hoặc lỗi thì trả ``available=false`` kèm lý do thay vì làm hỏng tab.
    """
    return read_langfuse_summary(days)


@router.get("/ai-observability/assessments")
def list_recent_assessments_for_observability(
    days: int = Query(7, ge=1, le=90),
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_admin_role),
):
    """Danh sách assessment gần đây để Admin đi từ một con số xấu tới đúng trace.

    Tab "Chất lượng AI" chỉ có số tổng hợp, nên khi p95 xấu Admin không có đường
    nào tới trace cụ thể. Đây là đường đó.

    Dữ liệu lấy từ PostgreSQL, **chỉ liên kết** lấy từ snapshot — trang này phải
    mở được khi Langfuse đang chết, vì đó chính là lúc cần chẩn đoán nhất.

    Không trả nội dung CV, tên ứng viên hay ghi chú HR: chỉ id, thời điểm, model,
    điểm và cờ. Link trace chỉ có khi host + project id đã cấu hình.
    """
    db = SessionLocal()
    try:
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
        rows = db.execute(text("""
            SELECT ar.assessment_id, ar.position_id, ar.application_id, ar.completed_at,
                   ar.matching_status, ar.matching_score, ar.evidence_coverage,
                   ar.mandatory_coverage, ar.needs_mandatory_review,
                   ar.provider_model_snapshot,
                   p.title AS position_title
            FROM app_private.assessment_runs ar
            LEFT JOIN app_private.positions p ON p.position_id = ar.position_id
            WHERE ar.status = 'COMPLETED'
              AND ar.completed_at >= now() - make_interval(days => :days)
            ORDER BY ar.completed_at DESC, ar.assessment_id DESC
            LIMIT :limit
        """), {"days": days, "limit": limit}).mappings().all()

        # Chi phí cho **cả trang** trong một truy vấn, không phải một truy vấn cho
        # mỗi dòng. "Chưa có giá" phải phân biệt được với "0 đồng": một lần chấm
        # toàn dùng RULE không gọi LLM nào (chi phí thật = 0), còn một lần chấm
        # trước migration thì không có bản ghi usage (chi phí = không rõ). Gộp hai
        # thứ đó lại sẽ làm báo cáo chi phí trông rẻ hơn thực tế.
        costs = db.execute(text("""
            SELECT assessment_id,
                   count(*) AS attempts,
                   count(estimated_cost_usd) AS priced_attempts,
                   sum(estimated_cost_usd) AS estimated_usd
            FROM app_private.llm_usage_attempts
            WHERE assessment_id = ANY(CAST(:ids AS uuid[]))
            GROUP BY assessment_id
        """), {"ids": [str(row["assessment_id"]) for row in rows]}).mappings().all()
    finally:
        db.close()

    cost_by_assessment = {str(row["assessment_id"]): row for row in costs}
    items = []
    for row in rows:
        snapshot = row["provider_model_snapshot"] if isinstance(row["provider_model_snapshot"], dict) else {}
        runtime = snapshot.get("runtime") if isinstance(snapshot.get("runtime"), dict) else {}
        items.append({
            "assessment_id": str(row["assessment_id"]),
            "position_id": str(row["position_id"]),
            "position_title": row["position_title"],
            "application_id": str(row["application_id"]),
            "completed_at": row["completed_at"].isoformat() if row["completed_at"] else None,
            "model": snapshot.get("actual_model") or runtime.get("model_name"),
            "matching_status": row["matching_status"],
            "matching_score": float(row["matching_score"]) if row["matching_score"] is not None else None,
            "evidence_coverage": float(row["evidence_coverage"]) if row["evidence_coverage"] is not None else None,
            "mandatory_coverage": float(row["mandatory_coverage"]) if row["mandatory_coverage"] is not None else None,
            "needs_mandatory_review": bool(row["needs_mandatory_review"]),
            # Nhãn môi trường đã ghi lúc chấm, không suy từ cấu hình hiện tại.
            "environment": snapshot.get("langfuse_environment"),
            "trace_url": langfuse_trace_url(snapshot.get("langfuse_trace_id")),
            **_cost_fields(cost_by_assessment.get(str(row["assessment_id"]))),
        })
    return {"days": days, "items": items}


def _cost_fields(row: Any) -> dict[str, Any]:
    """Chi phí của một lần chấm, phân biệt "không rõ" với "miễn phí".

    ``estimated_usd`` là ``None`` khi chưa có bản ghi usage nào (dòng cũ, hoặc lần
    chấm chưa chạy xong) **và** khi có attempt nhưng không attempt nào có giá.
    Giao diện phải hiện dấu gạch, không hiện ``$0.00``: con số 0 trông như một sự
    thật đã đo được.

    Đây là ước tính theo bảng giá đã cấu hình, không phải hoá đơn của nhà cung
    cấp — cùng giới hạn như mọi số khác trong bảng ``llm_usage_attempts``.
    """
    if row is None:
        return {"cost_usd": None, "cost_attempts": 0, "cost_priced_attempts": 0}
    return {
        "cost_usd": float(row["estimated_usd"]) if row["estimated_usd"] is not None else None,
        "cost_attempts": int(row["attempts"] or 0),
        "cost_priced_attempts": int(row["priced_attempts"] or 0),
    }


@router.get("/ai-observability/anomalies")
def get_ai_anomalies(
    days: int = Query(7, ge=1, le=90),
    current_user: dict = Depends(require_admin_role),
):
    """So cửa sổ ``days`` gần nhất với ``days`` ngày ngay trước đó.

    Ngưỡng đặt cao có chủ ý: hệ thống này có rất ít assessment mỗi ngày, nên phép
    so sánh ngây thơ sẽ báo động liên tục và Admin sẽ học cách bỏ qua cảnh báo.
    Mỗi phát hiện đều kèm số mẫu để người đọc tự đánh giá; ``insufficient_data``
    là câu trả lời thật, không phải lỗi.

    Chỉ đọc, không ghi, không trả nội dung CV hay ghi chú HR.
    """
    return read_ai_anomalies(days)


@router.get("/ai-observability/quality-by-model")
def get_ai_quality_by_model(
    days: int = Query(30, ge=1, le=90),
    current_user: dict = Depends(require_admin_role),
):
    """Chất lượng theo model và prompt version — đo bằng số lần HR phải sửa máy.

    Vì sao không lấy từ Langfuse: ``observationModelName`` và
    ``observationPromptVersion`` của view ``scores-numeric`` chỉ có giá trị khi
    quan sát mang model/prompt của SDK, mà span ``hra.assessment`` không truyền
    ``model=`` và prompt version nằm trong metadata (LF-5 không làm). Đọc từ
    PostgreSQL vừa đúng hơn vừa không phụ thuộc ``LANGFUSE_ENABLED``.

    Không trả nội dung CV, ghi chú HR hay tên ứng viên: chỉ nhóm, số đếm và tỷ lệ.
    """
    return read_ai_quality_breakdown(days)


@router.get("/ai/auxiliary-drafts")
async def list_auxiliary_drafts(current_user: dict = Depends(require_admin_role)):
    """List write-only credential drafts; activation is a separate action."""
    db = SessionLocal()
    try:
        rows = db.execute(text("""
            SELECT config_id, service_type, config, (api_key_ciphertext IS NOT NULL) AS api_key_configured,
                   api_key_hint, created_at FROM app_private.ai_auxiliary_config_drafts
            ORDER BY created_at DESC, config_id DESC LIMIT 100
        """)).mappings().all()
        return [dict(row) for row in rows]
    finally:
        db.close()


def _save_auxiliary_draft(service_type: str, config: dict, ciphertext: str | None,
                          hint: str | None, current_user: dict) -> dict:
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        if service_type == "LTR" and config.get("model_version"):
            found = db.execute(text("SELECT 1 FROM app_private.ltr_model_versions WHERE model_version=:version"),
                               {"version": config["model_version"]}).scalar_one_or_none()
            if not found:
                raise HTTPException(status_code=400, detail="Không tìm thấy model LTR trong registry")
        row = db.execute(text("""
            INSERT INTO app_private.ai_auxiliary_config_drafts
                (service_type, config, api_key_ciphertext, api_key_hint, created_by)
            VALUES (:service, CAST(:config AS jsonb), :ciphertext, :hint, :user_id)
            RETURNING config_id, service_type, config, (api_key_ciphertext IS NOT NULL) AS api_key_configured,
                      api_key_hint, created_at
        """), {"service": service_type, "config": json.dumps(config), "ciphertext": ciphertext,
               "hint": hint, "user_id": current_user["user_id"]}).mappings().one()
        db.execute(text("""
            INSERT INTO app_private.audit_events (actor_user_id, action_type, object_type, object_id, outcome)
            VALUES (:user_id, 'CREATE_AI_AUXILIARY_DRAFT', 'AI_AUXILIARY_CONFIG', :id, 'DRAFT')
        """), {"user_id": current_user["user_id"], "id": row["config_id"]})
        db.commit()
        return {**dict(row), "runtime_active": False}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/ai/bge/drafts", status_code=201)
async def create_bge_draft(request: BGEDraftRequest, current_user: dict = Depends(require_admin_role)):
    submitted = request.model_dump()
    api_key = submitted.pop("api_key")
    try:
        submitted["api_base"] = canonical_endpoint(submitted["api_base"])
        ciphertext = encrypt_api_key(api_key) if api_key else None
        hint = api_key_hint(api_key) if api_key else None
    except AISecretConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    except (AIConfigError, AISecretError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    return _save_auxiliary_draft("BGE", submitted, ciphertext, hint, current_user)


@router.get("/ai/bge/route-set")
async def get_bge_route_set(current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        try:
            chain = load_active_bge_chain(db)
        except EmbeddingError:
            chain = None
        return {"route_set": chain, "enabled": service_enabled(db, "BGE"),
                "worker_status": "unknown", "network_policy_external_allowed": bool(settings.ALLOW_EXTERNAL_API)}
    finally:
        db.close()


@router.post("/ai/bge/route-set", status_code=201)
async def create_bge_route_set(request: BGERouteSetRequest, current_user: dict = Depends(require_admin_role)):
    if not request.destinations_approved:
        raise HTTPException(status_code=400, detail="Cần xác nhận từng endpoint BGE đã được phê duyệt xử lý dữ liệu")
    ids = [str(item) for item in request.route_config_ids]
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        lock_service_for_update(db, "BGE")
        for route_id in ids:
            try:
                route = load_bge_route(db, route_id)
                provider = provider_for_pinned_route(db, route)
                if provider.dimension != 1024:
                    raise EmbeddingError("BGE dimension must be 1024")
                provider._check_endpoint_policy()
            except (EmbeddingError, KeyError, ValueError, TypeError) as exc:
                raise HTTPException(status_code=400, detail=f"Cấu hình BGE không hợp lệ: {type(exc).__name__}") from None
        db.execute(text("UPDATE app_private.bge_route_sets SET status='DISABLED', disabled_at=NOW() WHERE status='ACTIVE'"))
        set_service_enabled(db, "BGE", True, current_user["user_id"])
        row = db.execute(text("""
            INSERT INTO app_private.bge_route_sets(route_config_ids, status, created_by)
            VALUES (CAST(:ids AS jsonb), 'ACTIVE', :user_id) RETURNING route_set_id
        """), {"ids": json.dumps(ids), "user_id": current_user["user_id"]}).mappings().one()
        db.execute(text("""
            INSERT INTO app_private.audit_events(actor_user_id, action_type, object_type, object_id, outcome)
            VALUES (:user_id, 'SELECT_BGE_ROUTE_SET', 'BGE_ROUTE_SET', :id, 'ACTIVE')
        """), {"user_id": current_user["user_id"], "id": row["route_set_id"]})
        db.commit()
        return {"route_set_id": str(row["route_set_id"]), "enabled": True, "worker_status": "unknown"}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/ai/bge/disable")
async def disable_bge(current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        lock_service_for_update(db, "BGE")
        set_service_enabled(db, "BGE", False, current_user["user_id"])
        db.execute(text("UPDATE app_private.bge_route_sets SET status='DISABLED', disabled_at=NOW() WHERE status='ACTIVE'"))
        db.execute(text("""
            INSERT INTO app_private.audit_events(actor_user_id, action_type, object_type, outcome)
            VALUES (:user, 'DISABLE_BGE', 'BGE_ROUTE_SET', 'OFF')
        """), {"user": current_user["user_id"]})
        db.commit()
        return {"enabled": False, "worker_status": "unknown"}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.get("/ai/reranker")
async def get_reranker(current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        selection = current_reranker(db)
        return {"enabled": selection is not None, "selection": selection, "worker_status": "unknown"}
    finally:
        db.close()


@router.post("/ai/reranker/enable", status_code=201)
async def enable_reranker(request: RerankerEnableRequest, current_user: dict = Depends(require_admin_role)):
    if not request.destinations_approved:
        raise HTTPException(status_code=400, detail="Cần phê duyệt gửi dữ liệu đến Cloudflare reranker")
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('hra-reranker-selection', 418630021))"))
        try:
            route = load_bge_route(db, str(request.bge_config_id), include_secret=True)
            endpoint = cloudflare_rerank_endpoint(route['config'].get('api_base') or '')
            if not route.get('api_key'):
                raise RerankerError('Cloudflare API key is required')
            from app.services.embedding import BGEHttpEmbeddingProvider
            if not settings.ALLOW_EXTERNAL_API:
                raise RerankerError('External API disabled')
            BGEHttpEmbeddingProvider(api_base=endpoint)._check_endpoint_policy()
        except (RerankerError, EmbeddingError, ValueError, KeyError, TypeError):
            raise HTTPException(status_code=400, detail="Cấu hình Cloudflare hoặc chính sách mạng không hợp lệ") from None
        db.execute(text("UPDATE app_private.reranker_selections SET current=false, retired_at=NOW() WHERE current"))
        selection_id = db.execute(text("""
            INSERT INTO app_private.reranker_selections(bge_config_id, model_name, created_by)
            VALUES (:config_id, :model, :user) RETURNING selection_id
        """), {"config_id": str(request.bge_config_id), "model": RERANKER_MODEL,
                "user": current_user['user_id']}).scalar_one()
        db.execute(text("""
            INSERT INTO app_private.audit_events(actor_user_id, action_type, object_type, object_id, outcome, metadata)
            VALUES (:user, 'ENABLE_RERANKER', 'RERANKER_SELECTION', :id, 'ON', CAST(:metadata AS jsonb))
        """), {"user": current_user['user_id'], "id": selection_id,
                "metadata": json.dumps({"model_name": RERANKER_MODEL, "bge_config_id": str(request.bge_config_id)})})
        db.commit()
        return {"enabled": True, "selection_id": str(selection_id), "worker_status": "unknown"}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/ai/reranker/disable")
async def disable_reranker(current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('hra-reranker-selection', 418630021))"))
        db.execute(text("UPDATE app_private.reranker_selections SET current=false, retired_at=NOW() WHERE current"))
        db.execute(text("""
            INSERT INTO app_private.audit_events(actor_user_id, action_type, object_type, outcome)
            VALUES (:user, 'DISABLE_RERANKER', 'RERANKER_SELECTION', 'OFF')
        """), {"user": current_user['user_id']})
        db.commit()
        return {"enabled": False, "worker_status": "unknown"}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/ai/ltr/drafts", status_code=201)
async def create_ltr_draft(request: LTRDraftRequest, current_user: dict = Depends(require_admin_role)):
    submitted = request.model_dump()
    if submitted["mode"] != "OFF" and not submitted.get("model_version"):
        raise HTTPException(status_code=400, detail="Cần chọn model LTR trong registry")
    return _save_auxiliary_draft("LTR", submitted, None, None, current_user)


@router.get("/semantic/health")
async def get_semantic_health(current_user: dict = Depends(require_admin_role)):
    """Database intent plus process-local counters, never proof of worker health."""
    db = SessionLocal()
    try:
        enabled = service_enabled(db, "BGE")
        state = "DISABLED"
        if enabled:
            try:
                load_active_bge_chain(db)
                state = "READY_UNVERIFIED"
            except EmbeddingError:
                state = "MISCONFIGURED"
        return {"enabled": enabled, "state": state,
                "worker_status": "unknown", "counter_scope": "this API process only",
                "runtime": get_semantic_counters()}
    finally:
        db.close()


@router.get("/audit/verify")
async def verify_audit_integrity(current_user: dict = Depends(require_admin_role)):
    """Verify the audit hash chain without exposing audit metadata."""
    db = SessionLocal()
    try:
        return verify_audit_chain(db)
    finally:
        db.close()


@router.get("/ltr/models")
async def list_ltr_models(current_user: dict = Depends(require_admin_role)):
    """List LTR registry metadata without returning model artifacts."""
    db = SessionLocal()
    try:
        rows = db.execute(text("""
            SELECT model_version, status, metrics, feature_names, training_examples,
                   training_groups, data_sha256, artifact_sha256, registered_by,
                   reviewed_by, reviewed_at, review_reason, created_at, approved_at
            FROM app_private.ltr_model_versions
            ORDER BY created_at DESC, model_version DESC
            LIMIT 100
        """)).mappings().all()
        return [dict(row) for row in rows]
    finally:
        db.close()


def _review_ltr_model(model_version: str, action: str, reason: str, current_user: dict) -> dict:
    target_status = "APPROVED" if action == "APPROVED" else "REJECTED"
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        row = db.execute(text("""
            SELECT model_version, artifact, metrics, data_sha256, artifact_sha256, status
            FROM app_private.ltr_model_versions
            WHERE model_version = :model_version
            FOR UPDATE
        """), {"model_version": model_version}).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy LTR model version")
        if str(row["status"] or "").upper() != "DRAFT":
            raise HTTPException(status_code=409, detail="Chỉ có thể phê duyệt hoặc từ chối model ở trạng thái DRAFT")
        artifact = row["artifact"]
        if isinstance(artifact, str):
            artifact = json.loads(artifact)
        try:
            model = LTRModel.from_artifact(artifact)
        except (LTRError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=409, detail=f"Artifact LTR không hợp lệ: {exc}") from None
        current_hash = artifact_sha256(artifact)
        if model.model_version != model_version:
            raise HTTPException(status_code=409, detail="Artifact LTR không khớp model version trong registry")
        if row["artifact_sha256"] and str(row["artifact_sha256"]) != current_hash:
            raise HTTPException(status_code=409, detail="Artifact hash trong registry không khớp nội dung artifact")
        if action == "APPROVED" and not model.passes_gates(
            min_ndcg=float(settings.LTR_MIN_NDCG_AT_10),
            min_pairwise=float(settings.LTR_MIN_PAIRWISE_ACCURACY),
            min_test_examples=int(settings.LTR_MIN_HOLDOUT_EXAMPLES),
            min_test_groups=int(settings.LTR_MIN_HOLDOUT_GROUPS),
        ):
            raise HTTPException(status_code=400, detail="Artifact chưa đạt quality gates để phê duyệt")

        db.execute(text("""
            UPDATE app_private.ltr_model_versions
            SET status = :status,
                artifact_sha256 = :artifact_sha256,
                reviewed_by = :user_id,
                reviewed_at = NOW(),
                review_reason = :reason,
                approved_at = CASE WHEN :status = 'APPROVED' THEN NOW() ELSE NULL END
            WHERE model_version = :model_version
        """), {
            "status": target_status, "artifact_sha256": current_hash,
            "user_id": current_user["user_id"], "reason": reason,
            "model_version": model_version,
        })
        metrics = row["metrics"] if isinstance(row["metrics"], dict) else {}
        db.execute(text("""
            INSERT INTO app_private.ltr_model_review_events
                (model_version, artifact_sha256, actor_user_id, action, from_status,
                 to_status, reason, metrics, data_sha256)
            VALUES (:model_version, :artifact_sha256, :user_id, :action, 'DRAFT',
                    :status, :reason, CAST(:metrics AS jsonb), :data_sha256)
        """), {
            "model_version": model_version, "artifact_sha256": current_hash,
            "user_id": current_user["user_id"], "action": action,
            "status": target_status, "reason": reason,
            "metrics": json.dumps(metrics, ensure_ascii=False),
            "data_sha256": row["data_sha256"],
        })
        db.execute(text("""
            INSERT INTO app_private.audit_events
                (actor_user_id, action_type, object_type, object_id, outcome, metadata)
            VALUES (:user_id, :action_type, 'LTR_MODEL', NULL, :status,
                    CAST(:metadata AS jsonb))
        """), {
            "user_id": current_user["user_id"],
            "action_type": f"LTR_MODEL_{action}",
            "status": target_status,
            "metadata": json.dumps({
                "model_version": model_version,
                "artifact_sha256": current_hash,
            }, ensure_ascii=False),
        })
        updated = db.execute(text("""
            SELECT model_version, status, artifact_sha256, reviewed_by, reviewed_at,
                   review_reason, approved_at
            FROM app_private.ltr_model_versions
            WHERE model_version = :model_version
        """), {"model_version": model_version}).mappings().one()
        db.commit()
        return dict(updated)
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/ltr/models/{model_version}/approve")
async def approve_ltr_model(
    model_version: str,
    request: LTRModelReviewRequest,
    current_user: dict = Depends(require_admin_role),
):
    return _review_ltr_model(model_version, "APPROVED", request.reason, current_user)


@router.post("/ltr/models/{model_version}/reject")
async def reject_ltr_model(
    model_version: str,
    request: LTRModelReviewRequest,
    current_user: dict = Depends(require_admin_role),
):
    return _review_ltr_model(model_version, "REJECTED", request.reason, current_user)


@router.get("/worker/health")
async def get_worker_health(current_user: dict = Depends(require_admin_role)):
    """Queue indicators, not a substitute for external alerting/liveness probes."""
    db = SessionLocal()
    try:
        row = db.execute(text("""
            SELECT COUNT(*) FILTER (WHERE status = 'PENDING') AS pending,
                   COUNT(*) FILTER (WHERE status = 'PROCESSING') AS processing,
                   COUNT(*) FILTER (WHERE status = 'PROCESSING' AND
                       (heartbeat_at IS NULL OR heartbeat_at < NOW() - INTERVAL '2 minutes')) AS stale_heartbeat,
                   COUNT(*) FILTER (WHERE status = 'PROCESSING' AND attempt_started_at < NOW() - INTERVAL '30 minutes') AS long_running,
                   COUNT(*) FILTER (WHERE status = 'FAILED' AND completed_at >= NOW() - INTERVAL '24 hours') AS failed_24h,
                   (SELECT COUNT(*) FROM app_private.operation_recovery_events WHERE recovered_at >= NOW() - INTERVAL '24 hours') AS recoveries_24h,
                   COALESCE(EXTRACT(EPOCH FROM (NOW() - MIN(created_at) FILTER (WHERE status = 'PENDING'))), 0)::integer AS oldest_pending_seconds
            FROM app_private.operations WHERE capability IN ('CV_PROCESSING', 'ASSESSMENT', 'RANKING')
        """)).mappings().one()
        return {**dict(row), "stale_after_seconds": 120, "long_running_after_seconds": 1800}
    finally:
        db.close()


@router.get("/ai/ltr/selection")
async def get_ltr_selection(current_user: dict = Depends(require_admin_role)):
    db = SessionLocal()
    try:
        return {"selection": current_selection(db), "enabled": service_enabled(db, "LTR"),
                "worker_status": "unknown"}
    finally:
        db.close()


@router.post("/ai/ltr/selection", status_code=201)
async def select_ltr_shadow(request: LTRSelectionRequest, current_user: dict = Depends(require_admin_role)):
    if request.mode != "OFF" and bool(request.draft_config_id) == bool(request.model_version):
        raise HTTPException(status_code=400, detail="Cần chọn một model hoặc draft LTR")
    if request.mode == "SHADOW" and not request.shadow_approved:
        raise HTTPException(status_code=400, detail="Cần xác nhận phê duyệt phạm vi SHADOW")
    if request.mode == "ACTIVE" and not request.active_approved:
        raise HTTPException(status_code=400, detail="Cần xác nhận phê duyệt ACTIVE, chất lượng và kế hoạch rollback")
    if request.mode == "OFF" and (request.draft_config_id or request.model_version):
        raise HTTPException(status_code=400, detail="OFF không chọn model hoặc draft")
    db = SessionLocal()
    try:
        _lock_active_admin(db, current_user["user_id"])
        lock_service_for_update(db, "LTR")
        version, digest = None, None
        draft_id = str(request.draft_config_id) if request.draft_config_id else None
        if request.mode != "OFF":
            if draft_id:
                row = db.execute(text("""
                    SELECT config, service_type FROM app_private.ai_auxiliary_config_drafts
                    WHERE config_id=:id FOR SHARE
                """), {"id": draft_id}).mappings().first()
                if not row or row['service_type'] != 'LTR' or not isinstance(row['config'], dict) or row['config'].get('mode') != request.mode:
                    raise HTTPException(status_code=400, detail="Draft LTR không khớp chế độ lựa chọn")
                version = row['config'].get('model_version')
            else:
                version = request.model_version
            if not isinstance(version, str) or not version:
                raise HTTPException(status_code=400, detail="Cấu hình LTR thiếu model version")
            try:
                model = approved_model(db, version, lock=True)
                digest = model.artifact_sha256
            except (LTRError, ValueError, TypeError, KeyError):
                raise HTTPException(status_code=409, detail="Model LTR chưa được phê duyệt hoặc không đạt kiểm tra artifact/gate") from None
            if request.mode == "ACTIVE":
                observed = db.execute(text("""
                    SELECT 1 FROM app_private.ranking_runs r
                    JOIN app_private.ltr_managed_selections s ON s.selection_id=r.ltr_selection_id
                    WHERE r.status='COMPLETED' AND r.ltr_mode='SHADOW'
                      AND s.model_version=:version AND s.artifact_sha256=:digest
                      AND EXISTS (SELECT 1 FROM app_private.ranking_items i
                                  WHERE i.ranking_run_id=r.ranking_run_id AND i.ltr_score IS NOT NULL
                                    AND i.ltr_score::text NOT IN ('NaN', 'Infinity', '-Infinity'))
                    LIMIT 1
                """), {"version": version, "digest": digest}).first()
                if not observed:
                    raise HTTPException(status_code=409, detail="Cần có ít nhất một ranking SHADOW hoàn tất với đúng artifact trước ACTIVE")
            if not draft_id:
                draft_id = str(db.execute(text("""
                    INSERT INTO app_private.ai_auxiliary_config_drafts(service_type, config, created_by)
                    VALUES ('LTR', CAST(:config AS jsonb), :user) RETURNING config_id
                """), {"config": json.dumps({"mode": request.mode, "model_version": version}),
                        "user": current_user['user_id']}).scalar_one())
        db.execute(text("UPDATE app_private.ltr_managed_selections SET current=false, retired_at=NOW() WHERE current"))
        selection_id = db.execute(text("""
            INSERT INTO app_private.ltr_managed_selections
                (draft_config_id, mode, model_version, artifact_sha256, reason, created_by)
            VALUES (:draft_id, :mode, :model, :hash, :reason, :user_id) RETURNING selection_id
        """), {"draft_id": draft_id, "mode": request.mode, "model": version, "hash": digest,
               "reason": request.reason, "user_id": current_user['user_id']}).scalar_one()
        set_service_enabled(db, "LTR", request.mode != "OFF", current_user['user_id'])
        db.execute(text("""
            INSERT INTO app_private.audit_events(actor_user_id, action_type, object_type, object_id, outcome, metadata)
            VALUES (:user, 'SELECT_LTR_MANAGED', 'LTR_SELECTION', :id, :mode, CAST(:metadata AS jsonb))
        """), {"user": current_user['user_id'], "id": selection_id, "mode": request.mode,
                "metadata": json.dumps({"model_version": version, "artifact_sha256": digest, "reason": request.reason,
                                        "active_approved": request.active_approved})})
        db.commit()
        return {"selection_id": str(selection_id), "mode": request.mode,
                "enabled": request.mode != "OFF", "worker_status": "unknown"}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# --- HR thresholds -----------------------------------------------------------
# These used to be constants in code. They are business numbers (how many days is
# "soon", how many days is "waiting too long"), so HR owns them, not a deploy.


class SettingUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Giới hạn chung rộng nhất của mọi cài đặt (ngân sách LLM: 1.000.000 xu =
    # 10.000 USD); khoảng đúng của từng cài đặt do `validated_value` quyết định,
    # vì chỉ chỗ đó biết cài đặt đó là ngày hay tiền.
    value: int = Field(ge=0, le=1_000_000)


@router.get("/settings")
def list_hr_settings(current_user: dict = Depends(require_admin_role)):
    """Every tunable threshold with its current value, default and allowed range."""
    db = SessionLocal()
    try:
        values = load_settings(db)
        return {"settings": public_payload(values)}
    finally:
        db.close()


@router.patch("/settings/{key}")
def update_hr_setting(key: str, payload: SettingUpdateRequest, current_user: dict = Depends(require_admin_role)):
    """Change one threshold. Admin-only, audited, and validated against its range."""
    db = SessionLocal()
    try:
        before = load_settings(db).get(key)
        try:
            value = save_setting(db, key, payload.value, current_user["user_id"])
        except SettingError as error:
            db.rollback()
            # 400, not 422: the message is written for HR and names the range.
            raise HTTPException(status_code=400, detail=str(error))
        db.execute(text("""
            INSERT INTO app_private.audit_events
                (actor_user_id, action_type, object_type, outcome, metadata)
            VALUES (:user_id, 'UPDATE_APP_SETTING', 'APP_SETTING', 'SUCCESS', CAST(:metadata AS jsonb))
        """), {
            "user_id": current_user["user_id"],
            "metadata": json.dumps({"key": key, "from": before, "to": value}),
        })
        db.commit()
        return {"key": key, "value": value, "previous_value": before}
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
