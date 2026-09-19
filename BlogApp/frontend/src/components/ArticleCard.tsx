import React from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { Clock, Calendar, ArrowRight } from 'lucide-react';
import { Article } from '@/types';
import { formatDate, formatReadingTime } from '@/lib/utils';
import { Badge } from '@/components/ui/Badge';

interface ArticleCardProps {
  article: Article;
  layout?: 'standard' | 'compact' | 'horizontal';
}

export function ArticleCard({ article, layout = 'standard' }: ArticleCardProps) {
  if (layout === 'horizontal') {
    return (
      <article className="group flex flex-col md:flex-row gap-6 items-start justify-between py-6 border-b border-zinc-200 dark:border-zinc-800/80 transition-colors">
        <div className="flex-1 space-y-3">
          <div className="flex items-center gap-3 text-xs text-zinc-600 dark:text-zinc-400">
            {article.category && (
              <Link href={`/category/${article.category.slug}`}>
                <Badge variant="accent" size="sm" className="hover:bg-indigo-100 dark:hover:bg-indigo-900 transition-colors">
                  {article.category.name}
                </Badge>
              </Link>
            )}
            <span className="flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5" />
              <time dateTime={article.published_at || article.created_at}>
                {formatDate(article.published_at || article.created_at)}
              </time>
            </span>
            <span>•</span>
            <span className="flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" />
              {formatReadingTime(article.reading_time_minutes)}
            </span>
          </div>

          <Link href={`/blog/${article.slug}`} className="block group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
            <h3 className="font-serif text-xl sm:text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100 leading-snug">
              {article.title}
            </h3>
          </Link>

          {article.excerpt && (
            <p className="text-sm text-zinc-600 dark:text-zinc-400 line-clamp-2 leading-relaxed">
              {article.excerpt}
            </p>
          )}

          <div className="flex items-center gap-2 pt-1">
            <Link
              href={`/blog/${article.slug}`}
              className="inline-flex items-center gap-1 text-xs font-semibold text-zinc-900 dark:text-zinc-100 group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors"
            >
              Read full analysis <ArrowRight className="w-3 h-3 group-hover:translate-x-1 transition-transform" />
            </Link>
          </div>
        </div>

        {article.hero_image_url && (
          <div className="relative w-full md:w-56 h-36 flex-shrink-0 rounded-xl overflow-hidden bg-zinc-100 dark:bg-zinc-800">
            <Image
              src={article.hero_image_url}
              alt={article.hero_image_alt || article.title}
              fill
              className="object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
              sizes="(max-width: 768px) 100vw, 224px"
            />
          </div>
        )}
      </article>
    );
  }

  return (
    <article className="group flex flex-col justify-between h-full bg-white dark:bg-[#111114] border border-zinc-200 dark:border-zinc-800/80 rounded-2xl overflow-hidden hover:shadow-xl hover:border-zinc-300 dark:hover:border-zinc-700 transition-all duration-300">
      <div>
        {article.hero_image_url ? (
          <div className="relative w-full h-48 bg-zinc-100 dark:bg-zinc-800 overflow-hidden">
            <Image
              src={article.hero_image_url}
              alt={article.hero_image_alt || article.title}
              fill
              className="object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
              sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
            />
          </div>
        ) : (
          <div className="h-3 bg-gradient-to-r from-zinc-200 to-zinc-300 dark:from-zinc-800 dark:to-zinc-700" />
        )}

        <div className="p-6 space-y-3">
          <div className="flex items-center justify-between text-xs text-zinc-600 dark:text-zinc-400">
            {article.category ? (
              <Link href={`/category/${article.category.slug}`}>
                <Badge variant="accent" size="sm">
                  {article.category.name}
                </Badge>
              </Link>
            ) : (
              <span />
            )}
            <span className="flex items-center gap-1 font-mono">
              <Clock className="w-3 h-3" />
              {formatReadingTime(article.reading_time_minutes)}
            </span>
          </div>

          <Link href={`/blog/${article.slug}`} className="block group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
            <h3 className="font-serif text-lg font-bold tracking-tight text-zinc-900 dark:text-zinc-100 line-clamp-2 leading-snug">
              {article.title}
            </h3>
          </Link>

          {article.excerpt && (
            <p className="text-sm text-zinc-600 dark:text-zinc-400 line-clamp-3 leading-relaxed">
              {article.excerpt}
            </p>
          )}
        </div>
      </div>

      <div className="p-6 pt-0 mt-auto border-t border-zinc-100 dark:border-zinc-900/60 pt-4 flex items-center justify-between text-xs text-zinc-600 dark:text-zinc-400">
        <time dateTime={article.published_at || article.created_at}>
          {formatDate(article.published_at || article.created_at)}
        </time>
        <Link
          href={`/blog/${article.slug}`}
          className="inline-flex items-center gap-1 font-semibold text-zinc-900 dark:text-zinc-100 group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors"
        >
          Read <ArrowRight className="w-3 h-3 group-hover:translate-x-0.5 transition-transform" />
        </Link>
      </div>
    </article>
  );
}
