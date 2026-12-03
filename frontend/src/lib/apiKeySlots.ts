// Dựng danh sách API key gửi lên khi quản lý từng khóa trên thẻ nhà cung cấp.
//
// Khóa đã lưu được tham chiếu bằng vị trí (`reuse_index`) thay vì gõ lại
// plaintext, nên thêm/xoá/đổi thứ tự/tắt một khóa không cần nhập lại cả danh sách.
// Tách khỏi component để test được bằng Node.

export type KeyRow = {
  reuseIndex: number | null;
  value: string;
  label: string;
  enabled: boolean;
};

export type KeySlotPayload = {
  reuse_index?: number;
  value?: string;
  label: string | null;
  enabled: boolean;
};

export const MAX_API_KEY_ROWS = 10;

export type KeyRowsProblem = 'too-many' | 'missing-value' | 'no-enabled';

export function keyRowsProblem(rows: KeyRow[]): KeyRowsProblem | null {
  if (rows.length > MAX_API_KEY_ROWS) return 'too-many';
  if (rows.some(row => row.reuseIndex === null && !row.value.trim())) return 'missing-value';
  if (rows.length > 0 && !rows.some(row => row.enabled)) return 'no-enabled';
  return null;
}

export function hasReusedKeyRow(rows: KeyRow[]): boolean {
  return rows.some(row => row.reuseIndex !== null);
}

export function buildKeySlotPayload(rows: KeyRow[]): KeySlotPayload[] {
  return rows.map(row => ({
    ...(row.reuseIndex !== null ? { reuse_index: row.reuseIndex } : { value: row.value.trim() }),
    label: row.label.trim() || null,
    enabled: row.enabled,
  }));
}
