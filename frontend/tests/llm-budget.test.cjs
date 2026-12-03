// Ngân sách LLM: giao diện nói USD, API nhận xu, và chỉ cảnh báo.
//
// Ba điều dễ sai và đều im lặng nếu sai: gửi USD thô thành xu (25 thành
// $0.25), đọc cả đời thay vì tháng hiện tại, và biến cảnh báo thành chặn.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const read = (...parts) => fs.readFileSync(path.join(__dirname, '..', ...parts), 'utf8');

test('ô nhập ngân sách hiện USD và gửi API bằng xu nguyên', () => {
  const source = read('src', 'app', 'admin', 'HrSettings.tsx');

  assert.ok(source.includes("setting.unit === 'usd_cents'"), 'phải phân biệt đơn vị theo từng cài đặt');
  assert.ok(source.includes('(setting.value / 100).toFixed(2)'), 'phải hiện xu thành USD có 2 số lẻ');
  assert.ok(source.includes('Math.round(Number(raw) * 100)'), 'phải đổi USD thành xu nguyên');
  assert.ok(source.includes('/^\\d+(\\.\\d{1,2})?$/'), 'chỉ cho tối đa 2 chữ số thập phân');
  assert.ok(source.includes('inputText(s)'), 'bản nháp phải khởi tạo bằng USD, không phải xu thô');
  assert.ok(source.includes('draft !== inputText(setting)'), 'so sánh thay đổi phải theo USD');
});

test('tab LLM chính cảnh báo khi vượt ngân sách', () => {
  const source = read('src', 'app', 'admin', 'page.tsx');

  assert.ok(source.includes('budget_exceeded'), 'phải dùng cờ vượt ngân sách do API tính');
  assert.ok(source.includes('llm-budget-banner'), 'cảnh báo phải có data-testid để kiểm được');
  assert.ok(source.includes('month_unpriced_attempts'), 'phải nêu lượt chưa tính được trong tháng');
});

test('backend tính tháng hiện tại và ngân sách 0 là tắt cảnh báo', () => {
  const source = read('..', 'backend', 'app', 'api', 'admin.py');

  assert.ok(source.includes("date_trunc('month', NOW())"), 'mốc tháng do cơ sở dữ liệu quyết định');
  assert.ok(source.includes('budget_cents > 0'), 'ngân sách 0 phải là tắt, không phải luôn vượt');
  assert.ok(source.includes('load_settings(db)["llm_monthly_budget_usd_cents"]'), 'ngân sách đọc từ cài đặt, không phải hằng số');
});
