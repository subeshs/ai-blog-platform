'use client';

import React, { useState, useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { api } from '@/lib/api';

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const redirectUrl = searchParams.get('redirect') || '/admin';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // If already logged in, redirect immediately
  useEffect(() => {
    if (api.auth.isAuthenticated()) {
      router.replace(redirectUrl);
    }
  }, [router, redirectUrl]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      await api.auth.login({ email, password });
      router.replace(redirectUrl);
    } catch (err: any) {
      setError(err.message || 'Authentication failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleFillDemo = () => {
    setEmail('admin@journal.io');
    setPassword('admin12345');
    setError(null);
  };

  return (
    <div className="bg-white dark:bg-stone-900 py-8 px-6 shadow-sm sm:rounded-xl sm:px-10 border border-stone-200 dark:border-stone-800">
      {error && (
        <div className="mb-6 p-4 rounded-lg bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900/50 text-red-700 dark:text-red-400 text-sm flex items-start gap-2">
          <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span>{error}</span>
        </div>
      )}

      <form className="space-y-5" onSubmit={handleSubmit}>
        <div>
          <label
            htmlFor="email"
            className="block text-xs font-semibold uppercase tracking-wider text-stone-700 dark:text-stone-300 mb-1"
          >
            Editorial Email
          </label>
          <div className="mt-1">
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="admin@journal.io"
              className="block w-full rounded-lg border border-stone-300 dark:border-stone-700 bg-white dark:bg-stone-800 px-3.5 py-2.5 text-stone-900 dark:text-stone-100 placeholder-stone-400 dark:placeholder-stone-500 focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-500 text-sm transition-colors"
            />
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-1">
            <label
              htmlFor="password"
              className="block text-xs font-semibold uppercase tracking-wider text-stone-700 dark:text-stone-300"
            >
              Secret Key / Password
            </label>
          </div>
          <div className="mt-1">
            <input
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="block w-full rounded-lg border border-stone-300 dark:border-stone-700 bg-white dark:bg-stone-800 px-3.5 py-2.5 text-stone-900 dark:text-stone-100 placeholder-stone-400 dark:placeholder-stone-500 focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-500 text-sm transition-colors"
            />
          </div>
        </div>

        <div>
          <button
            type="submit"
            disabled={loading}
            className="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm font-medium text-white bg-stone-900 dark:bg-stone-100 dark:text-stone-900 hover:bg-stone-800 dark:hover:bg-white focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-stone-900 dark:focus:ring-offset-stone-900 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? (
              <div className="flex items-center gap-2">
                <svg className="animate-spin h-4 w-4 text-current" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                <span>Authenticating...</span>
              </div>
            ) : (
              'Enter Editorial Suite'
            )}
          </button>
        </div>
      </form>

      <div className="mt-6 pt-6 border-t border-stone-100 dark:border-stone-800/80">
        <div className="rounded-lg bg-stone-50 dark:bg-stone-800/50 p-3.5 border border-stone-200/70 dark:border-stone-700/50">
          <div className="flex items-center justify-between text-xs text-stone-500 dark:text-stone-400 mb-2">
            <span className="font-semibold uppercase tracking-wider">Default Credentials</span>
            <button
              type="button"
              onClick={handleFillDemo}
              className="text-amber-600 dark:text-amber-400 hover:underline font-medium"
            >
              Auto-fill
            </button>
          </div>
          <div className="space-y-1 text-xs font-mono text-stone-700 dark:text-stone-300">
            <div className="flex justify-between">
              <span className="text-stone-400 dark:text-stone-500">Email:</span>
              <span>admin@journal.io</span>
            </div>
            <div className="flex justify-between">
              <span className="text-stone-400 dark:text-stone-500">Password:</span>
              <span>admin12345</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <div className="min-h-screen bg-stone-50 dark:bg-stone-950 text-stone-900 dark:text-stone-100 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <div className="text-center">
          <Link
            href="/"
            className="inline-block font-serif text-3xl font-bold tracking-tight hover:opacity-80 transition-opacity"
          >
            JOURNAL<span className="text-amber-600 dark:text-amber-500">.</span>
          </Link>
          <h2 className="mt-4 font-serif text-2xl font-semibold tracking-tight">
            Editorial Access
          </h2>
          <p className="mt-2 text-sm text-stone-600 dark:text-stone-400">
            Sign in to manage dispatches, categories, and editorial releases.
          </p>
        </div>

        <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
          <Suspense
            fallback={
              <div className="bg-white dark:bg-stone-900 py-12 px-6 shadow-sm sm:rounded-xl sm:px-10 border border-stone-200 dark:border-stone-800 flex justify-center">
                <div className="w-6 h-6 border-2 border-stone-300 border-t-amber-600 rounded-full animate-spin" />
              </div>
            }
          >
            <LoginForm />
          </Suspense>

          <div className="mt-6 text-center">
            <Link
              href="/"
              className="text-xs text-stone-500 hover:text-stone-800 dark:hover:text-stone-300 transition-colors"
            >
              ← Return to Public Journal
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
