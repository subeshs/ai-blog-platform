import React from 'react';
import Link from 'next/link';
import { api } from '@/lib/api';
import { formatDate, formatReadingTime } from '@/lib/utils';
import { Archive, Calendar, ArrowRight } from 'lucide-react';
import { EmptyState } from '@/components/ui/EmptyState';

export const revalidate = 60;

export const metadata = {
  title: 'Chronological Archive',
  description: 'Complete chronological history of all dispatches published in The Synthesis.',
};

export default async function ArchivePage() {
  let archiveData: any[] = [];

  try {
    archiveData = await api.getArchive();
  } catch (error) {
    console.error('Failed to load archive:', error);
  }

  return (
    <div className="max-w-4xl mx-auto space-y-12">
      {/* Header */}
      <div className="border-b border-zinc-200 dark:border-zinc-800 pb-8 space-y-3">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">
          <Archive className="w-4 h-4" />
          <span>Chronological Index</span>
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
          Publication Archive
        </h1>
        <p className="text-zinc-600 dark:text-zinc-400 text-base sm:text-lg max-w-2xl">
          A temporal record of all published research, essays, and technical analyses grouped by year and month.
        </p>
      </div>

      {/* Archive Groups */}
      {archiveData.length > 0 ? (
        <div className="space-y-16">
          {archiveData.map((yearGroup) => (
            <section key={yearGroup.year} className="space-y-8">
              {/* Year Header */}
              <div className="flex items-baseline gap-4 border-b-2 border-zinc-900 dark:border-zinc-100 pb-2">
                <h2 className="font-serif text-3xl sm:text-4xl font-black text-zinc-900 dark:text-zinc-100">
                  {yearGroup.year}
                </h2>
                <span className="text-xs uppercase font-mono tracking-wider text-zinc-500">
                  {yearGroup.count} {yearGroup.count === 1 ? 'Dispatch' : 'Dispatches'}
                </span>
              </div>

              {/* Months */}
              <div className="space-y-10 pl-2 sm:pl-6">
                {yearGroup.months.map((monthGroup: any) => (
                  <div key={monthGroup.month_number} className="space-y-4">
                    <div className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-zinc-700 dark:text-zinc-300">
                      <Calendar className="w-4 h-4 text-indigo-500" />
                      <span>{monthGroup.month_name}</span>
                      <span className="text-xs text-zinc-400 font-mono font-normal">
                        ({monthGroup.count})
                      </span>
                    </div>

                    <div className="divide-y divide-zinc-200 dark:divide-zinc-800/80 border-l border-zinc-200 dark:border-zinc-800 pl-4 sm:pl-6">
                      {monthGroup.articles.map((article: any) => (
                        <div
                          key={article.id}
                          className="py-3 flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 group"
                        >
                          <div className="space-y-1">
                            <Link
                              href={`/blog/${article.slug}`}
                              className="font-serif text-base sm:text-lg font-bold text-zinc-900 dark:text-zinc-100 group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors"
                            >
                              {article.title}
                            </Link>
                            {article.category && (
                              <div className="text-xs text-zinc-500">
                                In {article.category.name}
                              </div>
                            )}
                          </div>

                          <div className="flex items-center gap-3 text-xs text-zinc-400 font-mono flex-shrink-0">
                            <span>{formatDate(article.published_at || article.created_at)}</span>
                            <span>•</span>
                            <span>{formatReadingTime(article.reading_time_minutes)}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ))}
        </div>
      ) : (
        <EmptyState
          title="Archive is currently empty"
          description="There are no published articles recorded in the archive yet."
          actionLabel="Explore Home"
          actionHref="/"
        />
      )}
    </div>
  );
}
