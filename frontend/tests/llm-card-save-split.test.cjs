/**
 * Thẻ nhà cung cấp chính phải có hai đường lưu khác nhau.
 *
 * Trước đây "Lưu thẻ" vừa tạo phiên bản vừa kích hoạt ngay, nên một lỗi gõ
 * trong ghi chú khóa cũng đổi chuỗi đang chạy. Giờ nút nháp chỉ tạo phiên bản,
 * còn kích hoạt là một cú bấm riêng có xác nhận.
 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const CARD = fs.readFileSync(
  path.join(__dirname, '..', 'src', 'app', 'admin', 'LlmRouteCard.tsx'),
  'utf8',
);

test('có cả nút lưu nháp và nút lưu & kích hoạt', () => {
  assert.ok(CARD.includes('saveCard(false)'), 'thiếu đường lưu nháp');
  assert.ok(CARD.includes('saveCard(true)'), 'thiếu đường lưu & kích hoạt');
  assert.ok(CARD.includes("t('Lưu bản nháp')"), 'thiếu nhãn lưu nháp');
  assert.ok(CARD.includes("t('Lưu & kích hoạt')"), 'thiếu nhãn lưu & kích hoạt');
});

test('chỉ kích hoạt khi người dùng chọn, không kích hoạt ngay sau khi tạo', () => {
  assert.ok(CARD.includes('const activating = primary && activateNow;'),
    'thiếu cờ phân biệt hai đường lưu');
  const enableAt = CARD.indexOf('await adminApi.enableAiConfig(newId);');
  const guardAt = CARD.indexOf('if (activating) {');
  assert.notStrictEqual(enableAt, -1, 'không thấy lời gọi kích hoạt');
  assert.notStrictEqual(guardAt, -1, 'thiếu điều kiện kích hoạt');
  assert.ok(guardAt < enableAt, 'kích hoạt phải nằm trong nhánh "Lưu & kích hoạt"');
});

test('bản nháp không đổi chuỗi đang chạy', () => {
  const draftAt = CARD.indexOf("await onChanged();");
  const draftMessage = CARD.indexOf("t('Đã lưu bản nháp; chuỗi đang chạy không đổi cho tới khi kích hoạt.')");
  assert.notStrictEqual(draftMessage, -1);
  assert.ok(draftAt < draftMessage, 'nhánh nháp chỉ tải lại rồi báo đã lưu');
});
