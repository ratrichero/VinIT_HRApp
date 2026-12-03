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

const { latestUndoTarget, diffVersionSnapshots } = loadTypeScriptModule('src/lib/llmVersionHistory.ts');

const version = (overrides) => ({
  config_id: 'config',
  status: 'DISABLED',
  created_at: '2026-12-01T00:00:00Z',
  provider: 'compatible',
  provider_name: 'OpenAI',
  model_name: 'gpt-4o',
  api_base: 'https://api.openai.com/v1',
  api_key_configured: true,
  api_key_count: 1,
  ...overrides,
});

test('hoàn tác trỏ đúng phiên bản bị tắt gần nhất', () => {
  const versions = [
    version({ config_id: 'active', status: 'ACTIVE', disabled_at: null, enabled_at: '2026-12-02T10:00:00Z' }),
    version({ config_id: 'replaced-now', disabled_at: '2026-12-02T10:00:00Z' }),
    version({ config_id: 'older', disabled_at: '2026-12-01T09:00:00Z' }),
    version({ config_id: 'draft', status: 'DRAFT', disabled_at: null }),
  ];
  assert.equal(latestUndoTarget(versions)?.config_id, 'replaced-now');
});

test('bản nháp chưa từng chạy không phải đích hoàn tác', () => {
  assert.equal(latestUndoTarget([version({ status: 'DRAFT', disabled_at: null })]), null);
  // Dữ liệu cũ thiếu disabled_at: không đoán, thà ẩn nút hoàn tác.
  assert.equal(latestUndoTarget([version({ disabled_at: undefined })]), null);
  assert.equal(latestUndoTarget([]), null);
});

test('cùng thời điểm tắt thì lấy bản tạo sau, không phụ thuộc thứ tự trả về', () => {
  const first = version({ config_id: 'a', disabled_at: '2026-12-02T10:00:00Z', created_at: '2026-12-01T00:00:00Z' });
  const second = version({ config_id: 'b', disabled_at: '2026-12-02T10:00:00Z', created_at: '2026-12-02T00:00:00Z' });
  assert.equal(latestUndoTarget([first, second])?.config_id, 'b');
  assert.equal(latestUndoTarget([second, first])?.config_id, 'b');
});

test('bảng diff đúng bảy dòng và chỉ đánh dấu dòng thật sự khác', () => {
  const left = version({
    config_id: 'a', api_key_count: 2, input_price_per_million_usd: '0.15',
    fallback_config_ids: ['f2'],
  });
  const right = version({
    config_id: 'b', model_name: 'gpt-4o-mini', api_key_count: 1,
    input_price_per_million_usd: null, api_base: 'https://api.openai.com/v1/',
    fallback_config_ids: ['f1'],
  });
  const names = { f1: 'Groq · llama', f2: 'Groq · llama' };
  const rows = diffVersionSnapshots(left, right, id => names[id]);
  const byKey = Object.fromEntries(rows.map(row => [row.key, row]));
  assert.deepEqual(rows.map(row => row.key), [
    'provider', 'model', 'baseUrl', 'inputPrice', 'outputPrice', 'apiKeys', 'chain',
  ]);
  assert.equal(byKey.provider.changed, false, 'cùng tên nhà cung cấp');
  assert.equal(byKey.model.changed, true);
  assert.equal(byKey.baseUrl.changed, true, 'dấu / cuối Base URL vẫn là giá trị khác');
  assert.equal(byKey.inputPrice.values[1], '—', 'phiên bản chưa nhập giá hiện dấu gạch');
  assert.equal(byKey.inputPrice.changed, true);
  assert.equal(byKey.apiKeys.values[0], '2');
  assert.equal(byKey.apiKeys.changed, true);
  // Hai chuỗi khác config_id nhưng trùng tên hiển thị vẫn phải là "khác".
  assert.equal(byKey.chain.changed, true);
  assert.equal(byKey.chain.values[0], 'Groq · llama');
});

test('so một phiên bản với chính nó thì không dòng nào khác', () => {
  const entry = version({ input_price_per_million_usd: 0.15, output_price_per_million_usd: null });
  assert.deepEqual(diffVersionSnapshots(entry, entry).filter(row => row.changed), []);
  const restyled = { ...entry, input_price_per_million_usd: '0.150' };
  assert.equal(diffVersionSnapshots(entry, restyled).find(row => row.key === 'inputPrice').changed, false);
});

test('trang quản trị nối nút hoàn tác và bảng so sánh vào lịch sử', () => {
  const page = fs.readFileSync(path.join(__dirname, '..', 'src', 'app', 'admin', 'page.tsx'), 'utf8');
  assert.ok(page.includes("t(\"Hoàn tác\")"), 'thiếu nút Hoàn tác');
  assert.ok(page.includes('latestUndoTarget(versions)'), 'nút hoàn tác phải dựa trên bản bị tắt gần nhất');
  assert.ok(page.includes("t(\"So sánh hai phiên bản\")"), 'thiếu bảng so sánh');
  assert.ok(page.includes('diffRows.map('), 'bảng diff phải render từ diffRows');
});
