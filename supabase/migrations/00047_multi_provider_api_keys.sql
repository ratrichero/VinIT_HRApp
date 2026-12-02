-- Nhiều API key cho một nhà cung cấp OpenAI-compatible.
--
-- Trước đây mỗi phiên bản chỉ giữ một api_key_ciphertext. Admin cần nhiều khóa
-- của cùng một nhà cung cấp (mỗi dòng một khóa), dùng khóa đầu rồi xoay vòng khi
-- khóa đó bị từ chối. Mỗi khóa vẫn là ciphertext Fernet riêng, không lưu
-- plaintext và không trả về qua API.
--
-- api_key_ciphertext cũ được giữ để đọc các phiên bản đã tạo trước migration
-- này; phiên bản mới ghi api_key_ciphertexts và để api_key_ciphertext NULL.

ALTER TABLE app_private.ai_configuration_versions
    ADD COLUMN IF NOT EXISTS api_key_ciphertexts JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE app_private.ai_configuration_versions
    DROP CONSTRAINT IF EXISTS ai_configuration_versions_api_key_ciphertexts_check;

ALTER TABLE app_private.ai_configuration_versions
    ADD CONSTRAINT ai_configuration_versions_api_key_ciphertexts_check
        CHECK (
            jsonb_typeof(api_key_ciphertexts) = 'array'
            AND jsonb_array_length(api_key_ciphertexts) <= 10
        );

COMMENT ON COLUMN app_private.ai_configuration_versions.api_key_ciphertexts IS
    'Danh sách Fernet ciphertext của API key Admin nhập cho nhà cung cấp OpenAI-compatible, theo đúng thứ tự dùng để xoay vòng. Không bao giờ lộ qua API, view, log, audit hay snapshot tác vụ.';

-- Chuyển các khóa đã lưu trước đây vào danh sách; giữ nguyên cột cũ để đọc.
UPDATE app_private.ai_configuration_versions
SET api_key_ciphertexts = jsonb_build_array(api_key_ciphertext)
WHERE api_key_ciphertext IS NOT NULL
  AND api_key_ciphertexts = '[]'::jsonb;

-- View công khai thêm số khóa đã lưu; vẫn không lộ ciphertext.
DROP VIEW IF EXISTS public.ai_configuration_versions;
CREATE VIEW public.ai_configuration_versions
WITH (security_invoker = true) AS
SELECT
    config_id,
    provider,
    provider_name,
    model_name,
    model_version,
    deployment_mode,
    ai_policy_version,
    status,
    enabled_at,
    disabled_at,
    created_at,
    api_base,
    temperature_default,
    created_by,
    (
        api_key_ciphertext IS NOT NULL
        OR jsonb_array_length(api_key_ciphertexts) > 0
    ) AS api_key_configured,
    jsonb_array_length(api_key_ciphertexts) AS api_key_count,
    api_key_hint
FROM app_private.ai_configuration_versions;

REVOKE ALL ON public.ai_configuration_versions FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.ai_configuration_versions TO service_role;
