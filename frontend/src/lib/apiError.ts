// Đọc `detail` của lỗi API thành một chuỗi hiển thị được.
//
// FastAPI trả lỗi kiểm dữ liệu (422) dưới dạng mảng object; đưa thẳng mảng đó
// vào JSX làm React ném "Objects are not valid as a React child" và mất luôn
// thông báo thật. Ở đây chỉ lấy chuỗi, hoặc ghép từng trường với thông điệp.

type ValidationItem = { loc?: unknown[]; msg?: unknown };

function validationMessage(item: unknown): string {
  if (!item || typeof item !== 'object') return '';
  const entry = item as ValidationItem;
  const message = typeof entry.msg === 'string' ? entry.msg : '';
  if (!message) return '';
  const field = Array.isArray(entry.loc)
    ? entry.loc.filter(part => part !== 'body' && part !== 'query' && part !== 'path').join('.')
    : '';
  return field ? `${field}: ${message}` : message;
}

export function errorDetail(error: unknown, fallback: string): string {
  const detail = (error as { response?: { data?: { detail?: unknown } } })
    ?.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail.map(validationMessage).filter(Boolean);
    if (messages.length) return messages.join('; ');
  }
  return fallback;
}
