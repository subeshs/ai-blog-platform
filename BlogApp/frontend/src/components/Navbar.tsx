'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { ThemeToggle } from './ThemeToggle';
import { Menu, X, Shield, BookOpen, Archive, Info, Home, LogOut, User as UserIcon } from 'lucide-react';
import { cn } from '@/lib/utils';
import { api } from '@/lib/api';
import { User } from '@/types';

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [currentUser, setCurrentUser] = useState<User | null>(null);

  useEffect(() => {
    // Check if user is logged in
    const user = api.auth.getUser();
    setCurrentUser(user);
  }, [pathname]);

  const handleLogout = () => {
    api.auth.logout();
    setCurrentUser(null);
    router.push('/login');
  };

  const navLinks = [
    { href: '/', label: 'Home', icon: Home },
    { href: '/blog', label: 'Dispatches', icon: BookOpen },
    { href: '/archive', label: 'Archive', icon: Archive },
    { href: '/about', label: 'Colophon', icon: Info },
  ];

  const isAdmin = pathname.startsWith('/admin');

  return (
    <header className="sticky top-0 z-40 w-full border-b border-zinc-200 dark:border-zinc-800 bg-white/90 dark:bg-[#0b0b0d]/90 backdrop-blur-md">
      {/* Top micro bar */}
      <div className="border-b border-zinc-100 dark:border-zinc-900/80 px-4 py-1.5 text-[11px] uppercase tracking-widest text-zinc-600 dark:text-zinc-400 flex items-center justify-between max-w-7xl mx-auto">
        <span>Vol. I — Synthesized Intelligence & Systems</span>
        <div className="flex items-center gap-3">
          {currentUser ? (
            <div className="flex items-center gap-2.5">
              <span className="text-zinc-500 dark:text-zinc-400 lowercase font-mono hidden sm:inline">
                {currentUser.email}
              </span>
              <span className="text-zinc-300 dark:text-zinc-700 hidden sm:inline">|</span>
              <Link
                href="/admin"
                className={cn(
                  'inline-flex items-center gap-1.5 hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors',
                  isAdmin && 'font-semibold text-zinc-900 dark:text-zinc-100'
                )}
              >
                <Shield className="w-3 h-3 text-amber-500" />
                <span>Admin Suite</span>
              </Link>
              <span className="text-zinc-300 dark:text-zinc-700">|</span>
              <button
                onClick={handleLogout}
                className="inline-flex items-center gap-1 text-red-600 hover:text-red-700 dark:text-red-400 hover:underline cursor-pointer"
                title="Sign out of editor session"
              >
                <LogOut className="w-3 h-3" />
                <span>Logout</span>
              </button>
            </div>
          ) : (
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors"
            >
              <Shield className="w-3 h-3 text-zinc-400" />
              <span>Editor Sign In</span>
            </Link>
          )}
        </div>
      </div>

      {/* Main Masthead Bar */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <div className="flex items-center gap-8">
          <Link href="/" className="group flex items-baseline gap-2">
            <span className="font-serif text-2xl sm:text-3xl font-black tracking-tight text-zinc-900 dark:text-white group-hover:text-zinc-600 dark:group-hover:text-zinc-300 transition-colors">
              THE SYNTHESIS
            </span>
            <span className="text-[10px] uppercase font-bold tracking-widest px-1.5 py-0.5 rounded bg-zinc-900 text-white dark:bg-white dark:text-zinc-900">
              AI JOURNAL
            </span>
          </Link>

          {/* Desktop Navigation */}
          <nav className="hidden md:flex items-center space-x-1 lg:space-x-2 text-sm font-medium">
            {navLinks.map((link) => {
              const isActive =
                link.href === '/'
                  ? pathname === '/'
                  : pathname.startsWith(link.href);
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className={cn(
                    'px-3 py-1.5 rounded-md transition-colors',
                    isActive
                      ? 'text-zinc-900 dark:text-white bg-zinc-100 dark:bg-zinc-800/80 font-semibold'
                      : 'text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100 hover:bg-zinc-50 dark:hover:bg-zinc-800/40'
                  )}
                >
                  {link.label}
                </Link>
              );
            })}
          </nav>
        </div>

        {/* Right Action Items */}
        <div className="flex items-center gap-2">
          <ThemeToggle />

          {/* Mobile Menu Button */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-2 rounded-lg text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100 hover:bg-zinc-100 dark:hover:bg-zinc-800 focus:outline-none"
            aria-label="Toggle mobile menu"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Mobile dropdown */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#0b0b0d] px-4 pt-2 pb-4 space-y-1">
          {navLinks.map((link) => {
            const Icon = link.icon;
            const isActive =
              link.href === '/'
                ? pathname === '/'
                : pathname.startsWith(link.href);
            return (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setMobileMenuOpen(false)}
                className={cn(
                  'flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium',
                  isActive
                    ? 'bg-zinc-100 text-zinc-900 dark:bg-zinc-800 dark:text-white'
                    : 'text-zinc-600 hover:bg-zinc-50 dark:text-zinc-400 dark:hover:bg-zinc-800/50'
                )}
              >
                <Icon className="w-4 h-4" />
                {link.label}
              </Link>
            );
          })}
          {currentUser ? (
            <div className="pt-2 border-t border-zinc-200 dark:border-zinc-800 space-y-1">
              <div className="px-3 py-1.5 text-xs text-zinc-500 font-mono flex items-center justify-between">
                <span>Signed in as:</span>
                <span className="font-semibold text-zinc-800 dark:text-zinc-200">{currentUser.email}</span>
              </div>
              <Link
                href="/admin"
                onClick={() => setMobileMenuOpen(false)}
                className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-amber-600 dark:text-amber-400 hover:bg-amber-50 dark:hover:bg-amber-950/40"
              >
                <Shield className="w-4 h-4" />
                Admin Suite
              </Link>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  handleLogout();
                }}
                className="w-full flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/40 cursor-pointer"
              >
                <LogOut className="w-4 h-4" />
                Sign Out
              </button>
            </div>
          ) : (
            <Link
              href="/login"
              onClick={() => setMobileMenuOpen(false)}
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-zinc-600 dark:text-zinc-400 hover:bg-zinc-50 dark:hover:bg-zinc-800/40"
            >
              <Shield className="w-4 h-4" />
              Editor Sign In
            </Link>
          )}
        </div>
      )}
    </header>
  );
}
