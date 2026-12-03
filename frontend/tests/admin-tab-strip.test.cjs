'use strict';

// Dải tab trang /admin ở 390 px: tám tab cần 870 px nên chỉ ~263 px hiện ra.
// MUI mặc định ẩn nút cuộn ở màn < 600 px (`allowScrollButtonsMobile` = false),
// nên tab thứ tư trở đi bị cắt giữa chữ mà không có dấu hiệu nào cho biết còn
// tab phía sau. Test này canh đúng hai điều đó: dải tab cuộn được và nút cuộn
// không bị ẩn trên điện thoại.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const root = path.join(__dirname, '..');
const read = (...parts) => fs.readFileSync(path.join(root, ...parts), 'utf8');

test('dải tab /admin cuộn được và có nút cuộn trên điện thoại', () => {
  const source = read('src', 'app', 'admin', 'page.tsx');
  // Thuộc tính `onChange` chứa `=>` nên không thể cắt thẻ bằng regex `<Tabs[^>]*>`:
  // dấu `>` đầu tiên nằm trong mũi tên hàm, không phải cuối thẻ.
  const start = source.indexOf('<Tabs');
  assert.ok(start >= 0, 'không tìm thấy <Tabs> của trang quản trị');
  const label = source.indexOf('aria-label={t("Nhóm cấu hình AI")}', start);
  assert.ok(label > start, 'không tìm thấy aria-label của dải tab');
  const tabs = source.slice(start, label + 40);

  assert.match(tabs, /variant="scrollable"/, 'dải tab phải cuộn được');
  assert.match(tabs, /allowScrollButtonsMobile/, 'phải bật nút cuộn trên điện thoại');
  assert.doesNotMatch(tabs, /scrollButtons=\{false\}/, 'không được tắt nút cuộn');
});
