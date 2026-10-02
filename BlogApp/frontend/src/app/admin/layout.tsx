'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import {
  LayoutDashboard,
  FileText,
  PlusCircle,
  FolderTree,
  ExternalLink,
  Shield,
  LogOut,
  User as UserIcon,
  Users,
  Sparkles,
  Bell,
  CheckCheck,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { api } from '@/lib/api';
import { User } from '@/types';

interface AdminNotification {
  id: string;
  title: string;
  message: string;
  type: string;
  timestamp: string;
  link: string;
}

const AI_SERVICE_URL = process.env.NEXT_PUBLIC_AI_SERVICE_URL || 'http://localhost:8001';

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);

  // In-app Notifications State
  const [notifications, setNotifications] = useState<AdminNotification[]>([]);
  const [unreadCount, setUnreadCount] = useState<number>(0);
  const [showNotifications, setShowNotifications] = useState<boolean>(false);

  const fetchNotifications = async () => {
    try {
      const res = await fetch(`${AI_SERVICE_URL}/api/scheduler/notifications?limit=8`);
      if (res.ok) {
        const data: AdminNotification[] = await res.json();
        setNotifications(data);
        // Only count notifications from the last 24h as active unread if not viewed
        setUnreadCount(data.length);
      }
    } catch {
      // Quiet fail if service is offline
    }
  };

  useEffect(() => {
    fetchNotifications();
    const interval = setInterval(fetchNotifications, 30000); // 30s gentle poll
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    // Check local token presence
    if (!api.auth.isAuthenticated()) {
      router.replace(`/login?redirect=${encodeURIComponent(pathname)}`);
      return;
    }

    const cachedUser = api.auth.getUser();
    if (cachedUser) {
      setCurrentUser(cachedUser);
    }

    // Always validate token with backend /api/auth/me
    api.auth
      .getMe()
      .then((fetchedUser) => {
        setCurrentUser(fetchedUser);
        setIsCheckingAuth(false);
      })
      .catch(() => {
        api.auth.logout();
        router.replace(`/login?redirect=${encodeURIComponent(pathname)}`);
      });
  }, [pathname, router]);

  const handleLogout = () => {
    api.auth.logout();
    router.replace('/login');
  };

  const navigation = [
    { name: 'Dashboard', href: '/admin', icon: LayoutDashboard, exact: true },
    { name: 'Articles', href: '/admin/articles', icon: FileText, exact: false },
    { name: 'AI Studio', href: '/admin/ai', icon: Sparkles, exact: true },
    { name: 'New Dispatch', href: '/admin/articles/new', icon: PlusCircle, exact: true },
    { name: 'Categories & Tags', href: '/admin/categories', icon: FolderTree, exact: true },
    { name: 'Users & Staff', href: '/admin/users', icon: Users, exact: true },
  ];

  if (isCheckingAuth) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-3 text-stone-500">
          <div className="w-8 h-8 border-2 border-stone-300 border-t-amber-600 rounded-full animate-spin" />
          <p className="text-xs uppercase tracking-widest font-mono">Verifying Editorial Access...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col lg:flex-row gap-8 py-2">
      {/* Admin Sidebar */}
      <aside className="w-full lg:w-64 flex-shrink-0">
        <div className="border border-zinc-200 dark:border-zinc-800 rounded-2xl bg-zinc-50/50 dark:bg-[#111114] p-5 space-y-6">
          <div className="flex items-center justify-between pb-4 border-b border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 relative">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-stone-900 dark:bg-stone-100 text-white dark:text-stone-900 flex items-center justify-center font-bold shadow-xs">
                <Shield className="w-4 h-4" />
              </div>
              <div>
                <h2 className="font-serif font-bold text-sm">Editorial Desk</h2>
                <p className="text-[11px] text-zinc-500 font-mono">Guarded Control</p>
              </div>
            </div>

            {/* Notification Bell Button */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setShowNotifications(!showNotifications);
                  if (!showNotifications) setUnreadCount(0);
                }}
                className="relative p-1.5 rounded-lg text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 hover:bg-zinc-200/60 dark:hover:bg-zinc-800 transition-colors cursor-pointer"
                title="Notifications"
                aria-label="View recent discovery alerts"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-purple-600 text-[9px] font-bold text-white shadow-xs animate-pulse">
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
              </button>

              {/* Notification Popover Dropdown */}
              {showNotifications && (
                <div className="absolute left-0 lg:left-auto lg:right-0 mt-2 w-80 rounded-2xl bg-white dark:bg-[#18181b] border border-zinc-200 dark:border-zinc-700 shadow-xl z-50 overflow-hidden animate-in fade-in zoom-in-95 duration-150">
                  <div className="px-4 py-3 border-b border-zinc-100 dark:border-zinc-800 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Sparkles className="w-3.5 h-3.5 text-purple-600" />
                      <span className="text-xs font-bold text-zinc-900 dark:text-zinc-100 uppercase tracking-wider">
                        Discovery Alerts
                      </span>
                    </div>
                    {notifications.length > 0 && (
                      <button
                        onClick={() => setNotifications([])}
                        className="text-[10px] text-zinc-500 hover:text-zinc-800 dark:hover:text-zinc-300 flex items-center gap-1 cursor-pointer"
                      >
                        <CheckCheck className="w-3 h-3" />
                        Clear
                      </button>
                    )}
                  </div>

                  <div className="max-h-72 overflow-y-auto divide-y divide-zinc-100 dark:divide-zinc-800">
                    {notifications.length === 0 ? (
                      <div className="p-6 text-center text-xs text-zinc-500">
                        No recent alerts. Discovery runs and notifications will appear here.
                      </div>
                    ) : (
                      notifications.map((n) => (
                        <Link
                          key={n.id}
                          href={n.link || '/admin/ai'}
                          onClick={() => setShowNotifications(false)}
                          className="block p-3.5 hover:bg-zinc-50 dark:hover:bg-zinc-800/60 transition-colors"
                        >
                          <div className="flex items-start gap-2">
                            <span className="mt-1 h-2 w-2 rounded-full bg-purple-500 flex-shrink-0" />
                            <div className="space-y-0.5">
                              <p className="text-xs font-semibold text-zinc-900 dark:text-zinc-100">
                                {n.title}
                              </p>
                              <p className="text-[11px] text-zinc-500 leading-snug line-clamp-2">
                                {n.message}
                              </p>
                              {n.timestamp && (
                                <p className="text-[10px] text-zinc-400 font-mono pt-0.5">
                                  {new Date(n.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                </p>
                              )}
                            </div>
                          </div>
                        </Link>
                      ))
                    )}
                  </div>

                  <div className="p-2 border-t border-zinc-100 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/50 text-center">
                    <Link
                      href="/admin/ai"
                      onClick={() => setShowNotifications(false)}
                      className="text-[11px] font-semibold text-purple-600 dark:text-purple-400 hover:underline"
                    >
                      Open AI Web Studio &rarr;
                    </Link>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Logged in User info */}
          {currentUser && (
            <div className="px-3.5 py-3 rounded-xl bg-stone-200/60 dark:bg-stone-800/60 border border-stone-300/60 dark:border-stone-700/60 text-xs">
              <div className="flex items-center justify-between mb-1.5">
                <div className="flex items-center gap-1.5 text-stone-500 dark:text-stone-400">
                  <UserIcon className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
                  <span className="font-semibold uppercase tracking-wider text-[10px]">Active Editor</span>
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="text-[11px] font-semibold text-red-600 hover:text-red-700 dark:text-red-400 flex items-center gap-1 hover:underline cursor-pointer"
                  title="Sign out of editor session"
                >
                  <LogOut className="w-3 h-3" />
                  <span>Logout</span>
                </button>
              </div>
              <div className="font-mono text-stone-900 dark:text-stone-100 truncate font-semibold">
                {currentUser.email}
              </div>
              <div className="text-[10px] text-stone-500 dark:text-stone-400 uppercase tracking-wider mt-0.5">
                Role: <span className="font-semibold text-stone-700 dark:text-stone-300">{currentUser.role}</span>
              </div>
            </div>
          )}

          <nav className="space-y-1">
            {navigation.map((item) => {
              const isActive = item.exact
                ? pathname === item.href
                : pathname.startsWith(item.href) && item.href !== '/admin';
              const Icon = item.icon;

              return (
                <Link
                  key={item.name}
                  href={item.href}
                  className={cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-zinc-900 text-white dark:bg-white dark:text-zinc-900 font-semibold shadow-xs'
                      : 'text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100 hover:bg-zinc-200/50 dark:hover:bg-zinc-800/60'
                  )}
                >
                  <Icon className="w-4 h-4" />
                  {item.name}
                </Link>
              );
            })}
          </nav>

          <div className="pt-4 border-t border-zinc-200 dark:border-zinc-800 space-y-2">
            <Link
              href="/"
              target="_blank"
              className="flex items-center justify-between text-xs font-medium text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200 px-3 py-2 rounded-lg hover:bg-zinc-200/40 dark:hover:bg-zinc-800/40 transition-colors"
            >
              <span>View Live Website</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </Link>

            <button
              onClick={handleLogout}
              className="w-full flex items-center justify-between text-xs font-medium text-red-600 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 px-3 py-2 rounded-lg hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
            >
              <span>Sign Out</span>
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Admin Content Area */}
      <section className="flex-1 min-w-0">
        {children}
      </section>
    </div>
  );
}
