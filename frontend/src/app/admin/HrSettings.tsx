'use client';

import * as React from 'react';
import { useState } from 'react';
import {
  Alert, Box, Button, Card, CardContent, CircularProgress, Stack, TextField, Typography,
} from '@mui/material';
import { useI18n } from '@/i18n/I18nProvider';
import { adminApi } from '@/lib/api';
import { errorDetail } from '@/lib/apiError';

/**
 * HR thresholds that used to be constants in the backend.
 *
 * The page deliberately shows the allowed range next to the field: a number that
 * only fails on save teaches nothing. Saving is per row so a mistake in one
 * setting cannot block the others.
 */
interface Setting {
  key: string;
  value: number;
  default: number;
  min: number;
  max: number;
  label: string;
  description: string;
  unit: 'days' | 'usd_cents';
}

// Cột `value_int` lưu ngày hoặc xu; người dùng nhập USD nên đổi ở đúng hai chỗ
// này — một chỗ sang chữ để hiển thị, một chỗ lại thành xu để gửi API.
const inputText = (setting: Setting) => (setting.unit === 'usd_cents'
  ? (setting.value / 100).toFixed(2) : String(setting.value));
const parseInput = (setting: Setting, raw: string) => (setting.unit === 'usd_cents'
  ? Math.round(Number(raw) * 100) : Number(raw));
const inputPattern = (setting: Setting) => (setting.unit === 'usd_cents'
  ? /^\d+(\.\d{1,2})?$/ : /^\d+$/);
const money = (cents: number) => (cents / 100).toFixed(2);

export default function HrSettings() {
  const { t, dateLocale } = useI18n();
  const [settings, setSettings] = useState<Setting[] | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [savingKey, setSavingKey] = useState<string | null>(null);
  // Per-row confirmation: the alert at the top of the page is out of view when HR
  // saves the second card, and "did it save?" must never be a guess.
  const [savedAt, setSavedAt] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = React.useCallback(async () => {
    try {
      setLoading(true); setError(null);
      const response = await adminApi.getSettings();
      setSettings(response.data.settings);
      setDrafts(Object.fromEntries(response.data.settings.map((s: Setting) => [s.key, inputText(s)])));
    } catch (err: any) {
      setError(errorDetail(err, t('Không tải được cài đặt.')));
    } finally {
      setLoading(false);
    }
  }, [t]);

  React.useEffect(() => { load(); }, [load]);

  const save = async (setting: Setting) => {
    const raw = (drafts[setting.key] ?? '').trim();
    // Catch the obvious cases before a round trip, and say why.
    if (!inputPattern(setting).test(raw)) {
      setError(setting.unit === 'usd_cents'
        ? t('“{0}” phải là số USD với tối đa 2 chữ số thập phân.', setting.label)
        : t('“{0}” phải là một số nguyên.', setting.label));
      return;
    }
    const value = parseInput(setting, raw);
    if (value < setting.min || value > setting.max) {
      setError(setting.unit === 'usd_cents'
        ? t('“{0}” phải nằm trong khoảng ${1}–${2}.', setting.label, money(setting.min), money(setting.max))
        : t('“{0}” phải nằm trong khoảng {1}–{2} ngày.', setting.label, setting.min, setting.max));
      return;
    }
    try {
      setSavingKey(setting.key); setError(null); setSuccess(null);
      await adminApi.updateSetting(setting.key, value);
      await load();
      setSavedAt(previous => ({ ...previous, [setting.key]: new Date().toLocaleTimeString(dateLocale) }));
      setSuccess(setting.unit === 'usd_cents'
        ? t('Đã lưu “{0}”: ${1}. Cảnh báo ngân sách dùng con số này ngay lần tải sau.', setting.label, money(value))
        : t('Đã lưu “{0}”: {1} ngày. Dashboard và danh sách ứng viên dùng con số này ngay lần tải sau.', setting.label, value));
    } catch (err: any) {
      setError(errorDetail(err, t('Không lưu được cài đặt.')));
    } finally {
      setSavingKey(null);
    }
  };

  if (loading && !settings) {
    return <Box sx={{ textAlign: 'center', py: 8 }}><CircularProgress color="secondary" /></Box>;
  }

  return (
    <Box>
      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>{error}</Alert>}
      <Box aria-live="polite">
        {success && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess(null)}>{success}</Alert>}
      </Box>
      <Alert severity="info" sx={{ mb: 3 }}>
        {t('Đây là những con số nghiệp vụ HR tự đặt, không phải hằng số kỹ thuật. Thay đổi có hiệu lực ngay và được ghi vào nhật ký kiểm toán.')}
      </Alert>
      <Stack spacing={2} data-testid="hr-settings">
        {(settings || []).map(setting => {
          const draft = drafts[setting.key] ?? '';
          const dirty = draft !== inputText(setting);
          const parsed = inputPattern(setting).test(draft.trim()) ? parseInput(setting, draft.trim()) : null;
          const invalid = parsed === null || parsed < setting.min || parsed > setting.max;
          return (
            <Card variant="outlined" key={setting.key} sx={{ borderColor: '#E4EAF2' }}>
              <CardContent sx={{ display: 'flex', gap: 3, alignItems: 'flex-start', flexWrap: 'wrap' }}>
                <Box sx={{ flex: '1 1 320px', minWidth: 260 }}>
                  <Typography variant="subtitle1" fontWeight={700} color="#0A2B57">{t(setting.label)}</Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>{t(setting.description)}</Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
                    {setting.unit === 'usd_cents'
                      ? t('Cho phép ${0}–${1} · mặc định ${2}', money(setting.min), money(setting.max), money(setting.default))
                      : t('Cho phép {0}–{1} ngày · mặc định {2} ngày', setting.min, setting.max, setting.default)}
                  </Typography>
                </Box>
                <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-start' }}>
                  <TextField
                    type="number"
                    size="small"
                    label={setting.unit === 'usd_cents' ? t('Số tiền (USD)') : t('Số ngày')}
                    value={draft}
                    onChange={event => {
                      setDrafts({ ...drafts, [setting.key]: event.target.value });
                      setSavedAt(previous => {
                        if (!(setting.key in previous)) return previous;
                        const next = { ...previous };
                        delete next[setting.key];
                        return next;
                      });
                    }}
                    error={dirty && invalid}
                    helperText={dirty && invalid ? t('Ngoài khoảng cho phép') : ' '}
                    inputProps={{ min: setting.unit === 'usd_cents' ? setting.min / 100 : setting.min, max: setting.unit === 'usd_cents' ? setting.max / 100 : setting.max, step: setting.unit === 'usd_cents' ? 0.01 : 1, 'aria-label': `${t(setting.label)} — ${setting.unit === 'usd_cents' ? t('Số tiền (USD)') : t('Số ngày')}` }}
                    sx={{ width: 140 }}
                  />
                  <Button
                    variant="contained"
                    color="secondary"
                    onClick={() => save(setting)}
                    disabled={!dirty || invalid || savingKey !== null}
                    sx={{ mt: 0.5 }}
                  >{savingKey === setting.key ? t('Đang lưu...') : t('Lưu')}</Button>
                  <Box role="status" aria-live="polite" sx={{ minWidth: 96, mt: 1.5 }}>
                    {savedAt[setting.key] && (
                      <Typography variant="caption" sx={{ color: '#067647', fontWeight: 600, display: 'block' }}>
                        {t('Đã lưu lúc {0}', savedAt[setting.key])}
                      </Typography>
                    )}
                  </Box>
                </Box>
              </CardContent>
            </Card>
          );
        })}
      </Stack>
    </Box>
  );
}
