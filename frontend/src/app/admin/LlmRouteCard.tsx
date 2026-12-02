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
  input_price_per_million_usd?: string | number | null;
  output_price_per_million_usd?: string | number | null;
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
  const [apiKeys, setApiKeys] = useState('');
  const [temperature, setTemperature] = useState(String(route.temperature_default));
  const [inputPrice, setInputPrice] = useState(route.input_price_per_million_usd == null ? '' : String(route.input_price_per_million_usd));
  const [outputPrice, setOutputPrice] = useState(route.output_price_per_million_usd == null ? '' : String(route.output_price_per_million_usd));
  const [advanced, setAdvanced] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<string | null>(null);

  const isCompatible = route.provider === 'compatible';
  const keyReusable = isCompatible && Boolean(route.api_key_configured)
    && baseUrl.trim().replace(/\/+$/, '') === (route.api_base || '').trim().replace(/\/+$/, '');

  const payload = () => {
    const value = Number(temperature);
    if (!model.trim() || !baseUrl.trim() || !Number.isFinite(value) || value < 0 || value > 1) {
      throw new Error(t('Vui lòng nhập Model, Base URL và temperature trong khoảng 0–1.'));
    }
    const validPrice = (v: string) => v === '' || (/^\d+(?:\.\d{1,6})?$/.test(v) && Number(v) <= 1000000);
    if (!validPrice(inputPrice) || !validPrice(outputPrice)) {
      throw new Error(t('Giá phải từ 0 đến 1.000.000, tối đa 6 chữ số thập phân.'));
    }
    const enteredKeys = apiKeys.split('\n').map(value => value.trim()).filter(Boolean);
    if (isCompatible && !enteredKeys.length && !keyReusable) {
      throw new Error(t('Vui lòng nhập API Key cho nhà cung cấp này.'));
    }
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
      ...(enteredKeys.length ? { api_keys: enteredKeys } : keyReusable ? { reuse_config_id: route.config_id } : {}),
    };
  };

  const run = async (action: () => Promise<void>) => {
    setBusy(true); setError(null); setOk(null); setTestResult(null);
    try {
      await action();
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || t('Không thể lưu nhà cung cấp này.'));
    } finally { setBusy(false); }
  };

  const saveCard = () => run(async () => {
    const body = payload();
    if (primary && !window.confirm(t('Lưu thẻ này sẽ tạo phiên bản mới và kích hoạt nó cho các tác vụ tiếp theo. Tiếp tục?'))) return;
    const created = await adminApi.createAiConfig(body);
    const newId = created.data.config_id as string;
    if (primary) {
      await adminApi.enableAiConfig(newId);
      setApiKeys('');
      await onChanged();
    } else {
      setApiKeys('');
      await onReplace(route.config_id, newId);
    }
    setOk(t('Đã lưu thẻ này thành phiên bản mới.'));
  });

  const testConnection = () => run(async () => {
    const body = payload();
    const response = await adminApi.testAiConnection({
      provider: body.provider, provider_name: body.provider_name, model_name: body.model_name,
      api_base: body.api_base, temperature_default: body.temperature_default,
      ...(apiKeys.trim() ? { api_keys: apiKeys.split('\n').map(value => value.trim()).filter(Boolean) } : keyReusable ? { reuse_config_id: route.config_id } : {}),
    });
    const data = response.data;
    setTestResult(`${data.message}${data.latency_ms != null ? ` · ${data.latency_ms} ms` : ''}`);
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
          <TextField fullWidth multiline minRows={1} maxRows={6} size="small"
            type="password" label="API Key" value={apiKeys}
            onChange={e => setApiKeys(e.target.value)} autoComplete="new-password" disabled={disabled}
            placeholder={keyReusable ? t('Để trống để giữ khóa đã lưu') : t('Mỗi dòng một API key')}
            helperText={route.api_key_configured
              ? `${t('Đã lưu')} ${route.api_key_count || 1} ${t('khóa')} ${route.api_key_hint || ''}`
              : t('Chưa lưu API key')} />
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
            <Button size="small" variant="contained" onClick={saveCard} disabled={disabled}>{t('Lưu thẻ')}</Button>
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
