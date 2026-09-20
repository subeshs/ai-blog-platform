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
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { api } from '@/lib/api';
import { User } from '@/types';

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);

  useEffect(() => {
    // Check local token presence
    if (!api.auth.isAuthenticated()) {
      router.replace(`/login?redirect=${encodeURIComponent(pathname)}`);
      return;
    }

    const user = api.auth.getUser();
    if (user) {
      setCurrentUser(user);
      setIsCheckingAuth(false);
    } else {
      // Validate with backend /api/auth/me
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
    }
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
          <div className="flex items-center gap-2.5 pb-4 border-b border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100">
            <div className="w-8 h-8 rounded-lg bg-stone-900 dark:bg-stone-100 text-white dark:text-stone-900 flex items-center justify-center font-bold">
              <Shield className="w-4 h-4" />
            </div>
            <div>
              <h2 className="font-serif font-bold text-sm">Editorial Desk</h2>
              <p className="text-[11px] text-zinc-500 font-mono">Guarded Control Panel</p>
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
