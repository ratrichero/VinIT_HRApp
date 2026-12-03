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

const { errorDetail } = loadTypeScriptModule('src/lib/apiError.ts');

const apiError = (detail) => ({ response: { data: { detail } } });

test('detail dạng chuỗi được giữ nguyên, không bọc lại', () => {
  assert.equal(errorDetail(apiError('Cần ít nhất một API key đang bật.'), 'dự phòng'),
    'Cần ít nhất một API key đang bật.');
});

test('detail 422 dạng mảng ghép thành chuỗi đọc được thay vì làm sập JSX', () => {
  const message = errorDetail(apiError([
    { loc: ['body', 'api_key_slots', 0, 'label'], msg: 'String should have at most 120 characters' },
    { loc: ['body', 'provider'], msg: 'Input should be a valid string' },
    { loc: ['body'], msg: 'Value error, invalid' },
  ]), 'dự phòng');
  assert.equal(message,
    'api_key_slots.0.label: String should have at most 120 characters; '
    + 'provider: Input should be a valid string; Value error, invalid');
});

test('mảng rỗng, mục rác hoặc detail trống thì dùng câu dự phòng', () => {
  assert.equal(errorDetail(apiError([]), 'dự phòng'), 'dự phòng');
  assert.equal(errorDetail(apiError([null, 'x', { loc: ['body'] }]), 'dự phòng'), 'dự phòng');
  assert.equal(errorDetail(apiError('   '), 'dự phòng'), 'dự phòng');
  assert.equal(errorDetail(new Error('mất mạng'), 'dự phòng'), 'dự phòng');
  assert.equal(errorDetail(undefined, 'dự phòng'), 'dự phòng');
});

test('thẻ nhà cung cấp dùng helper thay vì đưa thẵng detail vào JSX', () => {
  const card = fs.readFileSync(path.join(__dirname, '..', 'src', 'app', 'admin', 'LlmRouteCard.tsx'), 'utf8');
  assert.ok(card.includes('errorDetail('), 'phải dùng errorDetail cho lỗi API');
  assert.ok(!card.includes('err?.response?.data?.detail ||'), 'vẫn còn đưa detail thô vào alert');
});
