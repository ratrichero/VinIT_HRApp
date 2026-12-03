// Chọn bản để hoàn tác và dựng bảng so sánh hai phiên bản cấu hình LLM.
// Tách khỏi trang quản trị để test được bằng Node, không cần trình duyệt.

export type VersionHistoryEntry = {
  config_id: string;
  status: string;
  created_at: string;
  enabled_at?: string | null;
  disabled_at?: string | null;
  provider: string;
  provider_name?: string | null;
  model_name: string;
  api_base?: string | null;
  input_price_per_million_usd?: string | number | null;
  output_price_per_million_usd?: string | number | null;
  api_key_configured?: boolean;
  api_key_count?: number | null;
  fallback_config_ids?: string[] | null;
};

const time = (value: string | null | undefined): number | null => {
  if (!value) return null;
  const parsed = Date.parse(value);
  return Number.isFinite(parsed) ? parsed : null;
};

/** So sánh hai mốc thời gian; mốc thiếu đứng sau mốc có, bằng nhau thì không đổi. */
function laterTime(left: number | null, right: number | null): boolean | null {
  if (left === right) return null;
  if (left === null) return false;
  if (right === null) return true;
  return left > right;
}

function isNewer(candidate: VersionHistoryEntry, current: VersionHistoryEntry): boolean {
  const disabled = laterTime(time(candidate.disabled_at), time(current.disabled_at));
  if (disabled !== null) return disabled;
  const created = laterTime(time(candidate.created_at), time(current.created_at));
  if (created !== null) return created;
  // Cùng thời điểm: config_id làm thứ tự ổn định, không phụ thuộc API trả về.
  return candidate.config_id > current.config_id;
}

/**
 * Đích hoàn tác = phiên bản bị tắt gần nhất, tức bản vừa bị kích hoạt mới thay thế.
 * Chỉ phiên bản từng chạy mới có `disabled_at`; bản nháp chưa từng bật nên không
 * bao giờ được chọn. Thiếu `disabled_at` (dữ liệu cũ) thì không đoán bừa.
 */
export function latestUndoTarget<T extends VersionHistoryEntry>(versions: T[]): T | null {
  let best: T | null = null;
  for (const version of versions) {
    if (version.status === 'ACTIVE' || !version.disabled_at) continue;
    if (!best || isNewer(version, best)) best = version;
  }
  return best;
}

export type VersionDiffKey = 'provider' | 'model' | 'baseUrl' | 'inputPrice' | 'outputPrice' | 'apiKeys' | 'chain';
export type VersionDiffRow = { key: VersionDiffKey; values: [string, string]; changed: boolean };

const priceLabel = (value: string | number | null | undefined): string => {
  if (value === null || value === undefined || value === '') return '—';
  const parsed = Number(value);
  return Number.isFinite(parsed) ? String(parsed) : String(value);
};

const keyCount = (version: VersionHistoryEntry): string => String(
  version.api_key_count ?? (version.api_key_configured ? 1 : 0),
);

/**
 * Bảy dòng của bảng diff, so theo đúng thứ tự hiển thị. `changed` so giá trị đã
 * chuẩn hoá (0.15 và "0.150" là cùng một giá), riêng chuỗi dự phòng so danh sách
 * config_id: hai chuỗi khác id nhưng trùng tên hiển thị vẫn phải là "khác".
 */
export function diffVersionSnapshots(
  left: VersionHistoryEntry,
  right: VersionHistoryEntry,
  nameFor: (configId: string) => string | null | undefined = () => null,
): VersionDiffRow[] {
  const chainIds = (version: VersionHistoryEntry) => version.fallback_config_ids || [];
  const chainLabel = (ids: string[]) => (ids.length ? ids.map(id => nameFor(id) || id).join(' → ') : '—');
  const row = (key: VersionDiffKey, a: string, b: string, changed = a !== b): VersionDiffRow => ({
    key, values: [a, b], changed,
  });
  const leftChain = chainIds(left);
  const rightChain = chainIds(right);
  return [
    row('provider', left.provider_name || left.provider, right.provider_name || right.provider),
    row('model', left.model_name, right.model_name),
    row('baseUrl', left.api_base || '—', right.api_base || '—'),
    row('inputPrice', priceLabel(left.input_price_per_million_usd), priceLabel(right.input_price_per_million_usd)),
    row('outputPrice', priceLabel(left.output_price_per_million_usd), priceLabel(right.output_price_per_million_usd)),
    row('apiKeys', keyCount(left), keyCount(right)),
    row('chain', chainLabel(leftChain), chainLabel(rightChain), leftChain.join('|') !== rightChain.join('|')),
  ];
}
