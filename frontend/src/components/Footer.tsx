import React from 'react';
import Link from 'next/link';

export function Footer() {
  return (
    <footer className="border-t border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#070709] mt-20 transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 lg:py-16">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8 lg:gap-12 mb-12">
          {/* Publication Identity */}
          <div className="md:col-span-2 space-y-4">
            <Link href="/" className="inline-block">
              <span className="font-serif text-2xl font-black tracking-tight text-zinc-900 dark:text-white">
                THE SYNTHESIS
              </span>
            </Link>
            <p className="text-sm text-zinc-600 dark:text-zinc-400 max-w-md leading-relaxed">
              An independent technical publication interrogating frontier artificial intelligence,
              high-throughput systems architecture, and the thermodynamics of synthetic computation.
            </p>
            <div className="text-xs text-zinc-600 dark:text-zinc-400">
              Published with editorial integrity. Built with Next.js, FastAPI, and PostgreSQL.
            </div>
          </div>

          {/* Quick Links */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-zinc-900 dark:text-zinc-100">
              Navigation
            </h4>
            <ul className="space-y-2 text-sm text-zinc-600 dark:text-zinc-400">
              <li>
                <Link href="/" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  Front Page
                </Link>
              </li>
              <li>
                <Link href="/blog" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  All Dispatches
                </Link>
              </li>
              <li>
                <Link href="/archive" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  Chronological Archive
                </Link>
              </li>
              <li>
                <Link href="/about" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  Editorial Colophon
                </Link>
              </li>
            </ul>
          </div>

          {/* Editorial / Admin Links */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-zinc-900 dark:text-zinc-100">
              Editorial Desk
            </h4>
            <ul className="space-y-2 text-sm text-zinc-600 dark:text-zinc-400">
              <li>
                <Link href="/admin" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  Editor Dashboard
                </Link>
              </li>
              <li>
                <Link href="/admin/articles/new" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  Draft New Article
                </Link>
              </li>
              <li>
                <Link href="/admin/categories" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  Manage Categories
                </Link>
              </li>
              <li>
                <Link href="/sitemap.xml" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
                  Sitemap XML
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="border-t border-zinc-200 dark:border-zinc-800 pt-8 flex flex-col sm:flex-row items-center justify-between text-xs text-zinc-600 dark:text-zinc-400 gap-4">
          <p>© {new Date().getFullYear()} The Synthesis Journal. All rights reserved.</p>
          <p className="flex items-center gap-1">
            <span>Crafted for high-density reading.</span>
          </p>
        </div>
      </div>
    </footer>
  );
}
