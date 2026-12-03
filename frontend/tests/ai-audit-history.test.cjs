// Thẻ lịch sử thay đổi AI.
//
// Ba thứ dễ mất mà không ai thấy: phân trang (chỉ hiện 10 dòng đầu và tưởng
// hết), lọc theo người/thao tác, và phạm vi (lọt thay đổi không phải AI vào
// "lịch sử AI"). Test đọc mã nguồn vì các thành phần này là JSX + gọi API.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const read = (...parts) => fs.readFileSync(path.join(__dirname, '..', ...parts), 'utf8');

test('thẻ lịch sử gọi endpoint audit, có lọc và phân trang', () => {
  const source = read('src', 'app', 'admin', 'AiAuditHistory.tsx');

  assert.ok(source.includes('adminApi.getAiAuditEvents('), 'phải đọc qua endpoint audit');
  assert.ok(source.includes('offset: offset') || source.includes('offset,'), 'phải gửi offset lên máy chủ');
  assert.ok(source.includes('setOffset(offset + PAGE_SIZE)'), 'nút Sau phải sang trang kế');
  assert.ok(source.includes('setOffset(Math.max(0, offset - PAGE_SIZE))'), 'nút Trước phải lùi trang');
  assert.ok(source.includes('data-testid="ai-audit-history"'), 'thẻ phải có data-testid để kiểm');
  assert.ok(source.includes('errorDetail('), 'lỗi API phải qua errorDetail');
});

test('lọc theo thao tác và người thực hiện lấy lựa chọn từ dữ liệu', () => {
  const source = read('src', 'app', 'admin', 'AiAuditHistory.tsx');

  assert.ok(source.includes('filters.actions.map'), 'ô thao tác lấy danh sách từ API');
  assert.ok(source.includes('filters.actors.map'), 'ô người thực hiện lấy danh sách từ API');
  assert.ok(source.includes("setAction(event.target.value); setOffset(0)"), 'đổi bộ lọc phải về trang đầu');
  assert.ok(source.includes('ACTION_LABELS[event.action_type] || event.action_type'),
    'mã thao tác lạ phải hiện nguyên mã, không ẩn dòng');
});

test('endpoint audit nằm trong api và tab LLM chính dùng thẻ này', () => {
  const api = read('src', 'lib', 'api.ts');
  const page = read('src', 'app', 'admin', 'page.tsx');

  assert.ok(api.includes("'/admin/ai/audit'"), 'thiếu khai báo endpoint');
  assert.ok(page.includes('<AiAuditHistory'), 'tab LLM chính chưa render thẻ lịch sử');
});

test('backend chỉ trả thay đổi AI và metadata trong danh sách trắng', () => {
  const source = read('..', 'backend', 'app', 'api', 'admin.py');

  assert.ok(source.includes('_AI_AUDIT_OBJECT_TYPES'), 'phải có phạm vi đối tượng AI');
  assert.ok(source.includes("e.metadata->>'key' = :budget_key"), 'ngân sách LLM phải nằm trong phạm vi');
  assert.ok(source.includes('_AI_AUDIT_METADATA_KEYS'), 'metadata phải qua danh sách trắng');
});
