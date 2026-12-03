'use client';

import { useCallback, useEffect, useState } from 'react';
import {
  Alert, Box, Button, Card, CardContent, Chip, CircularProgress, Grid, MenuItem, Select, Table,
  TableBody, TableCell, TableContainer, TableHead, TableRow, Typography,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import { useI18n } from '@/i18n/I18nProvider';
import { adminApi } from '@/lib/api';
import { errorDetail } from '@/lib/apiError';

type QuotaRoute = {
  provider: string;
  model_name: string;
  quota_failures: number;
  successes: number;
  attempts: number;
  last_quota_at: string | null;
};

type QuotaHealth = {
  window_hours: number;
  routes: QuotaRoute[];
  state: 'OK' | 'QUOTA_EXHAUSTED';
  failing_route_count: number;
  deferred_operations: {
    waiting: number;
    gave_up: number;
    next_retry_at: string | null;
  };
  fallback_on_quota: boolean;
};

const WINDOWS = [1, 6, 24, 72, 168];

/**
 * Tình trạng quota nhà cung cấp AI.
 *
 * Ra đời từ một sự cố có thật: route chính trả 402 chín lần trong im lặng, hệ
 * thống chấm bằng model khác, và cùng một CV cho ra độ phủ 0.30 thay vì 0.89.
 * Cách duy nhất để phát hiện khi đó là nhìn vào một hồ sơ có điểm thấp bất
 * thường — tức là sau khi HR đã đọc và tin nó.
 *
 * Màn hình này hỏi trước. Hai con số nói lên nhiều nhất:
 *
 *   * `quota_failures` theo TỪNG route — vì "route chính hết quota, route phụ
 *     còn" là tình huống mà một con số tổng sẽ che mất;
 *   * `waiting` / `gave_up` — phân biệt "hệ thống đang chờ tiền" với "hệ thống
 *     đang hỏng", hai thứ cần hai người khác nhau xử lý.
 */
export default function QuotaHealth() {
  const { t, dateLocale } = useI18n();
  const [hours, setHours] = useState(24);
  const [data, setData] = useState<QuotaHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (window: number) => {
    setLoading(true);
    setError(null);
    try {
      const response = await adminApi.getLlmQuotaHealth({ hours: window });
      setData(response.data);
    } catch (err: any) {
      setError(errorDetail(err, 'Không đọc được tình trạng quota.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(hours); }, [hours, load]);

  const nf = (value: number | null | undefined) => (value == null ? '—' : value.toLocaleString(dateLocale));
  const when = (value: string | null) => (value ? new Date(value).toLocaleString(dateLocale) : '—');

  if (loading && !data) {
    return <Box sx={{ textAlign: 'center', py: 6 }}><CircularProgress color="secondary" /></Box>;
  }

  const exhausted = data?.state === 'QUOTA_EXHAUSTED';
  const failing = (data?.routes || []).filter(route => route.quota_failures > 0);

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 2, mb: 2 }}>
        <Box>
          <Typography variant="h6">{t("Tình trạng quota nhà cung cấp AI")}</Typography>
          <Typography variant="caption" color="text.secondary">
            {t("Đếm lỗi 402 theo từng route. Route chính hết quota trong khi route phụ còn quota là tình huống một con số tổng sẽ che mất.")}
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
          <Select size="small" value={hours} onChange={(event) => setHours(Number(event.target.value))} inputProps={{ 'aria-label': t("Khoảng thời gian") }}>
            {WINDOWS.map(value => (
              <MenuItem key={value} value={value}>
                {value < 24 ? t("{0} giờ", value) : t("{0} ngày", Math.round(value / 24))}
              </MenuItem>
            ))}
          </Select>
          <Button startIcon={<RefreshIcon />} variant="outlined" onClick={() => load(hours)} disabled={loading}>
            {t("Làm mới")}
          </Button>
        </Box>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{t(error)}</Alert>}

      {exhausted ? (
        <Alert severity="warning" sx={{ mb: 2 }} data-testid="quota-exhausted-banner">
          <Typography variant="body2" fontWeight={600}>
            {t("Nhà cung cấp AI đang từ chối vì hết quota ({0} route).", data?.failing_route_count ?? 0)}
          </Typography>
          <Typography variant="body2" sx={{ mt: 0.5 }}>
            {data?.fallback_on_quota
              ? t("Hồ sơ vẫn được chấm bằng route dự phòng. Kết quả đó KHÔNG so sánh được với hồ sơ chấm bằng route chính — độ phủ có thể thấp hơn hẳn vì model dự phòng thận trọng hơn, không phải vì ứng viên yếu hơn.")
              : t("Hệ thống KHÔNG chấm bằng model khác. Hồ sơ sẽ nằm chờ và tự chấm lại khi quota trở lại. Đây là lựa chọn có chủ ý: một con số sai tệ hơn một ô trống.")}
          </Typography>
        </Alert>
      ) : (
        <Alert severity="success" sx={{ mb: 2 }} data-testid="quota-ok-banner">
          {t("Không có lỗi quota nào trong khoảng đang xem.")}
        </Alert>
      )}

      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid item xs={12} sm={4}>
          <Card variant="outlined"><CardContent>
            <Typography variant="caption" color="text.secondary">{t("Hồ sơ đang chờ quota")}</Typography>
            <Typography variant="h4" sx={{ fontSize: 28, fontWeight: 700, color: (data?.deferred_operations.waiting ?? 0) > 0 ? '#B54708' : '#0A2B57' }}>
              {nf(data?.deferred_operations.waiting)}
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
              {t("Lần thử lại gần nhất:")} {when(data?.deferred_operations.next_retry_at ?? null)}
            </Typography>
          </CardContent></Card>
        </Grid>
        <Grid item xs={12} sm={4}>
          <Card variant="outlined"><CardContent>
            <Typography variant="caption" color="text.secondary">{t("Đã chờ quá ngưỡng")}</Typography>
            <Typography variant="h4" sx={{ fontSize: 28, fontWeight: 700, color: (data?.deferred_operations.gave_up ?? 0) > 0 ? '#B42318' : '#0A2B57' }}>
              {nf(data?.deferred_operations.gave_up)}
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
              {t("Hết tự động, cần người chấm lại bằng tay.")}
            </Typography>
          </CardContent></Card>
        </Grid>
        <Grid item xs={12} sm={4}>
          <Card variant="outlined"><CardContent>
            <Typography variant="caption" color="text.secondary">{t("Chấm bằng route dự phòng")}</Typography>
            <Typography variant="h4" sx={{ fontSize: 28, fontWeight: 700, color: data?.fallback_on_quota ? '#B54708' : '#067647' }}>
              {data?.fallback_on_quota ? t("Đang bật") : t("Đang tắt")}
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
              {t("Tắt: hồ sơ chờ chứ không chấm bằng model khác.")}
            </Typography>
          </CardContent></Card>
        </Grid>
      </Grid>

      <Card variant="outlined"><CardContent>
        <Typography variant="h6">{t("Lỗi quota theo route")}</Typography>
        <Typography variant="caption" color="text.secondary">
          {t("Chỉ liệt kê route có ít nhất một lỗi 402 trong khoảng đang xem.")}
        </Typography>
        <TableContainer sx={{ mt: 1 }}>
          <Table size="small" aria-label={t("Lỗi quota theo route")}>
            <TableHead><TableRow>
              {[t("Nhà cung cấp / model"), t("Lỗi 402"), t("Lượt thành công"), t("Tổng lượt"), t("Lỗi quota gần nhất")].map(label => <TableCell key={label}>{label}</TableCell>)}
            </TableRow></TableHead>
            <TableBody>
              {failing.map((route, index) => (
                <TableRow key={`${route.provider}-${route.model_name}-${index}`}>
                  <TableCell><Typography variant="body2">{route.provider}</Typography><Typography variant="caption" color="text.secondary">{route.model_name}</Typography></TableCell>
                  <TableCell><Chip size="small" color="warning" label={nf(route.quota_failures)} /></TableCell>
                  <TableCell>{nf(route.successes)}</TableCell>
                  <TableCell>{nf(route.attempts)}</TableCell>
                  <TableCell sx={{ whiteSpace: 'nowrap' }}>{when(route.last_quota_at)}</TableCell>
                </TableRow>
              ))}
              {!failing.length && <TableRow><TableCell colSpan={5}>{t("Không route nào báo hết quota trong khoảng này.")}</TableCell></TableRow>}
            </TableBody>
          </Table>
        </TableContainer>
      </CardContent></Card>
    </Box>
  );
}
