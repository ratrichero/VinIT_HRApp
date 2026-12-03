'use client';

import * as React from 'react';
import { useState } from 'react';
import {
  Alert, Box, Button, Card, CardContent, Chip, CircularProgress, Collapse, FormControlLabel, Switch,
  TextField, Typography,
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import { useI18n } from '@/i18n/I18nProvider';
import { adminApi } from '@/lib/api';
import { errorDetail } from '@/lib/apiError';
import { MAX_API_KEY_ROWS, buildKeySlotPayload, hasReusedKeyRow, keyRowsProblem, type KeyRow } from '@/lib/apiKeySlots';

export type LlmRoute = {
  config_id: string;
  provider: string;
  provider_name?: string | null;
  model_name: string;
  api_base?: string | null;
  temperature_default: number;
  api_key_configured?: boolean;
  api_key_count?: number | null;
  api_key_hint?: string | null;
  api_key_slots?: { hint?: string | null; label?: string | null; enabled?: boolean }[] | null;
  api_key_enabled_count?: number | null;
  input_price_per_million_usd?: string | number | null;
  output_price_per_million_usd?: string | number | null;
};

type KeyRowState = KeyRow & { key: string };

const normalizeEndpoint = (value: string) => value.trim().replace(/\/+$/, '').replace(/\/chat\/completions$/, '');

const KEY_PROBLEM_MESSAGES: Record<string, string> = {
  'too-many': 'Mỗi nhà cung cấp chỉ lưu tối đa 10 API key.',
  'missing-value': 'Mỗi dòng API key mới cần nhập khóa.',
  'no-enabled': 'Cần ít nhất một API key đang bật.',
};

type Props = {
  route: LlmRoute;
  index: number;
  primary: boolean;
  saving: boolean;
  onReplace: (oldId: string, newId: string) => Promise<void>;
  onToggle: (id: string, enabled: boolean) => Promise<void>;
  onMove: (id: string, delta: -1 | 1) => Promise<void>;
  onChanged: () => Promise<void>;
  chainFallbackIds: string[];
  canMoveUp: boolean;
  canMoveDown: boolean;
};

/**
 * Một nhà cung cấp trong chuỗi = một thẻ. Sửa thẻ tạo phiên bản mới rồi thay thế
 * đúng vị trí trong chuỗi; không sửa đè lên phiên bản cũ đang được tác vụ ghim.
 */
export default function LlmRouteCard({
  route, index, primary, saving, onReplace, onToggle, onMove, onChanged, canMoveUp, canMoveDown,
  chainFallbackIds,
}: Props) {
  const { t } = useI18n();
  const [model, setModel] = useState(route.model_name);
  const [baseUrl, setBaseUrl] = useState(route.api_base || '');
  // Mỗi dòng là một khóa đã lưu (tham chiếu vị trí) hoặc khóa mới cần nhập;
  // thứ tự dòng là thứ tự xoay vòng, khóa tắt vẫn giữ nhưng không dùng.
  const [keyRows, setKeyRows] = useState<KeyRowState[]>(() => (route.api_key_slots || []).map((slot, index) => ({
    key: `slot-${index}`, reuseIndex: index, value: '', label: slot.label || '', enabled: slot.enabled !== false,
  })));
  const [temperature, setTemperature] = useState(String(route.temperature_default));
  const [inputPrice, setInputPrice] = useState(route.input_price_per_million_usd == null ? '' : String(route.input_price_per_million_usd));
  const [outputPrice, setOutputPrice] = useState(route.output_price_per_million_usd == null ? '' : String(route.output_price_per_million_usd));
  const [advanced, setAdvanced] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<string | null>(null);

  const isCompatible = route.provider === 'compatible';
  // Khóa đã lưu chỉ dùng lại được khi Base URL không đổi; server cũng chặn.
  const canReuseStoredKeys = normalizeEndpoint(baseUrl) === normalizeEndpoint(route.api_base || '');
  const validateKeyRows = () => {
    const problem = keyRowsProblem(keyRows);
    if (problem) throw new Error(t(KEY_PROBLEM_MESSAGES[problem]));
    if (!keyRows.length) throw new Error(t('Vui lòng nhập API Key cho nhà cung cấp này.'));
    if (hasReusedKeyRow(keyRows) && !canReuseStoredKeys) {
      throw new Error(t('Base URL đã đổi; khóa cũ không dùng lại được. Xóa dòng khóa cũ hoặc nhập khóa mới.'));
    }
  };

  const payload = () => {
    const value = Number(temperature);
    if (!model.trim() || !baseUrl.trim() || !Number.isFinite(value) || value < 0 || value > 1) {
      throw new Error(t('Vui lòng nhập Model, Base URL và temperature trong khoảng 0–1.'));
    }
    const validPrice = (v: string) => v === '' || (/^\d+(?:\.\d{1,6})?$/.test(v) && Number(v) <= 1000000);
    if (!validPrice(inputPrice) || !validPrice(outputPrice)) {
      throw new Error(t('Giá phải từ 0 đến 1.000.000, tối đa 6 chữ số thập phân.'));
    }
    if (isCompatible) validateKeyRows();
    return {
      provider: route.provider,
      provider_name: route.provider_name || undefined,
      model_name: model.trim(),
      api_base: baseUrl.trim(),
      temperature_default: value,
      input_price_per_million_usd: inputPrice || null,
      output_price_per_million_usd: outputPrice || null,
      // Sửa thẻ chính phải giữ nguyên chuỗi dự phòng đang chạy; sửa thẻ dự phòng
      // thì không lồng thêm chuỗi con.
      fallback_config_ids: primary ? chainFallbackIds : [],
      fallback_destinations_approved: primary && chainFallbackIds.length > 0,
      ...(isCompatible && keyRows.length ? {
        api_key_slots: buildKeySlotPayload(keyRows),
        ...(hasReusedKeyRow(keyRows) ? { reuse_config_id: route.config_id } : {}),
      } : {}),
    };
  };

  const run = async (action: () => Promise<void>) => {
    setBusy(true); setError(null); setOk(null); setTestResult(null);
    try {
      await action();
    } catch (err: any) {
      setError(errorDetail(err, err?.message || t('Không thể lưu nhà cung cấp này.')));
    } finally { setBusy(false); }
  };

  // "Lưu bản nháp" tạo phiên bản mới mà không đổi chuỗi đang chạy — lỗi chính tả
  // trong khóa/ghi chú không làm hỏng tác vụ ngay. "Lưu & kích hoạt" mới đổi chuỗi.
  const saveCard = (activateNow: boolean) => run(async () => {
    const body = payload();
    const activating = primary && activateNow;
    if (activating && !window.confirm(t('Lưu thẻ này sẽ tạo phiên bản mới và kích hoạt nó cho các tác vụ tiếp theo. Tiếp tục?'))) return;
    const created = await adminApi.createAiConfig(body);
    const newId = created.data.config_id as string;
    if (!primary) {
      await onReplace(route.config_id, newId);
      setOk(t('Đã lưu thẻ này thành phiên bản mới.'));
      return;
    }
    if (activating) {
      await adminApi.enableAiConfig(newId);
      await onChanged();
      setOk(t('Đã lưu và kích hoạt thẻ này thành phiên bản mới.'));
    } else {
      await onChanged();
      setOk(t('Đã lưu bản nháp; chuỗi đang chạy không đổi cho tới khi kích hoạt.'));
    }
  });

  const testConnection = () => run(async () => {
    if (isCompatible) validateKeyRows();
    const body = payload();
    const response = await adminApi.testAiConnection({
      provider: body.provider, provider_name: body.provider_name, model_name: body.model_name,
      api_base: body.api_base, temperature_default: body.temperature_default,
      ...(isCompatible && keyRows.length ? {
        api_key_slots: buildKeySlotPayload(keyRows),
        ...(hasReusedKeyRow(keyRows) ? { reuse_config_id: route.config_id } : {}),
      } : {}),
    });
    const data = response.data;
    setTestResult(`${data.message}${data.latency_ms != null ? ` · ${data.latency_ms} ms` : ''}`);
  });

  const updateKeyRow = (key: string, patch: Partial<KeyRow>) => setKeyRows(rows => rows.map(row => (
    row.key === key ? { ...row, ...patch } : row)));
  const addKeyRow = () => setKeyRows(rows => [...rows, {
    key: `new-${Date.now()}-${Math.round(Math.random() * 1000000)}`,
    reuseIndex: null, value: '', label: '', enabled: true,
  }]);
  const removeKeyRow = (key: string) => setKeyRows(rows => rows.filter(row => row.key !== key));
  const moveKeyRow = (index: number, delta: -1 | 1) => setKeyRows(rows => {
    const target = index + delta;
    if (index < 0 || index >= rows.length || target < 0 || target >= rows.length) return rows;
    const next = [...rows];
    [next[index], next[target]] = [next[target], next[index]];
    return next;
  });

  const toggle = (on: boolean) => run(async () => {
    if (on && !window.confirm(t('Chỉ bật nhà cung cấp đã được phê duyệt xử lý dữ liệu. Xác nhận?'))) {
      return;
    }
    await onToggle(route.config_id, on);
  });

  const disabled = saving || busy;
  const title = route.provider_name || route.provider;

  return (
    <Card variant="outlined" sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <CardContent sx={{ p: 2.5, display: 'flex', flexDirection: 'column', gap: 1.5, flex: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
          <Typography variant="subtitle1" fontWeight={700} sx={{ minWidth: 0, overflowWrap: 'anywhere' }}>{title}</Typography>
          <Chip size="small" color={primary ? 'primary' : 'default'}
            label={primary ? t('Chính') : `${t('Dự phòng')} ${index}`} />
          <Box sx={{ ml: 'auto', display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <FormControlLabel
              sx={{ m: 0 }}
              control={<Switch size="small" checked disabled={primary || disabled} onChange={e => toggle(e.target.checked)} />}
              label={<Typography variant="caption">{t('Đang bật')}</Typography>}
            />
          </Box>
        </Box>

        <TextField fullWidth size="small" label="Model" value={model} onChange={e => setModel(e.target.value)} disabled={disabled} />
        <TextField fullWidth size="small" label="Base URL" value={baseUrl} onChange={e => setBaseUrl(e.target.value)} disabled={disabled} />
        {isCompatible && (
          <Box sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 2, p: 1.5, display: 'flex', flexDirection: 'column', gap: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
              <Typography variant="caption" fontWeight={700}>{t('Khóa API')}</Typography>
              <Typography variant="caption" color="text.secondary">
                {keyRows.filter(row => row.enabled).length}/{keyRows.length} · {t('Thứ tự xoay vòng từ trên xuống')}
              </Typography>
              <Button size="small" sx={{ ml: 'auto' }} onClick={addKeyRow} disabled={disabled || keyRows.length >= MAX_API_KEY_ROWS}>{t('Thêm khóa')}</Button>
            </Box>
            {keyRows.map((row, index) => (
              <Box key={row.key} sx={{ border: '1px dashed', borderColor: 'divider', borderRadius: 1.5, p: 1, display: 'flex', flexDirection: 'column', gap: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, flexWrap: 'wrap' }}>
                  <Chip size="small" label={`${index + 1}`} />
                  {row.reuseIndex !== null && (
                    <Typography variant="caption" color="text.secondary">
                      {t('Đã lưu')} {route.api_key_slots?.[row.reuseIndex]?.hint || route.api_key_hint || ''}
                    </Typography>
                  )}
                  {/* Nhóm điều khiển phải không co lại: thẻ này rộng ~355 px nên
                      chip + nhãn + nút không vừa một hàng; co lại thì "Xóa" rớt
                      xuống một mình, còn không co thì cả nhóm xuống dòng cùng nhau. */}
                  <Box sx={{ ml: 'auto', display: 'flex', alignItems: 'center', gap: 0.5, flexShrink: 0 }}>
                    <FormControlLabel sx={{ m: 0 }} control={<Switch size="small" checked={row.enabled} onChange={e => updateKeyRow(row.key, { enabled: e.target.checked })} disabled={disabled} />} label={<Typography variant="caption">{t('Bật khóa')}</Typography>} />
                    <Button size="small" disabled={disabled || index === 0} onClick={() => moveKeyRow(index, -1)} aria-label={`${t('Đưa lên')} ${index + 1}`}>{t('Lên')}</Button>
                    <Button size="small" disabled={disabled || index === keyRows.length - 1} onClick={() => moveKeyRow(index, 1)} aria-label={`${t('Đưa xuống')} ${index + 1}`}>{t('Xuống')}</Button>
                    <Button size="small" disabled={disabled} onClick={() => removeKeyRow(row.key)} aria-label={`${t('Xóa khóa')} ${index + 1}`}>{t('Xóa')}</Button>
                  </Box>
                </Box>
                {row.reuseIndex === null && (
                  <TextField fullWidth size="small" type="password" label="API Key" value={row.value}
                    onChange={e => updateKeyRow(row.key, { value: e.target.value })} autoComplete="new-password"
                    disabled={disabled} placeholder={t('Dán khóa mới')} inputProps={{ maxLength: 500 }} />
                )}
                <TextField fullWidth size="small" label={t('Ghi chú khóa')} value={row.label}
                  onChange={e => updateKeyRow(row.key, { label: e.target.value })} disabled={disabled}
                  placeholder={t('Ví dụ: project A')} inputProps={{ maxLength: 120 }} />
              </Box>
            ))}
            <Typography variant="caption" color="text.secondary">
              {t('Khóa tắt vẫn được giữ nhưng không dùng; khóa bật dùng theo thứ tự, khóa sau thử khi khóa trước bị từ chối.')}
            </Typography>
            {!canReuseStoredKeys && hasReusedKeyRow(keyRows) && <Typography variant="caption" color="error">
              {t('Base URL đã đổi; khóa cũ không dùng lại được. Xóa dòng khóa cũ hoặc nhập khóa mới.')}
            </Typography>}
          </Box>
        )}

        <Button size="small" variant="text" startIcon={<ExpandMoreIcon sx={{ transform: advanced ? 'rotate(180deg)' : 'none' }} />}
          onClick={() => setAdvanced(v => !v)} sx={{ alignSelf: 'flex-start', textTransform: 'none' }}>
          {t('Tham số nâng cao')}
        </Button>
        <Collapse in={advanced} unmountOnExit>
          <Box sx={{ display: 'flex', gap: 1.5, flexWrap: 'wrap' }}>
            <TextField size="small" type="number" label="Temperature" value={temperature}
              onChange={e => setTemperature(e.target.value)} disabled={disabled}
              inputProps={{ min: 0, max: 1, step: 0.05 }} sx={{ width: 150 }} />
            <TextField size="small" label={t('Giá vào / 1 triệu token')} value={inputPrice}
              onChange={e => setInputPrice(e.target.value)} disabled={disabled} inputProps={{ inputMode: 'decimal' }} sx={{ width: 190 }} />
            <TextField size="small" label={t('Giá ra / 1 triệu token')} value={outputPrice}
              onChange={e => setOutputPrice(e.target.value)} disabled={disabled} inputProps={{ inputMode: 'decimal' }} sx={{ width: 190 }} />
          </Box>
        </Collapse>

        {error && <Alert severity="error" onClose={() => setError(null)}>{error}</Alert>}
        {ok && <Alert severity="success" onClose={() => setOk(null)}>{ok}</Alert>}
        {testResult && <Alert severity="info" onClose={() => setTestResult(null)}>{testResult}</Alert>}

        {/* Hai hàng cố định: hàng nút Test/Lưu, rồi hàng "Thứ tự". Thẻ Chính để
            trống hàng sau nên hàng nút hai thẻ luôn thẳng nhau. */}
        <Box sx={{ mt: 'auto', display: 'flex', flexDirection: 'column', gap: 0.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, flexWrap: 'wrap' }}>
            {isCompatible && (
              <Button size="small" variant="outlined" onClick={testConnection} disabled={disabled}
                startIcon={busy ? <CircularProgress size={14} /> : undefined}>
                {t('Test kết nối')}
              </Button>
            )}
            {/* Ba nút không vừa một hàng ở thẻ ~355 px (một nửa cột 8/12): gom
                hai nút lưu làm một nhóm và cho phép nhóm xuống dòng cùng nhau,
                thay vì để "Lưu & kích hoạt" đứng riêng một hàng. */}
            <Box sx={{ display: 'flex', gap: 0.5, flexShrink: 0, ml: 'auto' }}>
              <Button size="small" variant="outlined" onClick={() => saveCard(false)} disabled={disabled}>{t('Lưu bản nháp')}</Button>
              <Button size="small" variant="contained" onClick={() => saveCard(true)} disabled={disabled}>{primary ? t('Lưu & kích hoạt') : t('Lưu thẻ')}</Button>
            </Box>
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, justifyContent: 'flex-end', height: 30 }}>
            {!primary && (
              <>
                <Typography variant="caption" color="text.secondary">{t("Thứ tự")}</Typography>
                <Button size="small" disabled={disabled || !canMoveUp} onClick={() => run(() => onMove(route.config_id, -1))}
                  aria-label={`${t('Đưa lên')} ${index}`}>{t('Lên')}</Button>
                <Button size="small" disabled={disabled || !canMoveDown} onClick={() => run(() => onMove(route.config_id, 1))}
                  aria-label={`${t('Đưa xuống')} ${index}`}>{t('Xuống')}</Button>
              </>
            )}
          </Box>
        </Box>
      </CardContent>
    </Card>
  );
}
