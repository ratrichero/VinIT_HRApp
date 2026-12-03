const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const ts = require('typescript');

function loadTypeScriptModule(relativePath) {
  const filename = path.join(__dirname, '..', relativePath);
  const output = ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
    fileName: filename,
  }).outputText;
  const loaded = { exports: {} };
  new Function('module', 'exports', 'require', output)(loaded, loaded.exports, require);
  return loaded.exports;
}

const {
  MAX_API_KEY_ROWS, buildKeySlotPayload, hasReusedKeyRow, keyRowsProblem,
} = loadTypeScriptModule('src/lib/apiKeySlots.ts');

const row = (overrides) => ({ reuseIndex: null, value: '', label: '', enabled: true, ...overrides });

test('bỏ khóa hay đổi thứ tự chỉ gửi vị trí khóa đã lưu, không gửi plaintext', () => {
  const rows = [
    row({ reuseIndex: 2, label: '  Khóa dự án C  ' }),
    row({ reuseIndex: 0, enabled: false }),
    row({ value: '  sk-new-12345678  ', label: 'Dự án mới' }),
  ];
  assert.deepEqual(buildKeySlotPayload(rows), [
    { reuse_index: 2, label: 'Khóa dự án C', enabled: true },
    { reuse_index: 0, label: null, enabled: false },
    { value: 'sk-new-12345678', label: 'Dự án mới', enabled: true },
  ]);
  assert.equal(hasReusedKeyRow(rows), true);
  assert.equal(hasReusedKeyRow([rows[2]]), false);
});

test('ghi chú trống thành null, không gửi chuỗi rỗng', () => {
  assert.deepEqual(buildKeySlotPayload([row({ reuseIndex: 1, label: '   ' })]), [
    { reuse_index: 1, label: null, enabled: true },
  ]);
});

test('khóa mới bỏ trống bị chặn, khóa đã lưu thì không cần nhập', () => {
  assert.equal(keyRowsProblem([row({ reuseIndex: 3 })]), null);
  assert.equal(keyRowsProblem([row({ reuseIndex: 3 }), row({ value: '   ' })]), 'missing-value');
  assert.equal(keyRowsProblem([row({ value: 'sk-12345678' })]), null);
});

test('danh sách rỗng hợp lệ nhưng tất cả khóa tắt thì không', () => {
  assert.equal(keyRowsProblem([]), null, 'nhà cung cấp chưa có khóa: component tự báo cần ít nhất một khóa');
  assert.equal(keyRowsProblem([row({ value: 'sk-1', enabled: false })]), 'no-enabled');
  assert.equal(keyRowsProblem([
    row({ reuseIndex: 0, enabled: false }), row({ value: 'sk-2', enabled: true }),
  ]), null);
});

test('quá 10 khóa bị chặn từ trước khi gửi', () => {
  const rows = Array.from({ length: MAX_API_KEY_ROWS }, () => row({ value: 'sk-12345678' }));
  assert.equal(keyRowsProblem(rows), null);
  assert.equal(keyRowsProblem([...rows, row({ value: 'sk-99999999' })]), 'too-many');
});

test('thẻ nhà cung cấp dùng trình quản lý khóa thay cho ô dán cả danh sách', () => {
  const card = fs.readFileSync(path.join(__dirname, '..', 'src', 'app', 'admin', 'LlmRouteCard.tsx'), 'utf8');
  assert.ok(card.includes('buildKeySlotPayload(keyRows)'), 'thiếu payload theo từng khóa');
  assert.ok(card.includes('apiKeySlots') || card.includes("from '@/lib/apiKeySlots'"), 'phải dùng helper slot');
  assert.ok(card.includes("t('Thêm khóa')"), 'thiếu nút thêm khóa');
  assert.ok(card.includes("t('Xóa khóa')") || card.includes('removeKeyRow'), 'thiếu xoá từng khóa');
  assert.ok(card.includes("t('Bật khóa')"), 'thiếu công tắc tắt tạm từng khóa');
  assert.ok(!card.includes('multiline minRows={1} maxRows={6}'), 'ô dán cả danh sách vẫn còn');
});
