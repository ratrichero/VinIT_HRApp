'use client';

import { useI18n } from '@/i18n/I18nProvider';
import LanguageSwitcher from '@/i18n/LanguageSwitcher';

import * as React from 'react';
import { useState } from 'react';
import { AppBar, Avatar, Badge, Box, Divider, IconButton, Menu, MenuItem, Toolbar, Tooltip, Typography } from '@mui/material';
import MenuIcon from '@mui/icons-material/Menu';
import NotificationsActiveIcon from '@mui/icons-material/NotificationsActive';
import KeyIcon from '@mui/icons-material/Key';
import LogoutIcon from '@mui/icons-material/Logout';
import { useRouter } from 'next/navigation';
import { DRAWER_WIDTH, DRAWER_WIDTH_COLLAPSED } from './Sidebar';
import NotificationBell from './NotificationBell';

const APPBAR_HEIGHT = 64;

interface HeaderProps {
  onOpenMenu: () => void;
  profile?: { display_name?: string; email?: string } | null;
  /** Số việc đang chờ, để việc mới không chỉ hiện khi HR tự mở dashboard. */
  workCount?: number | null;
  /** Menu trái đang thu gọn: header phải rộng ra đúng phần menu trả lại. */
  sidebarCollapsed?: boolean;
}

export default function Header({ onOpenMenu, profile, workCount, sidebarCollapsed = false }: HeaderProps) {
  const { t } = useI18n();
  const [anchor, setAnchor] = useState<HTMLElement | null>(null);
  const router = useRouter();

  const handleLogout = () => {
    localStorage.removeItem('hra_access_token');
    setAnchor(null);
    router.replace('/');
  };
  const name = profile?.display_name || profile?.email || t("Tài khoản");
  return (
    <AppBar position="fixed" sx={{ height: APPBAR_HEIGHT,
      width: { xs: '100%', md: `calc(100% - ${sidebarCollapsed ? DRAWER_WIDTH_COLLAPSED : DRAWER_WIDTH}px)` },
      ml: { md: `${sidebarCollapsed ? DRAWER_WIDTH_COLLAPSED : DRAWER_WIDTH}px` },
      transition: 'width .2s ease, margin-left .2s ease',
      zIndex: theme => theme.zIndex.drawer + 1, backgroundColor: '#0A2B57', boxShadow: '0 1px 3px rgba(0,0,0,.1)' }}>
      <Toolbar sx={{ minHeight: `${APPBAR_HEIGHT}px !important`, gap: 1.5 }}>
        <IconButton color="inherit" onClick={onOpenMenu} aria-label={t("Mở menu điều hướng")} edge="start" sx={{ display: { xs: 'inline-flex', md: 'none' } }}><MenuIcon /></IconButton>
        <Box sx={{ flexGrow: 1, minWidth: 0 }}>
          {/* noWrap: ở 390 px, tiêu đề dài bị vẽ đè lên các nút bên phải; cắt
              bằng ellipsis để thấy nó ngắn đi thay vì mất chữ. */}
          <Typography variant="body2" noWrap sx={{ color: '#fff', fontWeight: 700 }}>HR Resource Workspace</Typography>
        </Box>
        {typeof workCount === 'number' && workCount > 0 && (
          <Tooltip title={t('{0} việc cần làm', workCount)}>
            <IconButton
              color="inherit"
              data-testid="work-queue-badge"
              aria-label={t('{0} việc cần làm', workCount)}
              onClick={() => router.push('/dashboard#work-queue')}
            >
              <Badge badgeContent={workCount > 99 ? '99+' : workCount} color="error">
                <NotificationsActiveIcon />
              </Badge>
            </IconButton>
          </Tooltip>
        )}
        <NotificationBell />
        <LanguageSwitcher light />
        <Tooltip title={t("Tài khoản")}>
          <IconButton onClick={event => setAnchor(event.currentTarget)} aria-label={t("Mở menu tài khoản")} aria-haspopup="menu" aria-expanded={!!anchor}>
            <Avatar sx={{ width: 36, height: 36, backgroundColor: '#C72127', fontSize: 14, fontWeight: 700 }}>{name.charAt(0).toUpperCase()}</Avatar>
          </IconButton>
        </Tooltip>
      </Toolbar>
      <Menu anchorEl={anchor} open={!!anchor} onClose={() => setAnchor(null)}
        anchorOrigin={{ horizontal: 'right', vertical: 'bottom' }} transformOrigin={{ horizontal: 'right', vertical: 'top' }}
        PaperProps={{ sx: { mt: 1, minWidth: 220, borderRadius: 2 } }}>
        <Box sx={{ px: 2, py: 1 }}><Typography variant="body2" fontWeight={700}>{name}</Typography>
          {profile?.email && <Typography variant="caption" color="text.secondary">{profile.email}</Typography>}</Box>
        <Divider />
        <MenuItem onClick={() => { setAnchor(null); router.push('/change-password'); }} sx={{ gap: 1 }}><KeyIcon fontSize="small" />{t("Đổi mật khẩu")}</MenuItem>
        <MenuItem onClick={handleLogout} sx={{ gap: 1, color: 'error.main' }}><LogoutIcon fontSize="small" />{t("Đăng xuất")}</MenuItem>
      </Menu>
    </AppBar>
  );
}

export { APPBAR_HEIGHT };
