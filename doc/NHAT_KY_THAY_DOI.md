# Nhật ký thay đổi — công việc UI/UX tuyển dụng

Mỗi mục ghi lại một tính năng đã hoàn tất: vấn đề, thay đổi, phạm vi giữ nguyên,
kiểm thử đã chạy và phần chưa kiểm. Mục mới nhất nằm trên cùng.

**Quy trình.** Sau khi một tính năng UI/UX code xong và kiểm thử liên quan đã
chạy: (1) thêm mục nhật ký vào file này, (2) commit cùng phần code và test của
nhánh đang làm, (3) push lên nhánh đó. Nhánh chung duy nhất của dự án:
`freebuff/1434fda45407dc1a68600843` (nhánh `feature/ux-finish-application` đã được
bỏ; nội dung của nó nằm trọn trong nhánh chung).

## 2026-12-03 — Dải tab /admin hiện nút cuộn, rà bố cục 768 px

**Cách kiểm.** Đo trong trình duyệt cloud với API giả lập: dải tab ở 390 px rộng
263 px nhưng nội dung cần 870 px; hai nút cuộn `.MuiTabScrollButton-root` rộng
40 px, `display: flex`, bấm nút trái thì `scrollLeft` 182 → 0. Ở 768 px dải tab
rộng 625/870, bảng lịch sử AI rộng 663 px, `document.scrollWidth` = 753 px =
bề rộng khung nên không tràn ngang.

**Đã sửa.** `Tabs` ở `/admin` thêm `allowScrollButtonsMobile`: MUI mặc định ẩn
nút cuộn ở màn < 600 px, nên trước đây tám tab bị cắt giữa chữ mà không có dấu
hiệu nào cho biết còn tab phía sau. Sau khi bật, ở 390 px thấy hai mũi tên, tab
đang bị khuất hiện dạng "Chất l…" (MUI tự cắt nhãn) và bấm được để cuộn.

**Đã chạy.** `type-check` sạch, `eslint` sạch trên `page.tsx`, `test:unit`
**305/305** (1 test mới canh `allowScrollButtonsMobile`), `test:i18n` 6/6 (không
thêm chuỗi mới — chỉ thêm comment). Kiểm ngược: bỏ `allowScrollButtonsMobile`
— test đỏ đúng chỗ.

**Chưa kiểm.** Chưa thử 600–900 px ở mọi tab; chưa bấm thử ở trình duyệt di động
thật (chỉ Playwright với viewport 390/768); ảnh chụp ở `preview-shots/` không commit.

## 2026-12-03 — Rà bố cục trang quản trị ở 1440 và 390 px (API giả lập)

**Cách kiểm.** Chạy `next dev`, mở `/admin` trong trình duyệt cloud ở cỡ 1 440 và 390 px, chặn toàn bộ `/v1/**` bằng phản hồi giả (2 route, 3 + 2 khóa, 10 sự kiện
audit) để thấy hàng khóa dài nhất có thể. Số đo lấy bằng `getBoundingClientRect`,
không đoán từ ảnh.

**Đã sửa.**
- Hàng khóa: nhóm điều khiển (Bật khóa / Lên / Xuống / Xóa) bị co theo hàng nên
  "Xóa" rớt xuống một mình. Thêm `flexShrink: 0` và bỏ `flexWrap` bên trong nhóm:
  cả nhóm xuống dòng cùng nhau, không còn nút mổ côi.
- Hàng hai nút lưu: thẻ chính rộng 355 px, ba nút cần 389 px nên "Lưu & kích hoạt"
  đứng riêng một hàng — trong khi thẻ dự phòng ("Lưu thẻ" ngắn hơn) vẫn vừa một
  hàng. Gom hai nút lưu vào một nhóm `flexShrink: 0` + `ml: auto`: ở cả hai thẻ
  và cả hai bề rộng, hàng nút còn 2 dòng như nhau (Test kết nối ở trái, hai nút
  lưu sang phải ở dòng dưới), cao 94 px.
- Bảng lịch sử AI ở 390 px: 6 cột cần 664 px trong khung 301 px nên ba cột cuối
  nằm ngoài tầm nhìn, cột "Chi tiết" bị bóp còn ~55 px và mỗi dòng cao 513 px.
  Dùng `tableLayout: fixed`, ẩn ba cột phụ ở `xs` (người thực hiện/đối tượng/chi tiết
  gộp vào dòng phụ dưới tên thao tác), cắt chi tiết còn 2 dòng, tách ngày và giờ
  thành hai dòng (chuỗi đầy đủ rộng ~120 px, tràn sang cột bên cạnh). Sau khi sửa:
  bảng 301 px = khung, không cuộn ngang, dòng cao 65–81 px; ở 1 440 px bảng 1 059 px
  đủ 6 cột, dòng cao 53 px.
- `Header`: tiêu đề dài bị vẽ đè lên cụm nút bên phải ở 390 px; thêm `noWrap` để
  cắt bằng ellipsis.

**Đã chạy.** `type-check` sạch, `eslint` sạch trên 3 file, `test:unit` **304/304**
(1 test mới canh `tableLayout: fixed`, cột ẩn ở `xs` và `flexShrink: 0` của nhóm nút),
`test:i18n` **6/6** (không thêm chuỗi mới). Kiểm ngược hai lần: bỏ `tableLayout: fixed`
và bỏ `flexShrink: 0` — mỗi lần đỏ đúng test.

**Chưa kiểm.** Chưa thử ở 768 px (tablet) và ở zoom 200%; chưa bấm thử nút thật —
API là giả lập nên không có thao tác ghi nào xảy ra. Ảnh chụp nằm ở `preview-shots/`
(untracked, không commit). Trình duyệt cloud chỉ xem được qua hostname preview có
đăng nhập. Chưa chạy lại bộ test backend vì lần này không sửa backend.

## 2026-12-03 — Lịch sử thay đổi AI đọc từ `audit_events`

**Vấn đề.** Hệ thống ghi mọi thay đổi cấu hình AI vào `app_private.audit_events` (có
chuỗi hash), nhưng không có chỗ nào **đọc** ra: muốn biết "ai đổi model lúc 3 giờ sáng"
thì phải vào database. Kiểm toán mà chỉ ghi thì là bằng chứng không ai tra được.

**Thay đổi.**
- `GET /admin/ai/audit` (chỉ ADMIN): `action`, `object_type`, `actor_id`, `days` (mặc
  định 90, 1–3650), `limit` (1–100), `offset`. Trả `events`, `total`, `limit`,
  `offset`, và `filters` gồm danh sách thao tác + người thực hiện đang có để giao
  diện khỏi ghi cứng mã thao tác (mã mới vẫn chọn được).
- Phạm vi: `AI_CONFIG`, `AI_AUXILIARY_CONFIG`, `BGE_ROUTE_SET`, `RERANKER_SELECTION`,
  `LTR_SELECTION`, `LTR_MODEL`, cộng đúng một dòng `APP_SETTING` có
  `metadata->>'key' = 'llm_monthly_budget_usd_cents'`. Ngưỡng ngày của HR, phòng ban
  hay hồ sơ không lọt vào "lịch sử AI".
- Metadata qua danh sách trắng 10 khóa (`provider_name`, `model_name`,
  `model_version`, `artifact_sha256`, `key`, `from`, `to`, `reason`, `mode`,
  `bge_config_id`) — metadata là JSONB tự do, trả nguyên là mở đường cho một khóa bí
  mật lọt ra giao diện sau này.
- `AiAuditHistory.tsx` trong tab LLM chính: bảng Thời điểm · Người thực hiện · Thao tác ·
  Đối tượng · Chi tiết · Kết quả, lọc theo thao tác/người/khoảng thời gian, 10 dòng một
  trang, đổi bộ lọc thì về trang đầu. Mã thao tác lạ in nguyên mã thay vì ẩn dòng.

**Đã chạy.** Backend `pytest backend/tests -q` trên DB local có `TEST_DATABASE_URL` —
**1206 passed, 0 skipped** (1 test tích hợp mới: phạm vi, lọc, phân trang, 422 và
metadata không lộ); `ruff` sạch. Frontend `type-check` sạch, `eslint` sạch,
`test:unit` **303/303** (4 test mới trong `ai-audit-history.test.cjs`), `test:i18n`
**6/6**. Kiểm ngược ba lần, mỗi lần đỏ đúng test: bỏ nhánh ngân sách khỏi phạm vi;
trả `metadata` nguyên thay vì qua danh sách trắng; bỏ `offset + PAGE_SIZE` ở nút Tiếp.

**Chưa kiểm.** Chưa mở trình duyệt nên chưa thấy bảng, bộ lọc và nút phân trang trên
màn hình thật. Chưa đo hiệu năng trên bảng audit lớn: có `idx_audit_time`
(`created_at DESC`), `idx_audit_actor` và `idx_audit_object`, nhưng chưa chạy
`EXPLAIN` với dữ liệu thật. Tên người lấy từ `user_profiles.display_name`; tài khoản
không có profile thì hiện UUID. Bộ lọc người dùng hiện `actor_name` nếu có, không có
email. `total` và danh sách lọc là hai truy vấn riêng nên một sự kiện chen vào giữa
lúc tải có thể làm lệch tạm thời — chưa xử lý. Chưa chạy `verify_audit_chain` cùng
lúc với đọc.

## 2026-12-03 — Ngân sách LLM hằng tháng bằng USD và cảnh báo khi vượt

**Vấn đề.** Tab LLM chính chỉ hiện tổng chi phí ước tính từ trước tới nay, không có
mức trần nào: muốn biết "tháng này đã tiêu quá chưa" phải tự trừ bằng tay. Bảng
`app_private.app_settings` chỉ có `value_int` và mọi cài đặt trong đó đều là **ngày**,
giao diện còn ghi cứng chữ "ngày" ở nhãn ô nhập và câu khoảng.

**Cách lưu (không cần migration).** Thêm cài đặt `llm_monthly_budget_usd_cents`:
giá trị vẫn là số nguyên trong `value_int`, nhưng đơn vị là **xu** (1 USD = 100 xu),
0 = tắt cảnh báo, tối đa 1.000.000 xu (10.000 USD). Lý do: cột hiện tại là `INTEGER`,
thêm cột `NUMERIC` phải có migration mới (việc của người điều phối) và sẽ tạo hai
loại đơn vị trong cùng một bảng; lưu xu giữ nguyên kiểu cột, tránh sai số dấu phẩy
động, và tên khóa nói rõ đơn vị nên không ai đọc 2500 thành 2500 USD. Mỗi
`SettingSpec` nay có `unit` (`days`/`usd_cents`) và payload `/admin/settings` trả
`unit` để giao diện biết hiện "ngày" hay "$".

**Thay đổi.**
- `app_settings`: thêm spec ngân sách, `unit` trên mỗi spec, câu khoảng theo đúng đơn
  vị ("0.00–10000.00 USD"), từ chối số lẻ bằng thông điệp nêu "xu".
- `/admin/ai/usage-summary`: thêm `month_estimated_usd`, `month_priced_attempts`,
  `month_unpriced_attempts`, `month_started_at`, `budget_usd_cents`, `budget_usd`,
  `budget_exceeded`; mốc tháng là `date_trunc('month', NOW())` của máy chủ DB nên hai
  người ở hai múi giờ thấy cùng một con số. So sánh bằng `Decimal`, không bằng float.
- Tab LLM chính: băng cảnh báo `llm-budget-banner` khi ngân sách > 0, nêu "đã vượt"
  hay "trong mức", kèm số lượt chưa tính được trong tháng (con số là mức tối thiểu).
- `HrSettings`: ô nhập theo USD (tối đa 2 số lẻ), đổi sang xu trước khi gửi API; câu
  khoảng, nhãn ô và thông báo lưu đều theo đơn vị của từng cài đặt.
- Giới hạn chung của `SettingUpdateRequest` nới từ 10.000 lên 1.000.000 (khoảng đúng
  của từng cài đặt vẫn do `validated_value` quyết định).

**Cảnh báo, không chặn.** Vượt ngân sách không làm lời gọi LLM thất bại — đây là
lựa chọn có chủ ý: chặn giữa lúc chấm hồ sơ sẽ tạo hồ sơ dở dang và lỗi khó hiểu,
trong khi mục tiêu của mục này là *nhìn thấy* chi phí.

**Đã chạy.** Backend `pytest backend/tests -q` trên DB local có `TEST_DATABASE_URL` —
**1205 passed, 0 skipped** (3 test mới: 2 unit cho đơn vị/khoảng, 1 tích hợp cho
tháng + ngưỡng + quyền); `ruff` sạch. Frontend `type-check` sạch, `eslint` sạch,
`test:i18n` **6/6**, `test:unit` **299/299** (3 test mới trong `llm-budget.test.cjs`).
Kiểm ngược ba lần, mỗi lần đỏ đúng test: bỏ điều kiện tháng khỏi tổng tháng; đổi
`budget_cents > 0` thành `>= 0` (ngân sách 0 thành "luôn vượt"); bỏ phép đổi USD → xu
ở `HrSettings`.

**Chưa kiểm.** Chưa mở trình duyệt nên chưa thấy băng cảnh báo và ô nhập USD trên màn
hình thật. Chưa chạy với nhà cung cấp thật: số chi phí vẫn là ước tính từ token × giá,
không phải hóa đơn. Mốc tháng theo giờ máy chủ DB — máy chủ đặt múi giờ khác người
dùng thì tháng lệch ở vài giờ đầu/cuối tháng, chưa thử. Ngân sách không chặn lời gọi
(xem trên). Chưa thử trên Supabase/CI: không có migration mới, nhưng lần đầu chạy
trên DB chưa có dòng `llm_monthly_budget_usd_cents` thì `load_settings` trả mặc định 0
(tắt cảnh báo) — nhánh đó mới chỉ kiểm bằng fixture, chưa kiểm trên DB thật.

## 2026-12-03 — Bỏ tạm nghỉ khóa trong bộ nhớ tiến trình

**Vấn đề.** Cooldown 60 giây giữ trong dict của tiến trình chỉ có tác dụng giữa các
request trong **cùng** process. Chạy nhiều worker thì mỗi worker tự học riêng: một khóa
hỏng vẫn bị thử một lần ở từng worker, và quản trị viên vẫn thấy khóa "bật" trong khi
ứng dụng lặng lẽ bỏ qua nó. Lợi ích thật chỉ là bỏ một vòng 401 (ước lượng dưới 300 ms,
chưa đo) cho mỗi lần gọi LLM trong 60 giây — trong khi vòng lặp của **một** request đã
sẵn sàng xoay sang khóa kế tiếp, nên phần đắt của việc lặp lỗi trong cùng tác vụ đã
được chặn từ trước.

**Thay đổi.** Bỏ `KEY_COOLDOWN_SECONDS`, `_KEY_COOLDOWNS`, `_key_fingerprint`,
`_usable_api_keys`, `_cooldown_api_key`; `_resolve_api_keys` trả danh sách khóa đúng thứ
tự Admin nhập (không ẩn khóa nào), vòng xoay 401/403/429 trong từng request giữ nguyên.
Bỏ 2 test cooldown và một assert trong test xoay vòng.

**Cách làm đúng nếu sau này cần (chưa làm).** Đọc `Retry-After` của phản hồi thay vì
60 giây cố định, và lưu trạng thái theo từng khóa ở chỗ dùng chung — bảng DB (`llm_usage`
đã ghi lỗi quota theo route) hoặc Redis — để mọi worker đọc cùng một sự thật và
Quota Health thấy được lý do khóa bị bỏ qua.

**Đã chạy.** Backend `pytest backend/tests -q` trên DB local có `TEST_DATABASE_URL` —
**1202 passed, 0 skipped** (giảm đúng 2 test đã bỏ); `ruff` sạch.

**Chưa kiểm.** Chưa đo độ trễ thật khi khóa hỏng trên nhiều worker; con số dưới 300 ms là
ước lượng, không phải kết quả đo.

## 2026-12-03 — `errorDetail` ở mọi chỗ bắt lỗi của khu quản trị

**Vấn đề.** Trước đây chỉ thẻ nhà cung cấp (`LlmRouteCard`) dùng `errorDetail`; mọi chỗ
bắt lỗi khác vẫn gán thẳng `err.response?.data?.detail`. Lỗi 422 của FastAPI là mảng
object, nên một lần lưu sai định dạng (API key quá dài, giá sai kiểu) là React ném "Objects
are not valid as a React child" và mất luôn thông báo thật — ở cả form LLM chính, form cài
đặt HR, form dọn dữ liệu test lẫn các trang tài khoản/phòng ban/nhóm vị trí. Riêng
`QuotaHealth` còn không đọc `detail`, chỉ hiện một câu cố định.

**Thay đổi.**
- `admin/page.tsx` (12 chỗ: tải cấu hình, lưu/kích hoạt/hoàn tác cấu hình, kết nối thử,
  lưu nháp BGE, chọn chuỗi BGE, reranker, tắt BGE, duyệt/chọn LTR) và `HrSettings` (tải,
  lưu), `TestDataPurge`, `users`, `departments`, `job-families`: thay bằng
  `errorDetail(err, câu dự phòng)`.
- `QuotaHealth`: đổi `catch` trần thành `catch (err: any)` và hiện `detail` của máy chủ
  trước câu dự phòng — lần này có thêm thông tin, không chỉ đổi cách hiển thị.
- Câu dự phòng vẫn bọc `t(...)` như cũ nên bản dịch không đổi; `en.json` không sửa.

**Đã chạy.** Frontend `type-check` sạch, `eslint` sạch trên 7 file đã sửa, `test:i18n`
**6/6**, `test:unit` **296/296**. `grep -rn "data?.detail" src/app/admin` không còn dòng nào
ngoài `lib/apiError.ts`.

**Chưa kiểm.** Không thêm test mới: test chặn hiện có (`api-error.test.cjs`) chỉ đọc
`LlmRouteCard.tsx`, nên gỡ `errorDetail` ở các file còn lại sẽ **không** làm test đỏ —
chưa có kiểm ngược cho phần này. Không mở trình duyệt nên chưa thấy màn hình 422 thật;
backend không đổi nên không chạy lại pytest.

## 2026-12-03 — Tạm nghỉ khóa lỗi, tách lưu nháp, lỗi API đọc được

**Vấn đề.** (a) Khóa vừa bị 401/403/429 bị thử lại ngay ở tác vụ kế tiếp. (b) "Lưu thẻ"
của thẻ chính luôn kích hoạt ngay, nên một lỗi gõ trong ghi chú khóa cũng đổi chuỗi đang
chạy. (c) Lỗi 422 của FastAPI là mảng object; đưa vào Alert làm React ném "Objects are not
valid as a React child" và mất luôn thông báo thật.

**Thay đổi.**
- Xoay vòng: khóa bị từ chối được tạm nghỉ 60 giây trong tiến trình (`_KEY_COOLDOWNS`,
  hash SHA-256, không giữ plaintext); `_resolve_api_keys` bỏ khóa đang nghỉ nhưng nếu tất
  cả đang nghỉ thì vẫn thử đủ danh sách. Chỉ là bộ nhớ từng tiến trình — worker khác vẫn
  có thể thử lại, và cooldown mất khi restart.
- Thẻ chính có hai nút: "Lưu bản nháp" (tạo phiên bản, chuỗi đang chạy không đổi, không
  hỏi xác nhận) và "Lưu & kích hoạt" (hỏi xác nhận như cũ). Thẻ dự phòng vẫn "Lưu thẻ".
- `apiError.errorDetail` đọc `detail` dạng chuỗi hoặc ghép mảng 422 thành "trường: thông
  điệp"; thẻ nhà cung cấp dùng nó thay vì đưa mảng vào JSX.

**Đã chạy.** Backend `pytest backend/tests -q` trên DB trắng — **1204 passed, 0 skipped**;
`ruff` sạch. Frontend type-check/eslint sạch, `test:i18n` **6/6**, `test:unit` **296/296**
(7 test mới: 2 cooldown + 4 `api-error` + 3 `llm-card-save-split`). Kiểm ngược bốn lần,
mỗi lần đỏ đúng test: bỏ đánh dấu cooldown khi gặp 401; bỏ lọc khóa đang nghỉ; bỏ ghép
mảng 422; bỏ `activateNow` khỏi cờ kích hoạt.

**Chưa làm trong danh sách đề xuất.** (1) chốt migration `00047` trên CI/Supabase — việc
của người điều phối; local đã dựng DB trắng có migration này. (5) ngân sách/cảnh báo chi
phí — bảng `app_settings` chỉ lưu số nguyên ngày và UI ghi cứng đơn vị "ngày", cần quyết
định đơn vị USD và migration mới. (7) thẻ hoá LLM phụ — cần chốt thiết kế (BGE/LTR đã có
thẻ riêng). (8) UI audit thay đổi AI — cần endpoint đọc `audit_events` mới (hiện chỉ ghi).
(10) rà 390 px/bàn phím — chưa mở trình duyệt nên chưa kiểm.

## 2026-12-03 — Quản lý từng API key trên thẻ nhà cung cấp

**Vấn đề.** Ô API Key là một vùng nhiều dòng: muốn bỏ một khóa, đổi thứ tự hay tạm tắt
một khóa, Admin phải dán lại cả danh sách. Mọi khóa đều tham gia xoay vòng và không có
ghi chú nào để biết khóa thuộc project nào.

**Thay đổi.**
- Mỗi phần tử của `api_key_ciphertexts` có thể là object `{ciphertext, hint, label,
  enabled}`; chuỗi ciphertext cũ vẫn đọc được (khóa bật, không nhãn). Không cần migration:
  cột đã là JSONB và view công khai chỉ đếm phần tử.
- `/ai/config` nhận thêm `api_key_slots: [{reuse_index|value, label, enabled}]` (≤10, mỗi
  dòng đúng một nguồn): khóa đã lưu tham chiếu theo vị trí trong `reuse_config_id`, khóa
  mới nhập plaintext; gửi chung với `api_key`/`api_keys` bị 400; phải còn ít nhất một khóa
  bật; chỉ dùng lại được khi cùng Base URL.
- Kích hoạt giải mã kiểm tra mọi khóa và từ chối phiên bản chỉ có khóa tắt; khi xoay vòng
  chỉ dùng khóa bật. Active/list trả `api_key_slots` (hint/nhãn/bật, không ciphertext),
  `api_key_enabled_count`; hint theo khóa bật đầu tiên.
- Thẻ nhà cung cấp: mỗi khóa là một hàng có ghi chú, công tắc bật/tắt, nút lên/xuống/xóa
  và ô nhập chỉ cho khóa mới. Lưu thẻ gửi danh sách slot nên khóa cũ không bị gõ lại; ô
  dán cả danh sách bị bỏ.

**Đã chạy.** Backend `pytest backend/tests -q` trên DB trắng — **1202 passed, 0 skipped**;
`ruff` phạm vi CI sạch. Frontend `npm run type-check` sạch, `eslint` sạch, `test:i18n`
**6/6**, `test:unit` **289/289** (6 test mới trong `tests/api-key-slots.test.cjs`). Kiểm
ngược bốn lần, mỗi lần đỏ đúng test: bỏ lọc khóa tắt khi giải mã; ép mọi slot thành bật
khi lưu; bỏ kiểm "còn khóa bật"; bỏ `reuse_index` khỏi payload.

**Chưa kiểm.** Chưa mở trang trên trình duyệt nên chưa xem các hàng khóa thực tế (chưa
kiểm 390 px, chưa thử 10 khóa trên một thẻ). Chưa áp lên Supabase (không có migration
mới). Phiên bản cũ không có nhãn/hint từng khóa nên chỉ khóa đầu hiện hint.

## 2026-12-03 — Hoàn tác và so sánh hai phiên bản trong lịch sử LLM chính

**Vấn đề.** Lịch sử phiên bản chỉ có nút "Kích hoạt" cho mọi bản cũ. Sau khi lưu thẻ
(tạo phiên bản mới rồi kích hoạt), muốn quay lại bản trước phải tự tìm đúng dòng trong
danh sách tới 100 bản — không có dấu hiệu nào cho biết bản nào vừa bị thay thế. Muốn biết
hai bản khác nhau ở đâu (model, Base URL, giá, số khóa, chuỗi dự phòng) phải mở từng thẻ.

**Thay đổi.**
- `frontend/src/lib/llmVersionHistory.ts`: `latestUndoTarget` chọn bản bị tắt gần nhất
  (`disabled_at` lớn nhất; hòa thì bản tạo sau, rồi `config_id`), bỏ qua bản ACTIVE và bản
  nháp/dữ liệu cũ chưa từng chạy; `diffVersionSnapshots` dựng bảy dòng diff: nhà cung cấp,
  model, Base URL, giá vào, giá ra, số khóa, chuỗi dự phòng.
- Lịch sử phiên bản: hàng "Bản trước: … · tắt lúc …" kèm nút **Hoàn tác** (chỉ hiện khi có
  bản từng chạy); bấm thì hỏi xác nhận, kích hoạt lại đúng bản đó cùng chuỗi dự phòng đã
  lưu, và báo rõ tác vụ đang chạy giữ cấu hình đã ghim.
- Mỗi dòng có ô chọn **So sánh** (giữ tối đa hai bản); chọn hai bản thì hiện bảng so sánh
  cạnh nhau, dòng khác nhau được tô nền và đánh dấu "Khác", dòng giống ghi "Giống".
  Chuỗi dự phòng so theo `config_id` chứ không theo tên hiển thị, nên hai chuỗi khác nhau
  vẫn hiện "Khác" kể cả khi trùng tên.
- Không đổi API backend: danh sách `/v1/admin/ai/config` đã trả `enabled_at`, `disabled_at`,
  `fallback_config_ids`, `api_key_count`; chỉ thêm phần đọc các trường đó ở frontend.

**Đã chạy.** `npm run type-check` sạch; `npx eslint` hai file sửa sạch; `npm run test:i18n`
**6/6**; `npm run test:unit` **283/283** (thêm 6 test trong
`tests/llm-version-history.test.cjs`). Kiểm ngược hai lần, mỗi lần đỏ đúng test: bỏ điều kiện
"phải từng chạy" → test bản nháp/dữ liệu cũ đỏ; so chuỗi theo tên hiển thị thay vì
`config_id` → test chuỗi dự phòng đỏ.

**Chưa kiểm.** Chưa mở trang trên trình duyệt (API thật hay giả lập) nên chưa xem bảng diff
và nút hoàn tác thực tế, chưa kiểm bố cục 390 px. Chưa kích hoạt lại trên DB thật. Bản ghi
bị tắt trước khi có `disabled_at` không có hàng hoàn tác — vẫn dùng nút "Kích hoạt" trong danh sách.

## 2026-12-02 — Nhiều API key cho một nhà cung cấp, xoay vòng khi bị từ chối

**Vấn đề.** Mỗi phiên bản cấu hình chỉ giữ một `api_key_ciphertext`, nên một nhà cung cấp
có nhiều khóa (nhiều project, nhiều hạn mức) phải khai báo thành nhiều phiên bản trùng
Base URL. Khi khóa đầu hết hạn mức, tác vụ hỏng dù còn khóa khác dùng được.

**Thay đổi.**
- Migration `00047_multi_provider_api_keys.sql` thêm cột `api_key_ciphertexts JSONB` (tối đa
  10 phần tử), chuyển các khóa cũ vào danh sách và cập nhật view công khai thêm
  `api_key_count`; cột `api_key_ciphertext` cũ chỉ còn để đọc phiên bản trước migration.
- `POST /v1/admin/ai/config` nhận `api_keys: string[]` (mỗi dòng một khóa), vẫn nhận `api_key`
  cũ; gửi cả hai bị 400. Mỗi khóa được mã hoá Fernet riêng, giữ đúng thứ tự, hint hiển thị
  theo khóa đầu. `reuse_config_id` chép cả danh sách.
- Runtime trả thêm `api_key_count`; `active-config`, danh sách cấu hình và test kết nối đều
  đọc danh sách. Kích hoạt phiên bản kiểm tra giải mã được **mọi** khóa đã lưu.
- Gọi nhà cung cấp và nút "Test kết nối" dùng khóa đầu; gặp 401/403/429 thì thử khóa kế tiếp
  (ghi log `Rotating provider API key`), hết khóa mới trả lỗi.
- Thẻ nhà cung cấp: ô API Key thành nhiều dòng, helper hiện "Đã lưu N khóa ••••1234".

**Đã chạy.** Backend `pytest backend/tests -q` trên DB trắng (đã dựng lại để áp 00047) —
**1198 passed, 0 skipped**. Test mới: lưu 3 khóa giữ thứ tự + giải mã đúng + không lộ plaintext
+ `api_key_count` ở danh sách/active + dùng lại khóa; xoay vòng ở `test_provider_connection`
và ở `_call_llm` (401 khóa đầu → 200 khóa hai). Kiểm ngược ba lần, mỗi lần đỏ đúng test:
chỉ lưu khóa đầu, tắt xoay vòng ở Test kết nối, tắt xoay vòng ở lượt gọi thật.
`ruff` phạm vi CI sạch. Frontend: `npm run type-check` sạch, `eslint` sạch, `test:i18n` 6/6,
`test:unit` 277/277.

**Đã xem trên trình duyệt** (API giả lập): thẻ hiện "Đã lưu 3 khóa ••••9999", ô API Key nhiều
dòng một hàng, hàng nút vẫn thẳng giữa hai thẻ — `preview-shots/multi-key-1440.png` (không commit).

**Chưa kiểm.** Chưa gọi nhà cung cấp thật nên chưa xác nhận xoay vòng ngoài đời; chỉ xoay khi
401/403/429, không xoay khi 5xx/timeout. Chưa áp migration lên Supabase — số `00047` là số trống
kế tiếp sau `00046`, cần người điều phối xác nhận trước khi gộp. Chưa bấm Lưu thẻ thật trên UI,
chưa thử 390 px cho ô nhiều dòng.

## 2026-12-02 — Thẻ nhà cung cấp LLM sửa tại chỗ, thay cho chuỗi chỉ đọc

**Vấn đề.** Chuỗi nhà cung cấp đang chạy chỉ hiển thị để đọc. Muốn đổi model, Base URL,
giá hay khóa của một nhà cung cấp, người dùng phải cuộn xuống form, tạo một bản nháp mới,
rồi quay lại hộp "Dự phòng & phê duyệt" để chọn nó thay chỗ bản cũ. Ba bước rời rạc cho
một thay đổi nhỏ, và rất dễ lưu xong mà quên thay vào chuỗi.

**Thay đổi.**
- Mỗi nhà cung cấp trong chuỗi là một thẻ sửa được tại chỗ (`LlmRouteCard.tsx`): tên +
  chip "Chính"/"Dự phòng N" + công tắc bật/tắt, Model, Base URL, API Key, "Tham số nâng cao"
  (temperature và giá vào/ra mỗi triệu token), nút "Test kết nối", "Lưu thẻ"; thẻ dự phòng có
  thêm "Thứ tự: Lên/Xuống".
- "Lưu thẻ" vẫn tạo phiên bản mới (cấu hình bất biến, tác vụ đã ghim không đổi), nhưng tự thay
  đúng vị trí trong chuỗi; nếu là thẻ chính thì kích hoạt luôn. Sửa thẻ chính giữ nguyên chuỗi
  dự phòng đang chạy thay vì xóa trắng.
- Công tắc và Lên/Xuống gọi endpoint mới `POST /v1/admin/ai/chain`: chỉ sửa mảng
  `fallback_config_ids` của phiên bản ACTIVE, validate tối đa 3 route, không trùng nhau, không
  trùng nhà cung cấp chính, id phải tồn tại; ghi audit `UPDATE_AI_CHAIN`.
- Phiên bản đã lưu nhưng chưa nằm trong chuỗi có nút "Thêm vào chuỗi" trong lịch sử, để bật lại
  một nhà cung cấp vừa tắt.
- Form "Khai báo LLM chính" cũ gấp vào accordion **Nhà cung cấp chưa có trong chuỗi** (mở ra khi
  cần thêm nhà cung cấp mới), nên phần đầu tab chỉ còn chuỗi đang chạy và lịch sử.

**Đã chạy.**
- Backend: `pytest backend/tests -q` với `TEST_DATABASE_URL` trỏ DB local trắng — **1195 passed,
  0 skipped**. Test mới `test_admin_can_toggle_and_reorder_active_fallback_chain` phủ đổi thứ tự,
  bớt route, trùng id (422), id không tồn tại (400), trùng nhà cung cấp chính (400), chuỗi giữ
  nguyên khi yêu cầu sai, nội dung phiên bản không bị sửa, HR bị 403.
- Kiểm ngược hai lần, mỗi lần đều đỏ đúng test đó: bỏ `_validate_llm_fallbacks` và bỏ câu UPDATE.
- `ruff check --select F,B023,PLR0124,PLW0602 backend/` sạch.
- Frontend: `npm run type-check` sạch; `npx eslint` ba file đã sửa sạch; `npm run test:i18n` 6/6;
  `npm run test:unit` 277/277.

**Đã xem trên trình duyệt** (dev server + API giả lập, 1440 px và 390 px): thẻ Chính và hai thẻ
Dự phòng xếp lưới hai cột, ô nhập thẳng hàng, công tắc và chip không tràn; ở 390 px không có
cuộn ngang (`scrollWidth - clientWidth = 0`). Accordion "Nhà cung cấp chưa có trong chuỗi" đóng
sẵn. Ảnh: `preview-shots/final-cards-1440.png`, `preview-shots/final-cards-390.png` (không commit).

**Chưa kiểm.** Chưa bấm "Lưu thẻ"/công tắc với backend thật (API giả lập chỉ trả 200), nên chưa
xác nhận luồng tạo phiên bản mới rồi thay chỗ chạy end-to-end trên UI. Chưa làm nhiều API key cho
một nhà cung cấp: backend vẫn chỉ lưu một `api_key_ciphertext`, thẻ dùng một ô khóa và
`reuse_config_id` khi Base URL không đổi. Chưa thử bàn phím/trình đọc màn hình.

## 2026-12-02 — Tách giao diện khai báo LLM chính và LLM phụ

**Vấn đề.** Tab "LLM" gộp bốn cảnh báo dài, chuỗi provider, form khai báo, giá, dự phòng,
lịch sử và chi phí vào một cột; BGE và LTR lại nằm ở tab riêng nên người dùng không thấy
chúng đều là model phụ và không liên quan tới chuỗi chính. Khi cần sửa một trường, mắt phải
quét qua toàn bộ trang.

**Thay đổi.**
- Tab `LLM` đổi thành **LLM chính**, chia thành ba bước có nhãn số: (1) chuỗi đang chạy,
  (2) khai báo LLM chính, (3) lịch sử phiên bản. Cảnh báo theo ngữ cảnh (thiếu khóa mã hóa,
  ALLOW_EXTERNAL_API, cấu hình không hợp lệ) được dời xuống ngay trên form thay vì bốn alert
  chồng nhau ở đầu tab; phần còn lại gộp thành một câu chính sách duy nhất.
- Form khai báo được chia thành ba khung có viền: **Kết nối nhà cung cấp**, **Giá token**,
  **Dự phòng & phê duyệt**. Ba đoạn giải thích vận hành dài gom vào mục gấp được **Lưu ý vận hành**.
- BGE/reranker và LTR gộp vào một tab **LLM phụ**, mỗi phần một khung có dải màu bên trái,
  nhãn dịch vụ (BGE/LTR) và chip trạng thái ON/OFF đọc từ dữ liệu đã tải.
- Không đổi hành vi nào: mọi nút, điều kiện bật/tắt, xác nhận phê duyệt và API giữ nguyên.

**Đã chạy.** `npm run type-check` sạch; `npx eslint src/app/admin/page.tsx` sạch;
`npm run test:i18n` 6/6; `npm run test:unit` 277/277.

**Đã xem trên trình duyệt** (1440 px và 390 px; API giả lập qua chặn request, dữ liệu có tên
nhà cung cấp/model dài để thử xuống dòng). Ba chỗ lệch đã sửa:
- Dòng dự phòng bị tách nút: "Lên" nằm cuối dòng chữ còn "Xuống/Xoá" rơi xuống dòng dưới. Gom ba
  nút vào một khối không co, cho phần chữ `flex: 1 1 240px` + `overflowWrap: anywhere` — nay cả cụm
  nút xuống dòng cùng nhau, cả ở LLM chính và route BGE.
- "Mẫu nhanh" để nhãn chung dòng với nút nên chỉ một nút nằm lại dòng đầu. Tách nhãn thành dòng
  riêng, ba nút nằm chung một hàng.
- Lịch sử phiên bản gộp trạng thái vào chuỗi dài "provider · model · trạng thái" nên câu bị bẻ giữa
  từ. Trạng thái thành chip riêng bên phải, phần tên provider/model tự xuống dòng trong phần còn lại.

Đo bằng `getBoundingClientRect`: sáu ô trong "Kết nối nhà cung cấp" thẳng hàng theo cặp (cùng `y`),
ô phải nhất cách mép khung 16 px — không tràn; chip số "1"/"2" cách tiêu đề đúng 8 px ở 390 px.
Ảnh chụp toàn trang ở chế độ preview bị lệch do ghép khung hình, nên kết luận dựa trên ảnh viewport
và số đo DOM, không dựa trên ảnh full-page.

**Chưa kiểm.** Chưa bấm Lưu/Kích hoạt thật vì API là giả lập; chưa thử bàn phím, trình đọc màn hình
hay trình duyệt khác. Không thêm test UI mới vì thay đổi thuần bố cục; test hiện có không tham chiếu
tên tab cũ.

## 2026-12-01 (6) — Tách tab Tiếp nhận CV, gọn menu, thu gọn được thanh trái

Ba yêu cầu giao diện, cùng một lượt vì đều đụng khung điều hướng.

### 1. Tab "Danh sách ứng viên" không còn là chỗ tiếp nhận CV

Tab số 2 của trang Position mở đầu bằng `CVIntakePanel` — khung kéo-thả tệp — rồi
mới tới bốn ô số liệu và một nút sang trang xếp hạng. Nhãn tab nói "Danh sách ứng
viên" nhưng thứ đầu tiên nhìn thấy là chỗ nhận tệp, còn **danh sách thật** nằm ở
`/positions/[id]/applicants` (một trang riêng 1793 dòng có bộ lọc, chọn nhiều,
shortlist). Hai chỗ khác nhau, một cái tên.

**Không nhúng danh sách vào tab.** Chép bảng đó vào trang Position là tạo hai bản
sao của cùng một nghiệp vụ, và chúng lệch nhau ngay lần sửa đầu tiên — đúng loại
lỗi mà dự án này đã gặp với ngưỡng phủ (0.7 viết ở hai nơi).

**Thay đổi:**
- Tab 2 chỉ nói về hồ sơ **đang có**: bốn ô số liệu + nút "Mở danh sách ứng viên".
  Chưa có hồ sơ nào thì mời sang tab tiếp nhận (trước đây dẫn tới danh sách rỗng).
- Tab 5 mới — "Tiếp nhận CV" — chứa `CVIntakePanel`, cảnh báo khi chưa đủ điều
  kiện nhận, cảnh báo số hồ sơ đang bóc tách, và lối sang danh sách.
- `scrollToIntake` (nút "Nhận CV" ở đầu trang) mở tab 5.
- `TAB_SLUGS` thêm `intake` **ở cuối** chứ không chèn vào giữa: index là một phần
  của giao ước URL, chèn giữa làm mọi liên kết đã chia sẻ trỏ sai tab. Ánh xạ
  ngược đổi từ object viết tay sang `TAB_SLUGS.indexOf` để không thành bản sao.
- Backend `next_action` cho `UPLOAD_CV` đổi từ `tab=applications&intake=1` sang
  `tab=intake`.
- Liên kết cũ `?tab=applications&intake=1` **vẫn chạy**: tham số `intake=1` nay
  mở tab 5. Không sửa thì link đã chia sẻ rơi vào trang không có chỗ tải tệp.

### 2. Bỏ hai mục demo khỏi menu

Bỏ `Email offline (demo)` → `/email-demo` và `Talent Pool (demo)` →
`/talent-pool-demo`. Giữ `Talent Pool` (`/talent-pool`) và `Gmail thử nghiệm`
(`/gmail-test`) — cái sau là công cụ **thật** (gọi Gmail API, có nhánh spam/mã
độc/tiếp nhận), không phải mock.

**Chưa xoá file** của hai trang demo. Chúng không còn lối vào nào từ giao diện,
nhưng xoá trang là việc riêng và cần biết có ai đang mở bằng URL trực tiếp;
quyết định đó để người dùng chốt.

### 3. Thanh menu trái thu gọn được

Nút mũi tên ở đáy menu (cạnh phần bản quyền) chuyển giữa đủ chữ (260px) và rail
icon (72px). Trạng thái nhớ qua `localStorage` (`hra_sidebar_collapsed`).

Ba chi tiết đáng ghi lại:
- **Drawer mobile không thu gọn.** Nó che nội dung nên không có lý do tiết kiệm
  chỗ; dùng chung một cờ cho hai drawer là cách để menu điện thoại mất nhãn.
- **Nhãn nhóm đổi thành đường kẻ** khi ở rail. Chữ "Công việc tuyển dụng" ở 72px
  bị cắt thành dấu chấm lửng vô nghĩa; đường kẻ giữ nhịp phân nhóm mà không giả
  vờ có chữ.
- **`Header` phải co theo.** Nó đặt `width: calc(100% - DRAWER_WIDTH)`, nên nếu
  chỉ thu hẹp Drawer thì header rộng ra khỏi màn hình. Nay Header nhận
  `sidebarCollapsed` và tính lại cả `width` lẫn `ml`.

Đọc `localStorage` trong `useEffect` chứ không ở giá trị khởi tạo `useState`: chạy
ở đó sẽ làm HTML server khác HTML client ngay lần đầu (hydration mismatch) và menu
nhảy từ rộng sang hẹp sau khi tải.

**Kiểm thử.** Backend 918 passed / 220 skipped. Frontend `test:unit` 277 passed,
`test:i18n` 6/6 (thêm 7 khoá mới), `tsc --noEmit` sạch, `eslint` sạch trên bốn
file đã sửa.

**Chưa kiểm.** Chưa chạy e2e cục bộ (sandbox không có Chromium) — dựa vào job e2e
của CI. Chưa chụp màn hình để xem rail ở 1280px.

## 2026-12-01 (5) — Hồ sơ trượt must-have vẫn được xếp hạng

Người dùng chấm lại 3 CV và báo: "vẫn dính HR xác minh cả 3, chưa đảm bảo yếu tố
automatic matching và ranking". Kiểm dữ liệu production thì cả 3 **không** phải
`NEEDS_HR_VERIFICATION` mà là `POSSIBLE_MISMATCH` (coverage 0.89/0.92/0.92, đều
trên ngưỡng 0.7). Nhưng `rank_applications` bỏ hẳn trạng thái đó khỏi việc gán
`rank_number`, nên chạy lại hàm xếp hạng với đúng 3 trạng thái ấy cho ra:

    0/3 có số thứ hạng → bảng xếp hạng TRỐNG HOÀN TOÀN

Đó mới là lỗi người dùng thấy: một vị trí có ứng viên mà không ai có thứ hạng.

**Vì sao luật cũ ra đời và vì sao nó sai.** Commit `cbaa6a6` (30/11) cố ý không
gán hạng cho `POSSIBLE_MISMATCH`: "điểm thường 0 nên nó nằm cuối danh sách — đúng
chỗ không ai quay lại xem, nên một lần loại oan ở đó không có cơ chế nào phát
hiện". Lập luận đúng khi nhìn **một** hồ sơ. Nó bỏ sót ca **cả một đợt** cùng
trượt: mỗi CV trượt một tiêu chí khác nhau, không CV nào có hạng, và không ai
đọc được gì từ một bảng rỗng — kể cả biết rằng đó là do luật này.

**Thay đổi.** `rank_number` chỉ còn phụ thuộc `coverage >= MIN_EVIDENCE_COVERAGE`
và `status != NOT_ASSESSED`. Thứ tự vẫn giữ nguyên `status_order` sẵn có
(`MEETS_MANDATORY` → `NEEDS_HR_VERIFICATION` → `POSSIBLE_MISMATCH`), nên hồ sơ
lệch luôn nằm sau mọi hồ sơ sạch. Cái bảo vệ chống "loại oan nằm cuối không ai
thấy" nay là **nhãn**, không phải sự vắng mặt: `has_mismatch` vẫn đi kèm từng
dòng và giao diện vẫn hiện "Có dấu hiệu miss-match".

**Giữ nguyên.** Hồ sơ chưa chấm và hồ sơ dưới ngưỡng phủ vẫn không có hạng (test
riêng khoá ranh giới này). Hàng đợi rà soát của HR vẫn nhận `POSSIBLE_MISMATCH`.

**Đã cân nhắc và loại: hạ `NO_MATCH` thiếu trích dẫn xuống `UNCLEAR`.** Đọc lý do
`NO_MATCH` của Billy Chen ("No mention of SQL...", "No mention of unit tests...")
thì tưởng mô hình vi phạm quy tắc 4 của prompt ("NO_MATCH requires a verbatim
quote"). Nhưng đếm trên dữ liệu: **18 `evidence_items` cho 21 tiêu chí**, khớp
đúng 3 dòng `UNCLEAR` — nên mọi dòng `NO_MATCH` đều có trích dẫn, và trích dẫn
đã được kiểm từng ký tự (`processor.py:1647`: không khớp thì hạ `UNCLEAR` + gắn
`evidence_unverifiable`). Thêm nữa, `absence_check.py` được viết **có chủ ý** để
biến "CV không nhắc tới" thành `NO_MATCH` sau khi đối chiếu toàn văn CV; một chốt
chặn như vậy hoàn nguyên chính nó. Đã thử, thấy sai, đã rút lại.

**Kiểm thử.** Backend suite 918 passed / 220 skipped (trước: 918). Test đổi:
`test_possible_mismatch_never_gets_a_rank_number` →
`test_possible_mismatch_is_ranked_but_after_every_clean_application`, thêm
`test_a_whole_batch_of_mismatches_still_produces_a_ranking` (đúng 3 CV thật) và
`test_an_unassessed_application_still_gets_no_rank`. ruff sạch; `tsc --noEmit`
sạch (frontend không tự tính thứ hạng, chỉ hiển thị).

**Chưa kiểm.** Chưa chấm lại 3 CV trên production sau khi sửa — bảng xếp hạng
thật chỉ đổi sau một lượt chấm mới hoặc một lần publish lại.

## 2026-12-01 (4) — Chi phí mỗi lần chấm (migration 00045)

Đề xuất #7 cuối cùng. Trước đó `llm_usage_attempts` không có cột nào nối một lần gọi nhà
cung cấp với việc nghiệp vụ đã sinh ra nó, nên trả lời được "tháng này tốn bao nhiêu" nhưng
không trả lời được "một lần chấm tốn bao nhiêu" — câu hỏi duy nhất khiến người ta đổi cấu
hình AI.

**Quyết định quan trọng nhất: cột UUID, CỐ Ý không có khoá ngoại.** `llm_usage_attempts`
không bao giờ bị purge hay retention xoá (đã kiểm: không câu lệnh nào trong
`test_data_purge.py` hay `retention.py` nhắc tới bảng này). Nghĩa là mọi giá trị đặt vào đây
sẽ sống lâu hơn thứ nó trỏ tới. `ON DELETE CASCADE` sẽ xoá số liệu về **tiền đã tiêu thật**
mỗi khi một assessment bị xoá — báo cáo chi phí sẽ hụt đúng những tháng có nhiều yêu cầu xoá
dữ liệu, và không ai biết là đã hụt. Khoá ngoại thường còn có thể chặn chính luồng purge.
Vì vậy: id mồ côi sau khi purge là hành vi **mong muốn** — bản ghi chi phí vẫn đúng về số
tiền, chỉ không còn trỏ tới hồ sơ nào. Đã ghi lý do này trong migration và trong `COMMENT ON
COLUMN`, để người sau không "sửa" nó thành FK.

**Cả `operation_id`, không chỉ `assessment_id`.** `assessment_id` chỉ tồn tại với capability
ASSESSMENT. `CV_PROCESSING` và `CRITERIA_GENERATION` cũng gọi LLM và cũng tốn tiền nhưng
không có assessment nào để bám vào. `operation_id` có mặt cho mọi capability và đã nằm trên
`assessment_runs`.

**Ngữ cảnh đi qua `ContextVar`, không qua tham số.** `record_attempt` được gọi từ đúng một
chỗ trong `llm_client`, sâu trong đường gọi, và không biết gì về nghiệp vụ. Worker đặt
`operation_id` ngay sau khi claim, rồi bổ sung `assessment_id` khi run ra đời; `finally` reset
cả hai. Hai thời điểm đặt là lý do ngữ cảnh là một dict chứ không phải hai biến — tách biến
thì phải nhớ hai lần reset, và một lần quên là lượt chấm sau thừa hưởng id của lượt trước.
Chỉ **hai** khoá đã định được chép sang bảng, không chép nguyên dict: ngữ cảnh là chỗ rất dễ
lọt dữ liệu cá nhân vào bảng telemetry.

**Ba trạng thái chi phí phải khác nhau.** Không có bản ghi usage (dòng cũ, hoặc chấm chưa
xong) ⇒ `None` ⇒ giao diện hiện `—`. Chấm toàn bằng RULE, không gọi LLM lần nào ⇒ chi phí
thật là `$0`. Có lần gọi nhưng chưa nhập giá ⇒ tổng là con số **thiếu**, hiện kèm
`2/3 lần gọi chưa có giá`. Gộp "không rõ" với `0` sẽ làm báo cáo trông rẻ hơn thực tế mà
không ai phát hiện, vì cả hai đều là một con số.

**Một lỗi tôi tự gây ra.** Khi reverse-check, tôi chạy `git checkout app/services/llm_usage.py`
để gỡ bản tiêm lỗi — lệnh đó xoá luôn **toàn bộ code mới** của chính file đang sửa, vì file
chưa được commit. Tôi phát hiện ngay khi `grep` trả 0, và viết lại. Bài học: khi tiêm lỗi để
kiểm test, phải `cp` bản sao rồi `cp` trả lại, không dùng `git checkout` trên file chưa
commit.

**Kiểm thử.** 1136 pass (+6). Reverse-check: thay `link = usage_link_context.get()` bằng `{}`
⇒ 3 test đỏ (gắn đúng, không dính sang lượt sau, và đường LLM thật). Đổi "không có bản ghi"
thành `0.0` ⇒ test ba trạng thái đỏ đúng assertion. Chạy thật qua HTTP với DB có dữ liệu:
`cost_usd 0.0035`, `2/3 lần gọi chưa có giá`. e2e thêm hai dòng mock và kiểm cả `$0.25` lẫn
`1/3 lần gọi chưa có giá`, chọn dòng theo nội dung chứ không theo vị trí.

**Chưa kiểm.** Migration mới chỉ áp trên DB test cục bộ, **chưa** áp lên Supabase production
(`myrymlqdbyqmpynesiwk`). Giao diện chưa render trong trình duyệt (sandbox không có
Chromium); bài e2e sẽ chứng minh trên CI.

## 2026-12-01 (3) — Cảnh báo bất thường và chất lượng theo model/prompt

Làm #4 và #5. Bỏ #6: dự án không triển khai self-host, nên nhánh fallback Metrics API v1
sẽ là code chết — không có deployment nào đi qua nó.

**#5 — chất lượng theo model và prompt, đo bằng việc HR phải sửa máy.**
Đề xuất ban đầu nói dùng `observationModelName`/`observationPromptVersion` của Langfuse.
Đọc lại schema SDK 4.18.0 thì hai dimension đó **có** trên view `scores-numeric`, đúng như
đề xuất — nhưng không dùng được ở đây: span `hra.assessment` không truyền `model=`, và
`observationPromptVersion` lấy từ prompt object của Langfuse (LF-5, đã quyết không làm).
Đọc PostgreSQL vừa đúng hơn vừa không phụ thuộc `LANGFUSE_ENABLED`.

Quan trọng hơn: `evidence_coverage` hay `llm_decided_count` là số **máy tự tính về chính
nó**. Một model trả lời tự tin hơn sẽ đẩy chúng lên mà không tốt hơn. Thước đo duy nhất
không tự khen là `hr_criterion_verdicts` — HR có sửa kết luận của máy hay không, với
`machine_outcome` và `decided_outcome` chép lại đúng lúc quyết định. Đó là thứ module
`ai_quality_breakdown` đếm, theo `(model, prompt_version)`.

Chi tiết dễ sai: nâng/hạ cấp dùng `OUTCOME_RANK` **nhập** từ `hr_verdicts`, không chép
lại thứ tự vào SQL — hai bản sao của luật đó là cách chắc nhất để trang này nói khác API
về cùng một thay đổi. Tỷ lệ trả kèm `reviewed_criteria`, và `small_sample` bật dưới 20
tiêu chí; giao diện hiện cảnh báo đó **ngay cạnh** con số phần trăm, vì một dòng ghi chú
riêng thì coi như không có.

**#4 — cảnh báo bất thường, với ngưỡng cố ý "chậm".**
Ràng buộc quyết định thiết kế: hệ thống này có rất ít assessment mỗi ngày (đo được: 2 một
ngày). Với cỡ mẫu đó, phép so sánh ngây thơ báo động liên tục — 3 tiêu chí, 1 lần sửa là
"33%, tăng 33 điểm"; một hôm không lỗi hôm sau có lỗi là "tăng từ 0%". Cảnh báo sai thường
xuyên còn tệ hơn không cảnh báo, vì Admin sẽ học cách bỏ qua và lần báo thật bị bỏ qua cùng.

Ba ngưỡng phải cùng đúng: đủ mẫu ở **cả hai** cửa sổ (10), chênh tuyệt đối ≥10 điểm phần
trăm, chênh tương đối ≥50%. Hệ quả là nó **sẽ bỏ sót** thay đổi thật — đây là lựa chọn có
ý thức, và là lý do mỗi phát hiện kèm số mẫu, `thresholds`, và một `note` nói thẳng rằng
thay đổi nhỏ sẽ không xuất hiện. "Không đủ dữ liệu" là một câu trả lời thật, hiện ra chứ
không bị ẩn đi (ẩn đi thì đọc thành "ổn"). Độ trễ dùng ngưỡng tương đối, không dùng "điểm
phần trăm" — sai đơn vị.

Hai cửa sổ **bằng nhau** (`days` gần nhất so với `days` ngay trước); so 7 với 30 ngày thì
mọi tỷ lệ đều lệch chỉ vì thời gian dài hơn.

**Một lỗi tôi tự gây ra và đã sửa.** Test mới để lại `assessment_runs` giữa các bài test.
`seed` chỉ TRUNCATE `positions`, còn worker (`_process_pending_operations`) nhặt operation
PENDING **cũ nhất trong toàn DB**, và có bài chạy worker trong subprocess — nên
`test_process_crash_releases_lock...` đỏ. Tôi đã sai một lần khi đoán "flaky có sẵn": chạy
trên HEAD sạch là 122 passed, có tôi là 1 failed. Sửa: dữ liệu giả dùng operation
`DELETION` (hợp lệ theo CHECK nhưng ngoài tập capability worker nhặt). Sau đó
127 passed, 5/5 lần lặp xanh.

**Kiểm thử.** 1130 pass (+13). Reverse-check có chủ đích: hạ cả ba ngưỡng về 0 ⇒ 3 test
ngưỡng đỏ; đếm mọi dòng đã xem là "đã sửa" ⇒ test đếm đỏ đúng `4 == 3`. Endpoint chạy thật
qua HTTP với JWT và DB có dữ liệu: cảnh báo bắn đúng `8.3% → 45.8% (mẫu 12 → 24)`, bảng
cho hai dòng `gpt-4o-mini` 41.7% và `gpt-4o` mẫu nhỏ. OpenAPI 145 path.

**Chưa kiểm — và đây là chỗ yếu nhất.** Sandbox này **không chạy được Chromium**: chặn
CDN của playwright, và binary npm thiếu `libnss3`. Vì vậy giao diện chưa được render lần
nào. Tôi viết `ai-quality-breakdown.e2e.cjs` (mock `/v1`, nhóm GREEN) để CI — nơi có
Chromium — chứng minh nó render; tôi **chưa thấy bài đó xanh**. Đã kiểm thay thế bằng cách
chạy chính logic định dạng trong Node trên dữ liệu thật: chuỗi sinh ra khớp từng ký tự
những gì e2e khẳng định. Nếu CI đỏ ở bài này thì lỗi nằm ở chỗ tôi chưa nhìn thấy được.

## 2026-12-01 (2) — Danh sách assessment cho Admin; nhãn môi trường ghi lúc chấm; và ba đề xuất không đúng thực tế

Rà 8 đề xuất Langfuse còn lại. Làm 2, bác 3 vì **kiểm tra dữ kiện cho thấy chúng không đúng**, giữ 3 ở dạng ghi nhận.

**Đã làm — danh sách assessment gần đây (`GET /v1/admin/ai-observability/assessments`).**
Tab "Chất lượng AI" chỉ có số tổng hợp, nên p95 xấu mà Admin không có đường tới trace cụ
thể. Endpoint đọc PostgreSQL, **chỉ liên kết lấy từ snapshot**: trang này phải mở được khi
Langfuse chết, vì đó chính là lúc cần chẩn đoán nhất. Bảng trong tab nằm **ngoài** khối
`data?.available` đúng vì lý do đó, mỗi dòng có nút "Mở trace" tái dùng `trace_url()` và
chỉ hiện khi có id. Không trả tên ứng viên hay nội dung CV — chỉ id, thời điểm, model,
điểm, cờ.

**Đã làm — nhãn môi trường ghi lúc chấm.** `langfuse_environment` được worker ghi vào
`provider_model_snapshot` cạnh `langfuse_trace_id`, và API trả **giá trị đã ghi** thay vì
suy từ cấu hình hiện tại. Đổi `LANGFUSE_ENVIRONMENT` sau đó không làm nhãn của trace cũ
đổi theo — nếu suy lại thì nhãn sẽ nói sai về đúng thứ người ta đang chẩn đoán, và sai im
lặng vì cả hai giá trị đều là chuỗi hợp lệ. Nhân tiện gom biểu thức environment (trước đó
viết lại ở **hai** chỗ trong `langfuse_observability.py`) thành một hàm `environment()`.

**Bác — "xoá trace id khi purge/retention".** Đề xuất nói `langfuse_trace_id` "nằm vĩnh
viễn trong snapshot kể cả sau khi purge". Không đúng: cả `test_data_purge` (scope CV) và
`retention` đều `DELETE FROM app_private.assessment_runs`, và trace id nằm trong cột của
chính bảng đó — nó bị xoá cùng. Không có trace mồ côi để dọn. Việc duy nhất còn lại là
xoá trace **phía Langfuse**, mà API xoá trace là tuỳ chọn của deployment và cần quyết định
riêng; không làm khi chưa có yêu cầu.

**Bác — "khoá hành vi trace id thuộc đúng lần chấm khi chấm lại/copy review".** Kiểm
`assessment_recompute` và `copy_latest_reviews_to_results`: không đường nào chép
`provider_model_snapshot`. Chấm lại tạo run mới, `provider_snapshot` dựng từ đầu, nên
trace id không thể bị mang sang. Rủi ro đề xuất mô tả không tồn tại trong mã hiện tại.
Giữ lại ở đây làm ghi nhận: nếu sau này có ai thêm đường "chép snapshot", đây là thứ phải
kiểm.

**Hoãn có lý do — chi phí mỗi lần chấm trên hồ sơ (#7).** Đề xuất đúng: `llm_usage_attempts`
**không có** cột nào liên kết tới assessment hay operation (đã đọc schema thật). Cần
migration + truyền ngữ cảnh qua `ContextVar` + đổi `record_attempt`. Rẻ hơn đề xuất mô tả
(chỉ một chỗ gọi `record_attempt`), nhưng vẫn là thay đổi schema — để thành việc riêng.

**Hoãn có lý do — fallback Metrics API v1 (#6).** `doc/LANGFUSE_IMPLEMENTATION_PLAN.md`
ghi SDK dòng v4 chọn "để tương thích với self-host v3.63+" và LF-4 ưu tiên self-host. Nếu
đúng vậy thì Metrics API v2 không tồn tại trên deployment đích và tab sẽ luôn
`available=false`. Đây là việc thật, nhưng phải biết chắc đích là v3 trước khi viết —
nếu không thì thành code chết.

**Không làm — #4 (dải bất thường), #5 (chất lượng theo model/prompt).** Cả hai đều hợp lý
nhưng là tính năng mới, không phải phần còn thiếu của tích hợp hiện có. #5 đường (b) đáng
làm nhất vì không phụ thuộc Langfuse, nhưng cần chốt "tốt hơn" đo bằng gì — và hiện chưa
có golden set.

**Kiểm thử.** 1117 pass (+4). Reverse-check: đổi endpoint sang suy environment từ cấu hình
⇒ test tích hợp đỏ đúng assertion về nhãn. ruff bộ CI, tsc, eslint, i18n 6/6 sạch.
Endpoint mới: OpenAPI 143 path.

**Chưa kiểm.** Bảng mới chưa xem trong trình duyệt. Chưa có project Langfuse thật nên nhãn
môi trường mới chỉ được kiểm bằng dữ liệu dựng trong test.

## 2026-12-01 — Rà soát Langfuse: một lỗi thật, và một "bản sửa" của tôi hoá ra là lỗi

Rà soát phần freebuff vừa hợp nhất, rồi rà lại chính bản sửa của mình. Kết quả:
**một lỗi thật, và một lần tôi sửa đúng thành sai.**

**Lỗi thật — `NaN` từ Langfuse làm endpoint trả 500.** `_metric` dùng
`float(row[key])` trong `try/except (TypeError, ValueError)`. Nhưng `"NaN"` và
`"Infinity"` đều **đọc được** thành float nên không lọt vào `except`; chúng đi thẳng ra
`JSONResponse`, nơi FastAPI từ chối (`Out of range float values are not JSON compliant`).
Một phép tổng hợp rỗng bên Langfuse phá đúng lời hứa "tab Admin mở được dù Langfuse sập".
Sửa: `_metric` chỉ trả số hữu hạn, còn lại `None` (giao diện hiện `—`).

**Tôi đã sửa sai — và đây là phần đáng ghi nhất.** Tôi kết luận truy vấn nhóm theo ngày
sai vì dùng `{"field": "timestampDay"}` trong `dimensions`, và đổi sang
`timeDimension: {granularity: "day"}`. Căn cứ: một bản tài liệu liệt kê dimension của
Metrics API — nhưng đó là bảng của **v1**, và nó không có `timestampDay`.

Sai. Schema trong `langfuse==4.18.0` cài trong repo này liệt kê `timestampDay` là
dimension hợp lệ của view `scores-numeric`, mô tả "Day in YYYY-MM-DD format", và kết quả
nhóm theo dimension trả về đúng tên dimension đó. **Bản gốc của freebuff đúng.** Tôi đã
hoàn nguyên truy vấn và giữ lại phần đọc chịu lỗi (`timestampDay` trước,
`time_dimension` sau) để một thay đổi phía Langfuse không làm bảng trống im lặng.

Bài học cụ thể: khi cần biết một API nhận gì, đọc **schema của SDK đã cài** — nó được
ghim đúng phiên bản đang chạy — trước khi tin một trang tài liệu có thể đã lỗi thời. Và
một "bản sửa" không có kiểm chứng độc lập chỉ là một giả định khác, đắt hơn giả định cũ.

Test của tôi cũng sai theo: nó khoá giả định `timeDimension` và một stub trả về
`time_dimension`. Đã thay bằng test đọc thẳng schema SDK (`timestampDay` phải có mặt)
và một test cho nhánh dự phòng.

**Đã kiểm và không có lỗi** (ghi lại để khỏi rà lại): `trace_url` escape đúng cả project
id và trace id, trả `None` khi thiếu host/project id; quyền xem link đúng (ADMIN có
`hr_access` ⇒ `update_status` ⇒ nhận link; người xem qua shortlist thì không); hai
endpoint trả hồ sơ dùng hai khoá quyền khác tên nhưng tương đương; `environment` gửi lên
và lọc xuống cùng một biểu thức; endpoint là `def` nên FastAPI chạy trong threadpool;
`trace_id` của wrapper trả `None` (không rơi sang trace khác) khi span thiếu thuộc tính;
filter `"starts with"`/`"any of"`/`stringOptions` đúng schema.

**Kiểm thử.** 1113 pass. Reverse-check: bỏ `isfinite` ⇒ test `NaN` đỏ kèm đúng
`ValueError` của FastAPI. ruff bộ CI, tsc, eslint, i18n 6/6 sạch.

**Chưa kiểm.** Chưa có project Langfuse thật nên chưa đối chiếu với phản hồi thật lần
nào. Nếu self-host là Langfuse v3 thì Metrics API v2 không tồn tại (404) ⇒ tab hiện
"không đọc được", đúng fail-open nhưng là giới hạn thật.

## 2026-11-30 (4) — Quy tắc vắng mặt chưa từng chạy; trích dẫn khớp lỏng nói ra; máy tự đổi kết luận thì để lại dấu vết

Bốn việc còn lại của đề xuất sau đợt C. Việc đầu tiên không nằm trong đề xuất — nó
lộ ra khi viết test cho ba việc kia.

**Vấn đề 1 — quy tắc vắng mặt là code chết trên đường thật.** `absence_check` đọc
`finding["evidence_strength"]` và coi thiếu là `0.0`, rồi đòi `>= 0.8`. Nhưng finding
thô của mô hình **không có field đó**: nó chỉ có `confidence` và `confidence_band`.
`evidence_strength` là thứ `calculate_assessment_scores` tính ra **sau** bước này. Nên
mọi finding đều bị loại ở cổng "máy có chắc không", và quy tắc chưa từng đổi được kết
luận nào. Con số 15/21 tiêu chí rơi vào hàng đợi HR vẫn y nguyên sau khi "sửa".

Test cũ không bắt được vì nó gọi thẳng `apply_absence_rule` với finding tự chế **có sẵn**
`evidence_strength` — đúng hình dạng mà hàm muốn, không phải hình dạng mô hình trả về.

**Sửa 1.** Thang đo được đưa thành `matching_engine.evidence_strength()` (public, cùng
ngữ nghĩa cũ: dùng `evidence_strength` nếu có, không thì `confidence`, không thì band) và
`absence_check` gọi nó. Finding thô và finding đã chấm giờ được đo bằng cùng một thước.

**Vấn đề 2 — sửa xong thì đánh trượt oan một ca khác.** Test tích hợp cũ đỏ ngay:
mô hình khai `STRONG_MATCH` với **trích dẫn bịa**; worker hạ xuống `UNCLEAR`; trước đây
hồ sơ ra `NEEDS_HR_VERIFICATION`, giờ quy tắc thấy từ khoá không có trong CV nên kết luận
`NO_MATCH` → `POSSIBLE_MISMATCH`. "Máy chắc" ở đây là **máy chắc sai**: mô hình vừa bịa
một câu, nên "không thấy từ khoá" không chứng minh được gì về ứng viên.

**Sửa 2.** Worker đánh dấu `evidence_unverifiable` khi hạ một kết luận có trích dẫn không
tìm thấy trong CV; `absent_criteria` bỏ qua những finding đó. Không đánh dấu thì chính lần
mô hình bịa là thứ đánh trượt ứng viên.

**Vấn đề 3 — `span_source` được tính rồi bỏ đi.** `processor.py` phân biệt `EXACT` với
`TOLERANT` từ lâu nhưng chỉ gán vào dict trong bộ nhớ: không cột, không API, không giao
diện. HR đọc một trích dẫn lệch vài chữ so với CV mà không có cách nào biết vì sao — dù
hệ thống đã biết chính xác nó khớp lỏng ở đâu.

**Sửa 3.** Migration `00044` thêm `evidence_items.span_source` (`EXACT`/`TOLERANT`, `NULL` =
không do máy tìm hoặc dòng cũ). `EvidenceItem` schema và API trả về trường này; `EvidenceCard`
hiện chip "Khớp lỏng — có thể lệch vài chữ so với CV". Tách khỏi `verification_status` vì
hai câu hỏi khác nhau: "bằng chứng này dùng được không" và "nó khớp chặt tới mức nào" — một
trích dẫn `TOLERANT` vẫn là `VERIFIED`.

**Vấn đề 4 — `audit_events` không có dòng nào từ worker.** Quy tắc vắng mặt đổi kết luận
của mô hình mà chỉ ghi log; log bị xoay vòng, còn câu hỏi "vì sao hồ sơ này 0 điểm ở tiêu
chí đó" vẫn được hỏi vài tháng sau.

**Sửa 4.** Worker ghi `audit_events` với `action_type='ABSENCE_RULE_OVERRIDE'`,
`object_type='APPLICATION'`, `outcome='SUCCESS'`, metadata gồm `assessment_id`,
`criteria_version_id`, `policy_version`, `overridden_count` và **danh sách cách viết đã đối
chiếu**. Nếu quy tắc sai, đó là thứ duy nhất cho biết nó đã tìm gì trong CV.

**Vấn đề 5 — `requires_verification` bắt buộc trong schema nhưng prompt không định nghĩa.**
Mô hình phải trả field này, không được nói khi nào đặt, nên nó đoán. Hướng dẫn viết lần đầu
cũng **sai thực tế** và đã sửa lại: với `UNCLEAR`, `matching.py` đặt `requires_verification =
... or not is_scored` nên field của mô hình bị ghi đè thành `True` — nó chỉ có tác dụng trên
finding đã có kết luận. Hướng dẫn hiện nói đúng như vậy.

**Kiểm thử.** 1096 pass (1087 → +9). Reverse-check từng bản sửa: bỏ `evidence_strength` dùng
chung → test finding thô đỏ; bỏ dấu `evidence_unverifiable` → test tích hợp cũ đỏ
(`POSSIBLE_MISMATCH` thay vì `NEEDS_HR_VERIFICATION`); đặt `span_source` về `None` → test
tích hợp đỏ (`[None]`); bỏ khối INSERT audit → test đỏ; viết cứng ngưỡng `0.7` → test cấu
hình đỏ. `ruff` bộ rule của CI sạch; `tsc`, `eslint`, `test:i18n` (6/6) sạch. OpenAPI 141
path / 101 schema, `span_source` có trong `EvidenceItem`.

**Đã áp lên production (Supabase `myrymlqdbyqmpynesiwk`).** Lúc kiểm, DB thật đang dừng ở
`00042` — cả `00043` (đợt C2) lẫn `00044` đều **chưa** được áp, nên đây là lần triển khai
đầu của cả hai. Trước khi chạy DDL, schema production được so từng cột với DB test và khớp
tuyệt đối ở `00042`, nên hai migration chạy đúng đường đã kiểm. Sau khi áp, cột, `CHECK`,
index và comment được đọc lại từ `information_schema`/`pg_constraint` và khớp DB test.

Dữ liệu cũ: 3 dòng `assessment_runs` có `mandatory_coverage = NULL` ("chưa đo"), 0 dòng bị
gắn cờ; 8 dòng `evidence_items` có `span_source = NULL` ("không do máy tìm / dòng cũ") —
không dòng nào bị gán `EXACT` cho dữ liệu chưa từng được kiểm. Quyền `SELECT/INSERT/UPDATE`
trên các cột mới đã có cho cả hai role ứng dụng, nên mã cũ chạy trên schema mới không cần
triển khai lại backend.

**Việc còn lại khi triển khai VPS.** `pm2 restart hra-backend` sau khi pull để nạp mã mới;
DB production đã sẵn schema, **không cần chạy migration tay** nữa.

**Chưa kiểm.** Chưa chạy trên dữ liệu thật: không có Storage creds và không có LLM, nên
không chấm lại được 3 CV mới nhất. Con số 15/21 sau bản sửa này **chưa được đo lại** — chỉ
suy ra từ việc quy tắc giờ chạy được. Chip "Khớp lỏng" mới có test i18n và type, chưa có
ảnh chụp giao diện.

## 2026-11-30 (3) — Duyệt bộ tiêu chí mới thì tự chấm lại; hiệu chuẩn không bỏ rơi hồ sơ; must-have đo bằng độ phủ

Ba việc cùng gốc: một sự kiện làm dữ liệu cũ đi mà không có đường nào nối tiếp.

**Vấn đề 1 — duyệt rubric xong bảng xếp hạng biến mất.** Mọi truy vấn xếp hạng ghim vào
rubric `APPROVED` **mới nhất**. Duyệt bộ mới xong thì các dòng `ranking_items` của bộ cũ (giờ là
`SUPERSEDED`) không còn hiện ra: danh sách trống, không thông báo, không lượt chấm lại. Upload CV
thì đã tự chấm và tự xếp hạng từ lâu (`_process_cv_batch` → `_run_assessments` →
`_generate_ranking`), nên đường duyệt rubric là chỗ duy nhất còn hở.

**Sửa 1.** `rerun_queue.queue_rerun_for_rubric` xếp một operation `ASSESSMENT` với khoá chống
trùng `rerubric:{criteria_version_id}` (cột `operations.idempotency_key` đã `UNIQUE`). Chỉ cần
một operation vì `_run_assessments` tự gọi `_generate_ranking` khi chấm xong. Response
`POST /criteria/{id}/approve` mang thêm `rerun_operation_id` để giao diện nói "đang chấm lại"
thay vì hiện bảng rỗng.

Hai lỗi tự gây ra trong lúc làm, cả hai đều **làm hỏng đường đang chạy tốt** — test bắt được
chứ không phải đọc code:

- Guard `409` chống "đổi rubric giữa lúc đang chấm" khớp **mọi** operation `PENDING`, nên lượt
  chấm lại vừa xếp ở lần duyệt trước chặn luôn lần duyệt sau: tự khoá mình.
- Guard `409` của upload cũng khớp mọi `PENDING`, nên vừa duyệt rubric xong là **không tải được
  CV** nữa — trong khi upload *chính là* lượt chấm lại. Nay upload **xoá** lượt chấm lại đang
  chờ thay vì bị chặn. Xoá chứ không đánh dấu: `COMPLETED` mà không làm gì là nói dối rằng
  rubric đã được chấm lại; `FAILED` thì sinh cảnh báo cho một sự kiện bình thường.

**Vấn đề 2 — một verdict loại cả hồ sơ khỏi hàng đợi hiệu chuẩn.** `skip_ids` lấy mọi hồ sơ
có **bất kỳ** verdict nào. HR sửa 1 trong 12 tiêu chí là hồ sơ biến khỏi danh sách, nên 11 tiêu
chí còn lại — đúng những chỗ máy có thể đã sai — không bao giờ được ai nhìn lại.

**Sửa 2.** `fully_reviewed_application_ids` chỉ loại hồ sơ khi HR đã quyết **hết** tiêu chí
(đếm `criterion_id` khác nhau trên lần chấm mới nhất). Hồ sơ chưa chấm không bao giờ tính là đã
xong: không biết có bao nhiêu tiêu chí thì không thể nói đã quyết hết.

**Vấn đề 3 — luật đếm thay cho phép đo.** `matching.py` có `elif must_have: needs_verification
= True`: còn **bất kỳ** tiêu chí bắt buộc nào `UNCLEAR` là cả hồ sơ không có số thứ hạng. Đo trên
dữ liệu thật của một vị trí (must-have 30/30/25/15, nhóm 70%): một hồ sơ có 3/4 must-have rõ,
coverage toàn bộ 0.82, coverage must-have 0.75, vẫn không được xếp hạng vì một tiêu chí nặng
25% chưa rõ. Trong khi hồ sơ coverage 0.64 chịu đúng cách xử lý đó.

**Sửa 3 (bốn quyết định của người dùng).**

- Điều kiện đổi thành `mandatory_coverage < settings.MIN_MANDATORY_COVERAGE`. Mặc định **0.7**,
  bằng ngưỡng chung — mức chặt nhất mà vẫn đo được; hạ xuống là quyết định cấu hình.
- Hai cờ tách rời: `needs_verification` (coverage chung mỏng) và `needs_mandatory_review` (phần
  bắt buộc chưa đủ rõ). Cờ must-have **không** đổi `matching_status` — nếu đổi thì hồ sơ vẫn
  không có số thứ hạng và cả thay đổi này vô nghĩa. Có test riêng khoá đúng ranh giới đó.
- `POSSIBLE_MISMATCH` **không** được gán `rank_number`: máy đã kết luận hồ sơ trượt một tiêu chí
  bắt buộc, điểm thường 0, nên nếu có hạng nó nằm cuối danh sách — đúng chỗ không ai quay lại
  xem, và một lần loại oan ở đó không có cơ chế nào phát hiện.
- Migration `00043` thêm `assessment_runs.mandatory_coverage` và `needs_mandatory_review`. Không
  suy lại được về sau: `evidence_coverage` trộn cả nice-to-have, còn `weight_in_group` là số
  **hiện tại** của rubric trong khi điểm đã lưu tính bằng trọng số lúc chấm — sửa trọng số sau đó
  thì phép tính lại nói về một lần chấm chưa từng xảy ra. Cột để `NULL` cho dòng cũ: "chưa đo"
  khác "đo được 0".

Hai đại lượng mới đi ra qua tham số `diagnostics` (từ khoá, mặc định `None`) chứ không qua bộ giá
trị trả về: bộ đó có hơn ba mươi chỗ unpack, và đổi chữ ký của một hàm thuần để lấy thêm một số
là đổi vì lý do không liên quan.

**Kiểm ngược (đã chạy, mỗi lần đỏ đúng chỗ rồi khôi phục).** Gỡ lời gọi xếp hàng ⇒ 5 đỏ; gỡ
phần nới guard duyệt ⇒ 1 đỏ; quay luật hiệu chuẩn về "một verdict là đủ" ⇒ 2 đỏ; quay luật đếm
must-have ⇒ 1 đỏ; cho `POSSIBLE_MISMATCH` có hạng ⇒ 1 đỏ; gộp cờ must-have vào `matching_status`
⇒ 2 đỏ (unit + tích hợp); gỡ ghi cột ở worker ⇒ 1 đỏ.

**Đã chạy.** `pytest backend/tests -q` với `TEST_DATABASE_URL`: **1087 passed**. `pytest
backend/tests` không DB (đúng lệnh CI): 878 passed, 209 skipped. Ruff nhóm CI
(`F,B023,PLR0124,PLW0602`): sạch. OpenAPI: 101 schema / 141 path. CI 4/4 xanh.

**Chưa kiểm.** Chưa chấm lại 3 CV thật trên production (cần worker + LLM); con số before/after
trong báo cáo là tính từ dữ liệu **đã chấm**, không phải chấm lại. Chưa đặt `MIN_MANDATORY_COVERAGE`
khác 0.7 nên chưa có ca thật nào đi qua nhánh nới ngưỡng.

**Một chi tiết dễ mò lại.** Test tích hợp phải chọn trọng số **40%** cho tiêu chí không trả lời.
Đó là khoảng duy nhất tách được hai cổng: coverage chung 0.72 (qua) và must-have 0.60 (trượt).
Với 30% thì must-have ra đúng 0.70 — bằng ngưỡng, không dưới; với 45% thì coverage chung tụt còn
0.68 và cả hai cổng cùng chặn, test đỏ ở chỗ không nói được gì.

## 2026-11-30 — Đối chiếu nút "Mở trace" với URL của chính SDK

**Hiện trạng.** Nút đã có từ commit `8fd271f`: hai endpoint trả hồ sơ đọc `langfuse_trace_id` trong
`provider_model_snapshot` rồi trả `langfuse_trace_url`; trang hồ sơ hiện nút cạnh nhãn kết luận, mở tab
mới. Thiếu trace id, thiếu host hoặc thiếu `LANGFUSE_PROJECT_ID` thì `trace_url()` trả `None` và nút
không được render — đã có test unit + tích hợp cho cả ba trường hợp.

**Kiểm thêm lần này.** Thay vì tự tin vào chuỗi URL mình ghép, test mới so sánh **từng ký tự** với
`Langfuse.get_trace_url()` của chính SDK 4.18.0 (không gọi mạng: gán sẵn `_project_id` như SDK đã
resolve). Hai bên khớp nhau, nên đường dẫn project trong nút là đúng theo quy ước của hãng.

**Environment không nằm trong URL.** Đã đọc mã nguồn SDK (`_client/client.py`: URL chỉ có
`/project/{project_id}/traces/{trace_id}`) và trang chi tiết trace của Langfuse
(`web/src/pages/project/[projectId]/traces/[traceId].tsx` chỉ đọc thêm `timestamp`). Environment là
thuộc tính của chính trace và là bộ lọc toàn UI, không phải segment của deep link. Vì vậy không thêm
`?environment=`: nó không được đọc ở trang trace và chỉ làm link trông như đã lọc trong khi không lọc.
Trace id đã là duy nhất trong project nên link vẫn mở đúng bản ghi thuộc môi trường đã phát ra nó
(environment hiện trên trang trace). Test cũng khoá điều này: đặt `LANGFUSE_ENVIRONMENT=staging` rồi
so với SDK, URL không đổi.

**Kiểm ngược.** Thêm `?environment=<env>` vào `trace_url()` ⇒ test đối chiếu SDK đỏ (đã thử, đã khôi phục).

**Đã chạy.** `test_langfuse_observability.py` + `test_ai_observability.py`: 25 passed; ruff sạch.

**Chưa làm.** Tab Admin "Chất lượng AI" chỉ có số tổng hợp theo bước/ngày, không có dòng nào gắn với
một `assessment_run`, nên không có chỗ đặt nút mở trace ở đó; muốn có thì phải thêm một màn danh sách
assessment cho Admin (ngoài phạm vi yêu cầu này). Cũng chưa xem nút trên trình duyệt.

## 2026-11-30 — Xác minh `trace_id` và `cost_details` bằng SDK Langfuse thật

**Vì sao.** Hai thứ P0 dựa vào đều chỉ được kiểm bằng `FakeSpan` — lớp này tự khai
`trace_id = "trace-123"` và nhận **mọi** kwarg trong `update()`. Nếu SDK thật đặt tên khác (ví dụ
`get_current_trace_id`, hay khoá `cost_details_usd`), code sẽ chạy mà không ghi được gì: trace id
luôn `None` và `totalCost` luôn rỗng, không test nào đỏ.

**Cách kiểm.** Thêm test dùng đúng SDK 4.18.0 với `InMemorySpanExporter` của OpenTelemetry (không
mạng), rồi đọc **span đã export** thay vì object trả về:

- span `hra.assessment` thật trả `.trace_id` là 32 ký tự hex, **bằng đúng** `context.trace_id` của
  span export, và vẫn đọc được **sau khi** khối `with` đóng — worker đọc nó đúng ở chỗ đó;
- generation nằm cùng trace với span assessment;
- `generation.update(cost_details=...)` đi vào thuộc tính `langfuse.observation.cost_details` đúng số
  ta tính (2 USD/1M vào, 4 USD/1M ra, 1000/500 token ⇒ 0,002 + 0,002 = 0,004), `usage_details` vào
  `langfuse.observation.usage_details`.

**Kết quả.** Tên API trong code **đúng**, không phải sửa gì: `LangfuseSpan` có property `trace_id`
(không có `get_current_trace_id`), và SDK nhận `cost_details` dạng dict rồi serialize thành JSON.

**Một cạm bẫy phát hiện khi viết test.** OpenTelemetry chỉ cho đặt global `TracerProvider` **một lần**
trong tiến trình. Test đầu tiên dựng provider riêng chạy được, test thứ hai cũng dựng provider riêng
thì **không nhận được span nào** (`KeyError: 'hra.assessment'`) — lỗi im lặng đúng kiểu fake span che
mất. Đã gom hai test SDK thật về chung một fixture `real_sdk` (scope module) và `exporter.clear()` ở
đầu mỗi test.

**Kiểm ngược.** 2/2 đỏ: đổi chỗ đọc trace id sang chỉ `get_current_trace_id` ⇒ test đỏ; cho wrapper
nuốt `cost_details` trong `Observation.update` ⇒ test đỏ.

**Đã chạy.** `test_langfuse_observability.py`: 15 passed; toàn bộ backend: xem kết quả ở commit. Ruff
sạch.

**Chưa kiểm.** Chưa có project Langfuse thật: test chứng minh span mang đúng thuộc tính mà Langfuse
đọc, nhưng chưa thấy `totalCost` hiện trên UI thật.

## 2026-11-30 — Dọn lại phần đọc Langfuse sau khi rà P0

**Vì sao.** Rà lại P0 (reader, endpoint, tab "Chất lượng AI", test) với con mắt mới: phần logic đúng
nhưng có vài chỗ thừa và một chỗ kiểm tra trùng.

**Đã sửa (chỉ trong `langfuse_reader.py`, hành vi không đổi).**

- Bỏ hàm `_base_url()` — nó chỉ gọi lại `observability.resolved_base_url()`; hai chỗ dùng nay gọi
  thẳng, bớt một tầng gián tiếp khi đọc.
- `_post_query` đổi tên `_query_rows`: hàm này gửi **GET**. Tên cũ khiến người sửa sau tưởng là POST.
- `_queries`: `_environment()` được gọi hai lần trong cùng một biểu thức, nay gọi một lần.
- Dựng dòng `quality_daily`/`decision_sources_daily` trong **một** vòng lặp: trước đây gom vào hai
  dict rồi dựng lại từng dòng ở vòng thứ hai chỉ để điền `None` cho khoá thiếu. Nay `setdefault` điền
  sẵn khoá, và danh sách chỉ là các giá trị đã sắp theo ngày.
- Bỏ `days = max(1, min(90, int(days)))` trong `read_summary`: endpoint đã khai `Query(7, ge=1, le=90)`
  và đây là chỗ gọi duy nhất, nên điều kiện đó không bao giờ chạy — kiểm tra trùng chứ không phải
  phòng thủ.
- Payload: `_empty_payload` đổi thành `_base_payload` (nó là khung cho cả payload rỗng lẫn đầy đủ),
  và bỏ hai dòng gán lại `available`/`degraded_reason` vốn đã được suy ra từ `reason`.
- Tab "Chất lượng AI": ghi rõ `counter` trong effect là bản sao theo lint, không phải ref thứ hai.

**Cân nhắc nhưng không đổi.** (1) Bốn thẻ trong `AiQuality.tsx` lặp cùng một khuôn; gom thành
component thì gọn hơn nhưng là viết lại ~80 dòng JSX không đổi hành vi — để dành khi thật sự thêm thẻ
thứ năm. (2) `except Exception` trong `read_summary` là rộng có chủ ý: đọc số liệu sai định dạng cũng
phải fail-open, không chỉ lỗi mạng.

**Kiểm.** Test hiện có không phải sửa ngoài một tên hàm trong monkeypatch; `test_ai_observability.py`
+ `test_langfuse_observability.py`: 23 passed. Chạy lại toàn bộ backend và type-check/lint frontend sau
khi sửa (kết quả ghi ở commit).

## 2026-11-30 — Mở trace Langfuse từ hồ sơ ứng viên

**Vấn đề.** Trace id đã nằm trong `assessment_runs.provider_model_snapshot` từ mục trước, nhưng không
có đường nào đọc ra: HR chỉ thấy một hồ sơ có điểm, muốn xem lần chấm đó gọi model gì, tốn bao nhiêu,
chậm ở đâu thì phải mở Langfuse rồi dò bằng metadata. Trace id đã có sẵn, thiếu đúng một liên kết.

**Sửa.** `langfuse_reader.trace_url(trace_id)` dựng `{host}/project/{project_id}/traces/{trace_id}` từ
`LANGFUSE_PROJECT_ID` (biến môi trường mới, không bắt buộc). Hai endpoint trả hồ sơ —
`GET /v1/assessments/{id}` và `GET /v1/applications/{id}` — đọc trace id từ snapshot **gốc, trước khi
rút gọn**, rồi gắn `langfuse_trace_url` vào `AssessmentRun`. Trang hồ sơ hiện nút "Mở trace trong
Langfuse" cạnh nhãn kết luận, mở tab mới với `rel="noopener noreferrer"`.

**Ai thấy liên kết.** Chỉ người vận hành hồ sơ: `caps["update_status"]` (HR của vị trí) hoặc system
admin. Người chỉ xem qua shortlist không nhận được — trace là công cụ chẩn đoán, không phải bằng
chứng của kết luận. `provider_model_snapshot` vẫn bị `sanitize_provider_snapshot` rút gọn như cũ, nên
liên kết **không** kéo theo base URL, config id hay khoá nào.

**Thiếu cấu hình thì không có nút.** Thiếu `LANGFUSE_PROJECT_ID` hoặc host, `trace_url` trả `None` và
giao diện ẩn nút — thà không có nút còn hơn một liên kết dẫn tới trang 404. Base URL có `/` cuối vẫn
đúng, và cả project id lẫn trace id đều được `quote` trước khi ghép.

**Kiểm.** Hai test mới: một unit cho `trace_url` (đủ dữ kiện ⇒ đúng URL, có `/` cuối; thiếu project
id, thiếu host, thiếu trace id ⇒ `None`), và một test tích hợp ghi thẳng một assessment `COMPLETED`
có `langfuse_trace_id` rồi gọi thật hai endpoint: HR thấy đúng URL, snapshot vẫn rút gọn (không có
`langfuse_trace_id`, không có `runtime`). Kiểm ngược: bỏ dòng gắn `langfuse_trace_url` ở endpoint hồ
sơ ⇒ test tích hợp đỏ; bỏ điều kiện project id trong `trace_url` ⇒ test unit đỏ. Phần **ghi** trace id
đã có test từ mục trước, không lặp lại.

**Đã chạy.** `pytest backend/tests -q` với DB trắng cục bộ: **1054 passed, 0 skipped**. Frontend:
`npm run type-check` và `npm run test:i18n` (6 pass) sạch, eslint trên hai file đổi sạch. Ruff phạm vi
CI và toàn bộ rule trên file đổi: sạch (có sửa I001 do thêm import).

**Chưa kiểm.** Chưa mở Langfuse thật: URL đúng theo dạng tài liệu Langfuse nhưng chưa bấm thử trên
project thật, và chưa xem nút này trên trình duyệt. Chưa kiểm trường hợp project id chứa ký tự đặc
biệt ngoài thực tế (đã `quote`, nhưng chỉ test bằng id thường).

## 2026-11-30 — Endpoint chất lượng AI không còn chặn event loop

**Vấn đề.** `/v1/admin/ai-observability/summary` là `async def` nhưng gọi thẳng
`langfuse_reader.read_summary`, trong đó có ba lần HTTP đồng bộ nối tiếp với timeout 3 giây mỗi lần.
Một Langfuse chậm giữ event loop của **cả API** tới ~9 giây — mọi request khác phải chờ theo, dù đây
chỉ là tab Admin.

**Sửa.** Endpoint đổi thành `def` để FastAPI chạy nó trong threadpool (kèm comment giải thích, tránh
ai đó "sửa" lại thành `async def`). Ba truy vấn độc lập chạy song song bằng `ThreadPoolExecutor`
trên cùng một `httpx.Client` (client này thread-safe), nên trần chờ là **3 giây**, không phải 9.
Cache 60 giây, timeout 3 giây, `trust_env=False` và fail-open giữ nguyên — lỗi của một truy vấn vẫn
được `read_summary` bắt và trả `available=false`.

**Kiểm.** Hai test mới: một test dùng `threading.Barrier(3)` để chứng minh ba truy vấn thật sự chạy
đồng thời (tuần tự thì barrier không đủ người ⇒ đỏ; không phụ thuộc tốc độ máy), và một test khẳng
định endpoint **không** phải coroutine (tức là được FastAPI đưa vào threadpool). Kiểm ngược: đổi lại
thành gọi tuần tự ⇒ test song song đỏ; đổi `def` thành `async def` ⇒ test threadpool đỏ.

**Đã chạy.** `pytest backend/tests -q` với DB trắng cục bộ: **1052 passed, 0 skipped**; sau đó chạy lại
riêng module vừa sửa (8 passed) sau khi gộp `with` cho ruff. Ruff phạm vi CI và toàn bộ rule trên file
đổi: sạch.

**Chưa kiểm.** Không có Langfuse thật nên độ trễ đo trên stub, không phải trên mạng thật; chưa thử tải
nhiều Admin mở tab cùng lúc để đo số thread tiêu thụ.

## 2026-11-30 — Trace ID trong snapshot và cost_details cho Langfuse

**Vì sao.** Hai khoảng trống đã ghi ở bản nghiên cứu: (1) `trace_id` không được lưu ở đâu nên không
thể đi từ một hồ sơ sang đúng trace, chỉ dò được bằng metadata; (2) chỉ gửi `usage_details`, nên
Langfuse chỉ tính được tiền khi tên model khớp bảng giá của project — model nội bộ thường không khớp
và `totalCost` để trống dù ta đã biết chi phí.

**Đã làm.** Không migration: khi assessment chuyển `COMPLETED`, worker ghi
`provider_snapshot["langfuse_trace_id"]` (lấy từ span `hra.assessment`) vào cột JSONB
`assessment_runs.provider_model_snapshot` đã có. Chưa bật observability thì `trace_id` là `None` và
**không** ghi khoá rỗng — "không có trace" khác với "trace rỗng".

`llm_client._observability_cost_details` tính chi phí của riêng lượt gọi từ token provider trả về và
**giá Admin đã ghim trên route** (`input/output_price_per_million_usd`), rồi gửi kèm generation qua
`cost_details` (`input`/`output`/`total`). Thiếu token hoặc thiếu giá thì không gửi: 0 đồng không phải
"chưa biết", và một con số sai còn tệ hơn không có số. Đây là số của ta, không phải bảng giá của
Langfuse, nên hai bên không lệch nhau khi model không nằm trong catalog của Langfuse.

**Kiểm.** Hai test mới: một test gọi `_call_llm` thật với HTTP giả và runtime có giá (1000 token vào ×
2 USD/1M + 500 token ra × 4 USD/1M = 0,004 USD) rồi kiểm `cost_details` trong update của generation;
một test tích hợp chạy pipeline thật (upload DOCX + worker, LLM được stub) với observability client giả
và kiểm `provider_model_snapshot->>'langfuse_trace_id'`, đồng thời kiểm `snapshot["runtime"]` vẫn còn
nguyên. Kiểm ngược: bỏ dòng ghi trace id ⇒ test tích hợp đỏ; bỏ `cost_details=` ⇒ test chi phí đỏ.

**Đã chạy.** `pytest backend/tests -q` với DB trắng cục bộ: **1050 passed, 0 skipped**. Ruff phạm vi CI
(`F,B023,PLR0124,PLW0602`) và toàn bộ rule trên các file đổi: sạch. Sửa luôn một import `pytest` thừa
trong `test_ranking_publish.py` mà ruff phạm vi CI đã bắt (F401).

**Chưa kiểm.** Chưa có project Langfuse thật nên chưa xác minh Langfuse hiển thị đúng `costDetails`/
`totalCost` từ payload này; trace id mới chỉ được lưu, **chưa** có nút "mở trace" ở giao diện.

## 2026-11-30 — Tab "Chất lượng AI": đọc Langfuse, không phụ thuộc Langfuse

**Vì sao.** Tích hợp Langfuse đã gửi trace/score từ lâu nhưng chỉ xem được trong UI Langfuse; không ai
mở UI đó trong lúc tuyển dụng. Trong app, tab "Vận hành LLM" chỉ có số HTTP attempt và chi phí ước tính
từ PostgreSQL — nó không trả lời được câu hỏi chất lượng: bước nào chậm, lỗi ở đâu, độ phủ/tiêu chí
chưa rõ ra sao, bao nhiêu tiêu chí phải nhờ LLM. Đó đúng là phần dữ liệu Langfuse có mà DB nghiệp vụ
không có.

**Đã làm.** `backend/app/services/langfuse_reader.py` đọc **Metrics API v2**
(`GET /api/public/v2/metrics`, Basic auth) bằng `httpx` trực tiếp để có timeout cứng **3 giây**; cache
trong tiến trình **60 giây** theo số ngày (kể cả kết quả lỗi, để Langfuse đang chết không bị gọi mỗi
giây); `trust_env=False` để proxy môi trường không tự đổi đích dữ liệu. Ba truy vấn dựng bốn widget:

- `latency_by_step` — observations, `p95 latency` + `count` theo tên span `hra.*`;
- `errors_by_step` — observations, `count` với `level = ERROR`;
- `quality_daily` — scores-numeric, `avg value` của `evidence_coverage`/`unclear_criterion_count`
  theo `timestampDay`;
- `decision_sources_daily` — cùng truy vấn score, `rule_decided_count`/`llm_decided_count`.

Endpoint `GET /v1/admin/ai-observability/summary?days=7|30|90` (Admin-only) trả payload có
`available`, `degraded_reason` (`disabled`/`not_configured`/`unavailable`), `environment`, `sample_rate`,
`generated_at`, `widgets`, `totals`. **Không** trả khoá, host hay nội dung CV/JD. Langfuse tắt, thiếu khoá,
5xx hay timeout đều trả `available=false` với HTTP 200 — trang Admin mở được dù Langfuse sập.

FE: tab **"Chất lượng AI"** trong Admin → Vận hành LLM (`frontend/src/app/admin/AiQuality.tsx`),
hiển thị đúng trạng thái chưa bật/chưa cấu hình/không phản hồi thay vì bảng rỗng gây hiểu nhầm.

**Kiểm.** Thêm `backend/tests/test_ai_observability.py` (6 test) dùng **HTTP stub** đóng vai Langfuse:
chưa bật thì không gọi mạng; thiếu khoá ⇒ `not_configured`; đã cấu hình ⇒ 4 widget + đúng 3 truy vấn +
Basic auth; 500 ⇒ `unavailable` mà endpoint vẫn 200; cache 60 giây ⇒ hai lần đọc chỉ một lần gọi;
timeout đúng 3.0 và `trust_env=False`. Kiểm ngược: bỏ cache, bỏ fail-open, bỏ truy vấn score, bỏ timeout
— mỗi lần đều đỏ đúng test tương ứng rồi khôi phục.

**Đã chạy.** `pytest backend/tests -q` với DB trắng cục bộ: **1048 passed, 0 skipped**. FE:
`npm run type-check` sạch, `npm run test:i18n` 6 pass, eslint trên các file đổi sạch. Ruff (phạm vi CI +
toàn bộ rule trên file mới) sạch.

**Chưa kiểm.** Không có project Langfuse thật trong workspace nên chưa xác minh số liệu/độ trễ/quyền đọc
thật; tab chưa được xem trong trình duyệt. Metrics API v2 chỉ có trên self-host Langfuse v4+ — nếu triển
khai self-host v3 thì phải chuyển sang metrics v1.


## 2026-11-30 — Xếp hạng cập nhật tại chỗ, không sinh ảnh chụp mới mỗi cú bấm

**Vấn đề.** Bản trước cho `/review` và `/verdict` gọi `refresh_ranking`, và hàm đó **luôn**
`INSERT` một `ranking_runs` mới. Mỗi cú xác nhận của HR sinh thêm một ảnh chụp "đã công bố" chỉ
khác bản trước một dòng — lịch sử xếp hạng không còn đọc được, và `get_latest_ranking` đổi sang
ảnh chụp mới sau từng tiếng bấm dù không ai yêu cầu chấm lại. Hàm đó còn xếp bằng LTR `OFF`
cố định, nên một ảnh chụp đang công bố theo LTR đã ghim có thể bị tính lại bằng thứ tự mặc
định: thứ tự của cả những hồ sơ không ai động tới đổi mà không nói gì.

**Sửa.** `ranking_publish.refresh_ranking` giờ:

- Khoá vị trí (`FOR UPDATE`) rồi đọc lần chạy `COMPLETED` gần nhất của đúng
  `(position_id, criteria_version_id)` — khoá luôn dòng `ranking_runs` đó, nên hai người bấm
  đồng thời xếp hàng thay vì cùng chèn.
- Có lần chạy ⇒ sửa **tại chỗ**: `UPDATE` dòng `ranking_items` theo `ranking_item_id` (không
  xoá-rồi-chèn, vì `shortlist_share_items` trỏ tới khoá đó), chỉ `INSERT` hồ sơ mới đủ điều
  kiện. Không có lần chạy nào ⇒ tạo đúng một lần, và đó là ảnh chụp duy nhất cho tới lần chấm
  lại thật.
- Đọc lại selection LTR đã ghi trong lần chạy từ `ltr_managed_selections` (không tự ghép dict
  từ ba cột rời — `resolve_managed` so nguyên dict với selection hiện hành) và áp lại đúng chế
  độ đó. Mô hình không còn hiệu lực ⇒ fail-closed về thứ tự mặc định **và ghi `ltr_mode = OFF`
  vào lần chạy**, để cột không nói `ACTIVE` trong khi lần xếp hạng vừa rồi chạy `OFF`.

**Kiểm ngược.** Ép `run = None` (luôn tạo lần chạy mới) ⇒ test đơn vị và test tích hợp về một
ảnh chụp đều đỏ. Ép `pinned = None` (bỏ LTR đã ghim) ⇒ test "áp lại LTR đã ghim" đỏ (điểm
`ltr_score` rỗng, `ltr_mode` bị hạ).

**Đã chạy.** `pytest backend/tests -q` với DB trắng cục bộ: **1042 passed, 0 skipped** (thêm 5
test đơn vị trong `test_ranking_publish.py` và 1 test tích hợp). Chưa chạy e2e/browser; CI
(PostgreSQL 17) chưa chạy.

## 2026-11-30 — Xác nhận của HR có tác dụng thật; ngưỡng phủ một nguồn; CV hỏng có hàng đợi riêng

**Vấn đề.** Ba đường làm việc của HR không gặp nhau ở dữ liệu: (1) `POST /results/{id}/review`
chỉ ghi `hr_criterion_reviews`, nên bấm "xác nhận" xong hàng đợi trên dashboard đóng nhưng
`assessment_runs` không đổi — hồ sơ vẫn 0 hạng, vẫn "cần xác minh" ở trang xếp hạng; (2) thẻ
tiêu chí bỏ qua `hr_verdict` nên vẫn mời "kiểm tra thủ công" đúng việc HR vừa kết luận;
(3) review gắn với `result_id`, mà mỗi lần chấm lại sinh dòng kết quả mới, nên review cũ chết
im lặng. Kèm theo: ngưỡng phủ `0.7` có bốn bản sao (config, workspace, dashboard, giao diện),
và `CV_UNREADABLE` rơi khỏi mọi hàng đợi.

**Đợt A.**

- **A1.** `/review` gọi `recompute_assessment` ngay trong transaction và sau đó
  `ranking_publish.refresh_ranking` ghi một lần chạy xếp hạng mới. Một tiêu chí có review
  **CONFIRMED** nay được coi là đã trả lời: độ phủ tăng, trạng thái đổi, cờ
  `requires_hr_verification` hạ — nhưng `outcome`/`score` của máy không bị ghi đè (review là
  quyết định về *trích dẫn*, không phải về *kết luận*). Review **REJECTED** không đóng gì cả.
  Response `/review` mang thêm `matching_score`/`evidence_coverage`/`matching_status`.
- **A2.** `determineCriterionAction` nhận `hr_verdict` và xếp nó **trên** nhánh
  `verification_status === 'FAILED'` (và trên review): HR đã quyết thì không hiện "cần kiểm tra
  thủ công". `GET /applications/{id}` nay trả `hr_verdict` cho từng tiêu chí.
- **A3.** `hr_review_store.copy_latest_reviews_to_results` chép **review mới nhất** của từng
  tiêu chí sang dòng kết quả mới, phạm vi `(application_id, criteria_version_id)` — cùng phạm vi
  quyết định kết luận đã dùng. Giữ nguyên `reviewed_by` và `created_at` của lần xem gốc. Không
  đổi lược đồ DB, không thêm bảng.

**Đợt B.**

- **B1.** `workspace.py` và `dashboard.py` đọc `settings.MIN_EVIDENCE_COVERAGE` tại chỗ dùng;
  API trả `coverage_threshold` trong từng dòng xếp hạng, `latest_assessment` và summary
  dashboard. Giao diện bỏ hẳn hằng số `COVERAGE_THRESHOLD`; các màn hình dùng `isLowCoverage`
  với ngưỡng nhận từ payload.
- **B2.** `cv_unreadable` có ô đếm riêng, mục hàng đợi riêng (`CV_UNREADABLE`, deep link
  `?queue=CV_UNREADABLE` mở hồ sơ có nút "Xử lý lại CV"), nhãn riêng, và
  `matching_status_counts` trên dashboard không còn gộp nó vào `NOT_ASSESSED`.

**Lỗi thật phát hiện khi làm.** `assessment_recompute` đọc `document_row["document_id"]` từ
`db.execute(...).first()` (không `.mappings()`). Row của SQLAlchemy 2.0 không nhận khoá chuỗi,
nên đường `/verdict` nổ `TypeError` trên hồ sơ thật — unit test dùng session giả không thấy.
Đã sửa bằng `.mappings().first()`.

**Kiểm ngược (đã chạy, mỗi lần đều đỏ đúng chỗ rồi khôi phục).** Gỡ `recompute_assessment` khỏi
`/review` ⇒ test A1 đỏ; gỡ `refresh_ranking` ⇒ test A1 đỏ (không có `rank_number`); gỡ lệnh chép
review ở worker ⇒ test A3 đỏ; bỏ nhánh `hr_verdict` ⇒ 2 test frontend đỏ; viết lại `0.7` trong
`workspace.py` ⇒ test ngưỡng đỏ; bỏ `CV_UNREADABLE` khỏi `_WORK_TYPE_QUEUES` ⇒ test hàng đợi CV đỏ.

**Đã chạy.** `pytest backend/tests -q` với `TEST_DATABASE_URL` trỏ DB trắng cục bộ: **1036 passed,
0 skipped**. `npm run test:unit`: **277 passed**. `npm run type-check`: sạch. `npm run test:i18n`:
6 pass.

**Chưa kiểm.** Nhóm e2e `green` và giao diện thật không chạy trong lượt này (không có trình
duyệt); chip "CV không đọc được" và màu độ phủ mới chỉ được kiểm ở mức đơn vị/kiểu, chưa nhìn
tận màn hình. CI (PostgreSQL 17 + pgvector 0.8.x) chưa chạy — số liệu trên là PG 16.2 cục bộ.

## 2026-11-30 — CV mở ra không được cướp phím tắt; 43/43 bài e2e xanh

**Vấn đề 1 (lỗi thật).** `review-auto-advance.e2e.cjs` đỏ ở đoạn "CV đang mở": mở CV bằng
`Enter` xong thì `j/k/1/2` không còn tác dụng. Nguyên nhân không phải test: khung `iframe`
`#cv-pdf-viewer` của trình đọc PDF Chrome **tự giành focus** khi tải xong, và lúc đó mọi phím
rơi vào khung, không tới listener `keydown` đặt trên `window` của trang hồ sơ. HR phải bấm ra
ngoài khung CV sau **mỗi** lần mở/xem CV mới xác minh tiếp được. Đo bằng script riêng 10 lượt:
2/10 lượt focus còn nằm trong `iframe` sau 900ms, và thời điểm giành focus không cố định
(>600ms), nên chỉ hẹn giờ `blur()` một lần là không đủ.

**Sửa.** Trong `CVDocumentViewer.tsx`: `ref` tới khung, nghe `focus` trên khung để trả focus về
trang, và dò lại mỗi 100ms trong 2 giây đầu sau mỗi lần `cvUrl`/`selectedPage`/`isPdf` đổi
(khung giành focus muộn và không phát sự kiện `focus` trên thẻ). Khung vẫn cuộn được bằng con
lăn chuột — chỉ không giữ bàn phím.

**Kiểm ngược.** Bỏ phần trả focus ⇒ `review-auto-advance.e2e.cjs` đỏ lại `waitForFunction:
Đã xác minh 1/2` (đã thấy 3 lượt liên tiếp trước khi sửa); giữ nguyên ⇒ 6/6 lượt chạy liên
tiếp xanh.

**Vấn đề 2 (assertion cũ, không phải lỗi sản phẩm).** Sau khi arena đổi `intake-ui`,
`careers-public`, `mock-api-server`, ba khẳng định e2e trỏ vào thứ đã bị bỏ hoặc chưa từng có:

- `careers-public.e2e.cjs` đòi câu "Chỉ kiểm thử với CV và thông tin tổng hợp" — câu này đã bị
  bỏ có chủ đích (form nhận email thật; `careers-apply-form-copy.test.cjs` khẳng định nó **không**
  còn). Thay bằng thứ thực sự thay thế nó: câu đồng ý lưu hồ sơ 12 tháng, kiểm ở cả EN (ngay sau
  khi mở form) và VI (sau khi chuyển ngôn ngữ) — chặt hơn, không nới.
- `intake-ui.e2e.cjs` bấm `Gửi hồ sơ` trong **ngữ cảnh tiếng Anh** — nút nay đã dịch thành
  `Submit application`. Đổi tên nút cho đúng ngôn ngữ đang kiểm.
- Cả hai bài nộp form mà **không tick ô đồng ý**, thứ nay là bắt buộc (`apply()` chặn trước khi
  gọi API). Thêm `getByRole('checkbox').check()` — đúng thao tác người dùng thật phải làm, không
  phải nới assertion.

**Kiểm đã chạy.** `npm ci` + `npm run build` (Next 15.5.29, exit 0). Toàn bộ nhóm green trên
build production cổng 3100, chia 4 lệnh, mỗi bài một tiến trình: **43/43 PASS, 0 FAIL** —
a11y-mock, account-ui, applicant-criteria-filter, applicants-large-list-mock, bulk-actions,
bulk-recovery, by-criterion-confirm-all, by-criterion-double-confirm, capabilities, careers-public,
criterion-queue, deadline-work-queue-mock, docx-preview, intake-ui, draft-back-guard-mock,
duplicate-compare, duplicate-warning, finish-application, finish-direct-advance,
mandatory-fail-finish, measure-review-loop, position-open-partial-failure, prefetch-next-profile,
profile-lazy-panels, ranking-compact-mock, ranking-context-mock, retention-ui, review-auto-advance,
review-double-confirm, settings-mock, shortlist-filter-mock, shortlist-workspace-mock,
sticky-bar-height, sticky-review-actions, test-data-purge-mock, ux02-review, ux03-dashboard,
ux04-sticky-viewer, ux08-feedback, ux-metrics, verify-only, vocabulary-locale, workflow-create-mock.
`npm run test:unit` → **270 passed, 0 failed**.

**Chưa kiểm.** Nhóm `RED` (rỗng trong manifest) không có gì để chạy; nhóm `NEEDS_STACK`
(`careers-demo`, `synthetic-ui`) cần backend + DB thật nên **chưa** chạy trong lượt này. Chưa
chạy lại `pytest` backend (lượt này chỉ đổi frontend + e2e). Chưa thử bằng tay trên trình duyệt
thật: phím tắt với CV mở được kiểm bằng Chromium headless; chưa kiểm trên Firefox/Safari (chúng
dùng trình đọc PDF khác, có thể không giành focus). Chưa đo ảnh hưởng của việc trả focus: người
muốn dùng phím mũi tên để cuộn **trong** khung PDF sẽ không được — đó là đánh đổi có chủ ý.

## 2026-11-30 — Máy phải được chấm lại khi HR đổi ý thành "vẫn chưa rõ"

**Vấn đề.** `processor._human_decided_criterion_ids` vẫn tự viết câu SQL riêng, và câu đó hỏi
"có dòng nào khác `UNCLEAR` không" chứ không hỏi "dòng **mới nhất** là gì". Hệ quả: một dòng
`MATCH` cũ giữ tiêu chí trong danh sách "HR đã trả lời" vĩnh viễn. Khi HR đổi ý thành "vẫn
chưa rõ" — đúng lúc cần máy thử lại bằng CV/nội dung mới — tiêu chí bị bỏ qua ở bước chấm,
nên câu trả lời mới của HR không có tác dụng gì. Đây cũng là nguồn thứ hai lệch với
`latest_hr_verdicts` (chỉ xét dòng mới nhất).

**Sửa.** Hàm dẫn xuất thẳng từ `latest_hr_verdicts(application_id, criteria_version_id)`:
giữ những tiêu chí có `decided_outcome` của **dòng mới nhất** khác `UNCLEAR`. Call site trong
`_run_assessments` truyền `criteria_version_id` mà nó đã có (phiên bản rubric đang chấm).
"Chưa rõ" vẫn là một câu trả lời (được tính vào độ phủ) — chỉ không còn là lý do khoá việc
chấm lại. Docstring ghi rõ điều đó để lần sau không ai "tối ưu" ngược lại.

**Test kiểm ngược được** (`test_assessment_recompute.py`, 14 test, không cần DB). FakeSession
nay dựng cả `DISTINCT ON (criterion_id) … ORDER BY created_at DESC, verdict_id DESC` — mỗi
tiêu chí đúng một dòng, là dòng **mới nhất**; thiếu phần này thì fake trả nhiều dòng và test
không phân biệt được hai cách hiểu. Hai test mới: dòng mới nhất `UNCLEAR` sau một dòng
`MATCH` ⇒ danh sách rỗng (máy được chấm lại); dòng mới nhất `MATCH` sau một dòng `UNCLEAR`
⇒ vẫn `{c1}` (máy không được ghi đè).

Kiểm ngược thật: tạm đưa hàm về câu SQL cũ ⇒ test đầu đỏ `assert {'c1'} == set()`; khôi phục
⇒ 14 passed.

**Kiểm đã chạy.** `TEST_DATABASE_URL=…55433/hra_agentx_test pytest backend/tests -q` →
**1009 passed, 0 skipped** (PG 16.2 + pgvector 0.6.2 bundle `pgserver`; trước thay đổi: 1007).

**Sự cố môi trường (ghi lại vì sẽ gặp lại).** Server PostgreSQL của lượt trước bị treo giữa
chừng: các tiến trình còn lại ở trạng thái zombie nên `pg_ctl status` vẫn báo "running", và
lần `pg_ctl start` sau đó chết vì `lock file "/tmp/pgsock/.s.PGSQL.55433.lock" already
exists`. Phải xoá cả `/tmp/pgdata/postmaster.pid` lẫn socket lock rồi start lại. Lượt chạy
đầu vì thế ra `824 passed, 184 errors` — lỗi kết nối, không phải test hỏng.

**Chưa kiểm.** Chưa chạy e2e cho thay đổi này (nó không đụng giao diện); hành vi chỉ được
kiểm bằng FakeSession, nên một sai khác SQL (tên cột, `DISTINCT ON` trên DB thật) chỉ lộ khi
chạy qua PostgreSQL — lượt này mới chạy full suite chứ không có test riêng cho hàm này ở mức
DB.

## 2026-11-30 — Gom hai truy vấn verdict về một nguồn: hồ sơ không còn quay lại "cần xác minh" cho việc HR đã trả lời

**Vấn đề.** Hai đường đọc "quyết định mới nhất của HR cho từng tiêu chí" trả lời khác nhau
trên cùng dữ liệu: `processor._human_verdicts` lọc theo **application × phiên bản rubric**,
còn `assessment_recompute._latest_verdicts` lọc theo **một assessment**. Worker chấm lại thì
thấy quyết định HR đã đưa ở lần chấm trước, nhưng bước tính lại điểm ngay sau khi HR bấm lưu
thì không. Kịch bản thật: HR kết luận "chưa rõ" một tiêu chí ở lần chấm trước, hồ sơ được
chấm lại, HR ra quyết định mới trên tiêu chí khác. `human_resolved` của bước tính lại thiếu
quyết định `UNCLEAR` cũ, nên tiêu chí đó bị coi là *chưa ai trả lời*: độ phủ tụt xuống dưới
ngưỡng 0.7 và hồ sơ quay lại hàng "cần HR xác minh" cho đúng việc vừa được trả lời.

**Sửa: một câu SQL, một phạm vi.** Module mới `app/services/hr_verdict_store.latest_hr_verdicts`
nhận `application_id` + `criteria_version_id`; cả worker lẫn bước tính lại gọi đúng hàm đó.

- Worker truyền `criteria_version_id` mà nó đã biết (phiên bản rubric đang chấm), thay vì tự
  viết subquery "phiên bản APPROVED mới nhất của vị trí". Hai cách tương đương ở đường này,
  nhưng chỉ cách truyền tham số mới dùng chung được với đường kia.
- Bước tính lại lấy `application_id` và `criteria_version_id` ngay trong câu đọc tiêu chí
  (`_criteria_for_assessment`, vốn đã join `assessment_runs`) — không thêm round trip, không
  đoán "rubric mới nhất". Truyền phiên bản của **chính assessment đang xét** nên tính lại một
  assessment cũ vẫn áp đúng quyết định của nó.
- **`result_id` dùng để UPDATE phải thuộc assessment hiện tại.** Dòng verdict đọc lên có thể
  trỏ tới `result_id` của một lần chấm cũ; dùng nó là sửa điểm của một bảng điểm đã công bố.
  Nay ghi theo `result["result_id"]` — đọc từ `_findings_from_results`, tức chắc chắn thuộc
  assessment đang xét. Tiêu chí chỉ có quyết định của HR mà assessment này không có dòng thì
  bỏ qua (ghi log) chứ không ghi sang dòng của assessment khác.

**Test kiểm ngược được** (`backend/tests/test_assessment_recompute.py`, 12 test, không cần DB).
FakeSession nay mô phỏng đúng khác biệt duy nhất giữa hai phạm vi đọc: truy vấn theo
assessment chỉ thấy verdict gắn với kết quả của chính assessment đó, truy vấn theo
application × rubric thấy cả quyết định của lần chấm cũ. Ba test mới:

- verdict `UNCLEAR` ghi trên assessment cũ ⇒ độ phủ 1.0 và trạng thái `MEETS_MANDATORY`
  (trước: 0.8, quay lại hàng cần xác minh), điểm vẫn 80.0 — "chưa rõ" là đã trả lời, không
  phải điểm;
- verdict ghi trên assessment cũ ⇒ UPDATE chỉ rơi vào `r1` của assessment đang xét;
- worker và bước tính lại đọc ra cùng một dòng verdict.

Kiểm ngược thật: `git stash` bản sửa `assessment_recompute.py` rồi chạy lại ⇒ đúng 2 test
đỏ (`assert 0.8 == 1.0` và `assert [] == ['r1']`), khôi phục ⇒ 12 passed.

**Kiểm đã chạy.** `TEST_DATABASE_URL=…55433/hra_agentx_test pytest backend/tests -q` →
**1007 passed, 0 skipped** (PostgreSQL 16.2 + pgvector 0.6.2, DB trắng do `scripts/local-pg.sh`
dựng; trước thay đổi: 1004). `ruff check --select F` trên 4 file đã sửa → All checks passed.

**Chưa kiểm.** Chưa có test ở mức PostgreSQL thật cho tình huống hai assessment: hành vi được
kiểm bằng FakeSession mô phỏng phạm vi đọc, nên một sai khác SQL (tên cột, join, thứ tự
`DISTINCT ON`) chỉ lộ khi chạy trên DB thật. Chưa chạy trên PostgreSQL 17 của CI. Chưa chạy
lại e2e/frontend — mục này không đổi giao diện. `_human_decided_criterion_ids` vẫn tự viết
câu SQL riêng (cùng bộ lọc rubric): chưa gom vào nguồn này, và nó coi "dòng mới nhất là
`UNCLEAR`" là *đã trả lời* nếu có dòng cũ khác `UNCLEAR` — khác với `latest_hr_verdicts`
(chỉ xét dòng mới nhất). Chưa sửa vì nằm ngoài phạm vi lần này.

## 2026-11-29 — Rà phần mới nhận từ arena: một lỗi 500 thật, một nhãn bằng chứng sai, và bốn chỗ thừa

**Phạm vi.** Cây vừa fast-forward lên `ba4b574` (22 commit từ `arena/ea6e2570-vinit-hrapp`). Đọc lại
những gì mới nhận: `hr_verdicts`, `assessment_recompute`, `calibration_queue`, migration
`00042`, `CriterionVerdictDialog`, và chỗ worker gọi `apply_hr_verdicts`.

**Lỗi thật 1 — trang không có trích dẫn ⇒ 500.** Migration `00042` có ràng buộc
`hr_criterion_verdicts_quote_required_for_page`: có `evidence_page` mà không có
`evidence_quote` là bị từ chối. Nhưng đường API gửi `evidence_page` thẳng xuống, và hộp
thoại cho gõ trang trước khi gõ trích dẫn — nên một thao tác hoàn toàn hợp lý (điền trang,
quên dán câu) làm cả request nổ bằng `IntegrityError`, người dùng chỉ thấy 500.

Sửa: luật nhập liệu gom vào `hr_verdicts.verdict_problem` (trả **mã lỗi**, câu tiếng Việt
ở lớp API), API trả 422 cho cả ba luật cũ và mới, hộp thoại khoá ô "Trang" tới khi có
trích dẫn, xoá số trang khi xoá câu, và không gửi `evidence_page` khi thiếu trích dẫn.

**Lỗi thật 2 — số trang vượt `INTEGER` ⇒ 500.** `evidence_page` chỉ có `ge=1`. Dán một
chuỗi số dài vào ô trang là `DataError` ở cột `INTEGER`, xảy ra *sau* khi dòng verdict đã
được ghi. Thêm `le=10000` và `maxLength: 4` ở ô nhập.

**Lỗi thật 3 — trích dẫn của HR bị ghi `FAILED` sau lần chấm lại.** Đường tính lại điểm ghi
bằng chứng của người là `MANUAL_FIX`; đường worker ghi `VERIFIED` nếu máy đã kiểm chứng,
còn lại `FAILED`. Với finding do HR quyết (máy không chấm tiêu chí đó), `FAILED` là sai và
lặp lại mỗi lần chấm: câu HR vừa duyệt hiện như trích bịa. `apply_hr_verdicts` nay đánh dấu
`evidence_origin = "HR"` khi có trích dẫn do người nhập, và `evidence_status_for` quyết
định giá trị ghi — một định nghĩa, dùng chung, test được không cần DB.

**Chỗ thừa đã bỏ.**

- `HrCriterionVerdictCreate.downgrade_needs_reason` là một `model_validator` **rỗng** —
  tên nói có kiểm, thân hàm chỉ `return self`; luật thật nằm ở endpoint. Bỏ hẳn, kèm ghi
  chú vì sao schema này không kiểm được (nó không biết kết luận hiện tại của máy).
- `assessment_recompute.summary_for_result` không ai gọi, cùng hai hằng `HUMAN_SOURCES` /
  `MACHINE_SOURCES` chỉ để "test có thể khẳng định" — test thật không dùng chúng.
- Truy vấn `application_documents` nằm **trong** vòng lặp từng verdict, dù cùng một hồ sơ
  cho cùng một kết quả. Nay tra một lần.
- `group_weights` được tính lại y hệt ở mỗi hàng tiêu chí. Nay tính một lần sau vòng lặp.
- Hộp thoại in thẳng mã enum (`Máy kết luận: STRONG_MATCH`) — chuỗi tiếng Anh trong giao
  diện tiếng Việt, và HR phải tự dịch sang chính các lựa chọn ngay bên dưới. Dùng nhãn ngắn
  đã có trong `en.json`.

**Rủi ro đã thấy nhưng chưa sửa (cố ý).** `assessment_recompute._latest_verdicts` đọc
verdict **theo một assessment**, còn `processor._human_verdicts` đọc **theo application**.
Hệ quả hẹp: một verdict `UNCLEAR` trên assessment cũ (trước lần chấm lại) mất phần credit
coverage khi HR ra một verdict mới, vì `human_resolved` chỉ lấy verdict của assessment hiện
tại — hồ sơ có thể quay lại hàng "cần xác minh" cho việc HR đã trả lời. Sửa đúng cần gom
hai truy vấn về một nguồn (khác tham số `assessment_id`), mà `result_id` dùng để UPDATE
phải thuộc assessment hiện tại; làm vội sẽ tạo lỗi ghi nhầm dòng. Ghi lại để lần sau làm
có test. → **Đã sửa ở mục 2026-11-30** (`hr_verdict_store.latest_hr_verdicts`).

**Kiểm đã chạy.** `pytest backend/tests -q` → **814 passed, 190 skipped**; `pytest
backend/tests/test_assessment_recompute.py -q` → 9 passed (FakeSession, chạy được không
cần DB — đúng chỗ mình vừa đổi truy vấn); `npm run test:unit` → 270 passed; `npm run
type-check` → OK; `npm run test:i18n` → 6 passed; `node --test
tests/hr-verdict-ui.test.cjs` → 18 passed. Kiểm ngược: gỡ nhánh `PAGE_NEEDS_QUOTE` và nhánh
`MANUAL_FIX` → đúng 2 test mới đỏ, khôi phục → 41 passed. `ruff check` trên 4 file đã sửa:
100 lỗi so với 101 lỗi ở `HEAD` (toàn lỗi cũ, không thêm loại mới).

**Chưa kiểm.** Chưa chạy được bộ test cần DB: `scripts/local-pg.sh` đòi module `pgserver`
và `psql` — workspace này không có cả hai (`No module named 'pgserver'`, `Thiếu psql`), nên
190 test tích hợp vẫn `skipped` và điều kiện `0 skipped` của `AGENTS.md` §1.1 **chưa đạt**.
Chưa bấm thử hộp thoại trên trình duyệt: thay đổi giao diện mới chỉ qua `type-check` và test
đọc mã nguồn.

## 2026-11-29 — Bỏ số test ghim ở `AGENTS.md` §1.1 và `scripts/test-db.sh`

**Vấn đề.** Hai chỗ ghim `919 passed` (và `732 passed, 187 skipped`). Số đó lệch
đúng một test chỉ vì vừa thêm một test, và lần trước còn là 671 — ghim số tuyệt
đối nghĩa là mỗi lần thêm test lại phải sửa tài liệu, còn ai đọc thấy số khác thì
tưởng mình dựng DB sai.

**Sửa.** Đổi sang điều kiện kiểm được: **`0 skipped`**. Còn `skipped` nghĩa là DB
chưa dựng đúng (hoặc `TEST_DATABASE_URL` chưa vào đúng shell, hoặc tên DB không
kết thúc `_test`) — không phải test hỏng. Giữ môi trường đo (PostgreSQL 16.2 +
pgvector 0.6.2 của bundle `pgserver`) và ngày đo (2026-11-28), giữ ghi chú CI dùng
PG 17 + pgvector 0.8.x nên số `passed` có thể lệch, và ghi rõ số test tăng theo
thời gian nên đừng lấy số cũ làm chuẩn. `EXPECTED_PASSED` trong script bị bỏ hẳn.

**Sửa kèm.** `--help` của script in dải `sed -n '2,22p'` — dải này chạm cả
`set -euo pipefail` và bốn biến cấu hình, nên đọc help thấy code shell. Thu về
`2,16p` (hết khối comment đầu file).

**Kiểm đã chạy.** `bash -n scripts/test-db.sh` OK; `bash scripts/test-db.sh
--help` in đúng khối comment; `bash scripts/test-db.sh --export` in đúng
`TEST_DATABASE_URL`. `grep` lại hai file: không còn số `passed` ghim nào (chỉ còn
các số trong câu "đã đi qua 671 → 732 → 919 → …" để giải thích vì sao không ghim).

**Chưa kiểm.** Chưa dựng DB thật rồi chạy `pytest` trong lượt này — thay đổi chỉ
là văn bản và dải `sed`, không đụng bước tạo DB hay áp migration.

## 2026-11-29 — `ux04-sticky-viewer` + `ux-metrics` RED → GREEN: item dính không đi đủ xa, và event rời hồ sơ mất khi rời cả trang

**UX-04 — nguyên nhân bố cục.** Đo trên 1440×900: cột CV là `position: sticky`
với `top: 152px`, nhưng sticky chỉ đi được trong khoảng `đáy container − chiều cao
item`. Container kết thúc ở **695px**, item cao **606px** → item dừng ở **89px**
(ngay dưới header 64px) và tiêu đề "CV gốc" thành **118px**, tức vẫn nằm dưới
thanh hàng đợi (hết ở 143px). Nó không "bị che vì top sai" — `top` không bao giờ
được dùng tới tại tiêu chí cuối.

Trong 606px đó có **32px `padding-bottom` nằm bên trong chính item dính**: khoảng
trống chết, chỉ làm item cao thêm nên đi được ít hơn. Bỏ nó → tiêu đề lên
**150px** (qua 143 nhưng chỉ dư 7px). Hạ thêm chiều cao thẻ CV từ `100vh−400px`
xuống `100vh−440px` → **181px**, dư 38px cho font/zoom khác. Kiểm ngược: trả
chiều cao thẻ về 500px (giữ đã bỏ padding) thì bài **vẫn xanh** — nên nguyên nhân
thật là 32px padding; phần hạ thẻ chỉ là dư địa. Trạng thái trước khi sửa (cả hai
còn nguyên) đo được 118px và assertion đỏ, đúng như lúc bắt đầu lượt này.

**UX-04 — kiểm ngược.** Gỡ cả hai thay đổi → 118px, đỏ ở đúng assertion `got
118px` (đo đầu lượt). Không đổi assertion nào: ngưỡng 143px giữ nguyên.

**UX-metrics — nguyên nhân.** `PROFILE_CLOSED` chỉ được ghi trong cleanup của
`useEffect`. Cleanup đó chạy khi React unmount (điều hướng trong app), nhưng
**không** chạy khi rời **cả trang**: đóng tab, dán URL, bấm Back ra khỏi app.
Lúc đó context JS bị huỷ trước khi React kịp gọi cleanup, nên mọi lượt rời kiểu
đó mất event và thời gian ở trong hồ sơ chỉ đếm được khi HR đi vòng trong app —
lỗi đo thật, không phải lỗi test. Sửa: ghi thêm ở `pagehide` (sự kiện cuối còn
kịp ghi localStorage), cờ `closed` chống ghi hai lần khi unmount sau đó.

**Kiểm đã chạy.** `npm run type-check` OK; `npm run build` OK;
`node tests/ux04-sticky-viewer.e2e.cjs` → OK với **181px**;
`node tests/ux-metrics.e2e.cjs` → OK. Sáu bài xanh khác cũng đi qua trang hồ sơ
(`sticky-bar-height`, `sticky-review-actions`, `ux02-review`,
`profile-lazy-panels`, `prefetch-next-profile`, `capabilities`) vẫn PASS sau khi
đổi bố cục. `node --test tests/test-manifest.test.cjs` → 5/5 pass. Chuyển cả hai
sang `GREEN`; nhóm RED nay **rỗng**.

**Chưa kiểm.** Job CI thật trên runner; luồng với backend thật (hai bài chỉ mock
`/v1`); và chưa xem trực quan trang hồ sơ — kết luận "thoát thanh" dựa trên số
đo DOM (`getBoundingClientRect`) trong trình duyệt headless, không phải ảnh chụp.

## 2026-11-29 — `intake-ui` chuyển RED → GREEN: nút "Ứng tuyển thử nghiệm" không bị chặn, nó đã bị bỏ

**Giả thuyết cần kiểm.** Yêu cầu đặt ra là nút "Ứng tuyển thử nghiệm" bị chặn
bởi một điều kiện nào đó (route mock thiếu, cờ cấu hình, hay điều kiện dữ liệu).
Kiểm lại: `grep` toàn `frontend/src` **không có** chuỗi đó — nó chỉ còn trong
`en.json` và test. `2a7090a` ("xử lý bốn điểm phản hồi sau lượt test đầu") đã bỏ
nút trên từng tin và chuyển sang bấm cả dòng (`role="button"`, nhãn
`Xem chi tiết {title}`). Không cờ nào, mock nào hay điều kiện dữ liệu nào bật
được nút đó — nó không còn tồn tại. Giả thuyết sai, lần thứ ba trong chuỗi này.

**Sửa (test, không nới assertion).** Trỏ về điều khiển đang có: dòng tin
`Xem chi tiết` ở ngữ cảnh tiếng Việt, `View details` ở ngữ cảnh tiếng Anh — cả
nhánh tiếng Anh trước đó còn dùng nhãn Việt cho các ô (`Tên tổng hợp`,
`Gửi hồ sơ thử nghiệm`), trong khi trang đã dịch, nên đổi theo `Synthetic name`
/ `Send test application`. Ba route mà trang/khung trang thật sự gọi được thêm
vào mock: `/v1/careers/filters` (gọi khi mount; trước đây rơi vào nhánh 500 và bị
g ghi vào `errors`), `/v1/notifications` và `/v1/dashboard/work-queue`
(`AppLayout` hỏi ở mọi trang đã đăng nhập).

**Một chỗ nối thiếu ở CI.** `tests/run-e2e.cjs` spawn từng bài mà **không** đặt
`HRA_E2E_SYNTHETIC`, và job `frontend-e2e` cũng không — nên chỉ chuyển bài sang
GREEN là CI đỏ ngay ở dòng guard của bài. Runner nay đặt cờ đó khi spawn (nó đã
là nơi chỉ nhận server cục bộ dùng một lần), không đổi cấu hình CI.

**Kiểm đã chạy.** `node tests/intake-ui.e2e.cjs` → cả bốn dòng OK (careers retry +
withdrawal, gmail retry + identity, talent pool, thông báo lỗi theo ngôn ngữ).
Kiểm ngược: gỡ 3 route mock vừa thêm → đỏ với `Unexpected API: GET
/v1/careers/filters`, `/v1/notifications`, `/v1/dashboard/work-queue`; trả lại →
xanh. Chạy đúng đường CI: `node tests/run-e2e.cjs --group green --only intake`
với `HRA_E2E_SYNTHETIC` **chưa** đặt → `PASS intake-ui.e2e.cjs 10.2s`.
`node --test tests/test-manifest.test.cjs` → 5/5 pass. Chuyển bài sang `GREEN`
trong `e2e-manifest.cjs` (RED còn 2 bài). Không đụng mã nguồn nên không chạy lại
`build`/`type-check` cho lượt này.

**Chưa kiểm.** 2 bài RED còn lại (`ux-metrics`, `ux04-sticky-viewer`); job CI thật
trên runner; luồng thật với backend (bài chỉ mock `/v1` trong trình duyệt).

## 2026-11-29 — `careers-public` chuyển RED → GREEN: mỗi dòng tin chỉ còn một điều khiển "Xem chi tiết"

**Vấn đề.** Mỗi dòng tin trên `/careers` là một `Box role="button"` có
`aria-label = t('Xem chi tiết {0}', title)`, bên trong lại là một `Button` MUI
nhãn `Xem chi tiết`. Playwright so tên theo kiểu **chứa chuỗi**, nên
`getByRole('button', { name: 'Xem chi tiết' })` khớp cả hai phần tử — đếm ra **2**.
Đây cũng là lỗi a11y thật: hai điều khiển lồng nhau cùng một hành động, trình
đọc màn hình đọc hai lần.

**Sửa (ở trang, không sửa assertion).** Nhãn CTA đổi từ `Button` thành `Box
component="span"` chỉ để nhìn. Điều khiển tương tác duy nhất của dòng vẫn là cả
thẻ `role="button"`: bấm cả dòng, `Enter`/`Space`, `aria-label` và vùng bấm rộng
giữ nguyên; bấm đúng vào nhãn đỏ vẫn mở form vì sự kiện nổi lên thẻ (không cần
`stopPropagation` nữa). Bản tiếng Anh cũng chỉ còn một: `aria-label` dịch thành
"View details: {title}" nên vẫn khớp `name: 'View Detail'`.

**Một assertion còn lỗi thời.** Dòng chờ heading `Open positions` sau khi chuyển
sang tiếng Anh: `8728dcc` ("78 khoá không còn trả về tiếng Việt, 30 giá trị trùng
được tách") đã đổi `"Vị trí đang tuyển dụng"` từ "Open positions" thành
"Positions hiring now", vì "Open positions" nay thuộc khoá "Vị trí đang mở".
Assertion đổi sang bản dịch đang dùng — vẫn là "heading phải đổi ngôn ngữ",
không phải bỏ kiểm.

**Kiểm đã chạy.** `npm run build` OK; `npm run type-check` OK;
`node tests/careers-public.e2e.cjs` → in dòng OK. Kiểm ngược theo AGENTS §3: gỡ
sửa trang ra (trả lại `Button`), build lại, chạy bài → đỏ đúng dòng 79 với
`actual: 2, expected: 1`; trả sửa lại → xanh.
`node --test tests/test-manifest.test.cjs` → 5/5 pass. Chuyển bài sang `GREEN`
trong `e2e-manifest.cjs` (RED còn 3 bài).

**Chưa kiểm.** 3 bài RED còn lại (`intake-ui`, `ux-metrics`, `ux04-sticky-viewer`);
job CI trên runner; luồng thật với backend (bài chỉ mock `/v1`); và chưa xem
trực quan trang `/careers` sau khi đổi nhãn CTA — chỉ kiểm bằng DOM/roles trong
trình duyệt headless.

## 2026-11-29 — `test-data-purge-mock` chuyển RED → GREEN: mock đủ 10 route cấu hình AI của `/admin`

**Vấn đề.** `/admin` chỉ render cụm `Tabs` khi `config && options`. Mock của bài
(patch riêng, không dùng `fixtures/hr-screens.cjs`) trả `{}` cho mọi route lạ, nên
`active.data.config` là `undefined` → cả cụm `Tabs` không render → tab
"Dọn dữ liệu test" không tồn tại và `getByRole('tab', …)` hết giờ chờ. Lỗi nằm ở
mock, không ở trang.

**Sửa.** Thêm 10 route đúng shape thật lấy từ `backend/app/api/admin.py`:
`ai/active-config` (có `config`), `worker/health`, `ai/options`, `ai/config`,
`ai/auxiliary-drafts`, `ltr/models`, `ai/bge/route-set`, `ai/ltr/selection`,
`ai/reranker`, `ai/usage-summary`. Hai chỗ dễ sai: `auxiliary-drafts` và
`ltr/models` **phải là mảng** vì `auxDrafts.filter(...)` và `ltrModels.map(...)`
nằm ngoài nhánh `hidden` của tab, trả `{}` là nổ `map is not a function`; còn
`active-config` phải có `config.provider = 'local'` để trang đi nhánh
`options.models` / `options.endpoints` chứ không đòi API key.

**Hai lỗi nữa lộ ra sau khi Tabs render được**, cả hai đều là lỗi thật của test/
trang, không phải chỗ để nới assertion:

1. Bài chờ `getByText(/không tách rời được/)` — câu đó **đã bị gỡ** ở `2958e25`,
   nơi cảnh báo mở rộng phạm vi đổi sang `scope_note` do máy chủ soạn
   (`services/test_data_purge.py::_scope_note`: "Phạm vi được mở rộng sang: … khoá
   ngoại chặn …"). Mock nay trả đúng `scope_note` đó; assertion kiểm tiêu đề UI
   ghép từ `implied_scopes` + vế lý do trong câu của máy chủ. Không nới: vẫn là
   hai lần chờ "phải báo ra", chỉ đổi sang câu đang tồn tại.
2. `data-testid="purge-confirm-input"` nằm trên `FormControl` bọc ngoài nên
   `fill()` báo "Element is not an `<input>`". Chuyển vào `inputProps` để nó rơi
   đúng thẻ `<input>` (`TestDataPurge.tsx`).

**Kiểm đã chạy.** `npm run build` OK; `npm run type-check` OK; mock ban đầu để
nguyên thì bài đỏ đúng chỗ (chờ tab) — đo lại ngay trong lượt này trước khi sửa;
sau khi sửa: `node tests/test-data-purge-mock.e2e.cjs` → `purge e2e: OK`;
`node --test tests/test-manifest.test.cjs` → 5/5 pass (gồm ràng buộc "nhóm xanh
phải được CI gọi thật"). Chuyển bài sang `GREEN` trong `e2e-manifest.cjs`, RED
còn 4 bài.

**Chưa kiểm.** 4 bài RED còn lại (`careers-public`, `intake-ui`, `ux-metrics`,
`ux04-sticky-viewer`); job CI (chạy trên runner khác); test backend cần DB; và
luồng thật với backend — bài này chỉ mock `/v1` trong trình duyệt, nên nó chứng
minh giao diện phản ứng đúng với shape đã mock, **không** chứng minh
`/admin/test-data/*` của máy chủ chạy đúng.

## 2026-11-28 — Soát 5 bài e2e RED: không bài nào thiếu `/v1/notifications`, mỗi bài một nguyên nhân khác

**Giả thuyết cần kiểm.** Yêu cầu đặt ra là "5 bài RED chết vì
`fixtures/hr-screens.cjs` thiếu route `/v1/notifications`". Kiểm lại thì fixture
dùng chung **đã có** route đó từ `df9a63c` (`hr-screens.cjs:433`, trả
`{ items: [], unread_count: 0 }`), cùng `work-queue` (429) và
`duplicate-signals` (445). Cả 5 bài trong RED cũng không dùng fixture chung —
mỗi bài tự `context.route('**/v1/**')`. Nên giả thuyết sai; sửa fixture không
làm bài nào xanh.

**Đo lại nhóm đỏ** (Next 15.5.29 đã build, cổng 3100, Chromium headless shell):
**0/5 xanh, 71,7s**. Năm nguyên nhân, đo bằng cách chạy từng bài và probe trang:

| Bài | Lỗi thật | Nguyên nhân |
| --- | --- | --- |
| `careers-public` | `TimeoutError` chờ heading `Vị trí đang tuyển dụng` | trang gọi thêm `/v1/careers/filters`; mock trả `{}` → `filters.job_families` là `undefined` → `undefined.filter` → trang trắng |
| `test-data-purge-mock` | `TimeoutError` chờ tab `Dọn dữ liệu test` | tab nằm trong `config && options` của `/admin`; mock trả `{}` nên `active.data.config` là `undefined` → cả cụm `Tabs` không render |
| `intake-ui` | `TimeoutError` chờ nút `Ứng tuyển thử nghiệm` | nút không xuất hiện, kể cả khi đặt `HRA_E2E_SYNTHETIC=1` |
| `ux-metrics` | `AssertionError: leaving the profile records the leave event` | sự kiện rời hồ sơ không được ghi |
| `ux04-sticky-viewer` | `AssertionError: … got 118px` | tiêu đề CV không thoát thanh dính 143px |

**Đã sửa một chỗ, đúng loại "mock thiếu route".** `careers-public` gọi
`/v1/careers/filters` (`app/careers/page.tsx:84`) mà mock của bài không trả lời,
rơi vào nhánh cuối `json({})`. Thêm route trả `{ employment_types: [],
job_families: [] }` vào `installCareersApi` — **không sửa assertion nào**. Kết
quả: trang hết trắng, đi được tới bước kiểm ngôn ngữ.

Nhưng bài đó **vẫn đỏ**, vì lý do khác và thật: trang render **2** phần tử khớp
`getByRole('button', { name: 'Xem chi tiết' })` — thẻ nghề nghiệp là `DIV
role=button` với `aria-label` "Xem chi tiết {title}" (`careers/page.tsx:241`)
lồng một `BUTTON` cùng nhãn (dòng 263). Đây là lỗi a11y của trang (điều khiển
tương tác lồng nhau), không phải lỗi mock. Muốn xanh phải sửa trang (bỏ một
trong hai) hoặc nới assertion — cả hai đều ngoài phạm vi một sửa mock, nên
**không làm**. Lý do trong RED đã cập nhật theo đúng lỗi quan sát được.

**Không bài nào được chuyển sang GREEN.** RED vẫn 5, GREEN vẫn 38.

**Đã chẩn đoán, chưa sửa** (mỗi cái là một việc riêng, không phải một route):
`test-data-purge-mock` cần mock `/v1/admin/ai/active-config` (có `config`),
`/v1/admin/ai/options`, `/v1/admin/worker/health`, `/v1/admin/ai/config`,
`/v1/admin/ai/auxiliary-drafts`, `/v1/admin/ltr/models`,
`/v1/admin/ai/bge/route-set`, `/v1/admin/ai/ltr/selection`,
`/v1/admin/ai/reranker`, `/v1/admin/ai/usage-summary` — thiếu `route_set`,
`selection`, `config` là trang nổ hoặc ẩn tab. `intake-ui` cần xem vì sao nút
"Ứng tuyển thử nghiệm" không render. `ux-metrics` và `ux04-sticky-viewer` là lỗi
hành vi/bố cục thật, không liên quan mock.

**Chưa kiểm.** Chưa chạy lại `npm run test:e2e:green` sau khi sửa `careers-public`
— thay đổi chỉ thêm một nhánh route vào mock của một bài đang RED, không ảnh
hưởng nhóm xanh, nhưng chưa đo lại để nói chắc.

## 2026-11-28 — Đồng bộ số test backend ở `AGENTS.md` và `scripts/test-db.sh`: 919 / 187

**Vấn đề.** Hai chỗ người mới đọc trước khi chạy test vẫn ghi số cũ: `AGENTS.md`
§1.1 (`# kỳ vọng: 671 passed`) và tiêu đề §1.1 (`174 skipped`). `scripts/test-db.sh`
đã được sửa trước đó nhưng ghim **918**, trong khi lượt sửa ngay sau đó thêm một
test nên số thật là **919** — tức chính bản sửa cũng đã lệch. Người chạy thấy số
khác tài liệu sẽ tưởng mình dựng DB sai hoặc tưởng thiếu test.

**Số đo, ngày 2026-11-28, PostgreSQL 16.2 + pgvector 0.6.2 của bundle `pgserver`
(`scripts/local-pg.sh`), DB trắng do `scripts/test-db.sh` dựng:**

| Trạng thái | Kết quả |
| --- | --- |
| Đã export `TEST_DATABASE_URL` | **919 passed, 0 skipped** |
| Chưa export (hoặc tên DB không kết thúc `_test`) | **732 passed, 187 skipped** |

187 là số test **cần** DB, không phải test hỏng — đó là con số phải thấy khi quên
dựng DB, nên tiêu đề §1.1 nay ghi 187 thay vì 174.

**Sửa.** `AGENTS.md` §1.1: tiêu đề `174 skipped` → `187 skipped`, dòng lệnh
`671 passed` → `919 passed`, thêm bảng hai trạng thái kèm môi trường đo và câu
"số cũ 671 là của thời ít test hơn". `scripts/test-db.sh`: `EXPECTED_PASSED`
918 → 919, tiêu đề file `174 integration test` → `187`, comment nói thêm trường
hợp không có DB (`732 passed, 187 skipped`), và dòng in cuối ghi ngày đo.

Cả hai file vẫn giữ câu "CI dùng PostgreSQL 17 + pgvector 0.8.x nên số có thể
lệch; khi lệch thì log job `backend-integration` là chuẩn" — để không ai lấy số
của máy áp cho CI.

**Kiểm.** `bash -n scripts/test-db.sh` sạch; chạy lại phần cuối script in ra đúng
`Kỳ vọng: 919 passed, 0 skipped` kèm môi trường đo. `grep 671` trong hai file chỉ
còn ở hai câu giải thích lịch sử (cố ý giữ). Hai con số 919 và 732/187 đều là kết
quả chạy thật trong lượt này, không suy đoán.

**Chưa kiểm.** Chưa chạy trên CI (PG 17 + pgvector 0.8.x) nên **chưa biết** số ở
đó là bao nhiêu — vì vậy tài liệu chỉ định log CI làm chuẩn. Các tài liệu khác
còn nhắc 671 (`doc/PLAN_4_AGENT.md`, `doc/TICKETS_AGENT.md`,
`doc/CHECKLIST_DEPLOY_LAN_DAU.md`, `doc/RA_SOAT_*.md`) **không** sửa trong mục
này: chúng là ghi chép tại thời điểm của chúng, không phải hướng dẫn chạy test.

## 2026-11-28 — Soát nhiễm trạng thái giữa hai lần chạy: chỉ `audit_events` còn nhiễm

**Vấn đề.** Commit `b84d617` đã sửa một ca nhiễm (`app_settings` giữ
`deadline_soon_days = 14` sau khi test PATCH), nhưng đó là ca *tình cờ gặp*: chạy
hai lần liền trên cùng DB thì đỏ, chứ không có cách nào biết còn bảng nào khác
đang giữ trạng thái. Cần soát có hệ thống, và ghi lại đã soát bảng nào để lần sau
không soát lại từ đầu.

**Cách soát.** Chạy **toàn bộ** suite backend 4 lượt liên tiếp trên **cùng một DB**
(`hra_fixnum_test`, cổng 55441, không dựng lại giữa các lượt). Sau mỗi lượt, chụp
cả 68 bảng của `app_private`, `auth`, `public`: số dòng + md5 của toàn bộ nội dung
sau khi **che các cột `uuid` và thời gian** — nếu không che, mọi bảng đều "đổi"
mỗi lượt chỉ vì id và `created_at` mới, và phép so sánh thành vô dụng. Với những
bảng còn khác, dump từng dòng (vẫn che cột biến động) rồi đọc giá trị thật để
tách "giá trị sinh mỗi lượt" khỏi "trạng thái mang sang". Cũng soát `pg_sequences`:
chỉ **một** sequence có giá trị (`app_private.audit_event_chain_seq`).

**Kết quả soát 68 bảng.**

| Nhóm | Số bảng | Kết luận |
| --- | --- | --- |
| Không đổi cả số dòng lẫn giá trị | 58 | sạch |
| Chỉ đổi ở cột sinh mỗi lượt | 9 | sạch (xem cột gây đổi bên dưới) |
| Nhiễm thật | 1 | `audit_events` |

Số dòng **không đổi** ở mọi bảng qua cả 4 lượt — không bảng nào tích luỹ dữ liệu;
nếu chỉ so số dòng thì sẽ kết luận sai là không có nhiễm, nên phải so cả giá trị.

9 bảng "đổi mà sạch", kèm cột gây đổi (đều là giá trị sinh ngẫu nhiên mỗi lượt):

| Bảng | Cột đổi giữa hai lượt |
| --- | --- |
| `ai_auxiliary_config_drafts` | `api_key_ciphertext` (Fernet, IV ngẫu nhiên), `model_version` |
| `ai_configuration_versions` | `api_key_ciphertext`, `fallback_config_ids` (uuid) |
| `bge_route_sets` | `route_config_ids` (uuid) |
| `deletion_events` | `application_opaque_id` (sha256 của application id) |
| `ltr_managed_selections` | `model_version`, `artifact_sha256` |
| `ltr_model_review_events` | `model_version`, `artifact_sha256` |
| `ltr_model_versions` | `model_version`, `artifact_sha256` |
| `positions` | `position_code` (uuid) |
| `talent_pool_consents` | `token_hash` (token ngẫu nhiên) |

Bảng thứ 10 có đổi giá trị là `audit_events` (`event_hash`, `previous_event_hash`
băm cả `event_id`/`created_at` nên luôn khác), nhưng nó không sạch: xem ngay dưới.

**Bảng nhiễm thật: `app_private.audit_events`.** Không phải dòng dữ liệu — dòng bị
xoá đúng — mà là **sequence** `app_private.audit_event_chain_seq`. Fixture dùng
`TRUNCATE app_private.positions CASCADE`; CASCADE xoá `audit_events` (nó có FK tới
`positions`), nhưng PostgreSQL chỉ đặt lại sequence của bảng được truncate **trực
tiếp**, không đặt lại sequence của bảng bị xoá qua cascade. Trigger
`set_audit_event_hash` luôn `nextval`, nên event đầu tiên của lần chạy sau nối
tiếp số của lần trước — **đo được 2998, 3000 ở lượt trước và 3748, 3750 ở lượt
sau**. Không test nào đỏ vì chưa test nào ghim số này, nhưng chuỗi hash "mới"
không còn bắt đầu ở số nhỏ, và mọi phép kiểm dựa vào `chain_sequence` (đối chiếu
`previous_event_hash`, đếm event của một ca) sẽ phụ thuộc vào việc đã chạy bao
nhiêu lượt trước đó.

**Sửa.** Thêm `RESTART IDENTITY` vào đúng ba fixture có truncate kéo theo
`audit_events`:

- `backend/tests/test_phase1_integration.py` — fixture `seed` (positions CASCADE)
- `backend/tests/test_interviews_list_permissions_db.py` — fixture `calendar` (positions CASCADE)
- `backend/tests/test_accounts.py` — `reset_disposable_database` (auth.users CASCADE; `audit_events` cũng có FK tới `auth.users`)

Cú pháp phải là `TRUNCATE … RESTART IDENTITY CASCADE`, **không** phải
`… CASCADE RESTART IDENTITY` (sai thứ tự là lỗi cú pháp).

**Test ghim.** `test_audit_chain_restarts_after_fixture_clears_audit_events` trong
`test_phase1_integration.py` khẳng định sau fixture: sequence ở trạng thái đã đặt
lại (`last_value = 1`, `is_called = false`), event thử có `previous_event_hash
IS NULL` và `chain_sequence <= 2`. Không khẳng định `== 1` vì cột có DEFAULT
`nextval` **và** trigger cũng `nextval` — một INSERT tiêu hai số (đã ghim ở
`test_test_data_purge.py`), nên event đầu là 2 khi DEFAULT còn, là 1 khi luồng
purge đã gỡ DEFAULT.

**Kiểm ngược.** Gỡ `RESTART IDENTITY` khỏi fixture `seed` rồi chạy riêng test:
**đỏ** với `assert (2, True) == (1, False)` — tức sequence nối tiếp thay vì đặt
lại. Khôi phục thì **xanh 2 lượt liền** trên cùng DB.

**Kết quả toàn bộ suite trên cùng DB `hra_fixnum_test` (không dựng lại):**

| Lượt | Kết quả |
| --- | --- |
| 1–4 (trước khi sửa) | 918 passed mỗi lượt |
| 5 (sau khi sửa, có test mới) | **919 passed, 118,01s** |
| 6 (lượt liền sau, cùng DB) | **919 passed, 126,39s** |

Sau khi sửa, `audit_events` vẫn còn trong nhóm "đổi giá trị" nhưng chỉ vì
`event_hash` băm cả `event_id`/`created_at`; số chuỗi thì đã đúng: lượt cuối có
`chain_sequence` 2 và 4, `previous_event_hash` của event đầu là `NULL`.

**68 bảng đã soát** (`app_private` 67 bảng + `auth.users`):

```
account_initialization, ai_auxiliary_config_drafts, ai_configuration_versions,
ai_policy_versions, ai_runtime_controls, app_settings, application_documents,
application_identities, application_private_notes, application_retention_cases,
application_status_events, applications, assessment_policy_versions, assessment_runs,
audit_events, bge_route_sets, careers_intake_receipts, criteria_approval_events,
criteria_items, criteria_versions, criterion_assessment_results, cv_batch_items,
cv_batches, cv_chunk_embeddings, deletion_events, deletion_jobs, departments,
document_processing_runs, duplicate_signals, evidence_items, gmail_test_messages,
hr_criterion_reviews, interview_notifications, interview_participants, interviews,
jd_versions, job_families, llm_usage_attempts, ltr_managed_selections,
ltr_model_review_events, ltr_model_versions, operation_recovery_events, operations,
position_access_grants, position_assignments, position_create_requests,
position_status_events, positions, profile_facts, profile_versions, ranking_items,
ranking_runs, reranker_selections, retention_policy_versions, rubric_template_items,
rubric_template_versions, rubric_templates, scorecard_reopen_events,
shortlist_feedback, shortlist_scorecard_criteria, shortlist_scorecards,
shortlist_share_items, shortlist_shares, talent_pool_consents,
talent_pool_demo_consents, user_profiles, user_role_assignments, auth.users
```

**Chưa kiểm.** (1) Chưa chạy trên CI (PG 17 + pgvector 0.8.x) — số test và hành vi
`RESTART IDENTITY` ở đó chỉ suy ra từ tài liệu PostgreSQL, chưa đo. (2) Phép soát
chỉ thấy trạng thái **lộ ra qua dữ liệu trong DB**: một bảng giữ nguyên giá trị
nhưng đổi *ý nghĩa* (ví dụ cờ "đã xử lý" mà không test nào đọc) sẽ không bị phát
hiện. (3) Trạng thái ngoài DB — file trong `LOCAL_STORAGE_PATH` (mỗi test dùng
`tmp_path`), hàng đợi/Redis/LLM giả lập — không nằm trong phép soát này. (4) Bảng
thêm sau này không tự động được soát; muốn soát lại thì chạy hai lượt liền trên
cùng DB và so fingerprint đã che cột `uuid`/thời gian như mô tả ở trên.

## 2026-11-28 — `scripts/test-db.sh` in "kỳ vọng 671 passed": số cũ, và không nói đo trên DB nào

**Vấn đề.** Dòng cuối của `scripts/test-db.sh` — dòng người chạy đọc ngay trước
khi gõ `pytest` — ghi cứng `671 passed`. Bộ test backend nay là **918**. Một
người dựng DB trắng, thấy `918 passed, 0 skipped` sẽ tưởng mình dựng sai (có thể
đi tìm DB khác, hoặc tệ hơn là bỏ qua `skipped`), trong khi thực ra mọi thứ
đúng. Con số cũ nằm lại vì nó không gắn với thứ gì kiểm được: không ai sửa nó
khi thêm test, và nó không nói mình đo ở đâu — PG 16.2 cục bộ hay PG 17 trên CI
cũng có thể lệch số.

**Sửa.** Đưa số thành hằng `EXPECTED_PASSED=918` ở đầu script (một chỗ để sửa,
có comment nói rõ sửa khi nào), và in kèm **môi trường đã đo**: DB trắng do
chính script tạo, PostgreSQL 16.2 + pgvector 0.6.2 của bundle `pgserver`
(`scripts/local-pg.sh`), cục bộ. Thêm một câu: CI chạy PG 17 + pgvector 0.8.x
nên số có thể lệch, khi hai bên khác nhau thì **log job `backend-integration`
là chuẩn**, không phải dòng này. Không đổi hành vi dựng DB: cùng migration,
cùng bỏ qua `00035`, cùng chặn host/tên DB.

**Kiểm.** Dựng lại từ `/tmp` trắng: `bash scripts/local-pg.sh --port 55441
--name hra_fixnum_test` (tạo venv, bundle PG 16.2, hai shim extension, DB, áp
migration), rồi `pytest backend/tests -q` với `TEST_DATABASE_URL` trỏ vào DB đó
→ **918 passed, 22 warnings, 0 skipped, 143,08s**. Đúng bằng số in ra, nên dòng
kỳ vọng nay kiểm ngược được: sửa `EXPECTED_PASSED` thành số khác là thấy ngay
nó lệch với lần chạy thật. `bash -n scripts/test-db.sh` sạch; chạy lại phần
cuối script in ra đúng 918.

**Chưa kiểm.** Chưa chạy lại trên CI (PG 17 + pgvector 0.8.x) nên **chưa biết**
CI ra đúng 918 hay lệch — vì vậy dòng mới nói rõ log CI là chuẩn. `AGENTS.md`
§1.1 (dòng 32) vẫn ghi "kỳ vọng: 671 passed"; mục này **không** sửa file đó —
cần người điều phối đồng ý vì nó là quy ước chung của 4 agent.

## 2026-11-28 — Sáu bài e2e đỏ vì mock riêng thiếu route của khung trang

**Vấn đề.** Nhóm RED của `tests/e2e-manifest.cjs` có 6 bài đỏ cùng một lý do:
mock của chúng trả 500 cho `/v1/notifications`, `/v1/dashboard/work-queue` và
`/v1/positions/p1/duplicate-signals`. Ba route này không thuộc trang mà bài kiểm
— chúng do `AppLayout` (chuông thông báo, thẻ hàng đợi việc) và màn danh sách ứng
viên gọi ngay khi mount. Test đếm mọi request ngoài danh sách là lỗi, nên một
route mới của khung trang làm đỏ cả một nhóm không liên quan.

Điểm dễ chẩn đoán sai: fixture dùng chung `tests/fixtures/hr-screens.cjs` **đã**
có hai route đầu (từ `df9a63c`). Sáu bài này không dùng `installMockApi` — mỗi
bài tự `context.route('**/v1/**')` với danh sách route riêng, nên sửa fixture
chung không mở khoá được gì. Phải sửa đúng mock của từng bài.

**Sửa.** Thêm route trả **dữ liệu rỗng** vào mock riêng của từng bài:
`{ items: [], unread_count: 0 }` cho `/v1/notifications`, `[]` cho
`/v1/dashboard/work-queue` và `/v1/positions/p1/duplicate-signals`. Không đổi
một assertion nào, không nới điều kiện nào: các bài vẫn khẳng định
`unexpected == []`, nên route biến mất là đỏ lại ngay.

**Kết quả `npm run test:e2e -- --group red`** (Next 15.5.29 dựng bằng
`npm run build`, cổng 3100, Chromium headless shell 156):

| Trước khi sửa | Sau khi sửa |
| --- | --- |
| 0/11 xanh, 122,4s | **6/11 xanh, 5 đỏ, 123,4s** |

6 bài xanh: `a11y-mock`, `applicants-large-list-mock`, `draft-back-guard-mock`,
`retention-ui`, `shortlist-filter-mock`, `shortlist-workspace-mock`. 5 bài còn
đỏ giữ nguyên lý do cũ (`careers-public`, `test-data-purge-mock`, `intake-ui`,
`ux-metrics`, `ux04-sticky-viewer`) — không đụng vào.

**Manifest.** 6 bài chuyển từ RED sang GREEN, danh sách GREEN sắp theo tên
(32 → **38 bài**); RED còn 5 dòng. `npm run test:unit` = **237 pass** (gồm 5 test
canh manifest: file nào cũng có trong manifest, không khai file ma, không khai
trùng nhóm, và CI thật sự gọi nhóm xanh).

**Nhóm xanh (CI chạy đúng nhóm này).** `npm run test:e2e:green` = **38/38 xanh,
328,0s** trên cùng server vừa build — 6 bài mới không những xanh riêng lẻ mà còn
xanh khi chạy chung nhóm.

**Kiểm ngược.** Chính là lần chạy "trước khi sửa" ở bảng trên: gỡ route thì bài
đỏ đúng ở dòng `unexpected == []` với tên route vừa gỡ, nên test kiểm đúng thứ
nó nói chứ không phải xanh vì bị nới.

**Chưa kiểm.** Chưa chạy trên Chromium của CI (job `frontend-e2e` cài bằng
`--with-deps`); máy này thiếu thư viện hệ thống nên Chromium chạy bằng
`LD_LIBRARY_PATH` trỏ tới các gói giải nén trong `/tmp` — nếu CI đỏ, nghi thứ tự
này trước.

## 2026-11-27 — Nhiễm trạng thái giữa hai lần chạy: `seed` phải đặt lại ngưỡng HR

**Vấn đề.** `test_hr_settings_round_trip_and_reach_the_work_queue` PATCH
`deadline_soon_days` thành 14 rồi khẳng định `previous_value == 7` và
"với ngưỡng 7 thì chưa có việc" — nhưng nó **không trả ngưỡng về 7**. Fixture
`seed` chỉ truncate `app_private.positions` và `departments`; `app_settings` không
nằm trong CASCADE của bảng nào nên giá trị 14 sống sót sang lần chạy sau trên
cùng DB. Lần thứ hai đỏ ngay ở `assert deadline_items() == []`, và thông điệp
không hề nói "DB bẩn" nên rất dễ bị đọc thành lỗi flaky.

Vì sao không ai thấy: mỗi lần chạy thường dựng DB mới (`scripts/test-db.sh` từ
chối tạo lại DB đã có), còn CI luôn có container trắng. Chỉ khi chạy lại trên
**cùng** DB — đúng thứ vừa làm được nhờ `scripts/local-pg.sh` — lỗi mới lộ.

**Sửa.** Trong fixture `seed`: đặt lại hai dòng về giá trị migration 00033 đã seed
(7) bằng upsert `ON CONFLICT ... DO UPDATE SET value_int = 7, updated_by = NULL`.
Chọn upsert chứ không `TRUNCATE app_private.app_settings`:

* TRUNCATE cũng làm test xanh (vì `load_settings` tự trả mặc định từ code khi bảng
  rỗng), nhưng khi đó phép kiểm "mặc định đọc lên **từ migration**, không phải
  hằng số trong code" vẫn xanh mà **không còn chứng minh điều nó nói** — đúng kiểu
  test yếu đi trong im lặng.
* Upsert giữ nguyên dòng do migration tạo, chỉ trả giá trị về mặc định, nên cả hai
  phép kiểm đều đúng nghĩa.

**Kiểm ngược (cùng một DB, cổng 55441).** DB đang ở trạng thái bẩn
(`deadline_soon_days = 14`):

| Lần chạy | Có dòng đặt lại | Kết quả |
| --- | --- | --- |
| 1 | có | **1 passed** |
| 2 | có | **1 passed** |
| 1 | gỡ dòng (ngưỡng đặt tay về 7) | 1 passed — và để lại 14 |
| 2 | gỡ dòng | **1 failed**: `assert ['POSITION_DEADLINE_SOON'] == []` |

Gỡ dòng sửa là đỏ, giữ dòng là xanh — test kiểm đúng thứ nó nói.

**Đã chạy (cùng DB, không dựng lại).** `pytest backend/tests/test_phase1_integration.py`
**3 lần liên tiếp: 94 passed** mỗi lần (81,9s / 72,6s / 68,8s); sau đó
`pytest backend/tests -q` = **918 passed**; `ruff --select F` trên file vừa sửa:
All checks passed. Đọc lại bảng sau khi chạy: cả hai ngưỡng = 7.

**Chưa kiểm.** Mới soát `app_settings`. Chưa rà các bảng khác mà fixture không
truncate và test có ghi (`ai_runtime_controls` được fixture bật/tắt lại,
`llm_usage_attempts` được truncate tại chỗ trong một test) — nếu còn bảng nào giữ
trạng thái thì triệu chứng sẽ y hệt và cách tìm cũng y hệt: chạy hai lần trên cùng
DB. `scripts/test-db.sh` vẫn in "kỳ vọng 671 passed" (số cũ, thực tế 918).

## 2026-11-27 — `scripts/local-pg.sh`: dựng PostgreSQL cục bộ bằng một lệnh

**Vấn đề.** Bước dựng PostgreSQL để chạy integration test chỉ nằm trong đầu người
vừa làm: cài `pgserver`, tìm bundle `pginstall`, tự viết hai file extension shim,
`initdb`, `pg_ctl` với cổng riêng, rồi mới gọi `scripts/test-db.sh`. `/tmp` không
sống qua archive, nên phiên sau mất trắng và phải mò lại — mò sai một bước thì
triệu chứng rất khó đọc (Chromium báo thiếu font, test báo "Target page closed",
psql báo thiếu extension…).

**Script làm gì.** `bash scripts/local-pg.sh [--port 55433] [--name hra_agent_test]`
— bốn bước, mỗi bước kiểm trước khi làm:

1. Venv + `pgserver`: bundle PostgreSQL tự chứa, không cần root, không đụng
   PostgreSQL hệ thống (`/tmp/venv` mặc định).
2. Hai **shim extension** thuần SQL, kèm chú thích vì sao chúng trung thực:
   - `uuid-ossp`: `uuid_generate_v4()` → `gen_random_uuid()` của core (cùng là
     UUID v4 ngẫu nhiên; bundle không có libuuid).
   - `pgcrypto`: `digest(data, algo)` trên `sha256/sha384/sha512/sha224/md5` của
     core. PG 16 buộc pgcrypto phải có OpenSSL, mà máy chỉ có header OpenSSL 3.5
     (của Node) lệch ABI với libcrypto 3.0.13 — không dựng được bản thật. Cùng
     thuật toán, cùng byte đầu ra, nhưng **không** có `crypt()`/`pgp_sym_encrypt()`;
     nếu migration sau này cần chúng thì shim không đủ.
3. `initdb` + `pg_ctl` trên cổng riêng theo agent, socket riêng, log riêng; chờ
   `pg_isready` thay vì `sleep` mù.
4. Giao phần schema cho `scripts/test-db.sh` — vẫn là nguồn duy nhất của role
   stub, `schema auth` và danh sách migration (không chép sang đây).

`--stop` tắt server, giữ dữ liệu. Chạy lại khi server đang chạy thì chỉ tạo DB mới,
không khởi động lại và không ghi lại shim.

**Khác biệt với CI (PG 17 + `pgvector/pgvector:pg17`).** Ghi ở đầu script:

| | Máy (script này) | CI |
| --- | --- | --- |
| PostgreSQL | **16.2** (bundle `pgserver`, wheel tự chứa) | **17** (service container) |
| pgvector | **0.6.2** (dựng sẵn trong bundle) | **0.8.x** |
| contrib (`uuid-ossp`, `pgcrypto`) | không có → shim SQL | có thật |
| socket / auth | tự đặt `-k /tmp/pgsock`, `auth=trust`, chỉ `127.0.0.1` | service mặc định |
| locale | `C` (initdb) | mặc định image |

Hệ quả thực tế: test nào dựa vào cú pháp/opclass mới của pgvector ≥ 0.7 có thể
xanh trên CI mà đỏ ở máy (hoặc ngược lại); test nào dựa vào `crypt()` sẽ đỏ ở máy
vì shim không có. Khi nghi ngờ thì CI là chuẩn.

**Đã đo, từ `/tmp` trắng** (venv mới `/tmp/pgscript-venv`, data mới
`/tmp/pgscript-data`, cổng 55441):

- dựng xong DB trong một lần chạy (pip tải bundle, initdb 16.2, 2 shim, migration);
- `pytest backend/tests -q` trên DB đó: **918 passed, 0 skipped** (118,76s);
- chạy lại khi server đang chạy → tạo DB thứ hai, không khởi động lại;
- `--stop` → `server stopped`; chạy lại → tự `pg_ctl start` và tạo DB thứ ba.

**Chưa kiểm.** Chưa chạy trên macOS/Windows (script dùng `bash`, `awk`, `seq`).
Lần đầu cần mạng để `pip install pgserver`; máy không có mạng thì phải chép bundle
sẵn. `pgserver` bản mới có thể đổi bundle/đường dẫn — script thoát với thông báo
rõ nếu không thấy `pg_ctl`. Nhánh lỗi "server đang chạy ở cổng khác" mới chỉ được
viết, chưa dựng lại để thử. `AGENTS.md` §1.1 vẫn ghi "671 passed" (số cũ, thực tế
918) — sửa ở lần đụng file đó, không gộp vào đây.

## 2026-11-27 — 45 bài e2e: 15 bài không ai chạy, và một job CI chỉ chạy nhóm đang xanh

**Vấn đề đo được.** `frontend/tests` có **45 file `*.e2e.cjs`**. Đọc `package.json`
bằng máy: **15 file không được script nào nhắc tới** (con số 13 trong yêu cầu là
đếm thiếu — đo lại ra 15: `by-criterion-confirm-all`,
`by-criterion-double-confirm`, `careers-demo`, `criterion-queue`,
`duplicate-compare`, `finish-direct-advance`, `mandatory-fail-finish`,
`measure-review-loop`, `prefetch-next-profile`, `profile-lazy-panels`,
`review-auto-advance`, `review-double-confirm`, `sticky-bar-height`,
`sticky-review-actions`, `test-data-purge-mock`). `test-manifest.test.cjs` chỉ
canh `*.test.cjs`, nên không ai thấy. CI cũng **không có job e2e nào**.

**Cách sửa — ba mảnh.**

1. `tests/e2e-manifest.cjs`: danh sách duy nhất của cả 45 bài, chia **xanh / đỏ /
   cần stack thật**, mỗi bài đỏ có lý do đã quan sát (không phải "chắc là flaky").
2. `tests/run-e2e.cjs` + `npm run test:e2e` (cả bộ) và `npm run test:e2e:green`
   (đúng nhóm CI chạy). Mỗi bài một tiến trình riêng, có trần thời gian, in
   `PASS`/`FAIL` từng file, kết thúc bằng `x/45 xanh, y đỏ` và exit code thật.
   Runner kiểm server một lần trước khi chạy để không đẻ ra 32 lỗi giả
   "Target page has been closed".
3. Job `frontend-e2e` trong `.github/workflows/ci.yml`: cài Chromium khớp
   `playwright-core` (`npx playwright-core install --with-deps chromium`), build,
   dựng `next start` và chờ tới khi trả lời, rồi chạy **chỉ nhóm xanh**.

**Không sửa test nào để làm xanh.** 11 bài đỏ nằm nguyên trong nhóm RED kèm lý do:
nhóm lớn nhất (5 bài) chết vì fixture mock trong `fixtures/hr-screens.cjs` thiếu
`/v1/notifications` — header gọi endpoint đó ở mọi trang đã đăng nhập; sửa một
chỗ trong fixture sẽ mở khoá cả nhóm. Còn lại: `retention-ui` đếm request và coi
`/v1/notifications` + `/v1/dashboard/work-queue` là bất thường; `careers-public`,
`test-data-purge-mock`, `intake-ui` timeout chờ phần tử; `ux-metrics` sai ở
"leaving the profile records the leave event"; `ux04-sticky-viewer` đo tiêu đề CV
118px trong khi thanh dính 143px. Hai bài cần stack thật (`careers-demo`,
`synthetic-ui`) không thể chạy bằng mock.

**Đo lại bằng runner, không bằng niềm tin.**

| Nhóm | Kết quả | Thời gian |
| --- | --- | --- |
| xanh (`npm run test:e2e:green`) | **32/32 xanh** | 201,7s |
| đỏ (`--group red`) | **0/11 xanh, 11 đỏ**, exit 1 | 109,8s |

**Kiểm ngược manifest test** (2 lần, mỗi lần phục hồi rồi chạy lại):
xoá một file khỏi manifest → `moi file e2e deu co trong e2e-manifest` đỏ; đổi
bước CI `npm run test:e2e:green` thành `echo skipped` → `nhom e2e xanh phai duoc
CI goi that` đỏ. Phục hồi: 5/5 xanh.

**Đã chạy.** `test:unit` **237 pass** (234 cũ + 3 test manifest mới);
`test:i18n` 6 pass; `test:e2e:green` 32/32; `test:e2e --group red` báo đúng 11 bài.

**Chưa kiểm.** Job CI **chưa chạy thật** trên GitHub (mới kiểm cú pháp YAML bằng
mắt và bằng test canh chuỗi lệnh) — lần push đầu sẽ là lần chạy đầu. Runner ở
máy chạy Chromium 156 (headless shell) với thư viện/font cài trong `/tmp`, còn CI
cài Chromium bằng `--with-deps`; chênh lệch môi trường đó chỉ lộ ra ở job thật.
`npm run test:e2e` (cả bộ) **chưa chạy một lượt trọn vẹn**: 2 bài cần stack thật
sẽ đỏ, và 11 bài đỏ đã đo riêng.

## 2026-11-27 — Từ điển i18n: 78 khoá trả về tiếng Việt, 30 giá trị trùng, và hai test chặn

**Vấn đề.** `test:i18n` chỉ kiểm *có entry*, không kiểm entry nói gì, nên hai lỗi
im lặng cùng tồn tại:

1. **78 khoá** có giá trị y nguyên khoá tiếng Việt → giao diện tiếng Anh vẫn hiện
tiếng Việt. Con số thật lớn hơn con số đã báo trước đó (69): regex dùng bộ ký tự
thiếu (thiếu `ộ`, `ẽ`, `ậ`…) nên bỏ sót 9 khoá; test mới dùng bộ ký tự đầy đủ của
bộ test hiện có và lộ ra.
2. **30 nhóm giá trị tiếng Anh trùng** giữa các khoá → `translate` dựng bảng nghịch
Anh → Việt nên hai khoá cùng một bản dịch làm dịch ngược chọn sai khoá.

**Hai test mới** (`tests/i18n.test.cjs`, tổng 6 test):

| Test | Bắt gì |
| --- | --- |
| `không có khoá nào trả về y nguyên tiếng Việt…` | value === key và khoá có dấu tiếng Việt |
| `giá trị tiếng Anh là duy nhất…` | hai khoá cùng một bản dịch |
| `dịch ngược trả lại đúng khoá…` | chốt chặn: dịch vòng tròn 40 mẫu phải về đúng khoá gốc |

Hai danh sách miễn trừ có sẵn nhưng **để trống**: mỗi dòng thêm vào là một chỗ
người dùng tiếng Anh vẫn đọc tiếng Việt, hoặc một chỗ dịch ngược nhập nhằng —
phải kèm lý do cụ thể (tên riêng/mã).

**Sửa.** 2090 → **2081 entry**:

- **78 dòng dịch thật** (không phải `"X": "X"`), gồm cả các câu dài về rubric mẫu,
tiêu chí AI, nhóm vị trí, loại việc làm, cảnh báo tệp chưa quét virus.
- **30 nhóm trùng** được tách bằng bản dịch khác nghĩa: `Đang chờ`/`Chờ xử lý` →
`Pending`/`Queued`, `Điểm`/`Chấm điểm` → `Score`/`Grading`, `Sửa`/`Chỉnh sửa` →
`Edit`/`Modify`, `Vị trí tuyển dụng`/`Danh sách vị trí tuyển dụng` → `Recruitment
positions`/`Recruitment positions list`, …
- **9 khoá bị bỏ**: 2 khoá rác có khoảng trắng đầu (`"                      Đã xử
lý"`), 2 khoá chết (`Từ khóa bằng chứng`, `Shortlist chia sẻ`), và 5 khoá gộp về
một lối viết trong mã: `Huỷ`→`Hủy`, `Xoá tiêu chí`→`Xóa tiêu chí`, `Thêm vào
Shortlist`→`Thêm vào shortlist`, `Xem chi tiết & phản hồi`→`Xem chi tiết và phản
hồi`, `Giờ`→`Thời gian`. Gộp chứ không dịch khác nhau: cùng một từ mà hai lối
viết thì bản dịch phải giống nhau, nếu không bảng nghịch không thể vừa ý cả hai.

**Kiểm ngược.** Chèn thử một khoá chưa dịch và một khoá trùng giá trị → đúng **2
test đỏ** (hai test mới), 4 test còn xanh; phục hồi thì xanh lại.

**Đã chạy.** `test:i18n` **6 pass**; `test:unit` **234 pass**; `tsc` exit 0;
`next build` exit 0. Đo trực tiếp trên từ điển: `leak 0, dup 0, 2081 entry`.

**Chưa kiểm.** Chưa mở giao diện tiếng Anh để đọc bằng mắt. Bản dịch do mình
viết; vài chỗ phải chọn từ khác nghĩa để phá trùng (`Chấm điểm`→`Grading`,
`Chỉnh sửa`→`Modify`, `Mở`/`Đang mở`→`Open`/`Currently open`) — đúng nghĩa gần
nhất nhưng **nên có người duyệt nội dung** trước khi coi là bản dịch cuối.

## 2026-11-27 — Chuỗi lỗi "bằng cấp": cờ `threshold_pending` phải tắt được, và script đếm dữ liệu cũ

**Trạng thái khi bắt đầu.** Arena đã sửa hai phần trong `eb48521`: bỏ
`required_degree_level or 3` (giờ trả `unresolved`), và giữ spec DEGREE trong
response kèm cờ `threshold_pending` thay vì bỏ hẳn spec. Dead code
`required_degree = None` cũng đã biến mất. Hướng được chọn: **schema giữ chặt**,
cờ "cần xem lại" nằm ở response — không nới schema.

**Lỗi còn lại, đo được bằng cách đọc mã.** Cờ đó chỉ được máy chủ tính lại khi tải
trang. `patchSpec`, `changeKind` và `resync` trong `RubricItemEditor.tsx` chỉ gửi
`requirement_spec`, không đụng `threshold_pending` trong state. Nên: HR chọn xong
bậc bằng → `missingThreshold()` vẫn thấy `items[i].threshold_pending === true` →
vẫn chặn lưu với câu "chưa có ngưỡng"; tải lại trang thì máy chủ đọc ngưỡng cũ
trong DB nên vẫn đánh cờ. **Ngõ cụt: không lưu được, cũng không thoát ra được.**

**Sửa.** Thêm `pendingAfterEdit(spec)` vào `lib/requirementSpec.ts` — tính cờ từ
chính spec vừa sửa, đúng hai loại có ngưỡng bắt buộc (`YEARS`, `DEGREE`, khớp
`_PENDING_FILL` của máy chủ). Ba đường sửa spec trong editor đều truyền cờ đã
tính lại. Chốt chặn ở trang rubric giữ nguyên: item chưa ai sửa thì cờ vẫn đúng.

**Test mới.** `frontend/tests/requirement-spec-pending.test.cjs` (4 test, đã khai
trong `test:unit`): xét đúng hai ngưỡng, và cả ba đường sửa spec đều truyền cờ.

**Kiểm ngược (cả hai đầu chuỗi).**

| Gỡ dòng sửa | Kết quả |
| --- | --- |
| trả `patchSpec` về `onChange({ requirement_spec: next })` | đúng 1 test đỏ (`patchSpec tính lại cờ…`), 3 test còn xanh |
| trả `_evaluate_degree` về `spec.required_degree_level or 3` | đúng 1 test đỏ (`test_degree_without_a_level_never_decides_anything`), 7 test còn xanh |

Cả hai đã phục hồi mã.

**Script chỉ đọc.** `backend/scripts/audit_degree_specs.py` đếm tiêu chí DEGREE
đang thiếu bậc trong DB đã có, phân theo trạng thái bộ tiêu chí và theo vị trí;
có `--json`. Chỉ chạy `SELECT`, không tạo migration. Đo thật trên DB cục bộ:

```
DB trắng : DEGREE 0, thiếu bậc 0
Sau khi chèn 2 tiêu chí DEGREE (1 thiếu bậc, 1 có bậc 3):
  DEGREE 2, thiếu bậc 1 — DRAFT 1/2 — PROBE-DEGREE 1
Sau khi dọn: về 0
```

Tức script đếm đúng cả hai chiều, không đếm nhầm tiêu chí đã có bậc.

**Đã chạy.** `tsc` sạch; `test:unit` **234 pass** (230 + 4 test mới); `test:i18n`
pass; `next build` exit 0; `pytest backend/tests` trên PostgreSQL cục bộ **918
passed, 0 skipped**; ruff đúng phạm vi CI (`--select F` trên danh sách file trong
`ci.yml`) — All checks passed.

**Chưa kiểm.** Chưa mở giao diện bấm thử luồng "HR điền bậc rồi Lưu": sửa này
kiểm bằng test cấu trúc + đọc mã, không phải bằng thao tác thật. Ruff ngoài phạm
vi CI còn 2 lỗi F401 có sẵn trong `backend/app/api/notifications.py` (file của
arena, `datetime` và `HTTPAuthorizationCredentials` không dùng) — chưa sửa.

## 2026-11-27 — Quyền `GET /interviews`: test mức DB, và một lỗi 500 lộ ra theo

**Vấn đề.** Audit `doc/AUDIT_2026-11-27_NANG_CAP_GAN_DAY.md` mục 1 tìm ra `GET
/interviews` không tham số trả lịch của **mọi** vị trí kèm tên ứng viên. Arena đã vá
trong `eb48521` (403 khi không có `position_id`/`application_id`/`mine`; thêm đường
`application_id`; `InterviewPanel` gọi theo hồ sơ). Nhưng bộ test đi kèm dùng DB giả
nên chỉ kiểm **quyết định**, và không có test nào chứng minh `mine=true` trả đúng
buổi của mình.

**Sửa.** Thêm `backend/tests/test_interviews_list_permissions_db.py` — 5 test chạy
trên PostgreSQL thật, tự dựng hai buổi của hai người phỏng vấn khác nhau:

| Test | Khoá điều gì |
| --- | --- |
| `test_bare_list_is_forbidden_for_an_interviewer` | người phỏng vấn gọi không tham số → 403, thân lỗi không có tên ứng viên |
| `test_mine_true_returns_only_my_own_sessions` | `mine=true` → 200, đúng 1 buổi của mình, không có buổi của người kia |
| `test_hr_still_sees_the_whole_position_calendar` | đối chứng: HR của vị trí thấy cả hai buổi (để 403 trên không phải vì chặn tất cả) |
| `test_application_scoped_list_returns_only_that_application` | lọc theo hồ sơ trả đúng buổi của hồ sơ đó |
| `test_application_scoped_list_is_forbidden_for_an_interviewer` | người phỏng vấn không phải HR của vị trí → 403 |

**Lỗi thật lộ ra khi viết test.** `_INTERVIEW_SELECT` và hai câu khác trong
`backend/app/api/interviews.py` đọc `a.status`, nhưng `app_private.applications` chỉ
có `a.application_status` (từ commit arena `f835e5a`). Trên DB thật, **mọi** đường
đọc lịch phỏng vấn — list, chi tiết một buổi, và màn scorecard — ném
`UndefinedColumn` → 500. Không test nào bắt được vì tất cả dùng DB giả; đường 403
còn che mất lỗi vì nó chặn trước câu SELECT. Sửa cả ba chỗ thành
`a.application_status`.

**Kiểm ngược.** Đổi chốt 403 thành `if False and ...` rồi chạy lại: đúng 1 test đỏ
(`test_bare_list_is_forbidden_for_an_interviewer`), 4 test còn lại vẫn xanh — tức
phép kiểm bám đúng chốt chặn, không xanh nhờ may. Đã phục hồi mã.

**Đo lại `profile-transition-requests`** (server 3000, mock API, build hiện tại):

| Lần chuyển | `totalGet` | `paths` |
| --- | --- | --- |
| 1 | 2 | `/v1/interviews` 1, `/v1/applications/app-2` 1 |
| 2 | 2 | `/v1/interviews` 1, `/v1/applications/app-8` 1 |
| 3 | 1 | `/v1/interviews` 1 |

URL thật ghi được: `?application_id=app-5` khi mở hồ sơ, `?application_id=app-0` sau
khi bấm `n`. Nói thẳng: **số request không giảm** (vẫn 1 `GET /v1/interviews` mỗi lần
chuyển, như trước khi vá) — cái đổi là **phạm vi**: trước là `list({})` kéo tới 200
buổi của mọi vị trí rồi lọc ở client, nay máy chủ lọc theo hồ sơ và trả vài dòng. Hai
request `/v1/applications/app-N` còn lại là tải trước hồ sơ **sau nữa** trong hàng đợi
(script cho phép, và nó không phải chi tiết của hồ sơ đích).

**Đã chạy.** `pytest backend/tests -q` trên PostgreSQL cục bộ dựng lại từ
`scripts/test-db.sh`: **918 passed, 0 skipped** (913 trước + 5 test mới). 5 file test
liên quan phỏng vấn: 83 passed. Đo `profile-transition-requests`: pass toàn bộ
assertion.

**Chưa kiểm.** Chưa chạy e2e nào khác ngoài script đo trên; chưa thử ba endpoint vừa
sửa cột bằng tay trên giao diện (mới kiểm qua test HTTP + DB thật). PostgreSQL dùng
để đo là bản 16.2 của bundle `pgserver`, CI dùng 17.

## 2026-11-27 — Vá mock của 5 test arena làm đỏ: 18 → 13 test đỏ

**Vấn đề.** Mục trước đo được 5 test pass trước merge mà đỏ sau merge, tất cả vì mock **riêng của
mỗi test** thiếu route mới của arena. Fixture chung `fixtures/hr-screens.cjs` đã được vá ở commit
`df9a63c`, nhưng năm test này tự viết handler `context.route('**/v1/**')` nên không hưởng được.

**Sửa.** Thêm vào mock riêng của từng test, trả dữ liệu rỗng, không đổi assert nào:

| Test | Route thêm | Kiểu trả |
| --- | --- | --- |
| `account-ui` | `GET /v1/notifications` | `{items: [], unread_count: 0}` |
| `position-open-partial-failure` | `GET /v1/notifications` | `{items: [], unread_count: 0}` |
| `workflow-create-mock` | `GET /v1/notifications` | `{items: [], unread_count: 0}` |
| `deadline-work-queue-mock` | `GET /v1/notifications` | `{items: [], unread_count: 0}` |
| `ranking-context-mock` | `GET /v1/notifications` + `GET /v1/interviews` | `{items: [], unread_count: 0}` + `[]` |

`deadline-work-queue-mock` là ca đáng chú ý: mock của nó trả **500** cho mọi path lạ (để bắt request
chưa khai báo), nên thiếu route không hiện ra như "request lạ" mà như "máy chủ hỏng".

**Đo.** Trước: cả 5 đỏ (`account-ui` — `Unmocked API request: GET /v1/notifications`;
`position-open-partial-failure` — `Unexpected GET /v1/notifications`; `workflow-create-mock` — như trên;
`deadline-work-queue-mock` — `500 Internal Server Error`; `ranking-context-mock` — thêm cả
`GET /v1/interviews`). Sau: cả 5 pass, in đúng dòng "OK; all /v1 intercepted". Đối chứng: chính là
lần chạy trước khi vá (đỏ ở 5 dòng assert trên) và lần chạy trên cây `8fc5f0b` (pass) — không phải
suy luận.

**Đã chạy.** 5 test trên. **Chưa kiểm.** Chưa chạy lại toàn bộ 45 file sau khi vá (chỉ 5 file bị
sửa); 13 test đỏ còn lại (10 đã đỏ từ trước merge + 3 bị chặn cờ môi trường) giữ nguyên, chưa sửa.

## 2026-11-27 — Quét toàn bộ e2e: 18 test đỏ, trong đó 5 là nợ của arena

**Việc làm.** Chạy tuần tự cả **45** file `frontend/tests/*.e2e.cjs` trên cây hiện tại (HEAD
`df9a63c`, server 3000, mock API): **27 pass, 18 fail**. Để biết cái nào là nợ của arena chứ không
phải lỗi có sẵn, dựng thêm worktree tại `8fc5f0b` (HEAD trước khi merge arena), build và chạy lại
đúng 18 file đỏ trên cổng 3001 — **cùng file test**, vì merge không sửa file e2e nào (chỉ thêm unit
test và sửa `fixtures/hr-screens.cjs` + `mock-api-server.cjs`). Worktree và server 3001 đã dọn sau
khi đo.

**Arena làm đỏ — 5 test (pass trước merge, fail nay):**

| Test | Lỗi | Nguồn |
| --- | --- | --- |
| `account-ui` | `Unmocked API request: GET /v1/notifications` | `NotificationBell` (arena) |
| `position-open-partial-failure` | `Unexpected GET /v1/notifications` | `NotificationBell` |
| `workflow-create-mock` | `Unexpected GET /v1/notifications` | `NotificationBell` |
| `ranking-context-mock` | `Unexpected GET /v1/notifications` + `GET /v1/interviews` | `NotificationBell` + `InterviewPanel` |
| `deadline-work-queue-mock` | `500 Internal Server Error` | mock của test trả 500 cho mọi path lạ; probe in ra `UNMOCKED /v1/notifications` |

Tất cả đều là **mock riêng của từng test thiếu route mới**, không phải trang hỏng: hai component
mới của arena (`NotificationBell`, `InterviewPanel`) gọi endpoint mà 45 bộ mock rải rác trong
`tests/` chưa biết. Sửa `fixtures/hr-screens.cjs` (commit trước) chỉ chữa được nhóm dùng fixture
chung.

**Đã đỏ từ trước merge — 10 test (cùng lỗi, cùng dòng, trước và sau):** `a11y-mock`,
`applicants-large-list-mock`, `draft-back-guard-mock`, `retention-ui`, `shortlist-filter-mock`,
`shortlist-workspace-mock` (đều là `/v1/dashboard/work-queue` — và `/v1/positions/p1/duplicate-signals`
ở `applicants-large-list-mock` — bị tính là request lạ), `careers-public` (heading "Vị trí đang
tuyển dụng" không hiện trong 30 giây), `test-data-purge-mock` (không thấy tab "Dọn dữ liệu test"),
`ux-metrics` (thiếu sự kiện `PROFILE_CLOSED` khi rời hồ sơ), `ux04-sticky-viewer` (heading CV ở
118px, cần ≥ 143px). Sáu test đầu nay **có thêm** `/v1/notifications` trong danh sách lạ — sửa mock
của chúng thì phải thêm route đó, nếu không vẫn đỏ.

**Không chạy được trong phiên này — 3 test:** `careers-demo`, `intake-ui`, `synthetic-ui` tự chặn
khi thiếu cờ `HRA_E2E_SYNTHETIC=1` (kèm `HRA_E2E_HEALTH_URL`, `HRA_E2E_FIXTURE` cho `synthetic-ui`).
Đỏ y như trước merge, không liên quan arena.

**Chưa kiểm.** Ba test bị chặn cờ ở trên chưa chạy với cờ đầy đủ (cần backend + DB dùng-một-lần),
nên chưa biết chúng xanh hay đỏ. Chưa sửa 15 test còn lại — mục này chỉ đo và phân loại.

## 2026-11-27 (2) — Gộp nhánh freebuff vào arena: hai bên sửa cùng chỗ mà không xung đột

**Việc đã làm.** `arena/ea6e2570-vinit-hrapp` merge `freebuff/1434fda45407dc1a68600843`
(`b7fb4a6`) để hai nhánh cùng thấy mọi thay đổi. Bảy mục của
`doc/AUDIT_2026-11-27_NANG_CAP_GAN_DAY.md` đã sửa xong ở phía arena (`eb48521`), nên
nhánh này giờ có cả bản sửa lẫn bản audit của freebuff.

**Không có xung đột về nội dung**, nhưng có một chỗ hai bên cùng chạm và cả hai đều đúng:

- `AppLayout` — arena thêm `pathname` vào deps (badge không cập nhật khi đổi trang),
  freebuff thêm `badgeScreenRef` (đổi hồ sơ trong cùng danh sách không nên hỏi lại).
  Hai sửa bổ sung nhau; `tests/applayout-badge-deps.test.cjs` giờ khoá **cả hai** —
  làm đúng một nửa thì test đỏ.
- `tests/mock-api-server.cjs` — commit `7864b81` của arena (thêm `/v1/interviews` lọc
  theo `application_id` để xem được panel hồ sơ) nằm **sau** mốc freebuff merge
  (`0b23156`), nên bản của arena được giữ nguyên. Fixture `hr-screens.cjs` của freebuff
  trả `[]` cho cùng đường dẫn và so khớp theo `pathname`, nên `?application_id=` vẫn
  qua — hai mock không giẫm chân và không cần đồng bộ thêm.

**Gates sau merge.** `test:unit` **231** pass / 0 fail, `test:i18n` 3 pass, `tsc` sạch,
backend **732 passed / 181 skipped**, `ruff --select F` sạch trên đúng danh sách file
CI quét.

**Chưa kiểm.** E2E vẫn chưa chạy được ở sandbox arena: Playwright không tải được
Chromium (chặn host), và CI cũng không chạy e2e. Nghĩa là ba test `finish-direct-advance`,
`sticky-review-actions`, `profile-transition-requests` — thứ freebuff dùng để đo hai lần
sửa trên — **chưa được chạy lại** ở phía arena. Bản thân chốt `badgeScreenRef` thì có
test đọc mã khoá (đã đối chứng: gỡ chốt thì test đỏ).

## 2026-11-27 — Sau khi đồng bộ arena: mock thiếu hai route mới, và badge không được hỏi lại khi đổi hồ sơ

**Vấn đề.** Đồng bộ nhánh arena (46 commit) làm ba e2e `finish-direct-advance`,
`sticky-review-actions`, `profile-transition-requests` đỏ ở assert "không có request lạ". Nguyên
nhân không nằm ở code trang: hai thành phần mới của arena gọi endpoint mà
`tests/fixtures/hr-screens.cjs` chưa mock — `InterviewPanel` gọi `GET /v1/interviews` ngay khi
mở hồ sơ, `NotificationBell` gọi `GET /v1/notifications` khi mount (và mỗi 60 giây). Mock trả
`{}` cho đường dẫn lạ, nên đây là lỗi của fixture, không phải của trang.

**Sửa.** Thêm hai route vào mock: `/v1/interviews` trả `[]`, `/v1/notifications` trả
`{items: [], unread_count: 0}`. Danh sách rỗng là đúng ý: ba e2e này không kiểm lịch phỏng vấn
lẫn hộp thư, và dữ liệu rỗng không đổi bố cục trang nên số đo cũ vẫn so sánh được.

**Lỗi thứ hai lộ ra sau khi mock đủ.** `profile-transition-requests` đi tiếp được và đỏ ở dòng
244: ở lại một hồ sơ 32 giây rồi bấm `n`, trang tải lại badge việc-cần-làm
(`/v1/dashboard/work-queue`). Thủ phạm là thay đổi của arena trong `AppLayout`: thêm `pathname`
vào deps của effect badge (sửa lỗi thật — trước đó badge chỉ cập nhật lúc đăng nhập). Nhưng
`pathname` đổi cả khi chỉ đổi mã hồ sơ, nên sau 30 giây chốt giãn cách, mỗi lần bấm `n` lại tốn
một request. Hai bên không thể cùng đúng: test unit mới của arena đòi `pathname` trong deps, e2e
đòi không hỏi lại badge khi đổi hồ sơ trong cùng vị trí.

**Sửa (2).** Giữ `pathname` trong deps, thêm chốt `badgeScreenRef`: bỏ mã hồ sơ ở cuối đường dẫn
(`/positions/p1/applicants/app-2` → `/positions/p1/applicants`) rồi mới so. Đổi màn hình thật
(dashboard → vị trí → lịch) vẫn cập nhật badge; đổi hồ sơ trong cùng danh sách thì không.

**Đo** (ba e2e, 1440×900, mock, `app-2` còn 2 tiêu chí chờ):

| Test | Trước khi sửa mock | Sau |
| --- | --- | --- |
| `finish-direct-advance` | đỏ: `['GET /v1/interviews']` (dòng 181) | pass: `{clean:{clicks:1, reviewPostsAtFinish:0, statusPatches:0}}` |
| `sticky-review-actions` | đỏ: `['GET /v1/interviews']` (dòng 159) | pass: `OK` (390/768/1024/1440px) |
| `profile-transition-requests` | đỏ: `['GET /v1/interviews']` (dòng 142) | pass |

Sau khi thêm route `/v1/interviews` nhưng **chưa** thêm `/v1/notifications`, cả ba vẫn đỏ với
`['GET /v1/notifications']` — đối chứng cho thấy mỗi route là một khoảng trống riêng, không phải
một lỗi chung. Sau khi mock đủ, `profile-transition-requests` đỏ tiếp ở dòng 244 với
`["/v1/applications/app-0","/v1/interviews","/v1/dashboard/work-queue","/v1/applications/app-2"]`;
thêm chốt `badgeScreenRef` thì nhánh đó còn
`{auth: 0, paths: ["/v1/applications/app-0", "/v1/interviews", "/v1/applications/app-2"]}` — mất
đúng một request badge, không mất request nào khác.

**Đã chạy.** Ba e2e trên (pass), `review-loop-metrics.cjs` (pass, `keyboardProfile` giữ nguyên
`{keysPressed:4, deadKeys:0, finishByKey:true, clicksDuringFinish:0, shortcutsHelpOpened:true}`),
`test:unit` **188 pass / 0 fail**, `test:i18n` 3 pass, `tsc --noEmit` sạch, `eslint` trên
`AppLayout.tsx` sạch, `next build` exit 0.

**Chưa kiểm.** Chưa chạy lại toàn bộ bộ e2e (chỉ ba test bị ảnh hưởng và script đo). Chưa nhìn
tận mắt việc badge có cập nhật khi đi giữa các màn hình — đó là suy luận từ nhánh `badgeScreen`
khác nhau, không phải phép đo. Hệ quả đã biết của chốt mới: đi từ danh sách ứng viên vào một hồ
sơ trong **cùng** vị trí không làm mới badge nữa (trước đó có, sau thay đổi của arena); badge chỉ
mới lại khi đổi màn hình hoặc sau 30 giây ở màn hình khác. Nếu muốn badge mới cả trong trường hợp
này thì phải nới assert của `profile-transition-requests` — chưa làm vì yêu cầu là giữ nguyên assert.

## 2026-11-25 — Bàn phím đi trọn một hồ sơ: `f` hoàn tất, `?` mở bảng phím tắt

**Vấn đề.** Bàn phím dừng ở tiêu chí cuối. Xác nhận hết tiêu chí bằng `1` xong, muốn bấm
"Đã xử lý xong" phải rời bàn phím sang chuột — cử chỉ duy nhất còn lại của cả vòng duyệt. Còn
dòng gợi ý phím tắt ở đầu trang thì dài, chỉ nằm ở một chỗ nên HR không nhớ hết.

**Sửa.** `f` → `finish`, gọi đúng `startFinish()` mà nút "Đã xử lý xong" đang gọi (cùng một cửa,
không sinh đường hoàn tất thứ hai); `canFinish` false thì phím không làm gì. `?` mở hộp thoại
"Phím tắt khi duyệt hồ sơ" liệt kê 8 phím đang có hiệu lực, đóng bằng `Esc` hoặc nút Đóng.
Dòng gợi ý thêm "f hoàn tất hồ sơ · ? xem bảng phím tắt". Cả hai phím mới nằm trong
`reviewKeyboard.ts` và chịu chung điều kiện chặn: đang gõ chữ, có Ctrl/Cmd/Alt, hay sự kiện đã
bị xử lý thì không chen vào. Khoá i18n mới đã thêm vào `en.json`.

**Đo** (`tests/review-loop-metrics.cjs` mục 6, 1440×900, mock API, hồ sơ `app-2` còn 2 tiêu chí
chờ; đếm cú bấm chuột thật bằng listener `click` pha capture):

| Chỉ số | Trước (HEAD `8cae15c`) | Sau |
| --- | --- | --- |
| Phím cho một hồ sơ | 4 lần bấm, **2 lần vô ích** (`?`, `f`) | 4 lần bấm, **0 vô ích** |
| Hoàn tất bằng bàn phím | **không** (`finishByKey: false`) | **có** (mở hộp thoại hoàn tất) |
| Cú bấm chuột để hoàn tất | **1** | **0** |
| `?` mở bảng phím tắt | không | có, 8 dòng, `Esc` đóng được |

Số xác nhận tiêu chí không đổi (2 phím cho 2 tiêu chí, 1 request mỗi lần xác nhận) — thay đổi này
không đụng vào vòng xác nhận, chỉ nối thêm chặng cuối.

**Assert mới** (không nới assert cũ): `?` phải mở bảng, bảng phải có dòng về `f`, `Esc` phải đóng,
`f` phải hoàn tất được hồ sơ, và hoàn tất không được cần cú bấm chuột nào. Đối chứng: build lại
HEAD rồi chạy cùng script → fail ngay "`?` phải mở bảng phím tắt" với
`{deadKeys: 2, finishByKey: false, clicksDuringFinish: 1}`; khôi phục bản sửa → pass với
`{deadKeys: 0, finishByKey: true, clicksDuringFinish: 0}`.

**Đã chạy.** `review-keyboard.test.cjs` (11 test, gồm 1 test mới cho `f`/`?`), `i18n.test.cjs` (3),
`tsc --noEmit`, `next build`, và ba e2e liên quan: `finish-direct-advance`, `sticky-review-actions`,
`profile-transition-requests` — tất cả pass.

**Chưa kiểm.** Chưa nhìn bảng phím tắt bằng mắt (chỉ đọc text trong DOM ở 1440px) và chưa xem ở
390px. Chưa chạy nhánh `f` trên hồ sơ "sạch" (đi thẳng sang hồ sơ kế, không hộp thoại) — nhánh đó
dùng chung `startFinish()` đã có test `finish-direct-advance` cho nút. Chưa thử `?` khi một hộp
thoại khác đang mở: handler thoát sớm nên không mở chồng, nhưng đó là suy luận từ code, không
phải phép đo.

## 2026-11-25 — Thanh dính ở 390px: ba hàng 152px → hai hàng 110px

**Vấn đề.** Ở 390px thanh dính chiếm ba hàng (ngữ cảnh + bộ đếm / tiêu chí + hai quyết định /
hoàn tất + điều hướng): **152px**, 18% màn hình 844px. Hai nút điều hướng "Trước"/"Tiếp" tốn
82px + 71px cho hai từ mà không mang thông tin gì thêm ngoài mũi tên.

**Sửa.** Dưới 600px điều hướng chỉ còn **icon** (40px, `aria-label` đầy đủ "Hồ sơ trước" / "Hồ sơ tiếp theo"),
và thanh gộp còn **hai hàng**: hàng 1 = ngữ cảnh + bộ đếm + "Hoàn tất" + hai icon; hàng 2 = tiêu chí đang chọn +
**Xác nhận** + **Đánh dấu sai** với nhãn đầy đủ. Cách làm: ở màn hẹp các Box nhóm chuyển `display: contents`
và con của chúng xếp bằng `order` (0 ngữ cảnh → 1 bộ đếm → 2 hoàn tất → 3,4 điều hướng → 5 tiêu chí → 6,7
quyết định); từ 600px trở lên trả lại ba nhóm như cũ. Chip bộ đếm ở màn hẹp viết gọn "2/2" (nhãn đầy đủ vẫn
là `aria-label`), và `StickyActionBar` bớt đệm dọc 10px → 6px ở màn hẹp.

**Đo** (`tests/sticky-bar-height.e2e.cjs`, Chromium headless, mock API):

| Khổ | Trước | Sau |
| --- | --- | --- |
| **390×844** | **152px, 3 hàng, 18% màn hình** | **110px, 2 hàng, 13% màn hình** |
| 768×1024 | 120px, 2 hàng | 120px, 2 hàng |
| 1024×768 | 120px, 2 hàng | 120px, 2 hàng |
| 1440×900 | 120px, 2 hàng | 120px, 2 hàng |

Không tràn ngang ở cả bốn khổ; Xác nhận và Đánh dấu sai cùng một hàng ở cả bốn khổ.

**Assert.** Trước đây test chỉ in số ở 390px (trần phải bật bằng biến môi trường); nay chốt thẳng: **≤ 116px và
≤ 2 hàng** ở 390px — trần đặt trên số đo 110px và dưới bản cũ 152px. `sticky-review-actions` nay khẳng định nhãn
bộ đếm **theo từng khổ** ("2/2" / "Còn 2/2 tiêu chí chờ") *và* `aria-label` đầy đủ ở màn hẹp, thay vì một chuỗi
cho mọi khổ — không nới, thêm một phép kiểm a11y. Nhãn hai nút quyết định vẫn được khẳng định đầy đủ
("Xác nhận" / "Đánh dấu sai") ở cả bốn khổ.

**Đối chứng.** Build lại HEAD khi chưa sửa: test **fail** — "390: thanh dính phải ≤ 116px (đang 152px, bản ba hàng
152px)". Khôi phục bản sửa, build lại: pass (`390: 110px, 2 hàng`).

**Kiểm thử đã chạy.** `sticky-bar-height` (4 khổ, exit 0), `sticky-review-actions` (4 khổ), `finish-direct-advance`
(1/1/1 cú bấm), `profile-lazy-panels`, `ranking-context-mock` (link "Hồ sơ tiếp theo" vẫn tìm được theo tên),
`npx tsc --noEmit`, `npx next build` — đều pass.

**Chưa kiểm.** Chưa xem ảnh chụp và chưa thử bằng mắt trên máy thật; mới đo DOM trong Chromium headless ở
390×844 (chưa thử 360px hay 320px). Vùng chạm của hai nút icon là 40×43px — trên ngưỡng 40px nhưng chưa đo bằng
ngón tay thật. Chip "2/2" không còn chữ "tiêu chí" trên màn hình, chỉ còn trong `aria-label`.

## 2026-11-25 — Ý #6: lần chuyển đã không GET chi tiết hồ sơ đích, nay có phép kiểm

**Điều cần.** Bấm `n` sang hồ sơ kế không được phát sinh `GET /v1/applications/{id}` cho **chính hồ sơ đích**
— đó là request làm trang mới phải quay spinner.

**Hiện trạng khi kiểm.** Việc “tải trước hồ sơ kế sớm hơn” đã có từ trước: `PrefetchProfile` gọi
`prefetchApplication(nextId)` khi trình duyệt rảnh (tối đa 1500 ms), và `takePrefetchedApplication()` trả bản
vừa xong trong `PREFETCH_REUSE_MS = 5 giây` với `fresh: true`, nên trang đích vẽ bằng bản đó mà không đọc lại
API. Vì vậy con số “1 `GET`” trong cửa sổ mỗi lần chuyển **không phải** của hồ sơ đích mà là tải trước **hồ sơ
sau nữa** (đi app-5 → app-0 thì cửa sổ có `app-2`): chi phí bị đẩy lên trước, không lặp lại.

**Thay đổi.** Chỉ thêm phép kiểm, không sửa code sản phẩm: `tests/profile-transition-requests.cjs` nay khẳng
định mỗi lần chuyển có **0** request cho đường dẫn `/v1/applications/{toId}` của hồ sơ vừa mở (trước đây chỉ
in ra trong `paths`, không ai kiểm).

**Đo** (`profile-transition-requests`, 3 lần chuyển liên tiếp trong cùng vị trí):

| Bản | `GET` chi tiết của hồ sơ đích | Đường dẫn trong cửa sổ chuyển | Assert mới |
| --- | --- | --- | --- |
| Hiện tại (tải trước khi rảnh) | 0 / 0 / 0 | `app-2`, `app-8`, — | **pass** |
| Đối chứng: bỏ hẳn `prefetchApplication` | 1 ở lần chuyển đầu | `app-0` (đúng hồ sơ đích) | **fail**: "lần chuyển 1 không được GET chi tiết hồ sơ đích (app-0), thấy {\"/v1/applications/app-0\":1}" |

Tổng `GET` mỗi cửa sổ chuyển vẫn là 1 / 1 / 0 như trước — không tăng, không giảm; cái được khoá lại là
**hồ sơ đích không tự gọi lại**.

**Đã thử và bỏ.** Đổi tải trước sang chạy ngay khi hồ sơ hiện tại có dữ liệu (thay vì đợi rảnh) để “sớm hơn”:
build lại và đo — `paths` y hệt (`app-2`, `app-8`, —), `detail` 1 / 1 / 0, không có khác biệt nào đo được,
nên đã trả code về như cũ. Bản tải trước hiện tại đã kịp xong trong nhịp 0,2–0,4 giây mỗi hồ sơ của test.

**Chưa kiểm.** Chỉ mock API + Chromium headless trên máy ảo. Tải trước vẫn đợi rảnh tối đa 1500 ms: nếu máy/mạng
chậm tới mức 1500 ms mới rảnh thì bản tải trước có thể chưa xong lúc bấm `n`, trang đích sẽ `GET` lại — chưa đo
kịch bản đó, cũng chưa đo trên mạng thật.

## 2026-11-25 — Cửa sổ dừng 600 ms có đáng? Đo độ trễ chip số ghi chú

**Câu hỏi.** Cửa sổ dừng 600 ms (nạp ghi chú khi HR ở lại hồ sơ) đổi lấy điều gì? Đo thời gian từ lúc hồ sơ
hiện ra (`verification-progress` dựng xong) tới lúc chip "N ghi chú riêng tư" xuất hiện, trên CPU bình thường
và khi CPU bị bóp chậm 6 lần, kèm chi phí request của từng phương án.

**Cách đo.** Script mới `frontend/tests/notes-chip-latency.cjs`: mở danh sách → mở hồ sơ (mock trả sẵn 2 ghi
chú) → đo tới khi chip có mặt, rồi bấm `n` sang hồ sơ kế và đo lần hai; chạy hai lượt, lượt sau bóp CPU bằng
CDP `Emulation.setCPUThrottlingRate: 6`. Mỗi phương án là một bản build của trang hồ sơ, chỉ khác
`NOTES_SETTLE_MS` (600 / 250 / 0) hoặc bản hiện tại (không cửa sổ). Chi phí request lấy từ
`tests/profile-transition-requests.cjs` (lướt 3 hồ sơ cách 250 ms rồi dừng, panel đóng).

**Kết quả** (chip: ms sau khi hồ sơ hiện ra, hai lần đo; request: cho 3 lần lướt + 1 lần dừng):

| Phương án | Chip trên CPU 1x | Chip trên CPU 6x | Request ghi chú (3 lướt) | Ghi chú khi chuyển |
| --- | --- | --- | --- | --- |
| Không cửa sổ (hiện tại) | không hiện | không hiện | **0** | 0 |
| Cửa sổ 600 ms | 792 / 788 | 835 / 370 | 1 (của hồ sơ dừng lại) | 0 / 3 |
| Cửa sổ 250 ms | **289 / 294** | 422 / 191 | 1 (của hồ sơ dừng lại) | **2 / 3** |
| Cửa sổ 0 ms (nạp ngay) | **68 / 43** | 340 / 169 | **4** (cả 3 hồ sơ lướt qua) | **3 / 3** |

Hồ sơ hiện ra mất 150–260 ms trên 1x và 700–1600 ms trên 6x, nên bóp CPU có tác dụng thật. Trên 6x, một phần
cửa sổ dừng đã trôi qua trước khi khung hồ sơ vẽ xong, nên có mẫu chip chỉ còn 370–191 ms.

**Đọc số.** Cửa sổ dừng làm chip hiện muộn đúng bằng phần cửa sổ còn lại: 600 ms → ~790 ms; 250 ms → ~290 ms;
nạp ngay → 40–70 ms. Về phía request, cả ba phương án đều tối đa **một** request cho mỗi hồ sơ — khác biệt
chỉ là hồ sơ nào bị hỏi: 600 ms bỏ qua hồ sơ sống dưới 600 ms, 250 ms bỏ qua dưới 250 ms, nạp ngay thì hồ sơ
nào cũng hỏi. Với nhịp lướt 250 ms/hồ sơ đang đo, 600 ms tiết kiệm 2 request trên 3 lần chuyển so với 250 ms.

**Đề xuất.**
- Nếu chip trước khi mở panel **không cần**: giữ như hiện tại (0 cửa sổ, chỉ tải khi mở panel) — 0 request, chip
  và số ghi chú hiện khi panel mở; tiêu đề panel đã có "(2)". Cửa sổ 600 ms khi đó chỉ tốn thêm request.
- Nếu cần chip: dùng **250 ms** thay cho 600 ms — chip sớm hơn ~500 ms (≈2,7 lần), vẫn không hỏi gì cho hồ sơ
  lướt dưới 250 ms; cái mất là 2 request/3 lần chuyển trong nhịp lướt 250 ms.
- Giữ 600 ms chỉ đáng khi biết nhịp lướt thật của HR rơi vào khoảng 250–600 ms/hồ sơ. Hiện **không có dữ liệu
  thật** cho khoảng này (chỉ có `PROFILE_OPENED`/`PROFILE_CLOSED` trong localStorage của máy HR, chưa thu thập).

**Chưa kiểm.** Toàn bộ là mock API + Chromium headless trên máy ảo; số tuyệt đối phụ thuộc máy, chỉ nên so
tương đối giữa các phương án. Chưa đo trên mạng thật (request ghi chú đi qua mạng công ty) và chưa có phân bố
thời gian HR thật ở lại một hồ sơ. Lượt này không đổi code sản phẩm, chỉ thêm script đo và mục nhật ký này.

## 2026-11-25 — Mở panel ghi chú là có dữ liệu ngay, không chờ cửa sổ dừng

**Vấn đề.** Với cửa sổ dừng 600 ms (nạp ghi chú khi HR ở lại hồ sơ), nếu HR mở panel "Ghi chú nội bộ HR"
ngay khi vào hồ sơ thì panel phải chờ hết cửa sổ mới có dữ liệu — đo trên bản đó: **526 ms** và **579 ms**
từ cú bấm mở panel tới lúc request ghi chú đi (hai lần đo ở hai hồ sơ).

**Sửa.** Không thêm đường tải thứ hai: mở panel chỉ bật cờ `notesRequested`, và request vẫn do đúng effect cũ
phát ra, với `AbortController` + cờ `cancelled` cũ (đổi hồ sơ là cắt request đang bay). Mỗi hồ sơ mở panel
một lần = đúng một `GET .../private-notes`; đóng/mở lại không hỏi lại; hồ sơ kế không tự nạp.

**Đo** (nhánh `immediate` trong `tests/profile-transition-requests.cjs`: mở hồ sơ từ danh sách, bấm mở panel
ngay khi nút vừa có mặt, đo từ cú bấm tới sự kiện request; lặp lại ở hồ sơ kế và lấy số nhỏ hơn để một lần
máy chậm không làm fail oan):

| | Trước (`e0e7e07^`, còn cửa sổ dừng) | Sau |
| --- | --- | --- |
| Mở panel ngay khi vào hồ sơ → có request ghi chú | 526 / 579 ms | **125 / 104 ms** |
| Request ghi chú cho hồ sơ đó mỗi lần mở panel | 1, nhưng do hẹn giờ chứ không do cú bấm | **1**, do cú bấm |
| Đóng rồi mở lại panel | 0 thêm | 0 thêm |
| Hồ sơ kế khi panel đóng | 0 (trong cửa sổ test) | 0 |

**Assert.** `elapsedMs` = số nhỏ hơn của hai lần mở, phải **< 400 ms** (trần đặt giữa ~100 ms đo được và
~520–565 ms của bản phải chờ cửa sổ); cộng ba assert cấu trúc: `requestsAfterOpen` đúng
`['/v1/applications/app-5/private-notes']`, đóng/mở lại vẫn 1 request, `otherProfiles` rỗng.

**Đối chứng.** Build lại `e0e7e07^`: `elapsedFirstMs 526`, `elapsedSecondMs 579` → fail; bản hiện tại
`elapsedFirstMs 125`, `elapsedSecondMs 104` → pass cả script (`profile-transition-requests` exit 0). Bản cũ
cũng fail sớm hơn ở assert "mở/chuyển hồ sơ không được tải ghi chú".

**Đã thử và bỏ.** Đóng băng đồng hồ trang (`page.clock.install` + `pauseAt`) để assert không phụ thuộc tốc độ
máy: kiểm tra riêng cho thấy `setTimeout` tạo trước lúc cài đồng hồ vẫn chạy thật, nên cách này không phân
biệt được, đã bỏ khỏi test thay vì giữ một assert không đo đúng thứ mình tưởng.

**Chưa kiểm.** Chạy với mock API trong trình duyệt headless trên máy ảo, không phải backend/mạng thật; con số
~100 ms là của môi trường này. Không đo cảm giác chờ của HR trên mạng chậm.

## 2026-11-24 — Ghi chú chỉ tải khi mở panel: hồ sơ nào cũng 0 request

**Vấn đề.** Sau khi bỏ request cho hồ sơ đã rời, hồ sơ HR **dừng lại** vẫn tốn một
`GET /v1/applications/{id}/private-notes` sau 600 ms. Nhưng ghi chú nằm trong accordion ở cuối trang và
chỉ để đọc khi cần: phần lớn lần mở hồ sơ không ai mở panel đó, nên request vẫn là thừa.

**Sửa.** Bỏ hẳn `NOTES_SETTLE_MS` và effect tự tải. Thêm cờ `notesRequested`, chỉ bật khi `HRNotesPanel`
báo **mở panel lần đầu** (prop `onOpen`, gọi trong `onChange` của Accordion). Mở lại/đóng panel không hỏi
lại vì effect chỉ phụ thuộc cờ đó. `change-password` và các chỗ khác không đụng tới.

**Đo** (`tests/profile-transition-requests.cjs`: mở danh sách → mở hồ sơ → bấm `n` ba lần cách 250 ms →
dừng lại 1,5 s, rồi mở panel ghi chú của hồ sơ đang xem). Cửa sổ đo mỗi lần chuyển chỉ chờ mạng xong
(+200 ms), ngắn hơn mốc `NOTES_SETTLE_MS = 600` cũ, nên số "trước" cho một hồ sơ đứng yên lấy từ nhánh
lướt-rồi-dừng (1,5 s), không từ cửa sổ chuyển:

| | Trước | Sau |
| --- | --- | --- |
| Ghi chú tải khi lướt 3 hồ sơ **rồi dừng lại** ở hồ sơ cuối | 1 (của hồ sơ dừng lại) | **0** |
| Ghi chú tải khi mở panel của hồ sơ đang xem | 0 (đã tải sẵn) | **1** (đúng hồ sơ đó) |
| Ghi chú tải cho hồ sơ đã rời | 0 | 0 |
| `auth/me`, rubric, badge mỗi lần chuyển | 0 | 0 (không đổi) |

**Assert của nhánh lướt.** Nhánh "Lướt nhanh" chỉ khẳng định điều thật sự cần: **không request nào cho
hồ sơ HR đã rời** (`leftBehind`), và request nào có cũng chỉ cho hồ sơ **đang hiển thị** (`offProfile`). Số
request của hồ sơ đang xem chỉ được in ra, không đếm cứng: máy chạy chậm làm mỗi hồ sơ sống lâu hơn và một
request có thể tới muộn mà vẫn đúng — đó không phải lỗi để bắt. Chốt chặn để con số 0 không phải vì "không
có gì chạy": mở panel phải hỏi ghi chú của chính hồ sơ đang xem.

**Đối chứng.** Dựng lại bản trước thay đổi (`git show e0e7e07^:...page.tsx`, còn `NOTES_SETTLE_MS`), build
lại: dòng `TRANSITIONS` in `skim.beforeOpen: [{askedFor: app-8}]` (hồ sơ dừng lại vẫn bị hỏi ghi chú), rồi
test **fail** — "mở/chuyển hồ sơ không được tải ghi chú: [\"/v1/applications/app-8/private-notes\"]".
Khôi phục bản sửa, build lại: pass, `skim.beforeOpen: []`, `skim.afterOpen: [app-8]`.

**Hệ quả đã cân nhắc.** Không tải thì không biết số, nên chip "N ghi chú riêng tư" cạnh trạng thái và số
ghi chú theo tiêu chí chỉ hiện **sau khi mở panel** (trước đây hiện sau 600 ms). Panel "Ghi chú nội bộ HR"
là lối vào duy nhất và vẫn nằm cuối trang; đây là đánh đổi có chủ ý để đổi lấy 0 request.

**Kiểm thử đã chạy.** `profile-transition-requests` pass toàn bộ (chuyển hồ sơ, ở lại 32 giây, huỷ request
khi rời, đóng/mở panel, ghi chú không mang sang hồ sơ kế — nhánh này nay mở panel để tải ghi chú), chạy lại
lần nữa sau khi sửa assert của nhánh lướt: vẫn pass; `profile-lazy-panels` pass, `npx tsc --noEmit` pass,
`npx next build` pass.

**Chưa kiểm.** Chưa chạy trên backend thật (mọi `/v1/` đều mock); chưa đo lại trong 375/768px (panel vẫn là
accordion như cũ); chưa đo chi phí khi HR **mở panel** rồi chuyển hồ sơ rồi quay lại — mỗi lần mở hồ sơ
state reset nên panel tải lại (cố ý: ghi chú có thể vừa được thêm bởi HR khác).

## 2026-11-24 — Quản lý tài khoản và chi tiết vị trí: 2 lần `auth/me` còn 1

**Vấn đề.** Hai trang đã được chuyển sang `getCurrentUser()` ở mục dưới, nhưng chưa có số đo riêng:
chúng chỉ được kiểm gián tiếp qua luồng mở hồ sơ. Mở **thẳng** mỗi trang vẫn có hai nơi cùng hỏi
`GET /v1/auth/me` — khung trang (`AppLayout`, kiểm quyền) và chính trang (`admin/users` để biết dòng
nào là "Tài khoản của bạn", `positions/[id]` để biết vai trò theo vị trí) — cùng một câu trả lời,
gửi hai lần.

**Sửa.** Không thêm gì: hai trang đã đọc bản dùng chung (`lib/meCache.ts`, 30 giây, gắn token) từ mục
trước. Mục này chỉ thêm phép đo để xác nhận.

**Đo** (`tests/page-auth-me-requests.cjs`, mở thẳng URL trong tab mới, đếm `GET /v1/auth/me` từ lúc
điều hướng tới khi nội dung thật của trang hiện ra — dòng `Trần Minh HM` ở bảng tài khoản, tiêu đề
vị trí ở trang chi tiết — rồi đợi thêm 800 ms cho request thứ hai kịp bay; 2 lần mỗi trang):

| Trang | `auth/me` trước | `auth/me` sau | Tổng `GET` trước → sau |
| --- | --- | --- | --- |
| Quản lý tài khoản (`/admin/users`) | 2 | **1** | 4 → 3 |
| Chi tiết vị trí (`/positions/p1`) | 2 | **1** | 9 → 8 |

**Đối chứng.** Đưa `admin/users/page.tsx` và `positions/[id]/page.tsx` về `5543abc` (bản còn
`authApi.me()`), build lại: test **fail** — "quan-ly-tai-khoan lần 1: mở trang chỉ được hỏi auth/me
đúng một lần, thấy 2", và dòng `PAGE_AUTH_ME` cho cả hai trang đều `authMe: 2` ở cả 2 lần chạy.
Khôi phục bản sửa, build lại: pass, `authMe: 1` ở cả 4 lần chạy.

**Chốt chặn trong test.** Ngoài số đếm, test còn chờ nội dung thật của trang hiện ra (không thì con số
1 chỉ là do danh tính chưa từng được tải), và fail nếu có request `/v1/` nào ngoài danh sách đã mock
— để phép đo không bỏ sót đường tải mới.

**Kiểm thử đã chạy.** `node tests/page-auth-me-requests.cjs` pass; `npx next build` pass.

**Chưa kiểm.** Chưa chạy trên backend thật (mọi `/v1/` đều được mock); mới đo với một tài khoản
`ADMIN` + `HR_RECRUITER`; chưa đo `auth/me` cho trang danh sách vị trí và dashboard bằng script riêng
(số của chúng đã nằm trong nhánh "mở hồ sơ từ danh sách" của `profile-transition-requests`).

## 2026-11-23 — Mở hồ sơ từ danh sách: 2 lần `auth/me` còn 1

**Vấn đề.** `lib/meCache.ts` mới chỉ gom hai chỗ: khung trang (`AppLayout`) và trang hồ sơ. Các trang
khác vẫn gọi `authApi.me` trực tiếp, nên mở hồ sơ từ danh sách ứng viên tốn **2** `GET /v1/auth/me`
(danh sách tự hỏi để có bộ lọc "Của tôi" + khung trang hỏi để kiểm quyền) — cùng một câu trả lời.

**Sửa.** Chuyển 5 chỗ sang `getCurrentUser()` (bản dùng chung, 30 giây, gắn token): danh sách ứng
viên, dashboard, danh sách vị trí, chi tiết vị trí, và quản lý tài khoản (`admin/users`, cùng lỗi).
Chỗ dùng đổi từ `response.data` sang chính object. `change-password` giữ `authApi.me` trực tiếp vì
trang đó nằm ngoài khung trang — chỉ một lời gọi, không trùng.

**Đo** (`tests/profile-transition-requests.cjs`, nhánh "Mở hồ sơ từ danh sách", đếm `GET /v1/auth/me`
từ lúc mở danh sách tới khi hồ sơ dùng được):

| | Trước | Sau |
| --- | --- | --- |
| `auth/me` trước khi bấm vào hồ sơ | 2 | **1** |
| `auth/me` cho cả luồng mở hồ sơ | 2 | **1** |
| `auth/me` mỗi lần chuyển hồ sơ sau đó | 0 | 0 (không đổi) |

**Đối chứng.** Đưa 5 file về `HEAD` (gọi `authApi.me` trực tiếp), build lại: test **fail** với "mở hồ
sơ từ danh sách chỉ được hỏi auth/me tối đa một lần, thấy 2". Khôi phục bản sửa, build lại: pass.

**Kiểm thử đã chạy.** `profile-transition-requests` (nhánh mới + toàn bộ assert cũ),
`ux03-dashboard`, `dashboard-metrics`, `list-to-profile-requests`, `profile-lazy-panels` đều pass;
`npx next build` pass.

**Chưa kiểm.** Chưa đếm `auth/me` cho trang chi tiết vị trí và `admin/users` bằng số (chỉ sửa cùng
cách, các test hiện có của hai trang vẫn pass); chưa thử backend thật.

## 2026-11-23 — Ghi chú: không còn request cho hồ sơ HR đã rời (ý #2, lần hai)

**Vấn đề.** Mỗi lần bấm `n` vẫn còn một `GET /v1/applications/{hồ sơ cũ}/private-notes`. Lần sửa
trước (`4bc87f1`) chỉ cắt request đang bay khi rời hồ sơ — tức request **vẫn được gửi**, chỉ không
dùng kết quả. Trên mạng, đó vẫn là một request cho hồ sơ đã rời.

**Nguyên nhân thật.** Ghi chú được nạp bằng `runWhenIdle` ngay sau khi hồ sơ hiện ra (~180 ms). Nhịp
lướt hồ sơ của HR (`n` liền tay) chậm hơn thế, nên **hồ sơ nào cũng kịp gửi request trước khi bị
rời**; cleanup chỉ huỷ nó. Đo bằng cách lướt 3 hồ sơ cách nhau 250 ms: **3** request ghi chú
(app-0, app-2, app-8), trong đó **2** của hồ sơ đã rời. Chip số ghi chú và panel là thông tin phụ —
không đáng một request cho mỗi hồ sơ chỉ liếc qua.

**Sửa.** Ghi chú chỉ nạp khi HR **dừng lại** ở hồ sơ: `NOTES_SETTLE_MS = 600` (dài hơn nhịp lướt
250 ms, ngắn hơn một nhịp đọc tiêu đề). Rời trước mốc đó thì `clearTimeout` — không có request nào.
Thêm chốt kiểm URL ngay trước khi gọi API, vì đổi URL xảy ra trước khi React kịp dọn effect.

**Đo lại** (`tests/profile-transition-requests.cjs`, nhánh "Lướt nhanh"):

| | Trước (HEAD) | Sau |
| --- | --- | --- |
| Request ghi chú khi lướt 3 hồ sơ (250 ms/hồ sơ) | **3** (app-0, app-2, app-8) | **1** (app-8 — nơi HR dừng lại) |
| Request cho hồ sơ **đã rời** | **2** | **0** |
| Ghi chú mỗi lần chuyển (dừng lại đọc) | 1, của hồ sơ đang mở | 1, của hồ sơ đang mở (không đổi) |
| Tổng `GET /v1/` mỗi lần chuyển | 2 / 2 / 1 | 2 / 2 / 1 (không đổi) |

**Đối chứng.** Build lại `page.tsx` từ `HEAD` (không có cửa sổ dừng): test **fail** với "lướt 3 hồ sơ
chỉ được 1 request ghi chú… thấy app-0, app-2, app-8" (3 ≠ 1). Khôi phục bản sửa, build lại: pass.
Vòng đo chuyển hồ sơ nay chờ request ghi chú bằng cách **đọc danh sách request đã ghi nhận** thay vì
`waitForRequest`, để không lỡ request tới trước lúc đăng ký (đúng lỗi gặp ở lần chạy đối chứng đầu).

**Kiểm thử đã chạy.** `profile-transition-requests` (nhánh lướt nhanh + toàn bộ assert cũ: `auth/me`
= 0, `work-queue` = 0, ghi chú không mang sang hồ sơ kế), `profile-lazy-panels`,
`finish-direct-advance`, `sticky-review-actions`, `by-criterion-confirm-all` đều pass; `npx next build`
pass.

**Chưa kiểm.** Chưa đo cảm nhận độ trễ của chip ghi chú (nay hiện sau ~600 ms) trên máy chậm; 600 ms
là lựa chọn sản phẩm, không phải số đo tối ưu. Chưa thử trên backend thật.

## 2026-11-23 — Ghi chú không mang sang hồ sơ kế: nay có phép kiểm

**Vấn đề.** Phần xoá `notes` khi đổi hồ sơ không có test nào chứng minh: mock luôn trả mảng rỗng,
nên "không mang ghi chú sang" và "mang nhưng rỗng" cho ra cùng một màn hình.

**Phép kiểm mới** (trong `tests/profile-transition-requests.cjs`, nhánh "Ghi chú không mang sang hồ
sơ kế"). Mock trả ghi chú **riêng cho từng hồ sơ** — app-5 có 2 (1 chung + 1 cho tiêu chí `c2`),
app-0 có 1 (cũng cho `c2`, nên chỉ nội dung phân biệt được) — và **giữ** câu trả lời của app-0 trên
một cổng cho tới khi test mở. Trong cửa sổ đó:

| Điều kiện | Kỳ vọng |
| --- | --- |
| Trước khi chuyển (app-5, ghi chú đã về) | chip `2 ghi chú riêng tư`; chữ ghi chú của app-5 nằm cạnh tiêu chí `c2` |
| Sau khi bấm `n`, ghi chú app-0 **chưa** về | không còn chip số ghi chú; chữ của app-5 không còn trong `#criterion-c2` |
| Mở cổng (ghi chú app-0 về) | chip `1 ghi chú riêng tư` (không phải 2, không phải 3) và đúng chữ của app-0 |

**Ba lần đối chứng, để biết dòng nào thật sự giữ cho ghi chú không mang sang.**

1. Bỏ `setNotes([])` ở nhánh chính → test **vẫn pass**. Vì trang được gắn lại theo `applicantId`
   (Next đổi tham số động là dựng lại nhánh trang), `useState([])` tự đặt lại state.
2. Thêm "state sống qua lần gắn lại" (biến module giữ `notes`, `useState` đọc từ đó) + bỏ
   `setNotes([])` → **vẫn pass**. Vì nhánh `if (!mayManageNotes) { setNotes([]); ... }` cũng xoá
   ngay khi trang mount (lúc đó `application` chưa có nên quyền ghi chú là false).
3. Bỏ **cả hai** chỗ xoá + state sống qua lần gắn lại → **fail** đúng thông điệp "số ghi chú của hồ
   sơ cũ không được mang sang hồ sơ kế khi ghi chú mới chưa về". Tức phép kiểm bắt đúng lỗi, và hai
   chỗ xoá kia là hai lớp bảo vệ độc lập.

**Kiểm thử đã chạy.** `profile-transition-requests` pass trên bản build sạch (nhánh mới + các assert
cũ: `auth/me` = 0, `work-queue` = 0, ghi chú chỉ của hồ sơ đang mở); `npx next build` pass.

**Chưa kiểm.** Chỉ Chromium headless với mock; chưa thử với ghi chú thật từ backend (nhiều tác giả,
thời điểm khác nhau) — phép kiểm chỉ quan tâm số lượng và nội dung.

## 2026-11-23 — Nguyên nhân thật của hai request còn thừa mỗi lần chuyển hồ sơ

**Vấn đề nêu ra.** Mỗi lần chuyển hồ sơ còn 2 request thừa: `GET /v1/auth/me` hai lần và
`private-notes` của hồ sơ vừa rời.

**Đo trước khi sửa** (`tests/profile-transition-requests.cjs`, bản production, mock API):

| Lần chuyển | `auth/me` | `work-queue` | `private-notes` | Tổng `GET /v1/` |
| --- | --- | --- | --- | --- |
| Chuyển nhanh, 3 lần liên tiếp | 0 / 0 / 0 | 0 | của hồ sơ **đang mở** (app-0, app-2, app-8) | 2 / 2 / 1 |
| Ở lại hồ sơ 32 giây rồi chuyển | **1** | **1** | của hồ sơ đang mở | **5** |

Vậy "hai request thừa" là `auth/me` + `dashboard/work-queue`, không phải hai lần `auth/me`. Chúng
chỉ hiện khi HR ở lại một hồ sơ lâu hơn 30 giây — đúng nhịp làm việc thật, nên lần đo nhanh trước
đây (0/0/0) đã che mất.

**Nguyên nhân thật, từng cái.**

1. `auth/me`: `AppLayout` kiểm tra lại danh tính theo `pathname`, mà `pathname` có cả mã hồ sơ
   (`/positions/p1/applicants/app-5` → `app-0`). Mỗi lần bấm `n` là một "đổi trang" theo nghĩa đó.
   Trong 30 giây đầu, `lib/meCache.ts` che được lần hỏi này; quá 30 giây thì nó thành request thật.
   Thêm vào đó trang hồ sơ được gắn lại theo `applicantId` và tự gọi `getCurrentUser()` khi trình
   duyệt rảnh — cùng một câu hỏi, chỉ khác chỗ hỏi. Trước khi có `meCache`, hai chỗ này là hai
   request cách nhau 40–60 ms; sau khi có, chúng chỉ còn lộ ra khi bản dùng chung đã hết hạn.
2. `work-queue`: cùng effect đó (có giãn cách 30 giây) nên cũng chạy lại mỗi lần đổi `pathname`.
   Badge số việc không đổi khi chỉ chuyển giữa các hồ sơ của một vị trí.
3. `private-notes` của hồ sơ vừa rời: **không tái hiện được** trên nhánh này. Ở bốn mốc bấm `n`
   liền nhau (cách 0 / 10 / 30 / 70 ms), request ghi chú luôn mang id hồ sơ **đang hiển thị**
   (app-0 hoặc app-2), không có id hồ sơ đã rời; request đang bay thì đã bị huỷ (`ERR_ABORTED`,
   sửa ở `4bc87f1`). Còn một đường hở thật: ghi chú đang `POST` dở mà HR bấm sang hồ sơ khác thì
   bước tải lại sau `POST` hỏi ghi chú của hồ sơ vừa rời.

**Sửa.**

- `AppLayout`: khoá xác thực là **phạm vi** `/positions/{id}` (bỏ phần sau), không phải cả
  `pathname`. Đổi vị trí vẫn kiểm tra lại (vai trò gắn theo vị trí); chuyển hồ sơ trong cùng vị trí
  thì không. Badge `work-queue` dùng cùng khoá.
- `page.tsx`: bỏ lần tự gọi `auth/me`; đọc danh tính khung trang đã tải qua `getCachedUser()` /
  `subscribeCurrentUser()` (mới trong `lib/meCache.ts`), nên mở hồ sơ nào cũng không hỏi lại.
- `page.tsx`: nhịp rảnh nạp ghi chú thoát ngay nếu đã rời hồ sơ hoặc signal đã huỷ (không mở
  request để rồi huỷ), và `addNote` không tải lại ghi chú nếu URL đã sang hồ sơ khác.

**Đo sau khi sửa** (cùng script, cùng kịch bản):

| Lần chuyển | `auth/me` | `work-queue` | Tổng `GET /v1/` |
| --- | --- | --- | --- |
| Chuyển nhanh, 3 lần liên tiếp | 0 / 0 / 0 | 0 | 2 / 2 / 1 (không đổi) |
| Ở lại hồ sơ 32 giây rồi chuyển | **0** | **0** | **3** (`app-0`, tải trước `app-2`, ghi chú `app-0`) |
| Bấm `n` liền hai lần (0–70 ms) | 0 | 0 | ghi chú chỉ của hồ sơ đang hiển thị |

Tức mỗi lần chuyển bớt 2 request (5 → 3 khi ở lại lâu; 0 → 0 khi chuyển nhanh), và `auth/me` giờ
chỉ còn một lần cho mỗi lần đổi vị trí.

**Phép kiểm huỷ request nay chờ theo sự kiện, không ngủ.** Kịch bản cũ có ba con số cố định: route
mock ngủ 1.500 ms trước khi trả lời, rồi test ngủ 1.900 ms sau khi rời hồ sơ và 1.200 ms sau khi lùi
hồ sơ. Trên máy chậm, 1.900 ms có thể ngắn hơn thời gian trình duyệt kịp báo huỷ (flaky), còn trên
máy nhanh thì luôn thừa. Nay: route **giữ** mọi request ghi chú trên một cổng, test bấm `n` lần hai
rồi mới mở cổng, và chờ đúng một trong hai sự kiện — `requestfailed` (đã huỷ) hoặc `response` (vẫn
được trả lời) — cái nào tới trước; trần chờ **10.000 ms**, chỉ để báo lỗi rõ khi môi trường treo.
Trạng thái "không còn ghi chú đang bay" cũng chờ theo tập request đang bay, trần **5.000 ms**. Đo
lại cả script: **46,6 s → 43,5 s** (32 s trong đó là phép đo dwell 32 giây). Đối chứng bỏ
`controller.abort()`: test fail ngay với thông báo "…nhưng nó vẫn được trả lời (200)" — không phải
chờ hết trần.

**Kiểm thử đã chạy.** `profile-transition-requests` (thêm 2 phép đo + 3 assert mới: `auth/me` = 0
sau 32 giây, `work-queue` = 0, không có ghi chú ngoài hồ sơ đang xem) pass; `profile-lazy-panels`,
`list-to-profile-requests`, `finish-direct-advance`, `review-loop-metrics`, `review-double-confirm`
pass; `npx next build` pass.

**Chưa kiểm.** Chưa đo riêng trước/sau cho đường `POST` ghi chú chậm rồi rời hồ sơ (chỉ thêm chốt
chặn, chưa có số "trước"); chưa thử trên backend thật; `auth/me` vẫn được hỏi lại khi đổi vị trí
theo thiết kế.

## 2026-11-23 — "Đã xử lý xong hồ sơ này" đi thẳng khi không còn gì để ghi

**Vấn đề.** Hộp thoại hoàn tất luôn mở, kể cả khi hồ sơ đã xác minh đủ tiêu chí bị gắn cờ và trạng
thái không đổi. Ở trường hợp đó hộp thoại chỉ để chọn sẵn "giữ nguyên trạng thái" rồi bấm xác nhận:
hai cú bấm cho một việc đã xong, và một lần dừng không cần thiết trên mỗi hồ sơ.

**Sửa.** Nút `Đã xử lý xong hồ sơ này` gọi `startFinish`: nếu (a) không còn tiêu chí chờ
(`pendingResults.length === 0`), (b) không có bước trạng thái nào để ghi (không có quyền đổi trạng
thái, hoặc gợi ý rỗng, hoặc gợi ý bằng đúng trạng thái hiện tại), và (c) có hồ sơ kế trong hàng đợi,
thì ghi `VERIFICATION_COMPLETED` rồi `router.push(withCompletedFlag(keepContext(nextApplicantId)))`
— hồ sơ kế nhận cờ `completed=1` nên hiện dòng "Đã xử lý xong hồ sơ trước. Đang xem hồ sơ tiếp
theo." như khi đi qua hộp thoại, rồi cờ được bỏ khỏi URL. Ngược lại vẫn mở hộp thoại như cũ.

**Phạm vi giữ nguyên.** Còn tiêu chí chờ → hộp thoại (còn việc để ghi). Có đề xuất đổi trạng thái →
hộp thoại (ở đó mới có lựa chọn trạng thái và lý do). Là hồ sơ cuối hàng đợi → hộp thoại, để HR thấy
mình đang kết thúc ở đâu. Không tự động hoá quyết định nào: đường tắt chỉ bỏ bước xác nhận cho việc
không ghi gì.

**Đo** (`tests/finish-direct-advance.e2e.cjs`, bản production, hồ sơ đã xác minh đủ và trạng thái
`INTERVIEW` — không có gợi ý chuyển tiếp):

| Nhánh | Cú bấm (trước) | Cú bấm (sau) | Ghi dữ liệu | Điều hướng |
| --- | --- | --- | --- | --- |
| Không còn gì để ghi | **2** (mở hộp thoại + xác nhận) | **1** | 0 POST, 0 PATCH | sang hồ sơ kế, có dòng xác nhận |
| Còn 2 tiêu chí chờ | 1 (mở hộp thoại) | 1 | 0 | không đổi |
| Hết chờ, có đề xuất Shortlist | 1 (mở hộp thoại) | 1 | 0 | không đổi |

Số cú bấm đếm bằng listener `click` pha capture trên `window`, tức cú bấm thật.

**Đối chứng.** Build lại `page.tsx` từ `HEAD` (không có `startFinish`), chạy đúng kịch bản nhánh đầu:
`OLD_FINISH {"clicksAfterOpen":1,"clicksTotal":2,"advancedTo":"/positions/p1/applicants/app-0",
"patches":0,"posts":0}` — 2 cú bấm. Test mới trên bản đó **fail** (sau 1 cú bấm hộp thoại mở nên
không có điều hướng, `waitForURL` hết giờ). Khôi phục bản sửa, build lại: pass.

**Kiểm thử đã chạy.** `finish-direct-advance` (mới, 3 nhánh) pass; `finish-application` pass;
`mandatory-fail-finish` pass; `review-loop-metrics` pass; `npx next build` pass.

**Chưa kiểm.** Chưa bấm tay trên trình duyệt thật (chỉ Chromium headless qua Playwright); chưa thử
với hàng đợi có bộ lọc khác `NEEDS_VERIFICATION`; chưa đo trên hồ sơ thật ở backend (mock toàn bộ API).

## 2026-11-23 — "Xác nhận tất cả dòng đang hiện" ở màn duyệt theo tiêu chí

**Vấn đề.** Màn `by-criterion` gom nhiều hồ sơ cho **một** tiêu chí, nhưng mỗi dòng vẫn một cú bấm:
8 dòng đang hiện = 8 cú bấm cho cùng một quyết định giống nhau.

**Sửa.** Nút `Xác nhận tất cả dòng đang hiện` ở thanh trên. Bấm vào mở hộp thoại liệt kê đúng những
hồ sơ sẽ ghi (tên ứng viên; tối đa 10 dòng, quá thì "… và N hồ sơ khác"), rồi nút `Xác nhận N hồ sơ`.
Mỗi dòng vẫn là một `POST /assessments/results/{id}/review` riêng, ghi lần lượt, nên lịch sử
append-only giữ nguyên một dòng cho mỗi hồ sơ. Danh sách chỉ gồm dòng **đang hiện**, đang chờ xác
minh, có `result_id` và người xem có quyền xác minh — cùng điều kiện với nút của từng dòng. Khoá
một-lần-ghi dùng ref (`bulkInFlight`), không dùng state: state chỉ đổi sau lần render kế tiếp. Một
POST lỗi thì dừng, báo "đã xác nhận X/N", và bỏ các dòng đã ghi khỏi danh sách còn lại để bấm lại
không ghi trùng.

**Đo** (`tests/by-criterion-confirm-all.e2e.cjs`, 8 dòng đang hiện, bản production):

| | Từng dòng (đối chứng) | Xác nhận tất cả |
| --- | --- | --- |
| Cú bấm | **8** | **2** (mở danh sách + xác nhận) |
| POST | 8 | 8 |
| Danh sách xem trước | — | đúng 8 hồ sơ sẽ ghi; chưa ghi gì trước khi bấm |
| Bấm đúp nút xác nhận (một tác vụ JS) | — | 8 POST, không phải 16 |

Số cú bấm đếm bằng listener `click` pha capture trên `window` (cú bấm thật của người dùng), không
phải số lần gọi hàm.

**Đối chứng.** Build lại từ `HEAD` (bản không có nút): test **fail** vì không tìm thấy
`criterion-confirm-visible`. Bản có tính năng: pass.

**Sửa dữ liệu mock — lỗi thật của bộ test.** Lần chạy đầu, test bắt được `result_id` trùng: hồ sơ
`app-2` và `app-3` (nhóm so sánh trùng) cùng trả `r-c2`, tức hai hồ sơ khác nhau dùng chung một kết
quả. Hệ quả không chỉ ở test này: xác nhận ở hồ sơ này sẽ hiện "đã kiểm" ở hồ sơ kia. Đã sửa fixture
để mỗi hồ sơ có id riêng (`app-2:r-c2`, `app-3:r-c2`), đúng như handler chung đã ghi; cập nhật
`review-double-confirm` theo id mới, assertion giữ nguyên độ chặt.

**Kiểm.** `next build`; `npm run test:i18n` (khoá mới đã có trong `en.json`);
`by-criterion-confirm-all` (pass, số ở trên); `review-double-confirm`, `criterion-queue`,
`by-criterion-double-confirm`, `duplicate-compare` — đều pass.

**Chưa kiểm.** Chưa đo trên backend thật: mock trả tức thì nên 8 POST gần nhau về thời gian, dù vẫn
gửi tuần tự. Chưa thử nhánh "… và N hồ sơ khác" (cần > 10 dòng đang hiện, tức bấm "Tải thêm" hai
lần). Chưa thử trường hợp một POST lỗi giữa vòng: nhánh đó có xử lý nhưng chưa có test.

## 2026-11-23 — Rời hồ sơ là huỷ luôn request ghi chú đang bay

**Đính chính số đo trước.** Mục đề xuất ghi "mỗi lần chuyển gọi `private-notes` của hồ sơ **vừa
rời**". Đo lại bằng nhãn thời gian (console trong effect + `page.on('request')`, mốc là lúc bấm `n`):
request đó là của hồ sơ **vừa mở** — id trong URL trùng id trong request, gửi ~180 ms sau khi bấm, từ
`requestIdleCallback`. Id hồ sơ cũ không xuất hiện trong bất kỳ request ghi chú nào. Vậy không có
request ghi chú "thừa cho trang đã đi khỏi" để bỏ; số request mỗi lần chuyển vẫn là 1 và vẫn cần,
vì số ghi chú cạnh tiêu chí đọc từ danh sách đó.

**Vấn đề thật.** Vòng đời request sai: cờ `cancelled` chỉ bỏ qua câu trả lời, còn request vẫn chạy
hết cho một màn hình đã đổi; và trong lúc chờ, `notes` của hồ sơ cũ vẫn nằm trong state nên hồ sơ
mới hiện số ghi chú của hồ sơ trước.

**Sửa.** `applicationsApi.getPrivateNotes(id, signal)`; effect ghi chú tạo `AbortController`, cleanup
gọi `controller.abort()` (kèm `cancelIdle` như cũ), và câu trả lời bị huỷ (`ERR_CANCELED`) không bị
báo thành lỗi. Đầu effect xoá `notes`/`notesError` để hồ sơ mới không hiện ghi chú của hồ sơ cũ.
Ghi chú vẫn nạp đúng một lần cho mỗi hồ sơ sau khi hồ sơ dùng được; mở panel chỉ hiện bản đã nạp.

**Đo** (`tests/profile-transition-requests.cjs`, mock, bản production):

| | Trước | Sau |
| --- | --- | --- |
| `private-notes` mỗi lần chuyển (id) | 1, id = hồ sơ vừa mở | 1, id = hồ sơ vừa mở |
| Rời hồ sơ khi request đang bay (mock giữ 1,5 s) | hoàn tất `200` sau ~1,5 s cho hồ sơ đã rời | `net::ERR_ABORTED` ~75 ms sau khi rời |
| Request tải ghi chú khi mở panel | 0 | 0 |
| Tổng `GET` ba lần chuyển | 5 | 5 |

**Đối chứng.** Bỏ hai dòng `controller.abort()` rồi build lại: test **fail** ở
`ghi chú của /v1/applications/app-2/private-notes không được hoàn tất sau khi rời hồ sơ, thấy
["/v1/applications/app-2/private-notes","/v1/applications/app-8/private-notes"]`. Lần chạy đối chứng
đầu tiên pass vì phần sửa test chưa thực sự nằm trong file — bài học: phải `grep` lại file test sau
khi sửa, đừng tin "test xanh" khi chưa kiểm nó có chạy assertion mới.

**Kiểm.** `next build`; `profile-transition-requests` (assert id ghi chú từng lần chuyển, mở panel
không tải lại, huỷ khi rời), `profile-lazy-panels`, `list-to-profile-requests` — đều pass.

**Chưa kiểm.** Chưa đo trên backend thật. Trường hợp bấm `n` nhanh hơn ~180 ms thì request chưa được
gửi (đã bị `cancelIdle` chặn từ trước), nên không có gì để huỷ — chưa có test riêng cho nhịp đó.

## 2026-11-23 — Mỗi lần bấm `n` bớt hai `GET /v1/auth/me`

**Vấn đề.** Mỗi lần chuyển hồ sơ phát sinh **2** `GET /v1/auth/me`, trong tổng 4/4/3 `GET` của
ba lần chuyển — tức 6/11 request của cả vòng. Đo lại trên bản production trước khi sửa:
`auth/me` = 2, 2, 2.

**Nguyên nhân (đo, không đoán).** Thử đọc call stack qua CDP trước: chỉ ra được frame axios đã
minify, không phân biệt được chỗ gọi. Nên gắn tạm một tham số `?__me=…` cho từng chỗ gọi
`authApi.me` rồi đọc URL thật của request. Kết quả: hai request đến từ **hai chỗ khác nhau**,
cách nhau 40–60 ms, cùng một câu trả lời:

- `AppLayout` hỏi lại mỗi khi `pathname` đổi (effect phụ thuộc `pathname`, để làm mới quyền);
- trang hồ sơ hỏi **một lần khi mount** — nhưng Next gắn lại trang theo từng `applicantId`, nên
  "một lần khi mount" hoá ra là một lần cho mỗi hồ sơ.

**Sửa.** `lib/meCache.ts`: một bản dùng chung ngắn hạn, cùng kiểu với `rubricCache` — cửa sổ
**30 giây**, request đang bay dùng chung, lỗi thì bỏ khỏi bộ nhớ. Bản ghi gắn với **token** trong
`localStorage`, nên đăng xuất rồi đăng nhập tài khoản khác không đọc nhầm hồ sơ người trước; đổi
mật khẩu cũng xoá token nên cờ `must_change_password` không bị giữ lại. `AppLayout` và trang hồ sơ
cùng đọc qua `getCurrentUser()`.

**Đo lại** (`tests/profile-transition-requests.cjs`, cùng ba lần chuyển, bản production):

| | Trước | Sau |
| --- | --- | --- |
| `auth/me` mỗi lần chuyển | 2 / 2 / 2 | **0 / 0 / 0** |
| Tổng `GET` ba lần chuyển | 4 / 4 / 3 = **11** | 2 / 2 / 1 = **5** |
| `auth/me` khi mở hồ sơ đầu tiên | 4 | 2 |
| danh sách → hồ sơ (trung vị) | 6 | **4** |
| đối chứng tab mới (trung vị) | 9 | 8 |

**Đối chứng.** Bỏ đúng một dòng dùng chung trong `meCache` rồi build lại: test trả
`authPerTransition: [2,2,2]`, `fullLoopGetRequests: 11`, và **fail** ở dòng
`mỗi lần chuyển chỉ được hỏi auth/me tối đa một lần`. Phép kiểm mới không phải assert trang trí.

**Chốt chặn.** Assert `≤ 1` có thể xanh giả nếu danh tính không bao giờ được tải, nên test mở
menu tài khoản và chờ tên `Nguyễn Thu Hằng` lấy từ `auth/me`.

**Kiểm.** `next build` (typecheck); `profile-transition-requests` (pass); `list-to-profile-requests`
(ranking và danh sách vẫn 0; trung vị 6 → 4 và 9 → 8); `account-ui` (đăng xuất, đổi mật khẩu) pass.

**Chưa kiểm.** Chưa đo với backend thật — mock trả lời tức thì, nên số mili-giây sẽ khác còn số
request thì không. Chưa thử quyền bị thu hồi giữa phiên: với cửa sổ 30 giây, trang có thể dùng
quyền cũ tối đa 30 giây. Các màn khác (dashboard, danh sách ứng viên, danh sách vị trí) vẫn gọi
`authApi.me` trực tiếp — ngoài phạm vi phép đo lần này; `auth/me` còn 2 khi mở hồ sơ chính là lần
gọi riêng của trang danh sách.

## 2026-11-23 — Thanh dính dùng một bộ từ cho Xác nhận / Đánh dấu sai ở mọi khổ

**Vấn đề.** Dưới 600px hai nút quyết định ghi `Đúng` / `Sai`, từ 600px trở lên lại là
`Xác nhận` / `Đánh dấu sai` — cùng một hành động mà hai bộ từ. `Đúng`/`Sai` còn dễ đọc như kết luận
về **tiêu chí**, trong khi nút này nói về **trích dẫn** đang hiện.

**Đã cân nhắc.** Đổi cặp ngắn sang `Khớp`/`Không khớp` cho khỏi lẫn tiêu chí — nhưng như vậy vẫn
là hai bộ từ, và hai từ đó không khớp với câu trong hộp thoại ("Vì sao trích dẫn này không
đúng?") hay phần còn lại của màn hình. Chọn giữ `Xác nhận` / `Đánh dấu sai` ở **cả hai khổ**: đúng
nghĩa quyết định, trùng từ với hộp thoại, và không phải học hai cách gọi.

**Đo lại sau khi bỏ nhãn rút gọn** (`tests/sticky-bar-height.e2e.cjs`, 4 khổ): 390×844 vẫn
**152px, ba hàng**, Xác nhận và Đánh dấu sai vẫn cùng hàng, không tràn ngang; 768/1024/1440 vẫn
120px. Nhãn đầy đủ vốn đã vừa một hàng ở 390px vì hai nút này không có icon — bản rút gọn không
cần thiết cho bố cục, chỉ cho cách gọi tên.

**Bổ sung cùng ngày — phép kiểm nay phủ bốn khổ.** `sticky-review-actions` trước chỉ chạy 390px và
1440px, tức hai đầu; khoảng giữa không ai kiểm. Nay chạy 390×844, 768×1024, 1024×768, 1440×900 với
ba điều kiện cho mỗi khổ: nhãn đúng `Xác nhận` / `Đánh dấu sai` và **giống bộ từ của 390px**, hai nút
cùng hàng (so đường tâm dọc, lệch ≤ 2px — nút viền `Đánh dấu sai` cao hơn nút đặc 2px do đường
viền, nên so mép trên sẽ báo sai), và không tràn ngang. Đo được ở bốn khổ: nhãn giống nhau, lệch tâm
0px (390: tâm 206,5; 768: 182,5; 1024: 182,5; 1440: 190,5), không tràn ngang. Bản thân giao diện
không phải sửa — chỉ phép kiểm thiếu khổ.

**Hai khoá i18n `Đúng`/`Sai` đã xoá** khỏi `en.json` vì không còn chỗ dùng. Nhãn của Hoàn tất và
Trước/Tiếp vẫn có bản ngắn ở màn hẹp: đó là cùng một từ viết gọn (`Hoàn tất` = `Đã xử lý xong hồ sơ
này`), không phải hai khái niệm, và cần bản ngắn để hàng cuối vẫn đủ ba nút trong 390px.

**Kiểm.** `tsc --noEmit`, `eslint` hai file, `npm run test:i18n` (3/3), `npm run test:unit`
(131/131), `npm run build`. E2E trên bản production: `sticky-bar-height` (4 khổ),
`sticky-review-actions` (nay assert hai khổ dùng cùng một bộ từ, và nhãn là `Xác nhận` /
`Đánh dấu sai`), `review-double-confirm`, `mandatory-fail-finish` đều pass.

**Chưa kiểm.** Chỉ Chromium headless, chưa thử trên thiết bị thật; chưa thử với bản dịch tiếng
Anh (`Correct`/`Wrong` đã bị xoá, nhãn tiếng Anh nay dùng `Confirm`/`Mark as wrong` sẵn có).

## 2026-11-23 — Thanh dính ở khổ giữa: 768px và 1024px thấp hơn bản cũ, không cần đổi ngưỡng

**Vì sao đo thêm.** Lần làm gọn trước chỉ đo 390px và 1440px. Khoảng giữa (768/1024) là chỗ khó:
nhãn đầy đủ và icon điều hướng đã bật lại (từ 600px trở lên), trong khi thanh vẫn phải wrap — nếu
nhóm sai thì chính khoảng này lại cao hơn bản cũ.

**Cách đo.** Mở rộng `tests/sticky-bar-height.e2e.cjs` lên bốn khổ: 390×844, 768×1024, 1024×768,
1440×900; vẫn đo chiều cao, số hàng (gom theo tâm dọc), việc Xác nhận/Đánh dấu sai cùng hàng và
tràn ngang. Bản "trước" là checkout sạch của commit `5493738` (cha của `a7a3391`), build riêng và
chạy trên cổng 3100 với **cùng** script đo.

| Khổ | Trước (5493738) | Sau |
| --- | --- | --- |
| 390×844 | 400px · 6 hàng · 47,4% | **152px · 3 hàng · 18,0%** |
| 768×1024 | 168px · 3 hàng · 16,4% | **120px · 2 hàng · 11,7%** |
| 1024×768 | 168px · 3 hàng · 21,8% | **120px · 2 hàng · 15,6%** |
| 1440×900 | 128px · 2 hàng · 14,2% | 120px · 2 hàng · 13,3% |

Ở cả hai khổ giữa, thanh nay hai hàng như 1440px thay vì ba hàng, và thấp hơn 48px. Xác nhận /
Đánh dấu sai cùng hàng ở mọi khổ; không tràn ngang ở khổ nào. **Không phải chỉnh ngưỡng hay cách
nhóm** — bản mới tốt hơn bản cũ ở chính khoảng đang nghi.

**Chốt chặn.** Test thêm trần cho khổ giữa: 768 và 1024 phải ≤ 128px và không quá hai hàng (bản
cũ 168px / ba hàng), để lần sau có ai đổi nhóm mà làm thanh cao lại thì fail ngay.

**Kiểm.** `eslint` file test; chạy lại trên bản production hiện tại: cả bốn khổ pass, số y như bảng.

**Chưa kiểm.** Chỉ Chromium headless, chưa thử trên tablet thật; "trước" đo trên bản build tĩnh
của `5493738` chứ không phải cùng một tiến trình server, nhưng cùng script, cùng mock, cùng khổ.

## 2026-11-23 — Rubric dùng chung giữa các hồ sơ cùng vị trí: 14 → 11 request cho 3 lần chuyển

**Vấn đề.** Trang hồ sơ gọi `GET /v1/criteria/position/{id}/approved` mỗi lần mở, dù rubric thuộc
về **vị trí** chứ không thuộc hồ sơ — bấm `n` sang hồ sơ kế trong cùng vị trí không làm nó đổi.
Một vòng duyệt 6 tiêu chí chỉ chuyển hồ sơ một lần, nhưng duyệt liên tiếp nhiều hồ sơ thì request
này lặp y hệt mỗi lần.

**Thay đổi.** Thêm `src/lib/rubricCache.ts`: cache theo `positionId`, TTL 60 giây, request đang bay
dùng chung, lỗi thì bỏ khỏi bộ nhớ. Trang hồ sơ dùng `getApprovedRubric(positionId)` thay vì gọi
API trực tiếp. Vẫn là bản ngắn hạn như `profilePrefetch`: rubric sửa ở nơi khác sẽ tới trang sau tối
đa một phút, và chuyển sang vị trí khác thì khoá cache khác.

**Đo** — `tests/profile-transition-requests.cjs` (mới): mở danh sách → mở hồ sơ đầu → bấm `n` ba
lần; cửa sổ đếm chỉ mở trong lúc chuyển, không tính lần mở đầu.

| Lần chuyển | Trước: tổng `GET` (rubric) | Sau: tổng `GET` (rubric) |
| --- | --- | --- |
| 1 | 5 (1) | 4 (0) |
| 2 | 5 (1) | 4 (0) |
| 3 | 4 (1) | 3 (0) |
| **Cả 3 lần** | **14** | **11** |

Script tự fail nếu lần chuyển thứ hai trở đi còn gọi rubric, và còn mở "Yêu cầu gốc" của thẻ đầu
tiên để đọc câu mô tả lấy từ rubric — cache rỗng cũng làm số request đẹp, nên phải chứng minh nội
dung vẫn tới màn hình.

**Kiểm.** `tsc --noEmit`, `eslint` (3 file), `npm run build`. E2E trên bản production:
`profile-transition-requests` pass, `prefetch-next-profile`, `review-double-confirm`,
`sticky-review-actions`, `mandatory-fail-finish` đều pass.

**Chưa kiểm.** Chưa chạy với backend thật; TTL 60 giây chưa có test (sẽ cần chờ cả phút). Hai
request còn lại trong mỗi lần chuyển — `GET /v1/auth/me` hai lần và `private-notes` của hồ sơ vừa
rời — chưa xử lý trong lần này vì nằm ngoài câu hỏi về rubric.

## 2026-11-23 — Mở hồ sơ kế: một `GET` hồ sơ thay vì hai

**Vấn đề.** Bản tải trước vẽ được ngay, nhưng `loadData(initial)` vẫn gọi lại
`GET /v1/applications/{id}` ngay sau đó để "xác nhận". Với hồ sơ vừa tải trước xong vài trăm ms,
lần gọi đó chỉ lặp lại đúng dữ liệu vừa nhận — mỗi lần mở hồ sơ kế tốn hai request hồ sơ, cả vòng
duyệt tốn gấp đôi phần này.

**Sửa.** `profilePrefetch.ts` thêm `PREFETCH_REUSE_MS = 5 giây`; `takePrefetchedApplication` trả
`{ data, fresh }`. Trang hồ sơ vẽ ngay bằng `data` như cũ, nhưng chỉ đọc lại API khi `fresh` là
`false` — tức bản đã cũ hơn cửa sổ 5 giây. Bản cũ hơn 60 giây vẫn bị bỏ hẳn như trước. Phần áp
dụng dữ liệu (quyền, lịch sử, CV) được tách thành một hàm dùng chung cho cả hai đường, nên
đường không đọc lại vẫn đủ quyền và trạng thái như đường đọc lại.

**Đo** — `tests/prefetch-next-profile.e2e.cjs`, mock giữ request hồ sơ kế 600 ms, 3 lần lấy
trung vị. Test nay khẳng định **đúng một** `GET` hồ sơ cho mỗi lần mở (trước là "ít nhất hai").

| Bản | 3 lần (ms) | Trung vị | `GET` hồ sơ mỗi lần mở |
| --- | --- | --- | --- |
| Trước (luôn xác nhận lại) | 94, 100, 104 | 100 ms | 2 |
| Sau (chỉ đọc lại khi đã cũ) | 86, 87, 96 | **87 ms** | **1** |

Thời gian mở gần như không đổi — request thứ hai vốn không chặn lần vẽ đầu, nên thứ giảm được
là số request, không phải độ trễ. Nói cách khác: cùng một màn hình, nửa số request hồ sơ.

**Kịch bản thứ hai (mới) cho chiều ngược lại.** Chờ quá cửa sổ 5 giây rồi mới bấm `n`: đo được
`staleUsableMs: 84` (vẫn vẽ ngay từ bản tải trước, không quay lại spinner) và `detailRequests: 2`
(bản đã cũ nên có đọc lại API). Như vậy cửa sổ `fresh` thật sự có tác dụng, không phải bỏ luôn
lần xác nhận.

**Kiểm.** `tsc --noEmit`, `eslint` ba file, `npm run build`. E2E trên bản production:
`prefetch-next-profile` pass (cả hai kịch bản), `review-loop-metrics` pass (`withoutSelection`:
`getRequests: 0`, `requestsPerConfirm: [1,1]`; panel Profile mở sẵn: 0 `GET /profile`),
`review-double-confirm` pass.

**Chưa kiểm.** Chưa chạy với backend thật; 600 ms là độ trễ do mock dựng nên và 5 giây là cửa sổ
do mình chọn, chưa đo trên mạng thật. Test chép lại con số 5 giây thay vì import hằng số TS, nên
nếu đổi cửa sổ trong `profilePrefetch.ts` phải sửa cả test (nó sẽ fail rõ ràng, không im lặng).

## 2026-11-23 — Phép kiểm đường chuột của `review-double-confirm` không còn xanh giả

**Vấn đề.** Mục 2 của `tests/review-double-confirm.e2e.cjs` bấm `click({ force: true })` hai lần
vào nút Xác nhận trên thanh dính. Cú thứ hai rơi vào lúc React đã disable nút, nên trình duyệt
không phát sự kiện click: test vẫn xanh dù không có khoá nào. Phần đó chưa từng chứng minh đường
chuột bị chặn.

**Sửa.** Hai cú bấm nay xảy ra trong **cùng một tác vụ JS** (`button.click(); button.click();`),
ngay trong `page.evaluate`, và test đọc lại `disabled` **trước cú thứ hai**. Nếu React đã kịp
disable thì cú bấm đó bị trình duyệt chặn, phép kiểm vô nghĩa — nên test fail ngay với thông điệp
"cú bấm thứ hai phải tới được handler" thay vì lặng lẽ pass. Thêm một mốc 120ms để kiểm số POST
khi request đầu (700ms) còn đang bay.

**Đối chứng.** Bỏ dòng chặn `if (reviewSavingRef.current !== null) return;` ở trang hồ sơ, build
lại rồi chạy một probe tạm (chỉ đường chuột, để mục 1 không che mất kết quả):
`{"enabledBefore":true,"enabledForSecond":true}, posts: ["r-c2","r-c3","r-c3"]` — hai cú bấm đều
tới handler và ghi **hai** review cho `r-c3`. Khôi phục khoá, build lại: `["r-c2","r-c3"]`.

**Kiểm.** `review-double-confirm` pass trên bản production sau khi khôi phục nguồn; `eslint` pass;
`npm run build` pass; `git status` không còn thay đổi trong `src/`.

**Chưa kiểm.** Chưa chạy với backend thật; 700ms là độ trễ của mock.

## 2026-11-23 — Màn duyệt theo tiêu chí cũng chỉ ghi một review cho mỗi cú bấm

**Vấn đề.** `by-criterion/page.tsx` cũng gọi `reviewCriterionResult`, nhưng chỉ chặn bằng state:
nút Xác nhận / "Ghi lại" trong hộp thoại đánh dấu sai có `disabled={... || saving !== null}`. State
chỉ đổi **sau** lần render kế tiếp, nên hai cú bấm rơi vào cùng một nhịp (chuột nhanh, hoặc bấm
bàn phím hai lần) đều thấy "chưa lưu" và cùng gửi POST. Review là bảng append-only, nên đó là
cùng một quyết định bị ghi thành hai dòng — đúng lỗi đã sửa ở trang hồ sơ (`reviewSavingRef`),
nhưng màn này chưa có.

**Sửa.** Thêm `reviewInFlight` (ref, đổi ngay trong lần gọi đầu) làm khoá một-lần-ghi; `review()`
trả `'saved' | 'failed' | 'busy'` thay vì boolean, để chỗ gọi (nút Xác nhận và `submitReject`)
phân biệt được "bị bỏ qua vì đang lưu" với "lỗi thật" — nếu vẫn trả `false`, cú bấm thứ hai sẽ
hiện lỗi vô cớ. Hộp thoại chỉ đóng và chỉ báo lỗi khi có kết quả thật. Không đổi UI, không đổi
endpoint.

**Test mới `tests/by-criterion-double-confirm.e2e.cjs`.** Bấm hai lần **trong cùng một tác vụ JS**
(`button.click(); button.click();`) — cả hai xảy ra trước lần render đầu, nên nút khi đó vẫn
enabled: test đo đúng chốt chặn ở ref chứ không phải thuộc tính `disabled`. Mock giữ mỗi POST
700ms. Kiểm: đúng **1** POST cho `app-0:r-c2`, chip "Đã xác nhận", tiến độ `1/12`; rồi hộp thoại
đánh dấu sai của `app-1:r-c2` cũng bấm đôi → tổng cộng **2** review (`CONFIRMED`, `REJECTED`),
không có dòng trùng, hộp thoại đóng sau khi lưu.

**Đối chứng.** Bỏ dòng `if (reviewInFlight.current) return 'busy'` rồi build lại: test **fail** với
`cú bấm thứ hai trong lúc đang lưu không gửi thêm POST — 2 !== 1`. Khôi phục, build lại: pass.

**Kiểm.** `tsc --noEmit`, `eslint` hai file, `npm run build`. E2E trên bản build production:
test mới pass, `criterion-queue` pass (không hồi quy luồng xác nhận/đánh dấu sai/đổi tiêu chí).

**Chưa kiểm.** Chưa chạy với backend thật; 700ms là độ trễ do mock dựng nên, còn chốt chặn khoá
theo thời gian request chứ không theo đồng hồ. Chưa thử trên thiết bị cảm ứng thật.

## 2026-11-23 — Đo vòng duyệt với panel Profile đang mở sẵn, chặn mọi `GET /profile`

**Vì sao cần thêm kịch bản.** `tests/review-loop-metrics.cjs` trước đây đo vòng xác nhận khi panel
Profile **đóng**. Đó không phải cấu hình làm lỗi "panel bị gắn lại sau mỗi lần render" lộ ra: panel
đóng thì dù bị mount lại cũng chưa gọi `/profile` (chỉ nạp ở lần mở đầu), nên script vẫn xanh trong
khi bug quay lại. Cấu hình đúng để thử là panel **đang mở** rồi xác nhận hết tiêu chí.

**Kịch bản 5 (mới).** Mở panel bằng chính accordion `Profile ứng viên`, chờ response `/profile`
đầu tiên và chờ spinner biến mất (panel đã nạp xong, không phải chỉ vừa gửi request), rồi kiểm:
- mở panel = đúng **1** `GET …/profile` (không hơn: panel là một lần tải cho cả trang);
- xác nhận hết tiêu chí = **0** `GET …/profile` và **0** `GET …/status-events`; đây là chốt chặn
  sẵn có của `runLoop`, nay nhận thêm nhãn "panel Profile đang mở" để thông báo lỗi nói rõ cấu
  hình nào vừa hỏng;
- `aria-expanded` của panel **vẫn `true`** sau khi duyệt xong — panel bị mount lại thì tự đóng,
  nên đây là dấu hiệu trực tiếp của việc gắn lại, không chỉ là số request.

**Kết quả (bản build production, 1440×900).** `profileRequestsOnOpen: 1`,
`profileRequestsDuringConfirm: 0`, `panelStillExpanded: true`, 2 tiêu chí → 2 phím `1`, 2 POST
review (`requestsPerConfirm: [1, 1]`), `getRequests: 0` trong vòng xác nhận.

**Đối chứng.** Gắn tạm `key={`profile-${applicantId}-${Math.random()}`}` cho panel (buộc React
mount lại sau mỗi lần render), build lại và chạy: test **fail** với `panel vẫn mở sau khi xác nhận
hết tiêu chí — 'false' !== 'true'`. Khôi phục key cũ, build lại: pass. Vậy kịch bản bắt đúng cấu
hình đó, không phải một assert trang trí.

**Kiểm.** `eslint` file script; chạy trọn script 5 kịch bản trên bản build production (tất cả
pass), `npm run build` pass sau khi khôi phục nguồn.

**Chưa kiểm.** Chưa chạy với backend thật; số request đo trên mock. Chưa đo thời gian khi panel
mở (kịch bản này chỉ đếm request và trạng thái panel).

## 2026-11-23 — Danh sách → hồ sơ: 6 request, 0 lần gọi lại ranking và danh sách

**Vấn đề cần số.** Trang hồ sơ dựng bộ đếm "hồ sơ k/n" và prev/next từ hàng đợi. Trước đây mỗi
lần mở hồ sơ từ danh sách là một lần gọi lại `GET /v1/assessments/ranking/latest/{position}`
và cả danh sách `GET /v1/applications` — hai request lớn, chỉ để biết thứ tự những hồ sơ mà
trang trước vừa hiển thị. Nay danh sách để lại thứ tự đó trong `sessionStorage`
(`hra-applicant-navigation:{position}`) và trang hồ sơ dùng luôn, chỉ deep link lạnh mới dựng lại.

**Script đo `tests/list-to-profile-requests.cjs`.** Mở danh sách
`/positions/p1/applicants?queue=NEEDS_VERIFICATION&sort=REVIEW_PRIORITY`, chờ bảng dựng xong,
rồi **mới** bật cửa sổ đếm và bấm dòng đầu tiên — nhờ vậy chỉ đếm request do việc mở hồ sơ sinh
ra. Đếm `GET` vào `/v1/`, tách riêng hai path cần theo dõi. Chạy 3 lần mỗi nhánh, in một dòng
`LIST_TO_PROFILE {json}`.

**Đối chứng.** Xoá `sessionStorage` rồi bấm link trong cùng tab **không** phải đối chứng:
`onClick` của link ghi lại ngữ cảnh ngay trước khi điều hướng, nên tab vẫn có đủ thứ tự (đã thử,
đo được 0 request ranking — tức là phép đo không chứng minh gì). Đối chứng đúng là mở **cùng URL
hồ sơ đó ở tab mới**: `sessionStorage` rỗng như một link gửi cho đồng nghiệp, trang buộc phải
dựng lại hàng đợi từ ranking + danh sách. Trong nhánh này script **bắt buộc** thấy đúng 1 request
mỗi path, nếu không thì tự fail.

| Nhánh | 3 lần | Trung vị tổng `GET /v1` | ranking | danh sách | Bỏ request của khung |
| --- | --- | --- | --- | --- | --- |
| Từ danh sách (có `sessionStorage`) | 6, 6, 6 | **6** | **0** | **0** | **4** |
| Đối chứng: tab mới (rỗng `sessionStorage`) | 9, 9, 9 | 9 | 1 | 1 | 6 |

Chênh lệch 2 request đúng bằng ranking + danh sách. Con số 9 của đối chứng có thêm một request
`/v1/dashboard/work-queue` vì tab mới dựng lại cả khung ứng dụng (huy hiệu việc cần làm); đây
không phải request của hồ sơ, nên bảng tách riêng cột "bỏ request của khung" (`/v1/auth/me`,
`/v1/dashboard/work-queue`) — 4 so với 6, vẫn đúng chênh 2. Các request còn lại của một lần mở
hồ sơ: chi tiết hồ sơ, bộ tiêu chí đã duyệt, ghi chú riêng, và một lần tải trước dữ liệu hồ sơ
kế (app-0 khi hồ sơ đang mở là app-5).

**Kiểm.** `eslint` hai file test; script pass 3/3 lần ở cả hai nhánh với số y hệt nhau. Chạy trên
bản build production (`next start`), Chromium headless 1440×900.

**Chưa kiểm.** Chưa chạy với backend thật: số request là số *lần gọi*, không phải độ trễ; mock
trả lời tức thì nên không đo được thời gian tiết kiệm. Chưa đo trên mạng chậm hay thiết bị thật.

## 2026-11-23 — ranking-context-mock hết chập chờn: chờ đúng hồ sơ kế, không chờ thẻ h1 có sẵn

**Triệu chứng.** Chạy 3 lần thì 1–2 lần fail với `Unexpected GET /v1/applications/app-2`. Trước
đây ghi nhận là "flaky sẵn từ trước" và bỏ qua — nay tìm ra nguyên nhân, không phải nhiễu mạng.

**Nguyên nhân thật.** Mục 10 bấm "Hồ sơ tiếp theo" để sang app-2, nhưng mock chỉ có dữ liệu cho
app-0. Hai lỗi cộng lại:
1. Bước đó chờ `getByRole('heading', { level: 1 })` — một thẻ **đã có sẵn từ trang trước**, nên
   điều hướng client-side vừa đổi URL là test chạy tiếp trong khi hồ sơ app-2 còn đang tải;
2. request `GET /v1/applications/app-2` (và request tải trước hồ sơ kế tiếp theo) rơi vào nhánh
   "Unexpected", được đẩy vào mảng lỗi **sau** khi test đã kiểm tra mảng đó ở cuối — mục 11 đã
   điều hướng sang danh sách và có thể huỷ request trước khi nó tới route handler. Vì vậy cùng
   một lỗi lúc hiện lúc không.

**Sửa.** (a) Dựng dữ liệu cho mọi hồ sơ `app-N` trong hàng đợi (chi tiết, lịch sử trạng thái,
profile) từ chính danh sách xếp hạng, để trang hồ sơ mở bình thường thay vì rơi vào nhánh lỗi;
(b) chờ đúng **tên ứng viên của app-2** ("Ứng viên 3") thay vì thẻ h1 chung, và assert thêm URL
là `/applicants/app-2`. Không nới assertion nào: mục 10 vẫn kiểm đủ bộ đếm, prev/next, queue
trong URL; chỉ thay điểm chờ sai bằng điểm chờ đúng.

**Kiểm.** `ranking-context-mock` chạy **3/3 pass** sau khi sửa (trước khi sửa: 3/3 fail trên máy
này — lỗi chỉ chập chờn khi máy nhanh hơn). `eslint` pass.

**Chưa kiểm.** Chưa chạy lặp nhiều chục lần để khẳng định "không bao giờ flaky"; 3/3 là mức đã
đo. Chưa chạy với backend thật.

## 2026-11-22 — Thanh dính trên hồ sơ gọn lại ở màn hẹp: 400px → 152px

**Vấn đề.** Ở 390px mọi thứ trên thanh dính nằm trong một hàng flex `wrap`: ngữ cảnh hàng
đợi (ba dòng), bộ đếm, tên tiêu chí, Xác nhận, Đánh dấu sai, Hoàn tất, Hồ sơ trước, Hồ sơ tiếp
theo. Mỗi nút cao ~44px (theme đặt `padding: 10px 20px`), nhãn dài như "Đã xử lý xong hồ sơ
này" chiếm gần trọn một hàng → mỗi thứ một hàng, thanh cao **400px, 47,4% chiều cao màn hình**
(844px).

**Thay đổi.** Dưới 600px thanh là ba hàng có chủ đích thay vì để flex tự xuống dòng:
1. ngữ cảnh hàng đợi (một dòng, cắt ellipsis) + bộ đếm tiêu chí chờ;
2. tên tiêu chí (co lại được) + **Xác nhận và Đánh dấu sai cùng một hàng**;
3. Hoàn tất + Hồ sơ trước + Hồ sơ tiếp theo.

Nhãn chỉ đổi ở màn hẹp, từ 600px trở lên vẫn là chữ đầy đủ: `Đúng`/`Sai` (Xác nhận/Đánh dấu
sai), `Hoàn tất`, `Trước`/`Tiếp`. Icon của ba nút điều hướng ẩn dưới 600px — nhờ vậy ba nút
vẫn nằm chung một hàng mà nhãn không phải đổi. Hai khoá mới `Đúng`/`Sai` đã thêm vào
`en.json` ("Correct"/"Wrong"); các nhãn còn lại dùng khoá có sẵn.

**Một lỗi tự gây ra, đã sửa.** Ban đầu hàng ngoài giữ `flexWrap: 'wrap'` trong khi dưới 600px
nó là `flex-direction: column` — wrap theo hướng cột biến ba hàng thành ba *cột* cạnh nhau:
thanh rộng 565px trong khổ 390px (đo được, nút Xác nhận rơi ra ngoài màn hình). Sửa bằng
`flexWrap: { xs: 'nowrap', sm: 'wrap' }`.

**Đo** — `tests/sticky-bar-height.e2e.cjs` đo chiều cao thanh, số hàng (gom theo tâm dọc, vì
chip 24px và nút 45px cùng hàng lệch `top`), và hai nút quyết định có cùng hàng không; in một
dòng `STICKY {json}`.

| Khổ | Trước | Sau |
| --- | --- | --- |
| 390×844 | 400px — 47,4% màn hình | **152px — 18,0%** |
| 1440×900 | 128px — 14,2% | 120px — 13,3% |

Xác nhận và Đánh dấu sai cùng hàng ở 390px: **không → có**. Không tràn ngang ở cả hai khổ.
Đặt `HRA_E2E_STICKY_MAX_XS=170` để chốt trần chiều cao ở màn hẹp.

**Kiểm.** `tsc --noEmit`, `eslint`, `npm run test:i18n` (3/3), `npm run test:unit` (131/131),
`npm run build`. E2E trên bản production: `sticky-bar-height`, `sticky-review-actions`,
`review-auto-advance`, `review-double-confirm`, `criterion-queue`, `mandatory-fail-finish`,
`prefetch-next-profile`, `finish-application` đều pass. Ảnh: `artifacts/sticky-bar-390.png` và
`artifacts/sticky-bar-1440.png` (đã xem: ba hàng, không cắt chữ, không tràn).

**Chưa kiểm.** Chưa đo trên điện thoại thật (chỉ Chromium ở 390×844). Chiều cao mỗi hàng
không thể giảm thêm nếu không đổi `padding: 10px 20px` của theme cho nút — nay thanh đã đúng
ba hàng, muốn thấp nữa phải bỏ bớt phần tử chứ không phải xếp lại.

## 2026-11-22 — Tải trước dữ liệu hồ sơ kế tiếp: mở hồ sơ kế 704 ms → 100 ms

**Vấn đề.** `PrefetchProfile` chỉ gọi `router.prefetch(href)` — đúng việc mà chính
`next/link` của nút "Hồ sơ tiếp theo" đã làm khi link nằm trong khung nhìn. Vì vậy nó không tạo
ra khác biệt đo được. Thứ thật sự làm HR chờ khi bấm `n` không phải route mà là
`GET /v1/applications/{id}`: trang hồ sơ hiện spinner cho tới khi request đó xong.

**Thay đổi.** Thêm `src/lib/profilePrefetch.ts`: tải trước chính request dữ liệu hồ sơ kế, giữ
trong bộ nhớ của tab (một mục cho mỗi hồ sơ, hết hạn sau 60 giây, dùng một lần, lỗi thì bỏ qua
— tải trước thất bại không được làm hỏng gì). `PrefetchProfile` giờ nhận `applicantId` và gọi
việc tải trước trong `runWhenIdle`, y như trước; `loadData(initial)` lấy bản đã tải trước để
**vẽ ngay** rồi vẫn gọi lại API — màn hình không bao giờ tin dữ liệu cũ vô điều kiện.

**Đo.** `tests/prefetch-next-profile.e2e.cjs`: mock giữ request dữ liệu hồ sơ kế **600 ms**, đo
từ lúc bấm `n` tới lúc hồ sơ kế vẽ xong (tên ứng viên + thẻ tiêu chí), 3 lần lấy trung vị.

| Bản | 3 lần đo (ms) | Trung vị |
| --- | --- | --- |
| Có tải trước dữ liệu | 94, 100, 104 | **100 ms** |
| Đối chứng: bỏ dùng bản tải trước | 704, 706, 704 | **704 ms** |

Bản đối chứng là cùng một mã nguồn với `takePrefetchedApplication` trả `null` (một dòng, đã
gỡ sau khi đo), nên chênh lệch ~600 ms đúng bằng độ trễ của request — không phải nhiễu. Test
còn kiểm rằng sau khi vẽ từ bản tải trước vẫn có **request thứ hai** đọc lại hồ sơ từ API.

**Kiểm.** `tsc --noEmit`, `eslint` hai file, `npm run build`. E2E trên bản build production:
`prefetch-next-profile`, `review-double-confirm`, `review-auto-advance`, `profile-lazy-panels`,
`criterion-queue`, `mandatory-fail-finish`, `sticky-review-actions` đều pass; `npm run test:unit`
pass.

**Chưa kiểm.** Chưa chạy với backend thật: 600 ms là độ trễ do test dựng nên. Trên mạng thật,
mức tiết kiệm đúng bằng thời gian `GET /applications/{id}` của hồ sơ đó; nếu backend trả lời
trong 30 ms thì lợi ích cũng chỉ 30 ms. Chưa đo trên điện thoại thật hay mạng chậm.

## 2026-11-22 — Bấm `1` hai lần trên một tiêu chí: một review, con trỏ nhảy một lần

**Vấn đề.** Đường bàn phím không biết `reviewSaving`. Nút "Xác nhận" đã bị disable khi
`reviewSaving !== null`, nhưng phím `1` chỉ hỏi "tiêu chí này còn chờ HR không" — mà tiêu chí
chỉ hết chờ sau khi backend trả lời. Hai cú bấm sát nhau trong lúc request đầu còn bay cùng thấy
"chưa xác minh" và cùng gửi `POST …/review`. Review là bảng append-only, nên lịch sử của tiêu chí
có hai dòng `CONFIRMED` của cùng một người ở cùng một thời điểm — một quyết định được ghi hai lần.

**Vì sao chỉ dựa vào state là không đủ.** `setReviewSaving(resultId)` chỉ có hiệu lực sau khi
React vẽ lại. Cú bấm thứ hai có thể tới trước lần vẽ đó và vẫn đọc giá trị cũ. Vì vậy chốt chặn
nằm ở một `ref` đổi ngay trong lần gọi đầu (`reviewSavingRef`), và `handleReview` bỏ qua mọi
lần gọi khi đã có một lần ghi đang chạy. Con trỏ chỉ nhảy ở nhánh sau `await`, nên bỏ qua lần
bấm trùng cũng có nghĩa con trỏ chỉ nhảy một lần.

**Phím xác nhận.** `reviewShortcut` nhận thêm điều kiện `activeAwaitingReview && !reviewInFlight`:
đang lưu thì `1` không phải lệnh và cũng không bị `preventDefault`. Không mất thao tác nào của
HR: con trỏ chỉ sang tiêu chí kế sau khi request xong, nên không có cú bấm hợp lệ nào bị nuốt.

**Test mới `tests/review-double-confirm.e2e.cjs`.** Mock giữ mỗi POST review 700ms để hai lần
bấm chắc chắn rơi vào lúc đang lưu (nếu không, test chỉ đo tốc độ mạng). Test bấm `1` hai lần
liền, rồi kiểm: đúng **một** POST cho `r-c2`, tiến độ `1/2` (không phải 2), con trỏ sang `c3`;
sau đó bấm hai lần vào nút xác nhận cho tiêu chí thứ hai và kiểm tổng cộng đúng hai review
(`r-c2`, `r-c3`), không có dòng trùng.

**Đối chứng.** Tạm bỏ chốt chặn (`if (false) return;` + `canConfirm` không xét `reviewInFlight`)
rồi chạy lại test: **fail với `2 !== 1`** — đúng lỗi được báo. Khôi phục chốt chặn thì pass.

**Kiểm.** `tsc --noEmit`, `eslint` trên file trang, `npm run test:unit` (131/131), `npm run build`.
E2E trên bản build production: `review-double-confirm`, `review-auto-advance`, `mandatory-fail-finish`,
`sticky-review-actions` đều pass.

**Chưa kiểm.** Chưa chạy với backend thật (mock API trả lời trong trình duyệt). Con số 700ms là
của test, không phải độ trễ thật của endpoint; chốt chặn không phụ thuộc con số đó vì nó khoá
theo thời gian request chứ không theo đồng hồ.

## 2026-11-21 — Xác nhận tiêu chí: 0 request tải lại profile, và script đo tự chặn nếu tái diễn

**Truy vết.** Gắn tạm một dấu vết vào `load()` của `CandidateProfilePanel` để ghi lại
stack của mọi lần gọi, rồi chạy lại vòng duyệt: chỉ có **một** lần gọi, stack trỏ đúng vào
`onChange` của `AccordionSummary` (cú bấm mở panel), không có lần nào phát sinh từ việc xác
nhận tiêu chí. Đo trên hồ sơ 6 tiêu chí, panel **đang mở**, bấm xác nhận cả 6: `0,0,0,0,0,0`
request `/profile` — tổng cộng 1 cho cả lượt xem (lúc mở panel).

**Vì sao trước đây là 4.** Hai panel anh em (`CandidateProfilePanel`, `HRNotesPanel`) dùng chung
`key={applicantId}`. Khi hai phần tử cùng key nằm cạnh nhau, React gắn lại key chứ không giữ
định danh, nên mỗi lần trang render lại sau một lần xác nhận là subtree bị mount lại: 4 instance
panel cùng sống (mount mà không unmount theo nghĩa state bị bỏ), mỗi instance tự gọi `/profile`
khi mount. Đã sửa bằng key riêng (`profile-…`/`notes-…`) và panel chỉ tải ở lần mở accordion
đầu tiên. Con số "4" trong nhật ký trước là **4 lần lúc mở hồ sơ trên bản `bf16e19`**, cộng
thêm 2 lần sau mỗi lần xác nhận (13 lần cho một lượt xem).

**Chốt chặn.** `tests/review-loop-metrics.cjs` giờ in thêm `requestsPerConfirm` (số request sau
mỗi lần bấm xác nhận) và `getRequestCounts` (đếm theo path thay vì chỉ liệt kê), và **throw**
nếu trong vòng xác nhận có bất kỳ `GET …/profile` hay `GET …/status-events` nào. Chạy lại:
`requestsPerConfirm: [1, 1]` (đúng một POST review mỗi lần), `profileOrHistoryRequests: 0`,
`getRequests: 0`.

**Chưa kiểm.** Chưa chạy với backend thật. Con số trên đo trên Chromium headless với mock API;
nếu panel bị ép mount lại bằng một thay đổi khác trong tương lai, chốt chặn trong script sẽ báo
ngay chứ không im lặng như trước.

## 2026-11-21 — E2E cho nhánh hồ sơ trượt tiêu chí bắt buộc khi hoàn tất

**Vì sao cần.** Quy tắc "có tiêu chí MUST_HAVE kết luận NO_MATCH → chọn sẵn Loại vòng sàng
lọc" mới chỉ có unit test cho `suggestFinishStatus()`. Phần giao diện — hộp thoại có thật sự
chọn sẵn trạng thái đó, nút hoàn tất có bị chặn khi thiếu lý do, và có PATCH nào lọt ra trước
đó không — chưa có test nào chạy qua.

**Fixture mới.** `app-must-fail`: hồ sơ `IN_REVIEW`, tiêu chí c1 là MUST_HAVE nhưng kết luận
`NO_MATCH` (không có bằng chứng Python cho dịch vụ production) và vẫn chờ HR xác minh; c2 là
tiêu chí ưu tiên, không cần xác minh. Thêm route PATCH `/v1/applications/app-must-fail/status`
để ghi lại thân request. Các route cũ không đổi: `app-must-fail` không nằm trong danh sách
xếp hạng nên bộ đếm và prev/next của những test khác giữ nguyên.

**Test mới `tests/mandatory-fail-finish.e2e.cjs`.**
1. Mở hộp thoại hoàn tất → ô trạng thái hiện sẵn **Loại vòng sàng lọc**, dòng đề xuất nói rõ
   "Có tiêu chí bắt buộc chưa đạt… lý do vẫn cần bạn nhập", cảnh báo còn 1 tiêu chí chờ.
2. Nút hoàn tất **bị chặn**; nhập toàn khoảng trắng vẫn chặn.
3. Trước đó **không có PATCH trạng thái** và không có POST review nào; bấm cưỡng bức vào nút
   đang chặn cũng không gửi gì.
4. Nhập lý do → nút mở → gửi đúng một PATCH `REJECTED_SCREENING` kèm lý do, và một POST
   `CONFIRMED` cho tiêu chí bắt buộc; sau đó rời hồ sơ.

**Kiểm.** Test mới pass. Chạy lại không hồi quy: `finish-application`, `review-auto-advance`,
`sticky-review-actions`, `criterion-queue`, `capabilities`, `verify-only`, `duplicate-compare`,
`ranking-compact-mock`, `profile-lazy-panels`; unit **131/131**.

**Chưa kiểm.** Chưa chạy với backend thật (transition matrix và gate quyền là của mock, dựng
theo `APPLICATION_TRANSITIONS` trong `src/lib/applicationStatus.ts`). `ranking-context-mock`
vẫn flaky sẵn từ trước, lần này không chạy lại.

## 2026-11-21 — Thanh dính: hiện tên tiêu chí đang chọn, không phụ thuộc tooltip

**Vấn đề.** Trên thanh dính của hồ sơ, hai nút "Xác nhận"/"Đánh dấu sai" chỉ nói đang quyết
định cho tiêu chí nào qua tooltip. Trên điện thoại không có hover, nên HR thấy hai nút mà
không biết chúng áp cho tiêu chí nào — phải cuộn xuống thẻ bằng chứng để đoán.

**Sửa.** Thêm một chip nhỏ ngay cạnh hai nút, hiện `Đang chọn: <tên tiêu chí>`, cập nhật theo
tiêu chí đang chọn (kể cả khi tự nhảy sang tiêu chí kế sau khi xác nhận). Tên dài bị cắt bằng
ellipsis trên một dòng: tối đa 200px ở màn hẹp, 360px từ `sm` trở lên. Tooltip giữ nguyên cho
chuột. Dùng lại khoá i18n có sẵn `Đang chọn: {0}`, không thêm chuỗi mới.

**Kiểm.** `sticky-review-actions.e2e.cjs` (chạy ở 390px và 1440px) thêm assert: chip hiện tên
tiêu chí, nằm trong bề ngang màn hình, cao ≤ 30px (một dòng), `text-overflow: ellipsis`, và
sau khi xác nhận thì tên đổi sang tiêu chí kế. Không tràn ngang ở cả hai bề rộng. Ảnh chụp
390px/1440px xem bằng mắt: chip "Đang chọn: Thiết kế cơ sở..." nằm cùng dòng với nút Xác nhận.

**Chưa kiểm.** Chưa thử trên máy thật/trình duyệt di động thật (chỉ Chromium headless 390px).
Thanh dính ở 390px vẫn xếp mỗi nút một dòng (tình trạng có từ trước, chip không làm tăng số
dòng vì nó nằm chung dòng với "Xác nhận"), nên thanh vẫn cao — chưa gộp bớt nút.

## 2026-11-21 — Panel Profile ứng viên: không còn tự gọi lại `/profile` khi state hồ sơ đổi

**Đo lại đúng chỗ nghi ngờ.** Mở hồ sơ 6 tiêu chí, mở panel Profile, xác nhận 3 tiêu chí,
đổi tiêu chí đang chọn, mở panel ghi chú, đóng/mở lại panel — đếm `GET /v1/applications/{id}/profile`:

| Thời điểm | Trước (`bf16e19`) | Hiện tại |
|---|---|---|
| Vừa mở hồ sơ | 4 | **0** |
| Mở panel lần đầu | 4 | **1** |
| Sau 3 lần xác nhận tiêu chí | 10 | **1** |
| Sau khi đổi tiêu chí đang chọn | 12 | **1** |
| Sau khi mở panel ghi chú | 13 | **1** |
| Đóng rồi mở lại panel | 13 | **1** |

**Nguyên nhân (đã sửa ở lần trước, nay đo lại và khoá bằng test).** Hai panel anh em
(`CandidateProfilePanel` và `HRNotesPanel`) dùng chung `key={applicantId}` nên React gắn lại
key sai: mỗi lần trang render lại (mỗi lần xác nhận, đổi tiêu chí, mở hộp thoại) subtree bị
mount lại, panel nạp lại từ đầu và cộng dồn — 4 request ngay khi mở, rồi +2 mỗi lần xác nhận.
Đã đổi key thành `profile-${applicantId}` / `notes-${applicantId}`, và panel chỉ tải ở lần mở
accordion đầu tiên (`loadedOnce`), không tải khi mount. Vì vậy phần "tải lại còn sót" không
còn tái hiện: state đổi bao nhiêu lần cũng chỉ một request.

**Khoá lại.** `tests/profile-lazy-panels.e2e.cjs` thêm bước: mở panel, xác nhận 3 tiêu chí,
đổi tiêu chí, mở panel ghi chú → số request `/profile` phải giữ nguyên 1. Không còn đường
nào âm thầm quay lại hành vi cũ.

**Số toàn vòng (script baseline, 3 lần):** 20–22 request cả vòng, 8–9 request lúc mở,
`GET …/profile` **0** lần (baseline đầu tiên: 16 lần), mở tới dùng được 449–463 ms.

**Chưa kiểm.** Chưa chạy với backend thật. `ranking-context-mock` vẫn flaky đúng như trước
(2/3 lần pass, lỗi `Unexpected GET /v1/applications/app-2` ở bước chuyển sang danh sách sau
khi bấm "Hồ sơ tiếp theo"); lỗi này có từ trước lần sửa này.

## 2026-11-21 — Link "Mở hồ sơ" từ màn duyệt theo tiêu chí không kèm hàng đợi lạ

**Vấn đề.** Trên màn duyệt một tiêu chí, mỗi dòng có nút "Mở hồ sơ", nhưng href bị
gắn cứng `?queue=NEEDS_VERIFICATION&sort=REVIEW_PRIORITY`. Mở ra thì hồ sơ hiện bộ đếm
"hồ sơ k/n trong hàng đợi đang xem" của một hàng đợi HR không hề mở, và prev/next nhảy
theo hàng đợi đó — sang những hồ sơ không liên quan tới tiêu chí đang duyệt.

**Sửa.** `profileHref` giờ là đường dẫn hồ sơ thuần cộng đúng tiêu chí:
`/positions/{id}/applicants/{appId}#criterion-{criterionId}`. Bỏ import
`applicantProfileHref`/`ApplicantQueue`/`ApplicantSort` không còn dùng. Anchor vẫn trỏ
vào `id="criterion-…"` của `EvidenceCard` nên sang đó là đứng ngay tiêu chí đang duyệt;
không còn hàng đợi, hồ sơ hiện "Đang xem chi tiết hồ sơ" thay vì số thứ tự của hàng đợi sai.

**Kiểm.** `tsc` sạch, `eslint` sạch, `next build` OK. `tests/criterion-queue.e2e.cjs` nay
assert đúng `href` là `/positions/p1/applicants/app-1#criterion-c2` và không chứa
`queue=`/`sort=`; pass. `profile-lazy-panels` pass lại (không hồi quy ở trang hồ sơ).

## 2026-11-21 — Mở hồ sơ: cắt/hoãn request không cần cho màn hình đầu

**Đo lại trước khi sửa.** Mở hồ sơ (deep link `?queue=…&sort=…`) gọi 12 request: hồ sơ,
`/profile`, `/private-notes`, `/status-events`, rubric, ranking + toàn bộ danh sách ứng viên
(để dựng prev/next và bộ đếm "hồ sơ k/n"), `auth/me` (layout và trang), badge `work-queue`,
và prefetch RSC hồ sơ kế. Trong đó `/profile` và `/status-events` là hai khối accordion **đang
đóng**, chưa ai đọc.

**Đã làm.**

- **Profile ứng viên**: chỉ tải ở lần mở accordion đầu tiên, sau đó giữ nguyên; đóng rồi mở
  lại không tải lại. Panel không còn tự tải khi mount.
- **Lịch sử trạng thái**: tải khi mở accordion (có spinner trong lúc chờ), không tải trong
  `loadData` nữa.
- **Ghi chú nội bộ**, **auth/me của trang** (chỉ để hiện người phụ trách + nút nhận hồ sơ),
  **badge work-queue trên header**, và **prefetch hồ sơ kế** đều chạy khi trình duyệt rảnh
  (`runWhenIdle` trong `src/lib/idle.ts`, có hàm huỷ khi rời trang).
- **Prev/next và bộ đếm hàng đợi**: danh sách ứng viên đã để lại thứ tự id trong
  sessionStorage, nên đi từ danh sách sang hồ sơ không cần gọi lại ranking + danh sách nữa
  (0 request thay vì 2). Deep link lạnh vẫn dựng lại như cũ — nếu không, bộ đếm "hồ sơ 1/3"
  xuất hiện muộn và test prev/next cũ đỏ.

**Đo lại** (script baseline, 3 lần, trung vị; thêm mốc `profileFirstPaintMs` = lúc hồ sơ dùng
được, không chờ mạng lắng):

| Số đo | Trước | Sau | Đổi |
|---|---|---|---|
| Request lúc mở hồ sơ | 12 | **9** | −3 |
| — `GET …/profile` lúc mở | 1 | **0** | chỉ tải khi mở accordion |
| — `GET …/status-events` lúc mở | 1 | **0** | chỉ tải khi mở accordion |
| Tổng request cả vòng | 27 | **21** | −6 |
| Mở tới lúc dùng được | 522 ms | **444 ms** | −15% |
| Mở tới khi mọi request xong | 1135 ms | **1067 ms** | −6% |
| Số phím cả vòng | 7 | 7 | không đổi |
| 6 lần xác nhận | 512 ms | 465 ms | −9% |
| Sang hồ sơ kế | 148 ms | 137 ms | −7% |

**Đọc số cho đúng.** Con số "1,7 s" của lần đo đầu là mốc *mạng lắng* (networkidle), không
phải lúc HR dùng được: đo riêng thì hồ sơ dùng được sau ~500 ms cả trước và sau khi sửa, vì
các request kia chạy song song chứ không chặn. Vì vậy giá trị thật của lần này là **ít request
hơn** (27 → 21, mở trang 12 → 9) và **không tải dữ liệu cho khối đang đóng** — không phải
màn hình nhanh hơn 1,7 s. Mốc networkidle gần như không đổi (1135 → 1067 ms) đúng vì việc
hoãn vẫn hoàn tất trong cửa sổ đó.

**Kiểm.** `tsc` sạch, `eslint` sạch, `next build` OK, unit **131/131**, i18n **3/3**. E2E mới
`tests/profile-lazy-panels.e2e.cjs`: mở hồ sơ không gọi `/profile` hay `/status-events`; mở
profile tải đúng 1 lần, đóng/mở lại không tải lại; mở lịch sử tải đúng 1 lần. Các e2e cũ chạy
lại đều pass: `review-auto-advance`, `sticky-review-actions`, `finish-application`,
`verify-only`, `capabilities`, `duplicate-compare`, `criterion-queue`, `ranking-context-mock`,
`ranking-compact-mock`, `duplicate-warning`.

**Chưa kiểm.** Chưa thử backend thật. Số request của đường "đi từ danh sách" (bỏ được 2 request
ranking + danh sách) chưa đo riêng bằng script — script chỉ đo deep link lạnh. Còn 2 request
`auth/me` mỗi lần điều hướng (layout + trang) — gộp được nhưng cần chia sẻ state người dùng qua
context, chưa làm.

## 2026-11-21 — Sửa: mỗi lần xác nhận kéo theo tải lại `/profile` (16 → 1)

**Triệu chứng.** Baseline ghi 16 lần `GET /v1/applications/app-0/profile` cho một hồ sơ 6 tiêu
chí, thêm 1–2 lần sau mỗi lần xác nhận.

**Nguyên nhân.** Không phải hiệu ứng của panel tải lại. Đo trực tiếp trên trang (log tạm
`PANEL%MOUNT`, đếm `.MuiAccordion-root`):
`PAGE%MOUNT 1` rồi mỗi lần trang render lại, `CandidateProfilePanel` **mount thêm một lần
nữa** — sau khi mở trang có 4 khung "Profile ứng viên" nằm cạnh nhau trong DOM, bấm `j` thành
5. Mỗi bản là một instance thật, tự gọi `/profile` khi mount, bản cũ không bị gỡ.

Lý do là **hai children anh em trùng `key`**:

```jsx
{caps.viewCv && <CandidateProfilePanel key={applicantId} … />}
{caps.manageHrNotes && <HRNotesPanel key={applicantId} … />}
```

Hai panel cùng key `app-0` trong cùng một children array. React gặp key trùng thì không
reconcile được hai fiber đó với nhau và mount thêm bản mới thay vì cập nhật bản cũ; bản cũ
vẫn nằm trong DOM. Panel hồ sơ ứng viên là bản duy nhất tự tải dữ liệu khi mount nên mọi
request thừa đều rơi vào nó.

**Sửa.** Đổi key theo loại panel, vẫn giữ `applicantId` để panel được dựng lại khi đổi hồ sơ:
`key={`profile-${applicantId}`}` và `key={`notes-${applicantId}`}` (kèm chú thích trong code).
Không đổi dữ liệu, không thêm endpoint, không sửa cách ghi review.

**Đo lại bằng đúng script baseline** (3 lần, trung vị):

| Số đo | Trước | Sau | Đổi |
|---|---|---|---|
| Khung "Profile ứng viên" trong DOM | 4–5 | **1** | hết trùng lặp |
| `GET …/profile` mỗi hồ sơ | 16 | **1** | −15 |
| Tổng request trong vòng | 43 | **27** | −16 |
| — GET | 37 | **21** | −16 |
| — POST review | 6 | 6 | không đổi |
| Request để mở hồ sơ | 15 | **12** | −3 |
| Request sau mỗi lần xác nhận | ~4,7 | **~2,5** | −2,2 |
| Số phím cả vòng | 7 | 7 | không đổi |
| 6 lần xác nhận | 926 ms | **505 ms** | −45% |
| Mỗi lần xác nhận | 154 ms | **84 ms** | −45% |
| Sang hồ sơ kế | 257 ms | **141 ms** | −45% |
| Mở hồ sơ tới dùng được | 1704 ms | **1160 ms** | −32% |
| Thời gian ở trong hồ sơ | 2157 ms | **1490 ms** | −31% |

Request còn lại: `GET …/profile` 1, `status-events` 1, `private-notes` 1, `applications/app-0`
1, `criteria` 2, `ranking` 2, `auth/me` 4 (mỗi lần điều hướng một lần — layout), 6 POST review,
và 4 request của hồ sơ kế khi bấm `n`. Không còn request nào lặp theo số tiêu chí.

**Kiểm.** `tsc --noEmit` sạch, `eslint` sạch trên hai file; `next build` OK. E2E chạy lại đều
pass: `review-auto-advance`, `sticky-review-actions`, `finish-application`, `verify-only`,
`capabilities`, `duplicate-compare`, `criterion-queue`, và script đo baseline (assert đúng 6
POST, không có request lạ).

**Chưa kiểm.** Chưa thử trên backend thật; số thời gian phụ thuộc máy nên so theo trung vị
3 lần. Việc bấm `n` vẫn kéo 4 request của hồ sơ kế (`applications`, `status-events`,
`private-notes`, `profile`) — đó là lần tải đầu của hồ sơ mới, không phải tải lại.

## 2026-11-21 — Baseline: vòng duyệt một hồ sơ 6 tiêu chí

**Đo trước khi sửa gì.** Ba lần chạy `frontend/tests/measure-review-loop.e2e.cjs` trên mock
e2e sẵn có (`installMockApi`), hồ sơ app-0 được nối thêm c5/c6 ngay trong response của mock
để có đúng 6 tiêu chí đều đang chờ — không sửa fixture dùng chung, không thêm endpoint.
Cùng một kịch bản mỗi lần: mở hồ sơ trong hàng đợi `NEEDS_VERIFICATION` → bấm `1` cho tới
khi hết tiêu chí chờ → bấm `n` sang hồ sơ kế → đọc event `recordUxEvent` trong
`localStorage['hra-ux-events']`. Đếm request bằng `page.on('request')` chỉ trên trang đo.

| Số đo | Lần 1 | Lần 2 | Lần 3 | Trung vị |
|---|---|---|---|---|
| Số phím cho cả vòng | 7 | 7 | 7 | **7** |
| — phím xác nhận (`1`) | 6 | 6 | 6 | 6 |
| — phím sang hồ sơ kế (`n`) | 1 | 1 | 1 | 1 |
| — phím thừa | 0 | 0 | 0 | 0 |
| Tổng request trong vòng | 44 | 43 | 42 | **43** |
| — GET | 38 | 37 | 36 | 37 |
| — POST (ghi review) | 6 | 6 | 6 | 6 |
| Request để mở hồ sơ | 15 | 15 | 13 | 15 |
| Request phát sinh sau mỗi lần xác nhận | 4,8 | 4,7 | 4,8 | ~4,7 |
| 6 lần xác nhận (ms) | 1132 | 926 | 744 | **926** |
| Mỗi lần xác nhận (ms) | 189 | 154 | 124 | **154** |
| Từ hồ sơ này sang hồ sơ kế (ms), đồng hồ script | 294 | 247 | 257 | **257** |
| Khoảng lặng `PROFILE_CLOSED` → `PROFILE_OPENED` (ms) | 7 | 3 | 4 | 4 |
| Mở hồ sơ tới lúc dùng được (ms) | 1809 | 1506 | 1704 | 1704 |
| Thời gian ở trong hồ sơ (`duration_ms`) | 2526 | 2157 | 2064 | 2157 |

**Đọc số.**

- Vòng 6 tiêu chí tốn **7 phím**: mỗi tiêu chí một phím, không có phím thừa — vì xác nhận
  tự nhảy sang tiêu chí chờ kế tiếp, và `n` sang hồ sơ sau. Đây là mức sàn cho kịch bản
  "mỗi tiêu chí một quyết định riêng"; muốn ít hơn nữa thì phải gộp quyết định, không phải
  bớt phím điều hướng.
- **43 request cho một hồ sơ 6 tiêu chí** là chỗ còn nhiều: chỉ 6 request là ghi thật
  (một POST mỗi tiêu chí). Trong 37 GET, `GET /v1/applications/app-0/profile` bị gọi **16
  lần** — 1–2 lần lúc mở và thêm 1–2 lần sau *mỗi* lần xác nhận, tức khoảng 2,3 request
  thừa cho mỗi tiêu chí. Hồ sơ (`/v1/applications/app-0`), ghi chú riêng và lịch sử trạng
  thái thì **không** bị gọi lại sau khi xác nhận — phần bỏ tải lại toàn hồ sơ vẫn giữ.
- Thời gian **từ hồ sơ này sang hồ sơ kế là ~257 ms** (đồng hồ script, tới khi hồ sơ mới
  dựng xong). Khoảng lặng giữa hai event `recordUxEvent` chỉ 4 ms vì `PROFILE_OPENED` bắn
  ngay khi component mount, trước khi dữ liệu về — nên số dùng để so là 257 ms, còn 4 ms
  chỉ nói rằng điều hướng nội bộ không có quãng trắng.
- Mở một hồ sơ tốn ~1,7 s và HR ở trong hồ sơ ~2,2 s: với hồ sơ 6 tiêu chí, phần lớn thời
  gian là chờ mở, không phải ra quyết định.

**Cách đo lại.** `HRA_E2E_BASE_URL=… node tests/measure-review-loop.e2e.cjs` in ra một dòng
`BASELINE {json}` (thêm `HRA_MEASURE_DEBUG=1` để in request phát sinh sau từng lần xác nhận).
Số phụ thuộc máy chạy nên so theo trung vị của 3 lần, không so một lần.

## 2026-11-21 — Duyệt một tiêu chí trên nhiều hồ sơ

**Vấn đề.** Khi một tiêu chí bị nghi trên cả loạt hồ sơ (ví dụ "thiết kế cơ sở dữ
liệu quan hệ"), việc của HR là đọc *cùng một chỗ* trên vài chục CV rồi quyết
từng hồ sơ. Trang hồ sơ làm đúng một hồ sơ một lúc: mở hồ sơ, cuộn tới tiêu chí,
bấm, quay lại danh sách — lặp lại đến hết danh sách, và mỗi vòng đều phải tìm
lại đúng tiêu chí đó.

**Đã làm.**

- **Màn mới** `/positions/[id]/applicants/by-criterion`, mở từ nút `Duyệt theo
  tiêu chí` ngay cạnh `Mở hồ sơ kế tiếp` ở danh sách ứng viên.
- **Danh sách dựng từ ranking, không thêm endpoint**: một request ranking đã kèm
  kết quả từng tiêu chí của mọi hồ sơ, nên màn hiện ngay tên, hạng, kết luận và
  điểm của tiêu chí đang chọn. Chọn tiêu chí bằng ô chọn ở đầu màn; mặc định
  nhảy vào tiêu chí đầu tiên còn hồ sơ chờ, không phải tiêu chí đầu danh sách.
- **Mỗi dòng một hồ sơ, một trích dẫn** của tiêu chí đó (nguyên văn + số trang),
  kèm `Xác nhận` / `Đánh dấu sai` tại chỗ. Ghi vẫn qua
  `POST /assessments/results/{id}/review` sẵn có; đánh dấu sai bắt buộc nêu lý do.
- **Chỉ tiêu chí đang chờ mới cho thao tác**: dòng không bị gắn cờ ghi "Không
  cần xác minh", dòng đã kiểm ghi "Đã xác nhận"/"Đã đánh dấu sai" và khoá nút,
  thiếu quyền ghi review thì ghi rõ. Nút ở trạng thái khoá thay vì bấm rồi báo lỗi.
- **Mở hồ sơ đầy đủ** từ đúng dòng, kèm `#criterion-…` để sang đó là đứng ngay
  tiêu chí đang duyệt.
- **Tiến độ theo tiêu chí**: "Đã xác minh 2/12 hồ sơ theo tiêu chí này", đếm trên
  hồ sơ bị gắn cờ chứ không phải mọi dòng.
- **Tải theo trang**: mỗi trang 8 hồ sơ, chỉ tải chi tiết (trích dẫn, `result_id`,
  lần kiểm trước) của những dòng đang hiện; tiêu chí có hàng trăm hồ sơ không
  sinh hàng trăm request ngay khi mở màn.

**Kiểm thử đã chạy.** `tsc --noEmit` sạch; `eslint` sạch; unit **128/128** (4 test
mới cho `criterionQueue`: lọc theo xét tuyển + có kết quả, giữ thứ tự hạng và cờ
xác minh, sáu trạng thái dòng, đếm tiến độ chỉ trên hồ sơ bị gắn cờ); i18n **3/3**
(19 khoá mới); `next build` OK. e2e mới `tests/criterion-queue.e2e.cjs` pass: nút
trong danh sách mở đúng màn, mặc định chọn tiêu chí đang chờ, "0/12" và trang đầu
"8/12", trích dẫn + trang 3 của app-0, xác nhận tại chỗ → "Đã xác nhận", khoá nút
của dòng đó, "1/12", **hồ sơ khác vẫn chờ**, POST đúng `app-0:r-c2`/CONFIRMED;
chuyển sang tiêu chí không gắn cờ → "Không cần xác minh", "0/0", không ghi gì;
quay lại thì quyết định cũ còn; đánh dấu sai thiếu lý do bị khoá, có lý do thì
ghi REJECTED kèm lý do, "2/12"; link mở hồ sơ đúng `app-1` + `#criterion-c2`;
chưa bấm "Tải thêm" thì không gọi quá 8 chi tiết, bấm thì đủ 12. Fixture: hồ sơ
trong ranking giờ có `result_id` riêng từng hồ sơ (`app-0:r-c2`) để xác minh một
dòng không biến các dòng khác thành đã kiểm. Các e2e cũ chạy lại đều pass:
`finish-application`, `duplicate-warning`, `duplicate-compare`,
`sticky-review-actions`, `verify-only`, `review-auto-advance`, `capabilities`,
`ranking-compact-mock`, `ranking-context-mock`.

**Chưa kiểm.** Chưa thử trên backend thật. Ở 390px màn mới chưa được đo bằng mắt
(dòng dùng flex-wrap nên sẽ xuống hàng). `ranking-context-mock` một lần báo
`Unexpected GET /v1/applications/app-2` ngay sau khi điều hướng khỏi trang hồ sơ —
request của trang đang bị rời đi, chạy lại hai lần đều pass; test đã có từ trước và
không liên quan màn mới. `applicants-large-list-mock` vẫn fail vì mock riêng thiếu
route `/duplicate-signals` (có từ trước).

## 2026-11-21 — So sánh cạnh nhau hai hồ sơ bị gắn cờ trùng

**Vấn đề.** Cảnh báo trùng chỉ nêu tên hồ sơ đối ứng và một link sang hồ sơ đó.
Muốn quyết định, HR mở A, đọc định danh và bốn tiêu chí, quay lại danh sách, mở B
rồi so trong đầu — trong khi hai CV cần được nhìn ở hai trang khác nhau cùng lúc.
Không có chỗ nào trong hệ thống đặt hai hồ sơ cạnh nhau.

**Đã làm.**

- **Màn so sánh mới** `/positions/[id]/applicants/compare?left=…&right=…`. Cặp
  đang xem nằm trong URL, nên mở lại, tải lại hay gửi cho đồng nghiệp vẫn đúng
  hai hồ sơ; vào thiếu tham số thì màn nói rõ thay vì đoán.
- **Định danh hai bên**: tên, ID, email, điện thoại, tệp gốc, trạng thái, điểm
  tổng hợp, độ phủ bằng chứng, và link mở hồ sơ đầy đủ — đây là phần trả lời
  "có phải cùng một người không".
- **CV mỗi bên một khung riêng**: tải khi được yêu cầu, con trỏ trang độc lập,
  bấm trích dẫn ở tiêu chí nào thì chỉ khung của bên đó nhảy tới trang đó. Hai
  bên giữ được hai trang khác nhau — đúng thứ không làm được khi mở A rồi mở B.
- **Kết quả tiêu chí theo dòng**, hai bên trong cùng một dòng, kèm chip kết luận,
  điểm, trích dẫn và nút mở trang CV. Dòng hai bên kết luận khác nhau được đánh
  dấu "Khác kết luận", và đầu màn ghi tổng: "Khác kết luận ở 3/4 tiêu chí".
- **Lý do bị gắn cờ**: loại tín hiệu và độ tin cậy lấy từ `/duplicate-signals`,
  đối chiếu đúng cặp (bảng tín hiệu có thể ghi ngược thứ tự hai bên).
- **Lối vào**: trên dòng bị gắn cờ ở danh sách ứng viên, cạnh tên hồ sơ đối ứng
  có nút `So sánh`.

**Phạm vi giữ nguyên.** Màn so sánh không có hành động ghi nào — không đổi trạng
thái, không ghi review, không tự "dismiss" tín hiệu trùng (backend chưa có
endpoint đó). Mọi quyết định vẫn thực hiện ở hồ sơ, nơi đã có sẵn luồng và quyền.

**Kiểm thử đã chạy.** `tsc --noEmit` sạch; `eslint` sạch trên 3 file; unit
**127/127** (thêm 3 test cho `duplicateCompare`: dựng URL, tìm tín hiệu không phụ
thuộc thứ tự, đếm tiêu chí khác kết luận); i18n **3/3**; `next build` OK; e2e mới
`tests/duplicate-compare.e2e.cjs` pass với `DUPLICATE_SIGNALS` trong fixture (nút
So sánh trên dòng mở đúng cặp, hai định danh khác email, tín hiệu "Cùng email ·
92%", "Khác kết luận ở 3/4", c4 không bị đánh dấu, chưa tải CV nào khi mở màn, bấm
trích dẫn bên trái → khung trái trang 3 và chỉ 1 request CV, bấm bên phải → khung
phải trang 5 còn trái vẫn trang 3, nút "Trang sau" của khung trái không kéo khung
phải). Fixture có thêm `COMPARE_APPLICATIONS` để hai bên thật sự khác nhau.
Các e2e danh sách đã chạy lại và pass: `duplicate-warning`, `ranking-compact-mock`,
`ranking-context-mock`.

**Chưa kiểm.** Chưa thử trên backend thật; đề xuất/dữ liệu đều từ mock.
`applicants-large-list-mock.e2e.cjs` đang fail vì mock riêng của nó thiếu route
`/duplicate-signals` — lỗi có từ trước lượt này (trang danh sách đã tự tải tín hiệu
trùng từ trước), không liên quan màn so sánh. Màn so sánh chưa được đo ở 390px;
bố cục dựa trên Grid `xs=12` nên hai bên xếp chồng, chưa kiểm bằng mắt.

## 2026-11-21 — Hồ sơ: hộp thoại hoàn tất chọn sẵn đề xuất, thanh dính mang việc chính

**Vấn đề.** Hai chỗ cuối cùng còn bắt HR làm thêm một bước mà máy đã biết câu trả lời.

1. **Hộp thoại hoàn tất luôn mở ở "Giữ nguyên trạng thái".** Hồ sơ đã có điểm tổng
   hợp, kết quả từng tiêu chí và bước chuyển hợp lệ, nhưng HR vẫn phải mở ô chọn,
   tự suy ra nên chuyển sang đâu, rồi bấm thêm một ô "Tôi đã đối chiếu…" trước khi
   nút hoàn tất bấm được — ba thao tác cho một quyết định đã nằm sẵn trong dữ liệu.
2. **Việc chính của màn hồ sơ nằm ngoài tầm tay.** Trạng thái "còn mấy tiêu chí
   chờ" chỉ có trong khối tiến độ phía trên, còn hai nút Xác nhận/Đánh dấu sai chỉ
   nằm trong từng thẻ bằng chứng. HR đọc CV ở cột phải (trên điện thoại là cuộn
   xuống dưới), muốn quyết định phải cuộn ngược lên đúng thẻ đang xem.

**Đã làm.**

- **Chọn sẵn trạng thái đề xuất.** `suggestFinishStatus` (hàm thuần, có unit test)
  chọn theo thứ tự: có tiêu chí bắt buộc chưa đạt → loại ở vòng sàng lọc; hồ sơ
  còn "Mới" → "Đang xem"; "Đang xem" và điểm ≥ 60 → Shortlist; đã shortlist →
  phỏng vấn; còn lại giữ nguyên. Hộp thoại mở với giá trị đó, hiện một dòng nói vì
  sao, và HR vẫn đổi được. Đề xuất loại **không** bỏ qua bước nhập lý do.
- **Gộp cam kết vào nút chính.** Bỏ ô đánh dấu; thay bằng một dòng ngay trên nút
  ("Nút bên dưới là xác nhận của bạn: đã đối chiếu 2 tiêu chí trên với CV…") và
  nhãn nút "Xác nhận đã kiểm 2 tiêu chí và hoàn tất". Vẫn là một hành động rõ ràng
  của HR — bấm nút chính là cam kết, không tự động coi việc mở hộp thoại là đã kiểm.
  Điều kiện chặn duy nhất còn lại: loại hồ sơ mà chưa nêu lý do.
- **Thanh dính mang việc chính.** Thêm chip `Còn 2/2 tiêu chí chờ` (→ `Đủ 2/2 tiêu
  chí` khi xong) và hai nút `Xác nhận` / `Đánh dấu sai` cho tiêu chí đang chọn,
  đặt ngay trên thanh dính trước nút hoàn tất. Tooltip nêu tên tiêu chí đang chọn;
  hết việc thì cả hai nút tự tắt. Nút dùng chung `handleReview` với bàn phím và với
  thẻ bằng chứng, nên không có đường ghi thứ hai.

**Số đo.** Với hồ sơ đang xem, thao tác phải làm để hoàn tất một hồ sơ có 2 tiêu
chí chờ:

| Bước | Trước | Sau |
| --- | --- | --- |
| Chọn trạng thái sau khi hoàn tất | mở ô chọn + chọn 1 dòng (2 cú bấm) | 0 (đã chọn sẵn, đổi được) |
| Cam kết đã đối chiếu | 1 cú bấm vào ô đánh dấu | 0 (nằm trong nút chính) |
| Bấm xác nhận tiêu chí trên điện thoại 390px | phải cuộn tới thẻ bằng chứng | 0 cuộn: hai nút nằm trong khung nhìn (e2e kiểm `boundingBox` trong 390×844) |

**Kiểm thử đã chạy.** `tsc --noEmit` sạch; `eslint` sạch trên 2 file sửa; unit
**124/124** (thêm 6 test cho `suggestFinishStatus`, đã thêm file vào `test:unit`);
i18n **3/3**; `next build` OK; e2e mới `tests/sticky-review-actions.e2e.cjs` pass ở
cả 390×844 và 1440×900 (chip đếm đúng, hai nút trong khung nhìn, bấm xác nhận ghi
nhận và chuyển tiêu chí, mở đúng hộp thoại lý do khi đánh dấu sai, hết việc thì
nút tắt); `finish-application`, `verify-only`, `capabilities` pass sau khi cập nhật
theo luồng mới (ba test này trước đó dựa vào ô đánh dấu).

**Chưa kiểm.** Chưa thử trên backend thật; đề xuất trạng thái dựa trên dữ liệu mock.
Ngưỡng 60 điểm là hằng số `SHORTLIST_MIN_SCORE` chọn theo màu điểm đang dùng trong
trang, chưa phải chính sách do backend trả về — nếu tuyển dụng đổi ngưỡng thì phải
sửa ở đây.

## 2026-11-21 — Hồ sơ: xác nhận xong tự sang tiêu chí kế, không tải lại cả hồ sơ

**Vấn đề.** Vòng xác minh một hồ sơ bắt HR bấm thừa ở hai chỗ, đo trên mock
(`tests/review-loop-metrics.cjs`, 2 tiêu chí bị gắn cờ c2/c3):

1. **Con trỏ đứng lại sau khi xác nhận.** Người đã chọn tiêu chí bằng `j` (đúng
   như dòng phím tắt hướng dẫn) thì sau khi bấm `1`, con trỏ vẫn ở tiêu chí vừa
   xong; lần bấm `1` kế tiếp không làm gì. Đo được **16 phím cho 2 tiêu chí, 7
   lần bấm vô ích**, và hồ sơ vẫn kẹt ở "Đã xác minh 1/2" sau 8 vòng bấm.
2. **Mỗi lần xác nhận tải lại cả hồ sơ.** `handleReview` gọi `loadData()`, kéo
   theo `GET /applications/{id}`, `GET /status-events`, `GET /profile` (nhiều
   lần) và `GET /private-notes`: **15 GET cho 2 tiêu chí**, trang nhấp nháy, và
   chính lần tải lại đó là thứ làm con trỏ nhảy về chỗ cũ.
3. **CV không đi theo tiêu chí.** CV đang mở ở trang 3 của c2; xác nhận xong con
   trỏ sang c3 (trang 4) nhưng khung CV vẫn ở trang 3.

**Đã làm.**

- **Cập nhật tại chỗ thay vì tải lại.** `applyReview` ghi bản ghi review mà
  backend vừa trả về vào đúng tiêu chí trong `application`, không gọi
  `loadData()`. Hiệu ứng tải ghi chú đổi phụ thuộc từ cả object `application`
  sang một boolean quyền, nên một lần xác nhận không còn kéo theo lần tải ghi
  chú nữa.
- **Tự nhảy tiêu chí kế.** `nextPendingCriterionId` (thuần, có unit test) chọn
  tiêu chí còn chờ kế tiếp: đi tiếp về phía trước, chỉ quay lại tiêu chí còn chờ
  phía trên khi phía trước đã hết — bỏ sót nó sẽ im lặng. Không còn gì chờ thì
  con trỏ giữ nguyên ở tiêu chí vừa xác nhận.
- **CV đi theo con trỏ.** `focusCriterion` dùng chung cho `j/k` và cho bước nhảy
  sau xác nhận: đặt tiêu chí đang chọn, cuộn tới thẻ, và chuyển khung CV sang
  đúng trang trích dẫn — nhưng chỉ khi CV đã được HR mở (giữ nguyên quy tắc
  không tải CV trước khi được yêu cầu).
- **Tải trước hồ sơ kế tiếp.** `PrefetchProfile` gọi `router.prefetch` cho href
  của hồ sơ kế tiếp ngay khi hồ sơ hiện tại mở xong, không phụ thuộc việc link
  có nằm trong khung nhìn hay không.

**Số đo trước/sau** (cùng script, cùng mock, 1440×900):

| Chỉ số | Trước | Sau |
| --- | --- | --- |
| Phím để xác nhận 2 tiêu chí, không chọn tay | 2 | 2 |
| Phím để xác nhận 2 tiêu chí, có chọn tay bằng `j` | 16 (7 vô ích) | 3 (0 vô ích) |
| GET `/applications/{id}` + `/status-events` mỗi lần xác nhận | 2 | 0 |
| Tổng GET `/v1` cho 2 tiêu chí (không chọn tay) | 15 | 4 |
| Trang CV sau khi xác nhận (CV đang mở trang 3) | 3 | 4 |
| Request route hồ sơ kế tiếp trước khi bấm `n` | 1 | 1 |
| Thời gian tới khi hồ sơ kế tiếp hiện tên | 159 ms | 152–200 ms (dao động) |

Việc tải trước hồ sơ kế tiếp **không đo được cải thiện**: `<Link>` của nút "Hồ
sơ tiếp theo" nằm trong khung nhìn nên Next đã prefetch route đó từ trước. Lệnh
`router.prefetch` giữ lại để việc tải trước không phụ thuộc bố cục, nhưng trung
thực mà nói nó chưa tạo ra khác biệt đo được ở màn này.

**Phạm vi giữ nguyên.** Không thêm endpoint, không đổi shape dữ liệu: review vẫn
là `POST /assessments/results/{id}/review`, quyền vẫn do backend quyết. Không có
bước nhảy trạng thái nào; xác minh vẫn không đổi `application_status`. Panel
`Profile ứng viên` và ghi chú vẫn là hai component riêng.

**Kiểm thử đã chạy.** `npx tsc --noEmit` sạch; `eslint` sạch trên 2 file sửa;
unit **118/118** (thêm 4 test cho `nextPendingCriterionId`); i18n **3/3**;
`next build` OK; e2e mới `tests/review-auto-advance.e2e.cjs` pass (tự nhảy tiêu
chí, không có GET tải lại, CV 3→4, prefetch hồ sơ kế tiếp); e2e
`tests/finish-application.e2e.cjs` pass (vòng hoàn tất không hồi quy).

**Chưa kiểm.** Panel `Profile ứng viên` vẫn gọi lại `/v1/applications/{id}/profile`
mỗi khi state hồ sơ đổi (4 request lúc mở trang, và sau mỗi lần xác nhận) — hành
vi có từ trước, không sửa trong lượt này, và là phần còn lại duy nhất của câu
"tải lại hồ sơ". Chưa thử trên backend thật; toàn bộ số đo lấy từ mock tĩnh.

## 2026-11-21 — Danh sách ứng viên: một thanh lọc, lối vào hồ sơ kế tiếp ở đầu trang

**Vấn đề.** Trước bảng dữ liệu của `/positions/[id]/applicants` có tám khối xếp
chồng: dòng đếm, hai nút chế độ xem, câu giải thích, hàng chip hàng đợi, hàng
chip người phụ trách, hàng ba ô chọn tiêu chí, hàng tìm kiếm + sắp xếp, và dòng
"hiển thị x/y". Ở 1440×900 dòng dữ liệu đầu tiên nằm ở **700px** và chỉ thấy **2**
dòng. Ba vấn đề cụ thể:

1. Hai nút `Xếp hạng` / `Cần rà soát` trùng đúng hai lựa chọn của ô `Sắp xếp`,
   và bấm chúng còn âm thầm đặt lại hàng đợi về `Tất cả`.
2. Hàng chip người phụ trách chiếm một dòng riêng dù chỉ là một câu hỏi phụ.
3. Muốn mở hồ sơ kế tiếp, HR phải cuộn xuống bảng rồi tự tìm dòng — trong khi
   việc chính của màn này là duyệt liên tiếp.

**Đã làm.**

- **Một thanh lọc thay sáu khối.** Tìm kiếm, người phụ trách, sắp xếp ở hàng đầu;
  tiêu chí, bằng chứng, thời gian chờ ở hàng thứ hai; câu giải thích cách sắp
  xếp là dòng chú thích cuối thanh. Người phụ trách thành ô chọn (vẫn giữ số đếm
  trong từng lựa chọn) thay cho hàng chip. Nút `Xoá bộ lọc và tìm kiếm` chuyển
  vào thanh, và giờ cũng xoá luôn bộ lọc người phụ trách — trước đây bấm "xoá bộ
  lọc" mà bộ lọc đó vẫn còn.
- **Bớt nút trùng.** Bỏ hai nút chế độ xem; `Xếp hạng`/`Ưu tiên rà soát` chỉ còn
  một nơi là ô `Sắp xếp danh sách`. Đổi chế độ không còn đặt lại hàng đợi.
- **Lối vào "hồ sơ kế tiếp".** Nút `Mở hồ sơ kế tiếp` nằm ngay cạnh hành động
  chính ở header, trỏ vào hồ sơ đầu tiên trong danh sách đang xem mà còn việc
  (chưa xếp hạng hoặc bằng chứng cần xác minh); tooltip nêu tên ứng viên. Link
  mang theo ngữ cảnh duyệt (hàng đợi, từ khoá) như mọi link hồ sơ khác.
- **Chip hàng đợi gọn hơn.** Chip cỡ nhỏ ở mọi màn hình; trên điện thoại chúng
  chảy thành **một dải cuộn ngang** thay vì bảy dòng (390px không tràn ngang).

**Đo.** Cùng dữ liệu mock, 1440×900: dòng dữ liệu đầu tiên **700px → 610px**, số
dòng thấy trong màn đầu **2 → 3**. Thanh lọc cao 138px cho hai hàng điều khiển.

**Giữ nguyên.** Mọi hành vi lọc: chip hàng đợi kèm số đếm toàn vị trí, lọc theo
bằng chứng và thời gian chờ, tìm kiếm theo tên, sắp xếp 5 kiểu, `Cách đọc danh
sách` (mặc định đóng, mở bằng bàn phím), dòng đếm `Hiển thị x/y`, thanh hành
động nổi, biên bản lô và cột `Xem` của bảng.

**Kiểm.** `tsc --noEmit`, `eslint` (2 file sửa), unit **114/114**, i18n **3/3**,
`next build`. E2E: `ranking-compact-mock` (sửa selector: chọn chế độ qua ô Sắp
xếp thay hai nút đã bỏ; ngưỡng dòng đầu siết 720px → 660px; thêm assert thanh
lọc gọn và nút hồ sơ kế tiếp), `ranking-context-mock` (thêm mock
`/v1/dashboard/work-queue` cho badge header), `applicant-criteria-filter`,
`bulk-actions` — tất cả pass. Ảnh kiểm (không commit):
`artifacts/applicants-filter-bar.png`, `artifacts/applicants-filter-bar-390.png`.

**Chưa kiểm.** Chưa chạy trên backend thật (mọi e2e ở trên dùng mock);
`synthetic-ui` vẫn cần backend disposable + fixture token thật nên không chạy
được ở đây. Chưa đo lại trên màn 360px cho trang này (bulk-actions có chạy 360px
và pass, nhưng đó là thanh hành động, không phải thanh lọc).

## 2026-11-21 — Bố cục lại trang chi tiết vị trí: một việc chính, không lặp CTA

**Vấn đề.** Trang `/positions/[id]` là nơi HR ở lâu nhất nhưng bố cục buộc họ
đọc lại cùng một thông tin nhiều lần và cuộn mới bấm được việc chính:

1. Header có 6 nút cùng cỡ (Ứng viên, Đổi Hiring Manager, Dùng rubric, Chỉnh sửa
   vị trí, Đề xuất tiêu chí AI, Tải lên CV) — không nút nào nổi bật, xuống dòng
   lung tung ở màn hình 1280px.
2. Trước khi tới nội dung phải đi qua 3 khối xếp chồng: 6 thẻ số liệu, stepper,
   thẻ "hành động tiếp theo" — cùng nhắc lại một việc.
3. Tab "Danh sách ứng viên" lặp lại 4 thẻ số liệu đã có ở trên, cộng 2 nút dẫn
   tới cùng một trang xếp hạng, trong khi việc thật của tab là nhận CV.
4. Tab tiêu chí mở bằng nguyên văn JD (đã có tab JD riêng), rồi danh sách tiêu
   chí, lịch sử duyệt, và **nút duyệt nằm cuối cùng** — phải cuộn hết trang.
5. Đổi tab xong tải lại trang là quay về tab đầu; không gửi link thẳng cho đồng
   nghiệp được.
6. Nút "Tải lên CV" bị khoá mà không nói vì sao.

**Đã làm.**

- **Header hai tầng.** Hàng chính chỉ còn `Ứng viên (N)` và `Nhận CV` (nút thứ
  hai có tooltip giải thích khi bị khoá: cần bộ tiêu chí đã duyệt và vị trí đang
  mở). Hàng phụ cỡ nhỏ: `Đề xuất tiêu chí AI`, `Chỉnh sửa vị trí`, `Đổi Hiring
  Manager`. `Dùng rubric đã xuất bản` chuyển vào thanh công cụ của tab tiêu chí —
  đúng nơi HR chọn nguồn tiêu chí.
- **Ba khối thành một thẻ tổng quan.** `WorkflowStepper` thành dải chip 5 bước
  (bước hiện tại tô đậm, bước bị chặn đỏ, tooltip trạng thái); `PositionSummary`
  thành dải 6 số ngang vẫn bấm được để mở đúng hàng đợi; `NextActionCard` thêm
  biến thể `bare` để nằm cùng thẻ. Bớt ~2 khung và ~300px cuộn trước nội dung.
- **Tab ứng viên.** Bỏ 4 thẻ số liệu trùng và nút trùng: còn khung nhận CV (việc
  chính) + một dòng số liệu + một nút `Mở trang xếp hạng`.
- **Duyệt tiêu chí lên đầu tab.** Thẻ duyệt (trạng thái, vai trò của bạn, nút
  Từ chối / HR duyệt & gửi HM / duyệt trực tiếp / HM duyệt) nằm ngay dưới các
  cảnh báo, trên danh sách tiêu chí. Bỏ khối JD đầy đủ ở đầu tab, thay bằng nút
  `Xem JD · vN` trong thanh trọng số.
- **Tab gắn URL.** `?tab=criteria|applications|shortlist|jd` cập nhật bằng
  `replaceState` (Back vẫn về trang trước), áp dụng cho cả nút `Nhận CV` và
  "hành động tiếp theo". Nhãn tab kèm số đếm: `Tiêu chí (7)`, `Ứng viên (12)`,
  `Shortlist (4)`, `Mô tả công việc (JD) · v3`.
- **Chi tiết nhỏ.** Chip nhóm vị trí + hạn ứng tuyển ngay dưới tiêu đề (trước đây
  hạn chỉ thấy trong hộp thoại chỉnh sửa). `ApplyRubric`/`HiringManagerChange`
  nhận prop `size` để dùng được ở hàng phụ.

**Kiểm thử đã chạy (pass).**

| Lệnh | Kết quả |
| --- | --- |
| `npx tsc --noEmit` | 0 lỗi |
| `npx eslint` (6 file đã sửa) | 0 lỗi |
| `npm run test:i18n` | 3/3 pass (đã bổ sung 8 khoá tiếng Anh) |
| `npm run test:unit` | 114/114 pass |
| `npm run build` | build thành công, `/positions/[id]` 24.6 kB |

**Kiểm bằng trình duyệt (mock API).** Thêm `frontend/tests/mock-api-server.cjs`
dựng từ `tests/fixtures/hr-screens.cjs`, chạy ở cổng 8000 để Next.js proxy `/v1`
trả dữ liệu fixture; chạy `next start` và chụp màn hình ở 1280px và 900px. Năm
chỗ lệch lộ ra và đã sửa:

1. Tab cuối bị cắt thành "Mô tả công…" kèm nút cuộn — bỏ `· vN` khỏi nhãn và
   thu padding/font của tab; nay `scrollWidth` = `width` nên không tràn.
2. Ở cột hẹp, tên tiêu chí bị bóp còn vài chữ mỗi dòng và nút Xóa bị cắt — cho
   hàng tiêu đề xuống dòng, chip trọng số xuống dưới tên, Sửa/Xóa giữ một hàng.
3. Nút của "hành động tiếp theo" lơ lửng giữa thẻ (khối co theo nội dung) — tách
   thẻ tổng quan thành ba hàng có divider, nút nằm sát mép phải.
4. Khối tổng quan vẫn chiếm chỗ ở tab Ứng viên, đẩy khung nhận CV xuống dưới màn
   hình — chỉ hiện ở tab Tiêu chí; khung nhận CV nay nằm trong màn hình đầu.
5. Nút "Đề xuất tiêu chí AI" (và "Nhận CV") bị khoá im lặng — thêm tooltip nêu
   lý do, đọc được cả từ cây accessibility.

Đã xác nhận trên trình duyệt: header hai tầng đúng thứ bậc, dải chip bước một
hàng, dải số liệu đọc được cùng lúc, thẻ duyệt nằm ngay dưới tab bar (trước danh
sách tiêu chí), đổi tab cập nhật `?tab=`, F5 ở `?tab=jd` vẫn ở tab JD.

**E2E chạm trang vị trí.** Chạy bốn test được nêu, trên `next start` (127.0.0.1:3000)
với chromium headless shell cài trong máy. Hai test phải bổ sung mock, vì code đã
thêm hai lời gọi mà mock của test chưa có:

- `/v1/dashboard/work-queue` — badge "việc cần làm" trên header gọi ở mọi trang
  đã đăng nhập, kể cả trang vị trí; thiếu route thì test báo "Unexpected request"
  ở bước kiểm cuối dù mọi assertion đều đã qua.
- `POST /v1/criteria/generate/{id}` — luồng tạo vị trí sinh bộ tiêu chí nháp ngay
  sau khi tạo; thiếu route thì trang tạo đứng lại ở `/positions/new` và
  `account-ui` timeout khi chờ `?tab=criteria`.

| Test | Kết quả |
| --- | --- |
| `position-open-partial-failure.e2e.cjs` | pass (sau khi thêm mock work-queue) |
| `workflow-create-mock.e2e.cjs` | pass (sau khi thêm mock work-queue) |
| `account-ui.e2e.cjs` | pass (thêm mock work-queue + generate sau tạo vị trí) |
| `synthetic-ui.e2e.cjs` | **không chạy được ở đây** — cần backend disposable ở chế độ
  `testing` + fixture có token thật và dữ liệu seed; môi trường này chỉ có mock tĩnh |

Nhãn tab tiếng Anh `Job description (JD)` mà `synthetic-ui` bấm vẫn khớp sau khi bỏ
"· vN" (kiểm riêng trên mock ở locale `en`, mở được luôn hộp thoại tạo phiên bản
JD), nên việc đổi nhãn không làm hỏng test đó.

**Ghi chú môi trường.** Chromium headless shell trong sandbox này thiếu
`libnspr4/libnss3/libX*/fontconfig` và không có font nào (mọi chữ render cao 0px,
`getByText` báo hidden). Đã tải `.deb` của các thư viện + `fonts-dejavu-core`,
giải nén vào một thư mục riêng rồi chạy test với `LD_LIBRARY_PATH` và
`FONTCONFIG_FILE` trỏ vào đó. Không sửa gì trong repo cho việc này.

**Chưa kiểm.** Chưa thử ở ≤768px ngoài lần chạy `account-ui` (mobile 390px của
trang tài khoản) và chưa chạy `synthetic-ui` (lý do ở trên).
## 2026-11-21 (2) — Health báo ClamAV, và hồ sơ vào khi máy quét chết có dấu vết

**Hai việc, cùng một gốc: máy quét virus hỏng mà không ai biết.**

### 1. `/health/ready` báo trạng thái ClamAV

Trước: endpoint chỉ kiểm DB. `clamd` chết thì đường nhận CV trả 503 trong khi
health vẫn nói `ready` — không tín hiệu nào cho giám sát (HANG-01/HANG-03).

Nay trả thêm `clamav: connected | unavailable | disabled`. Ba giá trị, cố ý
không gộp: `disabled` (chưa cấu hình socket, chủ ý) khác `unavailable` (đã cấu
hình nhưng hỏng) — gộp lại thì không phân biệt được "chưa bật" với "đang lỗi".

**Không** trả 503 khi máy quét chết. Chỉ đường nộp CV phụ thuộc nó; xem vị trí,
chấm hồ sơ đã nhận, duyệt rubric vẫn chạy. 503 sẽ khiến load balancer rút backend
và biến "thiếu máy quét" thành "sập toàn hệ thống". Có cờ
`READINESS_REQUIRE_CLAMAV` (mặc định tắt) cho ai muốn siết.

Probe chỉ mở socket rồi đóng, không gửi dữ liệu — health chạy liên tục, đẩy tệp
qua clamd trong đó là tự tạo tải và có thể bị tính là một lượt quét.

### 2. Nhận hồ sơ khi máy quét chết — có cờ, có dấu, có audit

Trước: `careers_intake.py` chặn cứng ngay đầu request khi thiếu socket. Ở vòng
thử nghiệm, một dịch vụ phụ hỏng làm tắc **toàn bộ** form ứng tuyển.

Nay giữ nguyên hành vi mặc định (fail-closed 503), nhưng khi bật
`PUBLIC_CAREERS_UNSCANNED_FILES_ENABLED` thì vẫn nhận, với ba ràng buộc:

- Tệp **bẩn** luôn chặn 400 — nhánh `INFECTED` đứng **trước** nhánh đọc cờ, và
  có test khoá thứ tự đó.
- Bản ghi mang `application_documents.scan_state = 'UNSCANNED'` (migration
  `00038`, đã áp).
- Audit riêng `CAREERS_UNSCANNED_FILE_ACCEPTED`, không nhồi vào JSON của lần
  nhận hồ sơ — câu hỏi "hồ sơ nào vào lúc máy quét chết" phải tra bằng
  `action_type`.

Giao diện hồ sơ hiện chip vàng "Tệp chưa quét virus" kèm tooltip.

**Vì sao khác `jd_import.py`:** ở đó cờ chỉ cần một câu cảnh báo vì tệp gốc
không được lưu. Ở đây tệp được lưu và xử lý tiếp, nên cái giá của việc nhận bừa
cao hơn — vì vậy phải có dấu trên bản ghi, không chỉ một câu cảnh báo.

**Ghi chú vận hành.** Đường Gmail thử nghiệm gọi cùng hàm ghi và không truyền
cờ, nên mặc định `unscanned=False` → `'SCANNED'`. Đúng cho đường đó: nó đã chặn
`ScanVerdict.UNAVAILABLE` thành `REVIEW/ANTIVIRUS_UNAVAILABLE` từ trước khi ghi.

**Kiểm thử.** Backend 581 passed / 174 skipped (thêm 22: 8 cho health, 14 cho
đường nhận tệp). Unit frontend 127/127. `tsc`, `lint`, `build` sạch.

## 2026-11-21 — Nhóm vị trí có API quản trị, và `/careers` chỉ còn một nguồn nhóm

**Vấn đề 1 — mở một ngành tuyển dụng mới phải chạy SQL.** Bảng `job_families`
chỉ có dữ liệu mồi từ migration `00023`. Muốn thêm nhóm, người có quyền vào
database phải tự `INSERT`. Không có màn hình, không có audit.

**Đã làm.** `backend/app/api/job_families.py`:
`GET /job-families` (kèm `position_count`/`template_count`; `include_inactive`
chỉ ADMIN), `POST` (chuẩn hoá mã `IT Digital` → `IT_DIGITAL`, trùng mã → 409),
`PATCH` (chỉ `name` + `is_active`; tắt nhóm còn vị trí → 409 kèm số lượng).
Không có DELETE: nhóm đã gắn với vị trí/rubric thì xoá là mất chỗ trỏ tới.
`code` bất biến sau khi tạo vì rubric mẫu và báo cáo tham chiếu tới nó.
Màn hình `/admin/job-families` theo khuôn phòng ban.

**Vấn đề 2 — hai nguồn "nhóm" song song, và nguồn công khai là nguồn cũ.**
`/careers` lọc và gom danh mục theo cột text `positions.job_family`, trong khi
vị trí/rubric dùng bảng `job_families`. Hệ quả đo được trên dữ liệu thật
(`myrymlqdbyqmpynesiwk`): vị trí gán nhóm qua bảng có cột text `NULL` → lọc
theo bảng ra `IT & Digital`, lọc theo cột text ra `null`. Nhóm mới tạo trong
màn hình quản trị sẽ **không** xuất hiện trong danh mục ở `/careers`.

**Đã làm.** `/careers/jobs` và `/careers/filters` join `job_families` qua
`job_family_id` và đọc `f.name`; tham số `job_family` của API so với `f.name`.
Dùng `LEFT JOIN` để vị trí chưa gán nhóm **vẫn hiện tin** — hiện tại toàn bộ
tin thật đều chưa gán nhóm, `JOIN` sẽ làm trang trống hoàn toàn. Đổi tên nhóm
trong API quản trị giờ cập nhật luôn bản sao text trong cùng transaction.

**Phạm vi giữ nguyên.** Không xoá cột `positions.job_family`: cột vẫn được ghi
lúc tạo/sửa vị trí như bản sao lịch sử, nhưng không còn ai đọc để lọc/gom nhóm.
Không có migration mới — thay đổi thuần đọc.

**Kiểm thử.** Backend 559 passed / 174 skipped (thêm 41 test: 27 tĩnh + 16 gọi
thật endpoint với DB giả cho job_families, 7 khoá nguồn nhóm của `/careers`).
Unit frontend 127/127. `tsc`, `lint`, `build` sạch. **Chưa kiểm:** 38 test e2e
Playwright không chạy được trong sandbox (thiếu Chromium và Next server), nên
luồng `/careers` trên trình duyệt thật chưa được xác nhận lại.

## 2026-11-20 — Sáu cải tiến vòng duyệt hồ sơ: hàng đợi, phím tắt, lý do loại, ghi chú, người phụ trách

**Vấn đề.** Sáu chỗ HR phải làm lại việc máy đã biết, đo trên chính luồng duyệt
hồ sơ:

1. Dashboard báo "17 hồ sơ chờ xác minh" nhưng bấm vào chỉ mở **danh sách**, rồi
   HR tự tìm hàng đầu tiên — mỗi lượt mất thêm hai lần bấm và một lần đọc.
2. Xác minh 10–15 tiêu chí toàn bằng chuột; bàn tay đang ở bàn phím vẫn phải rời ra.
3. Khi loại hồ sơ, HR gõ lại cùng một lý do cho hàng chục hồ sơ cùng vị trí,
   trong khi hệ thống đã biết tiêu chí nào `NO_MATCH`/`UNCLEAR`.
4. Nhận xét về một tiêu chí bị dồn xuống ô ghi chú chung cuối trang, mất ngữ cảnh.
5. Hai HR cùng một vị trí không biết ai đang giữ hồ sơ nào, nên làm trùng hoặc
   cùng bỏ sót.
6. Không có tín hiệu nào cho biết "có gì mới" từ lần mở app trước.

**Đã làm (theo đúng thứ tự commit).**

- **Hàng đợi mở thẳng hồ sơ.** `backend/app/services/workspace.py` thêm
  `next_application_id` tính đúng định nghĩa của từng loại việc, dùng lại chính
  các hàm đếm (`_needs_verification`, `_in_screening`, `_WORK_TYPE_QUEUES`) để
  con số trên dashboard và hồ sơ được mở không lệch nhau; `api/dashboard.py` gắn
  id đó vào item. Frontend `lib/workQueueEntry.ts` dựng href, giữ `?queue=` để
  trang hồ sơ dựng lại hàng đợi và tiến độ 3/17 sẵn có.
- **Phím tắt xác minh.** `lib/reviewKeyboard.ts` (logic thuần): `j`/`k` hoặc mũi
  tên di chuyển tiêu chí (dừng ở hai đầu, không vòng), `y`/`n` xác nhận/từ chối.
  Chặn khi đang gõ trong input/textarea, khi có dialog mở, và bỏ qua phím có
  Ctrl/Meta/Alt — để không cướp phím của trình duyệt hay của ô ghi chú.
- **Gợi ý lý do loại.** `lib/rejectionReasons.ts` nhớ lý do đã dùng **theo vị
  trí** trong localStorage và đề xuất từ tiêu chí `NO_MATCH`/`UNCLEAR` của chính
  hồ sơ (kèm tên tiêu chí). Chọn bằng chip, không thêm combobox; không đổi API.
- **Ghi chú cạnh tiêu chí.** Migration `00036` thêm
  `application_private_notes.criterion_id`; `POST /private-notes` nhận
  `criterion_id` và **kiểm tra tiêu chí thuộc đúng vị trí** của hồ sơ. Trang hồ
  sơ gom ghi chú về một nguồn: ghi chú theo tiêu chí hiện trong `EvidenceCard`,
  ghi chú chung ở panel cuối trang, chip "N ghi chú riêng tư" ở đầu hồ sơ cuộn
  tới panel.
- **Người phụ trách hồ sơ.** Migration `00036` thêm `assigned_to`/`assigned_at` +
  index; `PATCH /applications/{id}/assignment` cho HR tự nhận/bỏ nhận, giao cho
  người khác chỉ HR Lead/Admin và người nhận phải là HR của vị trí; mọi thay đổi
  ghi `audit_events`. Danh sách/chi tiết trả thêm `assigned_to_name`. UI: chip
  "Phụ trách: …" + nút Nhận/Bỏ nhận; danh sách ứng viên có bộ lọc
  **Của tôi / Chưa ai nhận** kèm số đếm trên toàn vị trí.
- **Nhắc việc mới.** `lib/workQueueDigest.ts` so snapshot work-queue lần trước
  (localStorage) với hiện tại; badge số việc trên header và dải "có gì mới" trên
  dashboard. Không thêm bảng/endpoint: số liệu đã có sẵn ở work-queue.

**Kiểm thử đã chạy (pass).**

| Lệnh | Kết quả |
| --- | --- |
| `node --test tests/work-queue-entry.test.cjs` | 4/4 |
| `node --test tests/review-keyboard.test.cjs` | 6/6 |
| `node --test tests/rejection-reasons.test.cjs` | 6/6 |
| `node --test tests/work-queue-digest.test.cjs` | 6/6 |
| `node --test tests/criterion-notes.test.cjs tests/applicant-ownership.test.cjs` | 8/8 |
| `node --test tests/ux-metrics.test.cjs` | 11/11 |
| `node --test tests/i18n.test.cjs` | 3/3 |
| `npx tsc --noEmit` / `npx eslint` (các file đã sửa) | pass |
| `python -m py_compile` (`applications.py`, `candidate_details.py`, `schemas/applications.py`) | pass |

**Việc còn chờ / lưu ý.**

- **Migration `00036` chưa áp lên database nào.** Phải chạy trước khi thử: nhận
  hồ sơ, ghi chú theo tiêu chí, lọc "Của tôi".
- **Chưa chạy backend thật.** Môi trường này không có Postgres/pytest, nên các
  endpoint mới (`PATCH …/assignment`, `criterion_id` trong notes) mới chỉ được
  biên dịch, chưa được gọi. Cần thử bằng tài khoản HR và HR Lead thật, gồm cả
  trường hợp HR thường cố giao hồ sơ cho người khác (phải 403).
- **Hàng đợi/dashboard chưa lọc theo người phụ trách** — số liệu vẫn là toàn vị
  trí; chỉ màn danh sách ứng viên có bộ lọc mới. Nếu muốn "việc của tôi" ở
  dashboard thì phải thêm tham số lọc vào work-queue (việc riêng, chưa làm).
- **Lý do loại chỉ lưu ở trình duyệt** (localStorage theo vị trí), chưa lên
  backend; đổi máy/người là mất gợi ý. Cố ý, để không phải mở API mới.
- **Chưa kiểm giao diện/e2e.** Không có Chromium trong môi trường này; chip,
  ô ghi chú và phím tắt mới chỉ được typecheck/lint và test logic thuần.
- Email nhắc việc định kỳ (bước b của mục nhắc việc) **chưa làm** — cần chọn dịch
  vụ gửi email trước.

## 2026-11-19 — Tích hợp nhánh `freebuff` vào nhánh làm việc, gộp hai backlog

**Vấn đề.** Công việc UI/UX nằm trên `freebuff/1434fda45407dc1a68600843` (18
commit, rẽ từ `6aa867f`), còn các bản sửa tiêu chí nằm trên
`arena/ea6e2570-vinit-hrapp`. Hai nhánh chưa từng gặp nhau, và cả hai đều sửa
`frontend/src/i18n/en.json` — file dùng chung, nên không thể deploy riêng lẻ.

**Đã làm.** Nhánh `freebuff` đã tự merge `arena` vào trước (`4ff30da`), nên lần
này chỉ cần fast-forward, **không phát sinh xung đột**. Đã kiểm:

- `en.json`: giữ đủ 1694 key của freebuff **và** 18 key của phần sinh tiêu chí;
  không key nào bị mất. Tổng 1712 key.
- Bộ dữ liệu demo **vẫn là bản tiếng Anh** (`CV_01_daniel_whitfield.docx`…) —
  yêu cầu bắt buộc, không bị ghi đè.
- Không file nào trong phần sinh tiêu chí bị freebuff sửa: `criteriaGeneration.ts`,
  `CreatePositionProgressDialog.tsx`, `positions/new`, `deterministic_matching.py`,
  `api/criteria.py` đều giữ nguyên.
- Hai effect đọc `?tab=` trong trang vị trí vẫn không nhân đôi (một khi mount, một
  trong `handleAction`).

**Kiểm thử trên code đã hợp nhất.** Backend **432 passed**, 174 skipped. Frontend:
`tsc` sạch, unit **84 passed**, i18n 3/3, `next build` thành công, eslint sạch.
Con số unit 84 khớp chính xác phép cộng 49 + 27 + 8.

**Dọn dẹp.** Gộp `doc/HANG_CHO_VIEC.md` vào cuối `doc/VIEC_CHO_LAM.md` (phần B) và
xoá file cũ: hai backlog tên gần giống nhau là nguồn gây nhầm. Ghi chú bàn giao
nằm ngay dưới phần hướng dẫn dùng file.

**Chưa kiểm.** Không có Chromium trong môi trường này nên **toàn bộ e2e mới chưa
chạy được** — chỉ unit/contract test và build. Cần chạy các e2e đó trên máy có
trình duyệt trước khi tin vào các luồng hành động hàng loạt, retention và đo
lường UX.

## 2026-11-19 — Đo tác động của chính các cải tiến UX (thời gian xử lý, hồ sơ quá hạn, mức dùng lô)

**Vấn đề.** Dashboard chỉ có số lượng hàng đợi, nên bốn lượt cải tiến trước đều dừng
ở “cảm giác tốt hơn”: không có số nào cho biết HR mất bao lâu để đóng một hồ sơ cần
xác minh, hay còn bao nhiêu hồ sơ chờ quá 7 ngày. Không đo thì không biết việc nào
thật sự giúp, và cũng không có dữ liệu để chọn việc tiếp theo.

**Thay đổi.**

- `frontend/src/lib/uxMetrics.ts` (mới): bốn event nhẹ — `PROFILE_OPENED`,
  `PROFILE_CLOSED` (kèm thời lượng), `VERIFICATION_COMPLETED`, `BULK_RUN` (số hồ sơ,
  số lỗi, thời gian). Ghi vào `localStorage` của chính máy HR, giới hạn 500 event gần
  nhất, đọc lại có kiểm tra kiểu/bounds nên dữ liệu hỏng không dựng ra số đo giả.
  **Không gửi lên máy chủ và không ghi tên, CV hay nội dung hồ sơ** — chỉ id hồ sơ,
  thời điểm, thời lượng; unit test khẳng định việc này.
- Gắn đo tại đúng ba chỗ người dùng nêu: mở/rời hồ sơ (`applicants/[applicantId]`,
  một cặp event mỗi lượt xem), hoàn tất hồ sơ (ghi khi `handleFinish` thành công,
  không ghi khi lỗi), và chạy lô (`runBulkRows`, ghi cả lô lẫn phần lỗi để thấy lô có
  thật sự thay được việc làm từng hồ sơ). Đo lường không chạm vào luồng nghiệp vụ:
  mọi lỗi storage đều bị nuốt.
- Khối **“Tác động của cải tiến UX”** trên dashboard: trung vị thời gian ở trong hồ
  sơ, thời gian từ lần mở đầu tiên đến lúc hoàn tất (ghép với lần mở *sớm nhất* để
  mở lại không làm thời gian ngắn đi giả tạo), số hồ sơ đã hoàn tất, mức dùng lô
  (số hồ sơ · lỗi · thời gian trung bình), và **hồ sơ chờ xác minh quá hạn** lấy từ
  `work-queue` của máy chủ. Nút “Xoá số đo” chỉ xoá khoá của module này.
- Hai loại số đo được nói rõ ngay trên màn hình: số cục bộ chỉ tính trên trình duyệt
  này; số hồ sơ quá hạn và tuổi hồ sơ lâu nhất là số toàn hệ thống từ máy chủ.

**Phạm vi giữ nguyên.** Không sửa backend, không thêm bảng/endpoint, không đổi luồng
nghiệp vụ hay quyền.

**Kiểm thử.** `frontend/tests/ux-metrics.test.cjs` (mới, 9 test): ghi nối tiếp + giới
hạn 500 event, bỏ event hỏng/lạ, chỉ lưu id và thời lượng (không có tên/email/CV), trung vị thời gian ở hồ sơ không
bị lệch bởi một lượt rất dài, thời gian hoàn tất tính từ lần mở đầu tiên và không
ghép bừa khi thiếu mốc mở, tổng hợp lô (tỉ lệ lỗi 0.167 cho 5/30), chưa có event thì
mọi số đo là `null` chứ không phải 0, xoá số đo không đụng token phiên, và storage
bị chặn không làm hỏng luồng gọi.
`frontend/tests/ux-metrics.e2e.cjs` (mới) chạy dashboard thật với event đã gieo: khối
hiện 2,5 phút (trung vị), 20 phút (mở → hoàn tất), 1 lô với 12 hồ sơ · 1 lỗi, số quá
hạn 6 lấy từ máy chủ; nút xoá chỉ xoá khoá của module; mở một hồ sơ thật rồi rời đi
thì event `PROFILE_OPENED`/`PROFILE_CLOSED` được ghi đúng id và thời lượng, và
không có tên ứng viên hay email trong storage.
Hồi quy xanh: `ux03-dashboard`, `bulk-actions`, `finish-application` (ba màn vừa được
gắn đo) — `bulk-actions` còn khẳng định lô vẫn chạy đúng endpoint cũ sau khi thêm đo.

**Chưa kiểm.** Số đo hoàn toàn cục bộ: chưa có bảng event/endpoint tổng hợp phía máy
chủ, nên chưa đo được toàn bộ nhóm HR hay nhiều máy — đó là việc tiếp theo nếu cần
số liệu để bảo vệ quyết định. E2E mới chỉ khẳng định event mở/rời hồ sơ; việc ghi
`BULK_RUN` và `VERIFICATION_COMPLETED` mới được kiểm ở mức unit test của lib và qua
hồi quy luồng, chưa có assert riêng trong e2e. Chưa thử trên dữ liệu staging thật.

## 2026-11-19 — Màn “Dữ liệu & lưu trữ”: hàng đợi retention và timeline quyết định theo hồ sơ

**Vấn đề.** Backend đã có `backend/app/api/retention.py` từ trước (liệt kê case, tạo,
xác nhận, huỷ) nhưng frontend không có màn nào, nên muốn xử lý hàng đợi lưu trữ/xoá
dữ liệu thì phải gọi API tay. HR cũng không có chỗ xem lại chuỗi quyết định của một
hồ sơ khi đối chiếu với trường hợp xoá.

**Thay đổi.**

- `frontend/src/lib/api.ts`: thêm `retentionApi` với đúng bốn thao tác người dùng làm
  được — `listCases`, `generateCases`, `confirmCase`, `cancelCase`. Hai endpoint còn
  lại của backend (`execute`, `recover`) **không** được đưa lên màn hình: chúng xoá
  dữ liệu thật và cần quy trình vận hành riêng; thêm nút đó là vượt phạm vi và tăng
  rủi ro.
- `frontend/src/lib/retention.ts` (mới): kiểu `RetentionCase`, nhãn trạng thái (Chờ
  xác nhận / Đã lên lịch xoá / Đã xoá dữ liệu / Đã huỷ), nhãn thực thi, `summarize`,
  và quan trọng nhất là **quy tắc hiển thị đúng như máy chủ sẽ chấp nhận**:
  `canConfirmRetentionCase` chỉ bật khi case `PENDING`, đã đến hạn và không có lần
  thực thi đang chạy (backend trả 422 nếu chưa đến hạn, 409 nếu đã xoá/đang xoá);
  `canCancelRetentionCase` không bật khi đang thực thi; `hasApplicationTimeline`
  tắt timeline với hồ sơ đã xoá.
- `frontend/src/app/data-retention/page.tsx` (mới): chọn vị trí (tự chọn vị trí đã
  đóng đầu tiên), dòng tổng hợp (tổng · đến hạn · chờ xác nhận · đã lên lịch · đã
  huỷ), bảng trường hợp với mã ẩn danh, hạn xoá, trạng thái, trạng thái thực thi,
  thời điểm xác nhận và nút hành động. “Tạo trường hợp lưu trữ” mở hộp thoại giải
  thích rằng chỉ vị trí đã đóng và quá hạn mới sinh case, bước này chưa xoá gì; kết
  quả nói rõ tạo được bao nhiêu case (hoặc vì sao không tạo được). Xác nhận/huỷ đều
  có hộp thoại riêng nói rõ hậu quả, gọi đúng endpoint `POST …/confirm` và
  `POST …/cancel`, rồi cập nhật đúng dòng đó.
- **Timeline theo hồ sơ**: mỗi dòng mở được lịch sử quyết định của chính hồ sơ đó
  bằng endpoint sẵn có `GET /applications/{id}/status-events` (ai đổi, khi nào, từ
  trạng thái nào sang đâu, lý do, ghi chú). 403 hiện thông báo “chỉ HR phụ trách”,
  hồ sơ đã xoá thì nút timeline bị tắt kèm giải thích.
- 403 khi tải danh sách (vị trí ngoài phạm vi) hiện đúng thông báo thay vì bảng
  rỗng gây hiểu nhầm là “không có case”. Sidebar có mục **Dữ liệu & lưu trữ**
  (nhóm HR, cạnh Shortlist); quyền thật vẫn do backend quyết định.
- Toàn bộ chuỗi mới đi qua `t()` và có bản dịch tiếng Anh.

**Phạm vi giữ nguyên.** Không sửa backend, không đổi schema, không thêm endpoint:
chỉ dùng đúng hợp đồng retention và status-events đang có.

**Kiểm thử.** `frontend/tests/retention-cases.test.cjs` (mới, 6 test) cho tổng hợp
đếm, nút xác nhận/huỷ đúng điều kiện máy chủ chấp nhận, hồ sơ đã xoá không có
timeline, nhãn lạ không render `undefined`, và đếm ngày đến hạn với ngày thiếu/sai.
`frontend/tests/retention-ui.e2e.cjs` (mới) chạy trang thật với API giả: danh sách
case + tổng hợp, nút Confirm bật/tắt đúng, tạo case báo kết quả và tải lại danh sách,
xác nhận/huỷ gửi đúng POST và đổi chip của dòng, timeline mở đúng lịch sử quyết định
và đóng lại được, case đã xoá không có timeline, và vị trí 403 hiện thông báo.
Hồi quy `a11y-mock` pass sau khi thêm mục sidebar.

**Chưa kiểm.** VM này không có backend/Postgres nên mọi phản hồi retention (kể cả
403, 409, 422) chỉ mô phỏng bằng mock; chưa thử trên dữ liệu thật ở staging.
Bước `execute`/`recover` chưa có UI — cố ý, xem phần Phạm vi.

## 2026-11-19 — Trang tuyển dụng công khai: song ngữ, form tệp dùng được trên điện thoại

**Vấn đề.** `/careers` là bề mặt duy nhất ứng viên thấy, nhưng tiêu đề, nhãn form,
nút và phần đồng ý Talent Pool đều hardcode tiếng Việt, không có chuyển ngôn ngữ;
chỉ có thông báo lỗi đi qua `t()`. Ô tệp là `<input type="file">` mặc định của trình
duyệt — trên điện thoại nó bé, khó bấm và không nói đã chọn CV nào, nên sinh viên
nộp bằng điện thoại dễ bỏ cuộc ngay từ cửa.

**Thay đổi.**

- Toàn bộ chuỗi của trang đi qua `t()`: tiêu đề, cảnh báo chỉ dùng dữ liệu tổng hợp,
nút ứng tuyển, nhãn từng trường, mô tả Talent Pool, mã rút, thông báo thành công và
thông báo lỗi tải danh sách. Khoảng 25 khoá mới có bản dịch tiếng Anh trong
`src/i18n/en.json`.
- `LanguageSwitcher` đặt ở góc phải tiêu đề trang (cùng thành phần các trang công khai
khác đang dùng), nên ứng viên đổi VI/EN ngay tại chỗ; `<html lang>` đổi theo.
- Form được làm lại: các trường `fullWidth` với `autoComplete` đúng loại, nút chọn
CV là `Button component="label"` cao 44px chứa input tệp (vẫn giữ `name="cv"`,
`accept=".pdf,.docx"`), tên tệp đã chọn hiện ngay dưới nút, hai nút gửi/hủy xếp dọc
trên điện thoại và cao 44px. Bỏ `required` trên input tệp ẩn (trình duyệt báo
“invalid form control … is not focusable”) và kiểm tra tệp trước khi gửi, với thông
báo rõ ràng.
- Không đổi API hay payload: vẫn `POST /v1/careers/jobs/{id}/apply` với
`request_id`, `pool_opt_in`, `pool_token` và tệp multipart.

**Kiểm thử.** `frontend/tests/careers-public.e2e.cjs` (mới) với API tuyển dụng giả:
đổi sang EN thì tiêu đề/nhãn/nút/đồng ý/thông báo đều đổi và `html[lang]=en`, đổi lại
VI vẫn đúng; trên 390×844 form không cuộn ngang, mọi nút ≥ 44px và nằm trong màn
hình, chọn tệp xong thấy tên `careers-cv.pdf`, gửi đi đúng một request multipart có
`request_id` + `pool_opt_in` + tệp và hiện thông báo đã nhận. `docx`/`tsc`/`eslint`/unit
đều giữ nguyên xanh.

**Chưa kiểm.** Chưa thử trên thiết bị thật (e2e dùng viewport 390×844, có touch);
chưa có backend thật ở VM này nên phản hồi 202/409/422 của API tuyển dụng chỉ mô
phỏng bằng mock. Trang demo `/careers-demo` vẫn tiếng Việt — ngoài phạm vi yêu cầu.

## 2026-11-19 — Lô hàng loạt sống sót khi đóng tab: biên bản được giữ, chỗ dừng trung thực

**Vấn đề.** Mục 5 của danh sách cải tiến có ba phần: tiến trình, kết quả từng hồ sơ
và thử lại phần lỗi (đã làm ở mục trước), còn phần thứ ba chưa xong — **đóng tab là
mất dấu việc đang chạy**. Lô 30–50 hồ sơ chỉ cần một lần rớt mạng là HR mất biên bản:
không biết hồ sơ nào đã ghi, hồ sơ nào lỗi, và hồ sơ đang ghi dở thì đã sang trạng
thái mới hay chưa.

**Thay đổi.**

- `frontend/src/lib/bulkActionRun.ts`: biên bản lô được tuần tự hóa (`version`,
  `position_id`, `mode`, `reason`, `rows`, `saved_at`) và đọc lại qua
  `parseStoredBulkRun()`. Dữ liệu sai phiên bản, của vị trí khác, JSON hỏng, hoặc dòng
  có bước không hợp lệ bị bỏ toàn bộ — không dựng ra biên bản giả.
- Trạng thái mới `interrupted`: dòng đang chạy đúng lúc lô bị dừng được đánh dấu
  **“Chưa rõ kết quả”**, giữ số bước đã biết nhưng **không** được tự thử lại, vì bước
  cuối có thể đã lưu. `retryFailed()` chỉ đụng dòng `failed`; tiến trình đếm thêm
  `interrupted`.
- Màn xếp hạng lưu lô vào `localStorage` sau mỗi thay đổi (chỉ khi đã có hồ sơ rời
  trạng thái chờ, nên mở rồi đóng không tạo cảnh báo rác), và xoá khi mọi hồ sơ đã
  xong. Khi mở lại trang, nếu còn hồ sơ chưa xong thì hiện một dải nhắc:
  “Lô Shortlist lần trước chưa xong: 1/2 hồ sơ đã cập nhật, 1 lỗi, 0 chưa rõ kết quả”
  với **Xem biên bản** (mở lại đúng hộp thoại, đúng lý do chung, đúng chỗ dừng) và
  **Bỏ qua** (xoá bản lưu).
- Dòng bị gián đoạn trong hộp thoại nói rõ “Lô bị gián đoạn khi đang ghi hồ sơ này;
  mở hồ sơ để kiểm tra trạng thái trước khi làm lại” kèm link mở hồ sơ; khi chỉ còn
  dòng chưa rõ thì hộp thoại chỉ có **Đóng**, không có nút thử lại.
- Nút hành động của lô đã dừng đổi thành **Đóng** + **Thử lại {n} hồ sơ lỗi** (chỉ
  hiện khi thật sự có dòng lỗi), và `handleBulkApply` không chạy khi không còn dòng
  chờ — bấm nhầm không sinh thông báo “Đã cập nhật 0 hồ sơ”.

**Phạm vi giữ nguyên.** Vẫn tuần tự từng `PATCH /applications/{id}/status` hiện có,
không endpoint mới, không đổi schema hay ma trận trạng thái. `localStorage` chỉ là
bản lưu phía trình duyệt của chính HR, không gửi đi đâu; bị chặn storage thì lô vẫn
chạy bình thường.

**Kiểm thử.** `frontend/tests/bulk-run.test.cjs` thêm 3 test: dòng đang ghi thành
“chưa rõ” và không bị thử lại, lưu/đọc lại đúng và loại payload sai (sai vị trí, sai
phiên bản, JSON hỏng, dòng vô lý), dòng `running` khi đọc lại thành `interrupted`.
`frontend/tests/bulk-recovery.e2e.cjs` (mới) chạy một lô lỗi thật, **tải lại trang**,
thấy dải nhắc đúng số liệu, mở biên bản, thử lại chỉ đúng hồ sơ lỗi, rồi tải lại lần
nữa để chắc bản lưu đã được xoá; và một cảnh tab chết giữa bước hai: dòng hiện “Chưa
rõ kết quả”, có link mở hồ sơ, không có nút thử lại.

**Chưa kiểm.** Chưa thử trên trình duyệt thật khi mất mạng giữa request (e2e mô phỏng
bằng một PATCH trả 503 và bằng bản lưu viết tay); chưa có backend thật ở VM này.

## 2026-11-19 — Bảng DOCX giữ hàng cột; lọc hồ sơ theo bằng chứng và thời gian chờ

**Vấn đề 1 — CV dạng bảng đọc lệch hàng.** Bộ đọc DOCX duyệt mọi `w:p` trong tài
liệu, kể cả đoạn nằm trong ô bảng, nên bảng bị làm phẳng thành một dòng cho mỗi ô:
“Python”, “2022”, “VinIT” rơi xuống ba dòng và HR đối chiếu nhầm hàng khi so với tiêu
chí. CV sinh viên rất hay dùng bảng, nên đây là lỗi đọc sai chứ không chỉ là xấu.

**Thay đổi 1.** `frontend/src/lib/docxText.ts` giữ nguyên cấu trúc: duyệt con của
`w:body` theo đúng thứ tự, `w:p` thành đoạn, `w:tbl` thành **bảng** (hàng `w:tr`, ô
`w:tc`, text các đoạn trong ô ghép lại). Ô trộn giữ đúng vị trí cột (`w:gridSpan` → ô
trống đệm), hàng tiêu đề chỉ được đánh dấu khi Word đánh dấu (`w:tblHeader`), không
đoán. Nội dung trong content control (`w:sdt`) vẫn được đọc. `extractDocxBlocks()`
trả block cho phần hiển thị; `extractDocxParagraphs()` cũ vẫn còn cho chỗ chỉ cần
text (mỗi hàng bảng thành một dòng tab). `CVDocumentViewer` render block bảng bằng
`Table` của MUI, có tiêu đề khi Word đánh dấu. Vẫn không thêm thư viện, không đổi
backend, không dùng `innerHTML`.

**Vấn đề 2 — ô tìm chỉ lọc tên.** Dòng đếm chỉ nói “Đang lọc theo tên”, trong khi
việc HR làm hằng ngày là “hồ sơ nào thiếu bằng chứng cho tiêu chí X” và “hồ sơ nào
chờ tôi xác minh quá 3 ngày”; hai câu đó trước đây phải mở từng hồ sơ để tự dò.

**Thay đổi 2.** `frontend/src/lib/applicantReview.ts` thêm
`ApplicantCriteriaFilter` (`criterionId`, `outcome`, `verificationWaitingDays`) và
`matchesApplicantCriteriaFilter()`, ghép với bộ lọc hàng đợi và ô tên thay vì thay
thế nhau:

- “Thiếu bằng chứng” gồm kết quả `UNCLEAR`, kết quả còn `requires_verification`, và
  hồ sơ **không có** kết quả cho tiêu chí đó (kể cả hồ sơ chưa đánh giá) — đúng tập
  hồ sơ HR phải xem.
- Kết quả khác (`Chưa đáp ứng`, `Đã đáp ứng`, `Mọi kết quả`) lọc đúng kết quả đó;
  `MATCH` bao gồm `STRONG_MATCH`.
- “Chờ xác minh quá N ngày” đòi cả cờ cần xác minh **và** tuổi hồ sơ; hồ sơ không
  rõ ngày tạo không bị coi là đã chờ đủ N ngày.
- Màn xếp hạng có ba ô chọn (tiêu chí / bằng chứng / thời gian chờ), dòng đếm nói
  đúng đang lọc gì, và “Xoá bộ lọc và tìm kiếm” đặt lại cả ba. Không đổi API, không
  đổi schema; danh sách tiêu chí lấy từ chính `criterion_results` đã có trong xếp hạng.

**Kiểm thử.** `frontend/tests/applicant-criteria-filter.test.cjs` (mới, 5 test) cho
“thiếu bằng chứng”, từng kết quả, thời gian chờ (kể cả ngày tạo không rõ), và việc
ghép với hàng đợi/ô tên. `applicant-criteria-filter.e2e.cjs` (mới) bấm thật ba ô chọn
trên dữ liệu xếp hạng biến thiên và đối chiếu số dòng + tên dòng. `docx-preview.e2e.cjs`
giờ phục vụ một DOCX **có bảng** và kiểm bảng giữ đúng hàng, đúng thứ tự cột, hàng
tiêu đề là `th` thật.

**Chưa kiểm.** Không có backend chạy ở VM này nên dữ liệu xếp hạng thật vẫn qua
mock; DOCX thật của ứng viên (bảng trộn ô phức tạp, ảnh, chữ trong shape) chưa được
thử — bộ đọc vẫn chỉ đọc text, không dựng lại bố cục.

## 2026-11-19 — Hành động hàng loạt có biên bản: tiến trình, chỗ dừng, thử lại phần lỗi

**Vấn đề.** Shortlist/loại hàng loạt chạy lần lượt từng hồ sơ rồi mới báo kết quả,
nên với lô vài chục hồ sơ HR chỉ thấy nút “Đang cập nhật 20 hồ sơ…” không biết đang
ở hồ sơ nào. Khi một hồ sơ lỗi giữa đường, toàn bộ lỗi bị dồn thành một câu trong
Snackbar, kèm một câu cứng “đã ghi nhận bước Mới → Đang xem, chưa tới Shortlist”
hiển thị cho mọi trường hợp — kể cả khi hồ sơ lỗi ngay bước đầu và chưa ghi gì.
Muốn cứu những hồ sơ lỗi, HR phải chạy lại cả lô: hồ sơ đã xong bị gọi lại, và với
hồ sơ dừng giữa đường bước đã ghi lại bị lặp trong lịch sử.

**Thay đổi.**

- `frontend/src/lib/bulkActionRun.ts` (mới): lô được chốt thành danh sách hồ sơ kèm
  **các bước hợp lệ** lấy đúng từ ma trận chuyển trạng thái hiện có (Mới → Đang xem
  → Shortlist; Đang xem → Shortlist; loại một bước). Mỗi dòng nhớ `applied` (số bước
  đã ghi) và `reached_status`, nên biết chính xác chỗ dừng và biết lần sau đi tiếp
  từ đâu. `retryFailed()` chỉ đưa các dòng lỗi về chờ, `remainingSteps()` trả phần
  còn thiếu; `stopPoint()` trả `null` khi hồ sơ lỗi ngay bước đầu (chưa ghi gì thì
  không được nói “đã sang Đang xem”).
- Hộp thoại xác nhận giữ **biên bản tại chỗ**: tiến trình “Đang xử lý 2/5: <tên>”
  kèm thanh tiến độ, và từng hồ sơ có chip trạng thái (Chờ xử lý / Đang xử lý / Xong
  / Lỗi). Hồ sơ lỗi hiện lý do từ máy chủ và **chỗ dừng** (“Đã ghi nhận bước Đang
  xem, chưa tới Shortlist.”).
- Chỉ khi **tất cả** hồ sơ đều lỗi mới không có gì để thử lại; còn lại nút “Thử lại
  {n} hồ sơ lỗi” chạy đúng tập lỗi, không gọi lại hồ sơ đã xong và không lặp bước đã
  ghi. Lựa chọn trên trang được thu về đúng các hồ sơ lỗi, nên thanh hành động không
  mời chạy lại việc đã hoàn tất. Lô thành công toàn bộ vẫn đóng hộp thoại và báo
  bằng thông báo như trước.

**Phạm vi giữ nguyên.** Không thêm endpoint, không đổi schema hay ma trận chuyển
trạng thái: mỗi bước vẫn là một lần gọi `PATCH /applications/{id}/status` hiện có,
 và lý do chung vẫn được gửi cho từng hồ sơ. Lý do dùng cho thử lại là lý do còn
 trong hộp thoại, nên loại hàng loạt thử lại vẫn bắt buộc có lý do.

**Kiểm thử.** `frontend/tests/bulk-run.test.cjs` (mới, 5 test) cho bước hợp lệ, lọc
hồ sơ không có bước, thử lại chỉ phần lỗi và đi tiếp từ bước còn thiếu, chỗ dừng,
và đếm tiến trình. `bulk-actions.e2e.cjs` bổ sung cảnh lỗi thật: một hồ sơ Đang xem
chậm (thấy tiến trình), một hồ sơ Mới lỗi ở bước Shortlist (thấy lý do + chỗ dừng),
rồi thử lại chỉ gọi đúng hồ sơ lỗi và đúng bước còn thiếu.

## 2026-11-19 — Gom quyền màn hồ sơ về một object `capabilities`

**Vấn đề.** Màn hồ sơ tự quyết định hiện gì từ hai cờ rời `can_update_status` và
`can_manage_hr_notes`, trong khi mỗi endpoint có cổng riêng: ghi nhận xác minh bằng
chứng (`POST /assessments/results/{id}/review`) chỉ nhận quyền HR notes, còn
`can_update_status` là quyền đổi trạng thái. Hai quyền này không luôn đi cùng nhau —
ADMIN toàn cục có quyền đổi trạng thái nhưng không có quyền HR notes — nên người đó
vẫn thấy nút “Trích dẫn đúng, đã kiểm” / “Trích dẫn sai”, và bấm vào là **403**. Nút
“Đã xử lý xong hồ sơ này” cũng gửi review cho mọi tiêu chí còn chờ, nên cả vòng hoàn
tất hỏng ngay ở bước đầu.

**Thay đổi.**

- `backend/app/core/permissions.py`: `_application_access_flags` trả **một cờ cho một
  hành động** — `view_cv`, `view_evidence`, `update_status`, `review_evidence`,
  `manage_hr_notes`, `edit_profile`, `view_status_history`, `reprocess_cv` — mỗi cờ
  trùng đúng cổng của endpoint tương ứng. `application_capabilities()` công bố object
  này; `application_access()` cũ vẫn trả ba cờ như trước nhưng tính từ cùng một lần
  đọc, nên các chỗ gọi cũ không phải sửa và hai đường không thể lệch nhau.
- `backend/app/schemas/applications.py`: schema `ApplicationCapabilities`, gắn vào
  `ApplicationWithAssessment`. Ba cờ phẳng giữ nguyên cho client cũ.
- `backend/app/api/applications.py`: `GET /applications/{id}` trả `capabilities`;
  `view_evidence` được thu hẹp theo từng assessment, nên share chỉ tóm tắt vẫn không
  thấy bằng chứng.
- `frontend/src/lib/applicationCapabilities.ts` (mới): đọc object, đổi sang tên
  camelCase, có dự phòng ba cờ rời cho payload cũ; cờ thiếu = `false` (ẩn nút, không
  để lộ 403). `review_evidence` **không** suy ra từ `update_status`.
- Màn hồ sơ dùng một biến `caps` cho mọi nút: xác minh theo `reviewEvidence`, đổi
  trạng thái / lịch sử / xử lý lại CV theo `updateStatus`, ghi chú HR theo
  `manageHrNotes`, sửa hồ sơ theo `editProfile`. Bước hoàn tất chỉ gửi review cho
  người có quyền xác minh, và hộp thoại nói rõ phần việc còn lại vẫn chờ HR thay vì
  đòi xác nhận một việc họ không ghi được.

**Kiểm thử.** `tests/application-capabilities.test.cjs` (4 test: đọc đúng object, quyền
đổi trạng thái không kéo theo quyền xác minh, dự phòng cờ rời, cờ thiếu = false) —
`npm run test:unit` 48/48; `test:i18n` 3/3; `type-check` và `lint` pass; `py_compile`
ba file backend pass. e2e: `capabilities` (mới — người chỉ đổi được trạng thái: không
có nút xác minh, hộp thoại giải thích, không có request review nào), `verify-only`,
`finish-application`, `ux02-review`, `ranking-context` — pass. Fixture chung nay mô tả
đúng một HR phụ trách (đủ cả hai quyền); trước đó nó là “đổi trạng thái nhưng không
có quyền notes”, tức đúng hình dạng gây 403, và mock vẫn trả 201 nên lỗi bị che.

**Chưa kiểm.** Chưa chạy bộ test backend: VM này không cài được dependency Python
(`pytest` không có, không có virtualenv), nên object capabilities mới được kiểm ở
phía frontend với payload mô phỏng và chỉ đảm bảo biên dịch ở backend. Chưa thử với
API thật + DB thật cho các tổ hợp quyền khác (share chỉ tóm tắt, Hiring Manager).

## 2026-11-19 — Test i18n bắt được nhãn trong `src/lib` và lỗi trang ứng tuyển

**Vấn đề.** Test i18n chỉ quét file `.tsx` và chỉ tìm `t('<literal>')`, nên hai loại
chuỗi thoát lưới. (1) Nhãn khai báo trong `src/lib` (bảng nhãn hàng đợi, thông điệp
lỗi trả về nguyên văn): giao diện dịch chúng qua `t(LABELS[x])` nên test không thấy
khoá nào và một nhãn mới có thể lên production mà không có bản dịch. (2) Lỗi của
form ứng tuyển công khai: `careers/page.tsx` render thẳng `{error}`, nên câu tiếng
Việt vẫn hiện nguyên khi người dùng chọn tiếng Anh, dù khoá đã có bản dịch trong
`en.json`.

**Thay đổi.**

- `frontend/tests/i18n.test.cjs`: đọc bằng AST thay vì regex (comment không bị tính
  là nhãn) và mở rộng phạm vi thành đúng hai luật: `t('literal')` ở mọi file
  `.ts`/`.tsx` dưới `src` (trừ `src/i18n`), cộng mọi literal tiếng Việt trong
  `src/lib`. Literal nằm trong phép so sánh (`===`, `==`, `!==`, `!=`) được bỏ qua
  vì đó là hợp đồng với server (`'IN_REVIEW'`, `'application/pdf'`), không phải nhãn.
  Sau khi mở rộng đã rút lại còn hai luật này (bỏ nhánh `PropertyAssignment` /
  `ReturnStatement` thừa) và kiểm chứng âm: test bắt được literal trong
  `src/lib/intake.ts` và `src/lib/workQueueLabels.ts`, và không đòi dịch mã trạng thái.
- `frontend/src/app/careers/page.tsx`: render `{t(error)}`.
- `frontend/src/i18n/en.json`: thêm 6 bản dịch cho các câu lỗi của form ứng tuyển
  (không rõ đã nhận hay chưa, mã yêu cầu đã dùng, yêu cầu hết hạn, dịch vụ chưa
  sẵn sàng, dữ liệu không hợp lệ, lỗi chung).
- `frontend/tests/intake-ui.e2e.cjs`: thêm một lượt chạy giao diện tiếng Anh — gửi
  hồ sơ thử nghiệm với API bị ngắt và khẳng định câu lỗi hiện bằng tiếng Anh, không
  rơi về tiếng Việt.

**Kiểm thử.** `npm run test:i18n` 3/3, `npm run test:unit` 44/44, `npm run lint` và
`npm run build` pass; e2e `intake-ui` pass (gồm kiểm tra "Careers failure message
follows the selected language: OK").

**Chưa kiểm.** Chưa dịch phần còn lại của trang careers (tiêu đề, nút, cảnh báo vẫn
là tiếng Việt ở cả hai ngôn ngữ); mới kiểm đúng câu lỗi mà form trả về.

## 2026-11-19 — Bỏ nốt từ vựng "matching" khỏi bản dịch tiếng Anh

**Vấn đề.** Giao diện đã thay "matching" bằng từ vựng nghiệp vụ ở lượt trước, nhưng
`frontend/src/i18n/en.json` vẫn còn 11 khoá mở đầu bằng "Điểm matching", "Nhóm
matching", "Chạy matching"… Không màn hình nào còn hỏi những khoá này, nên chúng là
bản dịch mồ côi: người đọc file dễ tưởng giao diện vẫn dùng "matching", và lần sau
thêm lại thuật ngữ cũ sẽ không ai thấy mâu thuẫn. Ngược lại, khoá "Tất cả" (nhãn bộ
lọc đầu tiên) đang được dùng thật nhưng thiếu bản dịch, nên ở giao diện tiếng Anh
nhãn đó vẫn là tiếng Việt.

**Thay đổi** (chỉ dữ liệu, `frontend/src/i18n/en.json`):

- Xoá 11 khoá chứa "matching": "Điểm matching tổng hợp", "Lọc theo nhóm matching",
  "Nhóm matching", "Điểm matching", "Điểm matching cao nhất", "Chưa matching",
  "Chạy matching", "Một số hồ sơ đã sẵn sàng nhưng chưa được matching.", "Đã
  matching", "Hồ sơ chưa matching", "Matching & HR rà soát".
- Thêm `"Tất cả": "All"`.

**Kiểm thử.** `npm run test:i18n` 3/3 (test quét đúng các khoá `t('...')` trong
`src`), `npm run build` pass.

**Chưa kiểm.** Chưa mở lại màn hình xếp hạng ở chế độ tiếng Anh để nhìn nhãn bộ lọc
sau khi thêm bản dịch; chỉ khẳng định bằng test và build.

## 2026-11-19 — Thanh hành động nổi dùng được trên điện thoại

**Vấn đề.** Đo trên Chromium 390×844 (và 360×640): thanh hành động nổi
(`position: fixed`, `left: 50%`, không có `width`) co lại còn **195px rộng và
311px cao** — chiếm hơn một phần ba màn hình, nhãn nút gãy dòng, và trang không
chừa chỗ nên **dòng hồ sơ cuối nằm dưới thanh** (card cuối kết thúc ở 752px,
thanh bắt đầu ở 521px). Nút trong thanh chỉ cao 43–45px, nút xác nhận trong hộp
thoại còn thấp hơn mức chạm thoải mái.

**Thay đổi** (`frontend/src/app/positions/[id]/applicants/page.tsx`):

- Thanh trải hết bề ngang trên điện thoại (`left/right: 8px`, bỏ `translateX`),
  giữ kiểu canh giữa trên desktop; nhãn không gãy dòng, cỡ chữ 13px trên mobile
  để ba hành động xếp vừa hai dòng thay vì bốn.
- Mọi nút trong thanh và hai nút của hộp thoại cao **tối thiểu 44px**; hộp thoại
  xếp nút theo cột trên điện thoại để nút xác nhận rộng và nằm cuối tầm tay.
- Trang đo chiều cao thật của thanh (`ResizeObserver`) và tự chừa
  `padding-bottom` tương ứng, nên hồ sơ cuối luôn cuộn lên trên thanh thay vì bị
  che; không dùng con số cứng vì chiều cao thanh phụ thuộc bề ngang.
- Kết quả đo lại: 390×844 → thanh 167px cao, không chồng lấn (card cuối 581px,
  thanh 669px); 360×640 → thanh 167px, card cuối 357px, thanh 465px.

**Kiểm thử.** Bổ sung mục 5 vào `frontend/tests/bulk-actions.e2e.cjs`: chạy lại
luồng ở 390×844 và 360×640, khẳng định thanh trải sát hai mép, cao ≤ 40% màn
hình, đủ 4 nút với chiều cao ≥ 44px và không tràn ngang, card cuối cùng nằm trên
thanh sau khi cuộn hết, nút xác nhận ≥ 44px và nằm trọn trong màn hình, không có
exception phía client.

| Lệnh | Kết quả |
| --- | --- |
| `npm run test:e2e:bulk-actions` (có kiểm tra mobile) | pass |
| `npm run test:e2e:ranking-context`, `ranking-compact`, `duplicate-warning` | pass |
| `npm run type-check` / `npm run lint` / `npm run test:unit` / `npm run build` | pass |

**Chưa kiểm.** Chưa thử trên thiết bị thật hay trình duyệt di động khác
(iOS Safari, thanh địa chỉ động làm `innerHeight` thay đổi); chưa xem ảnh chụp —
chỉ đo hình học qua Chromium headless. Chưa kiểm bàn phím ảo che thanh khi gõ lý do
chung trong hộp thoại.

## 2026-11-19 — Shortlist hàng loạt được cả hồ sơ Mới (hai bước)

**Vấn đề.** Thanh hành động hàng loạt chỉ shortlist hồ sơ Đang xem; hồ sơ Mới bị
bỏ qua và hiện cảnh báo “cần chuyển sang Đang xem trước”. HR vừa lọc ra một lô
ứng viên mới vừa xem xong vẫn phải mở từng hồ sơ bấm hai lần, hoặc bỏ lô đó.

**Thay đổi** (chỉ frontend, không thêm endpoint, không đổi state machine):

- `frontend/src/app/positions/[id]/applicants/page.tsx`: lô shortlist nay gồm cả
  hồ sơ `NEW`. Mỗi hồ sơ Mới được đẩy qua đúng hai bước của ma trận hiện có:
  `NEW → IN_REVIEW → SHORTLIST`, mỗi bước một lần gọi
  `PATCH /applications/{id}/status`; hồ sơ Đang xem vẫn một bước.
- Hộp thoại xác nhận nêu rõ: số hồ sơ Mới sẽ **ghi nhận hai lần chuyển trạng
  thái** (`Mới → Đang xem → Shortlist`), mỗi bước là một lần gọi API trạng thái
  hiện có nên lịch sử hồ sơ có hai mục. Từng dòng trong danh sách được đánh dấu
  “Mới · 2 bước chuyển trạng thái”.
- Cảnh báo “bỏ qua” chỉ còn dành cho hồ sơ không shortlist được từ trạng thái
  hiện tại (đã Shortlist, hoặc ngoài vòng sàng lọc).
- Lỗi giữa hai bước được báo đúng chỗ dừng: hồ sơ Mới đã lưu bước đầu nhưng
  chưa tới Shortlist thì thông báo nói rõ, để HR không tưởng hồ sơ còn nguyên
  trạng thái.
- Thông báo thành công nêu số hồ sơ Mới đã ghi hai lần chuyển trạng thái.

**Kiểm thử.**

| Lệnh | Kết quả |
| --- | --- |
| `npm run type-check` / `npm run lint` / `npm run test:i18n` / `npm run test:unit` | pass |
| `npm run build` | pass |
| `npm run test:e2e:bulk-actions` (cập nhật) | pass |
| `npm run test:e2e:ranking-context`, `ux03-dashboard`, `duplicate-warning`, `vocabulary-locale` | pass |

E2E chọn 3 hồ sơ (Đang xem + đã Shortlist + Mới) và xác nhận: nút ghi
“Shortlist 2 hồ sơ”; hộp thoại có thông báo hai bước và dòng “Mới · 2 bước”;
chỉ bỏ qua 1 hồ sơ; các request đúng thứ tự
`app-0 SHORTLIST`, `app-11 IN_REVIEW`, `app-11 SHORTLIST`; thông báo cuối nêu
“hai lần chuyển trạng thái”.

**Chưa kiểm.** Chưa chạy với backend thật (mock chấp nhận mọi bước, chỉ kiểm
thứ tự request). Nhánh lỗi giữa hai bước chỉ được đọc trong code, chưa có e2e
giả lập PATCH thứ hai thất bại. Chưa xem trực quan hộp thoại — chỉ kiểm qua
Chromium headless.

## 2026-11-19 — Xem CV DOCX ngay trong màn hồ sơ (UX mục 4)

**Vấn đề.** Khung “CV gốc” chỉ nhúng được PDF. Với CV `.docx`, HR chỉ thấy dòng
“Tệp DOCX cần được tải xuống để xem.” — phải tải tệp ra ngoài rồi mở bằng Word
mới đọc được, trong khi việc đang làm là đối chiếu bằng chứng AI với nội dung CV
ngay trên màn hình.

**Phương án đã chọn.** Đọc tệp ngay trong trình duyệt, **không đổi backend và
không thêm thư viện tài liệu**:

- `.docx` là một ZIP chứa `word/document.xml`. Trình duyệt đã có
  `DecompressionStream('deflate-raw')`, nên chỉ cần đọc central directory của
  ZIP, giải nén đúng entry đó và lấy text từ các run `<w:t>` (kèm `w:tab`,
  `w:br`). File mới: `frontend/src/lib/docxText.ts`.
- Nội dung được render thành các đoạn văn bằng React text node, **không dùng
  `innerHTML`**, nên tệp CV không thể chèn HTML/script vào app.
- `CVDocumentViewer` thêm nhánh hiển thị văn bản DOCX cuộn được, kèm ghi chú
  “bố cục gốc có thể khác, tải CV gốc để xem đúng định dạng”. Nút chuyển trang
  vẫn tắt vì bản xem này không có số trang.
- Trang hồ sơ chỉ đọc DOCX **sau khi HR bấm “Xem CV gốc”** (giữ nguyên nguyên tắc
  tải theo yêu cầu); nếu không đọc được (tệp hỏng, `.doc` đổi đuôi, ZIP mã hoá)
  thì hiện thông báo và giữ nguyên nút tải bản gốc — không bao giờ mất đường lấy
  tệp.
- Lý do không chọn các phương án khác: chuyển DOCX→PDF ở server cần thêm
  LibreOffice/converter vào đường request (rủi ro vận hành, đổi backend); dùng
  thư viện render DOCX phía client (mammoth…) thêm dependency nặng và mở thêm bề
  mặt render HTML. Cách này chỉ thêm một file thuần TS đọc văn bản.

**Kiểm thử.**

| Lệnh | Kết quả |
| --- | --- |
| `npm run type-check` / `npm run lint` / `npm run test:i18n` / `npm run test:unit` | pass |
| `npm run build` | pass |
| `npm run test:e2e:docx-preview` (mới) | pass |
| `npm run test:e2e:ux04-sticky-viewer`, `ux02-review`, `finish-application`, `verify-only` | pass |

E2E mới dựng **DOCX thật** trong fixture (tự viết ZIP + WordprocessingML, nén
DEFLATE) và xác nhận: mở hồ sơ không tải CV; sau khi bấm chỉ có đúng một request
`cv-file`; văn bản hiện đủ từng đoạn, đoạn đầu đúng thứ tự; không có iframe PDF;
không có XML thô trong DOM; nút “Trang sau” bị tắt; có câu nhắc tải bản gốc;
không có exception phía client.

**Chưa kiểm.** Chưa thử với tệp DOCX thật nhiều trang/bảng biểu từ Word (fixture
là DOCX tối giản, có nén): bảng và cột sẽ được làm phẳng thành đoạn văn, không
giữ bố cục. Chưa xử lý `.doc` cũ (không phải ZIP) — sẽ rơi vào thông báo “không
đọc được” kèm nút tải gốc. Tệp DOCX có mật khẩu cũng rơi vào nhánh đó. Chưa đo
hiệu năng với CV dài trên thiết bị yếu.

## 2026-11-19 — Nút “Đã xử lý xong hồ sơ này” cho người chỉ có quyền xác minh

**Vấn đề.** Nút hoàn tất hồ sơ và cả nút xác nhận/xoá từng tiêu chí đều bị khoá
theo `can_update_status`. Backend lại cho phép xác minh bằng chứng theo
`can_manage_hr_notes` (`POST /assessments/results/{id}/review`). Người chỉ được
xác minh bằng chứng vì vậy không có cách nào đưa hồ sơ ra khỏi hàng đợi “Cần xác
minh” — vòng hoàn tất bị khoá cứng.

**Thay đổi** (chỉ frontend; không thêm endpoint, không đổi state machine, không
đổi quyền ở backend):

- `frontend/src/app/positions/[id]/applicants/[applicantId]/page.tsx`: nút hoàn
  tất và nút xác nhận tiêu chí hiện khi người dùng **xác minh được bằng chứng
  hoặc đổi được trạng thái** (`can_manage_hr_notes || can_update_status`), không
  còn phụ thuộc riêng `can_update_status`.
- Hộp thoại hoàn tất: phần chọn trạng thái (dropdown, lý do loại, ghi chú) chỉ
  hiện khi có quyền đổi trạng thái. Khi không có quyền đó, hộp thoại ghi rõ
  “Bạn chỉ có quyền xác minh bằng chứng; hồ sơ giữ nguyên trạng thái sau khi
  hoàn tất.” và `handleFinish` không gọi API đổi trạng thái.
- Thanh điều hướng hồ sơ trước/tiếp theo và đường quay lại danh sách xếp hạng
  cũng dùng điều kiện trên, để người chỉ xác minh vẫn đi hết hàng đợi.
- `frontend/src/i18n/en.json`: thêm bản dịch cho câu giải thích mới.

**Kiểm thử.**

| Lệnh | Kết quả |
| --- | --- |
| `npm run type-check` / `npm run lint` / `npm run test:i18n` / `npm run test:unit` | pass |
| `npm run build` | pass |
| `npm run test:e2e:verify-only` (mới) | pass |
| `npm run test:e2e:finish-application`, `ux02-review`, `ux04-sticky-viewer`, `ux08-feedback`, `ranking-compact`, `duplicate-warning` | pass |

E2E mới dùng hồ sơ giả `app-verifier` (`can_update_status: false`,
`can_manage_hr_notes: true`) và xác nhận: nút hoàn tất hiện; hộp thoại không có
`finish-status` nhưng có thông báo giải thích; vẫn bắt buộc tick xác nhận đã xem
bằng chứng; khi xác nhận chỉ gọi `POST .../review` cho từng tiêu chí, **không**
gửi `PATCH .../status`; sau đó chuyển sang danh sách kèm cờ `completed=1`.

**Chưa kiểm.** Chưa chạy với backend thật. Nhánh quyền chỉ-xác-minh hiện chỉ
được dựng bằng mock; nếu backend đổi cổng quyền của endpoint review thì frontend
phải đổi theo cùng. Khi người dùng chỉ có quyền đổi trạng thái (ví dụ ADMIN toàn
cục, `can_manage_hr_notes` false) nút xác nhận tiêu chí vẫn hiện như trước và
backend vẫn có thể trả 403 — hành vi cũ, không thuộc phạm vi thay đổi này.

## 2026-11-19 — Một bộ từ vựng hàng đợi, bỏ thuật ngữ “matching”, ngày theo ngôn ngữ

**Vấn đề.** Dashboard và trang xếp hạng gọi cùng một việc bằng hai tên khác nhau
(“File CV cần HR kiểm tra” / “Cần kiểm tra file”; “Hồ sơ cần xác minh bằng chứng” /
“Cần xác minh”), nên HR phải học lại từ vựng khi đổi màn hình. UI còn dùng chữ
“matching” của lập trình viên, và nhiều chỗ format ngày cứng `vi-VN` dù người
dùng đã chọn tiếng Anh.

**Thay đổi.**

- `frontend/src/lib/workVocabulary.ts` (mới): một nguồn duy nhất cho tên việc và
  ba cụm **Cần tôi xử lý / Cần tôi quyết / Đã quyết**, kèm hàm xếp từng loại
  việc Dashboard và từng hàng đợi xếp hạng vào cụm.
- `frontend/src/lib/applicantReview.ts` và `frontend/src/lib/workQueueLabels.ts`
  lấy nhãn từ module đó: chip lọc và việc trên Dashboard dùng đúng một cách gọi.
- Dashboard: `WorkQueueList` nhóm việc theo ba cụm có tiêu đề và số lượng; cụm
  “Đã quyết” hiện số hồ sơ đã xác minh xong (giữ `data-testid`
  `verification-complete-summary`), thay cho dòng rời phía trên.
- Trang xếp hạng: chip lọc được nhóm theo cùng ba cụm, ghi cụm ngay trước các
  chip trên cùng dòng chảy để không đẩy bảng dữ liệu xuống (đo lại: dòng đầu
  647px, vẫn dưới ngưỡng 720px của `ranking-compact`).
- Bỏ thuật ngữ “matching” khỏi UI: `Nhóm matching` → `Mức phù hợp`,
  `Điểm matching cao nhất` → `Điểm phù hợp cao nhất`, `Chưa matching` →
  `Chưa đánh giá`, `Đã matching` → `Đã đánh giá`, `Chạy matching` →
  `Chạy đánh giá`, `Matching & HR rà soát` → `Đánh giá & HR rà soát`.
- Định dạng ngày dùng `dateLocale` của ngôn ngữ đang chọn thay cho `vi-VN` cứng
  ở: `EvidenceCard`, `careers`, `careers-demo`, `talent-pool`,
  `talent-pool-demo`, `gmail-test`.
- `frontend/src/i18n/en.json`: 13 chuỗi mới cho cụm, nhãn và thông báo.
- Test: thêm assertion cụm/từ vựng vào `work-queue-labels.test.cjs`; loader của
  `workspace-ui` và `queue-contract` biết shim `./workVocabulary`; e2e mới
  `vocabulary-locale.e2e.cjs`; `ranking-context` mock thêm endpoint cảnh báo
  trùng (trang tự tải từ mục trước). `loadDuplicates` giờ chịu được payload
  không phải mảng thay vì làm sập cả trang.

**Kiểm thử đã chạy (pass).**

| Lệnh | Kết quả |
| --- | --- |
| `npm run type-check` / `npm run lint` | pass |
| `npm run test:i18n` | 3/3 |
| `npm run test:unit` | 44/44 (thêm test cụm) |
| `npm run build` | pass |
| `npm run test:e2e:vocabulary-locale` | pass |
| `npm run test:e2e:ux03-dashboard` | pass |
| `npm run test:e2e:ranking-compact` | pass (dòng đầu 647px) |
| `npm run test:e2e:ranking-context` | pass |
| `npm run test:e2e:duplicate-warning`, `bulk-actions`, `finish-application`, `deadline-mock` | pass |

E2E xác nhận: Dashboard và chip xếp hạng cùng có ba cụm “Cần tôi xử lý / Cần tôi
quyết / Đã quyết” và cùng từ ngữ cho từng việc; không còn chữ “matching” trong
nội dung hiển thị của Dashboard và trang xếp hạng; với ngôn ngữ tiếng Anh, hạn
ứng tuyển hiển thị `11/25/2026` thay vì `25/11/2026`.

**Chưa kiểm.** Chưa chạy với backend thật. Các trang public (careers, talent-pool)
đã dùng `dateLocale` nhưng chỉ được kiểm qua `careers-demo`; chưa xem trực quan
ở breakpoint khác ngoài 1440×1000.

## 2026-11-19 — Cảnh báo trùng không còn ngõ cụt

**Vấn đề.** Dòng bị gắn cờ chỉ hiện “Hồ sơ trùng lặp” mà không nói trùng với ai.
Muốn biết phải cuộn xuống cuối trang và bấm “Tải cảnh báo trùng”; vào hàng đợi
“Cảnh báo trùng” cũng không tự có dữ liệu. Cảnh báo vì thế không dẫn tới hành
động nào.

**Thay đổi (chỉ UI).**

- `frontend/src/app/positions/[id]/applicants/page.tsx`
  - Ngay trên dòng bị gắn cờ (bảng desktop và card mobile) có khối
    `duplicate-counterpart-{application_id}`: “Trùng với:” + tên hồ sơ đối ứng,
    là link mở thẳng hồ sơ đó (giữ nguyên queue/sort/từ khoá hiện tại).
  - Trạng thái của khối: đang tải thì báo đang tải; lỗi thì có nút thử lại;
    chưa có cặp thì nói rõ — không còn im lặng.
  - Danh sách cảnh báo trùng **tự tải** khi vào hàng đợi `DUPLICATE` và khi
    danh sách có dòng bị gắn cờ (một request cho mỗi lượt xem); `loadDuplicates`
    chuyển thành `useCallback` để effect không lặp vô hạn khi lỗi.
  - Card “Cặp cảnh báo trùng” ở cuối trang vẫn còn làm nơi xem toàn bộ cặp.
- `frontend/src/i18n/en.json`: 5 chuỗi mới.
- `frontend/tests/fixtures/hr-screens.cjs`: thêm một cặp cảnh báo trùng
  (`app-3` ↔ `app-9`) thay cho danh sách rỗng, dùng chung cho các e2e hiện có.
- `frontend/tests/duplicate-warning.e2e.cjs` + `npm run test:e2e:duplicate-warning`;
  ghi chú trong `frontend/tests/README.md`.

**Kiểm thử đã chạy (pass).**

| Lệnh | Kết quả |
| --- | --- |
| `npm run type-check` | pass |
| `npm run lint` | pass |
| `npm run test:i18n` | 3/3 |
| `npm run test:unit` | 43/43 |
| `npm run build` | pass |
| `npm run test:e2e:duplicate-warning` | pass (Chromium, mock `/v1`) |
| `npm run test:e2e:ranking-compact` | pass (dòng đầu vẫn ở 607px) |
| `npm run test:e2e:bulk-actions` | pass |
| `npm run test:e2e:finish-application` | pass |

E2E xác nhận: dòng bị gắn cờ hiện đúng tên đối ứng mà không cần bấm gì; chỉ
một request cảnh báo trùng được gửi; link mở hồ sơ `app-9`; vào
`?queue=DUPLICATE` tự tải cảnh báo và chỉ còn 2 dòng bị gắn cờ, mỗi dòng nêu
đúng đối ứng; dòng không bị gắn cờ không có khối này; không có request `/v1`
ngoài mock.

**Chưa kiểm.** Chưa chạy với backend/DB thật (không đổi backend). Khối đối ứng
trên card mobile nằm cùng component nhưng chỉ được kiểm ở desktop; chưa xem
trực quan ở các breakpoint khác. `test:e2e:applicants-mock` vẫn fail sẵn trên
HEAD vì `reactStrictMode` (đã đối chiếu ở mục trước).

## 2026-11-19 — Chọn nhiều dòng và xử lý hàng loạt trên trang xếp hạng

**Vấn đề.** Mỗi lần shortlist hay loại, HR phải mở từng hồ sơ. Ô chọn ở đầu
dòng lại chỉ bật cho hồ sơ đã shortlist (dùng để chia sẻ), nên không thể xử lý
một lô hồ sơ mới. Trang xếp hạng vì thế không dùng được như bàn làm việc.

**Thay đổi (giữ nguyên schema và ma trận chuyển trạng thái).**

- `frontend/src/app/positions/[id]/applicants/page.tsx`
  - Mọi hồ sơ còn trong vòng sàng lọc (`NEW`, `IN_REVIEW`, `SHORTLIST`) đều
    chọn được; hồ sơ ngoài sàng lọc bị khoá và có tooltip giải thích. Chọn tất
    cả chỉ áp dụng cho các dòng đang hiển thị trong vòng sàng lọc.
  - Thanh hành động nổi (`bulk-action-bar`, cố định đáy màn hình) hiện khi có
    lựa chọn: đếm số đã chọn, `Bỏ chọn`, `Shortlist N hồ sơ`, `Loại N hồ sơ`,
    `Chia sẻ Shortlist`.
  - Mỗi hành động mở dialog xác nhận: liệt kê hồ sơ sẽ đổi, nêu số bị bỏ qua,
    và lý do chung (bắt buộc khi loại, tuỳ chọn khi shortlist).
  - Shortlist hàng loạt chỉ áp dụng cho hồ sơ `IN_REVIEW` — đúng ma trận hiện
    tại (`NEW → SHORTLIST` không hợp lệ, hồ sơ đã Shortlist không cần làm lại);
    số còn lại được báo “Bỏ qua N hồ sơ”.
  - Loại hàng loạt gửi `REJECTED_SCREENING` kèm lý do chung cho từng hồ sơ.
  - Gọi tuần tự endpoint hiện có `PATCH /applications/{id}/status` cho từng hồ
    sơ; lỗi một hồ sơ không xoá kết quả của các hồ sơ đã lưu — banner báo
    “Đã cập nhật a/b hồ sơ” kèm danh sách lỗi.
  - Chia sẻ Shortlist vẫn chỉ gửi hồ sơ `SHORTLIST` trong lựa chọn.
- `frontend/src/i18n/en.json`: 27 chuỗi mới (thanh hành động, dialog, thông báo).
- `frontend/tests/bulk-actions.e2e.cjs` + `npm run test:e2e:bulk-actions`;
  ghi chú trong `frontend/tests/README.md`.

**Kiểm thử đã chạy (pass).**

| Lệnh | Kết quả |
| --- | --- |
| `npm run type-check` | pass |
| `npm run lint` | pass |
| `npm run test:i18n` | 3/3 |
| `npm run test:unit` | 43/43 |
| `npm run build` | pass |
| `npm run test:e2e:bulk-actions` | pass (Chromium, mock `/v1`) |
| `npm run test:e2e:finish-application` | pass |
| `npm run test:e2e:ux02-review` | pass |

**Chưa kiểm.** Chưa chạy với backend/DB thật. `test:e2e:applicants-mock` đang
fail sẵn trên HEAD (dev server bật `reactStrictMode` nên effect chạy hai lần,
`pagesRequested` thành `[1,1,2,2]`); đã đối chiếu bằng cách chạy lại với file
`page.tsx` của HEAD — cùng một lỗi, không phải hồi quy của thay đổi này.

## 2026-11-19 — Hoàn tất hồ sơ trong một hành động

**Vấn đề.** Vòng duyệt một hồ sơ đang phải bấm rời rạc: xác nhận từng trích dẫn,
mở dropdown đổi trạng thái, xác nhận dialog, rồi bấm "Hồ sơ tiếp theo". Mỗi hồ sơ
tốn nhiều lần bấm và HR dễ bỏ dở giữa chừng, hàng đợi không được dọn.

**Thay đổi (chỉ UI, không đổi state machine/API).**

- `frontend/src/app/positions/[id]/applicants/[applicantId]/page.tsx`
  - Nút chính **"Đã xử lý xong hồ sơ này"** đặt trong `StickyActionBar` sẵn có
    (không thêm thanh mới, giữ nguyên layout đã đo). Chỉ hiển thị khi
    `application.can_update_status` và không ở chế độ chia sẻ (`share`).
  - Dialog hoàn tất gồm: danh sách tiêu chí còn chờ xác minh, checkbox attest
    ("Tôi đã đối chiếu … và xác nhận trích dẫn là đúng"), select trạng thái
    (mặc định giữ nguyên, lý do bắt buộc khi chọn `REJECTED*`), checkbox chuyển
    sang hồ sơ kế tiếp.
  - Trình tự gọi API giữ nguyên: `reviewCriterionResult` cho từng tiêu chí còn
    chờ → `updateStatus` nếu trạng thái đổi → điều hướng `keepContext()` sang hồ
    sơ kế tiếp với cờ `completed=1`, hoặc quay lại danh sách khi hết hàng đợi.
  - Trang đích hiện banner "Đã xử lý xong hồ sơ trước. Đang xem hồ sơ tiếp theo."
    rồi xoá `completed` khỏi URL bằng `replaceState` để refresh không lặp lại.
  - Lỗi giữa chừng: báo "một số bước có thể đã được lưu nhưng hồ sơ chưa được
    chuyển", không điều hướng và không tuyên bố hoàn tất.
- `frontend/src/i18n/en.json`: thêm bản dịch tiếng Anh cho 16 chuỗi mới.
- `frontend/tests/fixtures/hr-screens.cjs`: mock tổng quát cho `app-*` (chi tiết,
  `PATCH /status`, status-events, profile, cv-file) để trang hồ sơ kế tiếp tải được.
- `frontend/tests/finish-application.e2e.cjs` + `npm run test:e2e:finish-application`;
  ghi chú trong `frontend/tests/README.md`.

**Giữ nguyên.** Không thêm endpoint, không đổi `APPLICATION_TRANSITIONS`, quyền,
consent, matching hay luồng phê duyệt. Việc ghi `CONFIRMED` chỉ xảy ra khi HR tick
attestation — không có xác nhận tự động.

**Kiểm thử đã chạy (pass).**

| Lệnh | Kết quả |
| --- | --- |
| `npm run type-check` | pass |
| `npm run lint` | pass |
| `npm run test:i18n` | 3/3 |
| `npm run test:unit` | 43/43 |
| `npm run build` | pass |
| `npm run test:e2e:finish-application` | pass (Chromium, mock toàn bộ `/v1`) |
| `npm run test:e2e:ux02-review` | pass (không hồi quy luồng xác minh cũ) |

E2E xác nhận: nút xuất hiện một lần; nút hoàn tất bị khoá khi còn tiêu chí chưa
attest; hoàn tất gửi đúng các `POST …/review` với `CONFIRMED` và **không** gửi
PATCH trạng thái; chuyển hồ sơ giữ `queue` + `completed=1` và hiện banner; khi chọn
`REJECTED_SCREENING` vẫn bắt buộc lý do và PATCH đúng payload; không có request
`/v1` nào ngoài mock.

**Chưa kiểm.** Chưa chạy với backend/DB thật (không đổi backend). Chỉ kiểm giao
diện ở 1440×900; chưa xem lại các breakpoint khác.
