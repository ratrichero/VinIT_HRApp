'use client';

import { useCallback, useEffect, useState } from 'react';
import {
  Alert, Box, Button, Card, CardContent, CircularProgress, FormControl, InputLabel, MenuItem, Select,
  Table, TableBody, TableCell, TableHead, TableRow, Typography,
} from '@mui/material';
import { useI18n } from '@/i18n/I18nProvider';
import { adminApi } from '@/lib/api';
import { errorDetail } from '@/lib/apiError';

/**
 * "Ai đổi gì, khi nào" cho cấu hình AI.
 *
 * Cùng nguồn với nhật ký kiểm toán (`audit_events`), nên không có bảng lịch sử
 * thứ hai để lệch nhau. Mã thao tác mới thêm sau này vẫn hiện được: nhãn lạ thì
 * in nguyên mã, thay vì ẩn dòng đi.
 */
type AuditEvent = {
  event_id: string;
  created_at: string;
  action_type: string;
  object_type: string;
  object_id: string | null;
  outcome: string | null;
  actor_user_id: string | null;
  actor_name: string | null;
  details: Record<string, string | number | null>;
};

type AuditFilters = {
  actions: string[];
  actors: { actor_user_id: string; actor_name: string | null }[];
};

const PAGE_SIZE = 10;
const WINDOWS = [7, 30, 90, 365];

const ACTION_LABELS: Record<string, string> = {
  CREATE_AI_CONFIG: 'Tạo cấu hình LLM',
  ENABLE_AI_CONFIG: 'Kích hoạt cấu hình LLM',
  UPDATE_AI_CHAIN: 'Đổi chuỗi dự phòng',
  CREATE_AI_AUXILIARY_DRAFT: 'Tạo bản nháp LLM phụ',
  SELECT_BGE_ROUTE_SET: 'Chọn chuỗi BGE',
  DISABLE_BGE: 'Tắt BGE',
  ENABLE_RERANKER: 'Bật reranker',
  DISABLE_RERANKER: 'Tắt reranker',
  SELECT_LTR_MANAGED: 'Chọn cấu hình LTR',
  LTR_MODEL_APPROVE: 'Duyệt model LTR',
  LTR_MODEL_REJECT: 'Từ chối model LTR',
  UPDATE_APP_SETTING: 'Đổi ngân sách LLM',
};

const OBJECT_LABELS: Record<string, string> = {
  AI_CONFIG: 'Cấu hình LLM',
  AI_AUXILIARY_CONFIG: 'LLM phụ',
  BGE_ROUTE_SET: 'Chuỗi BGE',
  RERANKER_SELECTION: 'Reranker',
  LTR_SELECTION: 'Cấu hình LTR',
  LTR_MODEL: 'Model LTR',
  APP_SETTING: 'Ngân sách LLM',
};

const detailText = (details: Record<string, string | number | null>) => Object
  .entries(details)
  .map(([key, value]) => `${key}=${String(value)}`)
  .join(' · ');

export default function AiAuditHistory() {
  const { t, dateLocale } = useI18n();
  const [days, setDays] = useState(90);
  const [action, setAction] = useState('');
  const [actor, setActor] = useState('');
  const [offset, setOffset] = useState(0);
  const [events, setEvents] = useState<AuditEvent[] | null>(null);
  const [filters, setFilters] = useState<AuditFilters>({ actions: [], actors: [] });
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setLoading(true); setError(null);
      const response = await adminApi.getAiAuditEvents({
        days, limit: PAGE_SIZE, offset,
        ...(action ? { action } : {}),
        ...(actor ? { actor_id: actor } : {}),
      });
      setEvents(response.data.events);
      setTotal(response.data.total);
      setFilters(response.data.filters);
    } catch (err: any) {
      setError(errorDetail(err, t('Không tải được lịch sử thay đổi AI.')));
    } finally {
      setLoading(false);
    }
  }, [action, actor, days, offset, t]);

  useEffect(() => { load(); }, [load]);

  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const page = Math.floor(offset / PAGE_SIZE) + 1;

  return (
    <Card variant="outlined" sx={{ mt: 3 }} data-testid="ai-audit-history">
      <CardContent sx={{ p: 2.5 }}>
        <Typography variant="h6">{t("Lịch sử thay đổi AI")}</Typography>
        <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 2 }}>
          {t("Ai đổi cấu hình gì, khi nào. Mỗi dòng lấy từ nhật ký kiểm toán (audit_events), nên nằm trong cùng chuỗi hash; thay đổi ngoài phạm vi AI không hiện ở đây.")}
        </Typography>

        <Box sx={{ display: 'flex', gap: 1.5, flexWrap: 'wrap', mb: 2 }}>
          <FormControl size="small" sx={{ minWidth: 200 }}>
            <InputLabel id="ai-audit-action-label">{t("Thao tác")}</InputLabel>
            <Select
              labelId="ai-audit-action-label"
              label={t("Thao tác")}
              value={action}
              onChange={event => { setAction(event.target.value); setOffset(0); }}
            >
              <MenuItem value="">{t("Tất cả thao tác")}</MenuItem>
              {filters.actions.map(code => (
                <MenuItem key={code} value={code}>{t(ACTION_LABELS[code] || code)}</MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 200 }}>
            <InputLabel id="ai-audit-actor-label">{t("Người thực hiện")}</InputLabel>
            <Select
              labelId="ai-audit-actor-label"
              label={t("Người thực hiện")}
              value={actor}
              onChange={event => { setActor(event.target.value); setOffset(0); }}
            >
              <MenuItem value="">{t("Tất cả người thực hiện")}</MenuItem>
              {filters.actors.map(item => (
                <MenuItem key={item.actor_user_id} value={item.actor_user_id}>
                  {item.actor_name || item.actor_user_id}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel id="ai-audit-days-label">{t("Khoảng thời gian")}</InputLabel>
            <Select
              labelId="ai-audit-days-label"
              label={t("Khoảng thời gian")}
              value={days}
              onChange={event => { setDays(Number(event.target.value)); setOffset(0); }}
            >
              {WINDOWS.map(value => <MenuItem key={value} value={value}>{t("{0} ngày", value)}</MenuItem>)}
            </Select>
          </FormControl>
        </Box>

        {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>{error}</Alert>}
        {loading && !events && <Box sx={{ textAlign: 'center', py: 3 }}><CircularProgress size={24} color="secondary" /></Box>}

        {events && events.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
            {t("Chưa có thay đổi nào trong khoảng đang xem.")}
          </Typography>
        )}

        {events && events.length > 0 && (
          // `tableLayout: fixed` + ẩn ba cột ở màn hẹp: bảng 6 cột không vừa
          // 340 px, và trước đây nó tràn ngang nên ba cột cuối nằm ngoài tầm
          // nhìn, còn cột "Chi tiết" bị bóp còn 55 px nên mỗi dòng cao 500 px.
          <Box sx={{ overflowX: 'auto' }}>
            <Table size="small" sx={{ tableLayout: 'fixed' }} aria-label={t("Lịch sử thay đổi AI")}>
              <TableHead>
                <TableRow>
                  <TableCell sx={{ width: { xs: 96, md: 150 } }}>{t("Thời điểm")}</TableCell>
                  <TableCell sx={{ width: 120, display: { xs: 'none', md: 'table-cell' } }}>{t("Người thực hiện")}</TableCell>
                  <TableCell>{t("Thao tác")}</TableCell>
                  <TableCell sx={{ width: 110, display: { xs: 'none', md: 'table-cell' } }}>{t("Đối tượng")}</TableCell>
                  <TableCell sx={{ width: 240, display: { xs: 'none', md: 'table-cell' } }}>{t("Chi tiết")}</TableCell>
                  <TableCell sx={{ width: 90, display: { xs: 'none', md: 'table-cell' } }}>{t("Kết quả")}</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {events.map(event => {
                  const actor = event.actor_name || event.actor_user_id || '—';
                  const action = t(ACTION_LABELS[event.action_type] || event.action_type);
                  const object = t(OBJECT_LABELS[event.object_type] || event.object_type);
                  const details = detailText(event.details);
                  return (
                    <TableRow key={event.event_id} sx={{ verticalAlign: 'top' }}>
                      {/* Ngày và giờ tách hai dòng: chuỗi đầy đủ rộng ~120 px và
                          tràn sang cột bên cạnh ở màn hẹp (đè lên tên thao tác). */}
                      <TableCell sx={{ verticalAlign: 'top' }}>
                        <Typography variant="caption" component="div" sx={{ whiteSpace: 'nowrap' }}>
                          {new Date(event.created_at).toLocaleDateString(dateLocale)}
                        </Typography>
                        <Typography variant="caption" component="div" color="text.secondary" sx={{ whiteSpace: 'nowrap' }}>
                          {new Date(event.created_at).toLocaleTimeString(dateLocale)}
                        </Typography>
                      </TableCell>
                      <TableCell sx={{ display: { xs: 'none', md: 'table-cell' }, wordBreak: 'break-word' }}>{actor}</TableCell>
                      <TableCell sx={{ wordBreak: 'break-word' }}>
                        {action}
                        {/* Màn hẹp: gộp người/đối tượng/chi tiết/kết quả vào một dòng
                            phụ để không phải cuộn ngang thì mới thấy "ai làm gì". */}
                        <Typography variant="caption" color="text.secondary" component="div" title={`${actor} · ${object}${details ? ` · ${details}` : ''}`}
                          sx={{ display: { xs: '-webkit-box', md: 'none' }, WebkitLineClamp: 3, WebkitBoxOrient: 'vertical', overflow: 'hidden', overflowWrap: 'anywhere' }}>
                          {actor} · {object}{details ? ` · ${details}` : ''}{event.outcome ? ` · ${event.outcome}` : ''}
                        </Typography>
                      </TableCell>
                      <TableCell sx={{ display: { xs: 'none', md: 'table-cell' }, wordBreak: 'break-word' }}>{object}</TableCell>
                      <TableCell sx={{ display: { xs: 'none', md: 'table-cell' } }}>
                        <Typography variant="caption" component="div" title={details || undefined}
                          sx={{ display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden', wordBreak: 'break-word' }}>
                          {details || '—'}
                        </Typography>
                      </TableCell>
                      <TableCell sx={{ display: { xs: 'none', md: 'table-cell' } }}>{event.outcome || '—'}</TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </Box>
        )}

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mt: 2, flexWrap: 'wrap' }}>
          <Button size="small" variant="outlined" disabled={loading || offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>{t("Trước")}</Button>
          <Button size="small" variant="outlined" disabled={loading || page >= pages}
            onClick={() => setOffset(offset + PAGE_SIZE)}>{t("Tiếp")}</Button>
          <Typography variant="caption" color="text.secondary" role="status" aria-live="polite">
            {t("Trang {0}/{1} · {2} thay đổi", page, pages, total)}
          </Typography>
          {loading && events && <Typography variant="caption" color="text.secondary">{t("Đang tải lại...")}</Typography>}
        </Box>
      </CardContent>
    </Card>
  );
}
