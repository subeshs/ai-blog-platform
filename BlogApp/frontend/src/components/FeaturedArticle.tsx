import React from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { Clock, Calendar, ArrowRight, Sparkles } from 'lucide-react';
import { Article } from '@/types';
import { formatDate, formatReadingTime } from '@/lib/utils';
import { Badge } from '@/components/ui/Badge';

interface FeaturedArticleProps {
  article: Article;
}

export function FeaturedArticle({ article }: FeaturedArticleProps) {
  return (
    <section className="relative overflow-hidden rounded-3xl border border-zinc-200 dark:border-zinc-800 bg-zinc-900 text-white shadow-2xl transition-all">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-0 min-h-[440px]">
        {/* Left Editorial Narrative */}
        <div className="lg:col-span-7 p-8 sm:p-12 lg:p-14 flex flex-col justify-between z-10">
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              <span className="inline-flex items-center gap-1 text-xs uppercase tracking-widest font-bold text-amber-400 bg-amber-400/10 px-2.5 py-1 rounded-full border border-amber-400/20">
                <Sparkles className="w-3 h-3" /> Featured Dispatch
              </span>
              {article.category && (
                <Link href={`/category/${article.category.slug}`}>
                  <Badge variant="outline" className="text-zinc-300 border-zinc-700 hover:border-zinc-500">
                    {article.category.name}
                  </Badge>
                </Link>
              )}
            </div>

            <Link href={`/blog/${article.slug}`} className="block group">
              <h2 className="font-serif text-2xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-white leading-tight group-hover:text-zinc-300 transition-colors">
                {article.title}
              </h2>
            </Link>

            {article.excerpt && (
              <p className="text-zinc-300 text-base sm:text-lg leading-relaxed max-w-xl font-light line-clamp-3">
                {article.excerpt}
              </p>
            )}
          </div>

          <div className="pt-8 mt-6 border-t border-zinc-800 flex flex-wrap items-center justify-between gap-4 text-xs sm:text-sm text-zinc-400">
            <div className="flex items-center gap-4">
              <span className="flex items-center gap-1.5">
                <Calendar className="w-4 h-4 text-zinc-500" />
                <time dateTime={article.published_at || article.created_at}>
                  {formatDate(article.published_at || article.created_at)}
                </time>
              </span>
              <span>•</span>
              <span className="flex items-center gap-1.5 font-mono">
                <Clock className="w-4 h-4 text-zinc-500" />
                {formatReadingTime(article.reading_time_minutes)}
              </span>
            </div>

            <Link
              href={`/blog/${article.slug}`}
              className="inline-flex items-center gap-2 font-medium text-white bg-white/10 hover:bg-white/20 border border-white/20 px-4 py-2 rounded-xl transition-colors backdrop-blur-sm"
            >
              Read full dispatch <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>

        {/* Right Hero Visual */}
        <div className="lg:col-span-5 relative min-h-[260px] lg:min-h-full overflow-hidden bg-zinc-950">
          {article.hero_image_url ? (
            <>
              <Image
                src={article.hero_image_url}
                alt={article.hero_image_alt || article.title}
                fill
                priority
                className="object-cover opacity-90 hover:scale-105 transition-transform duration-700 ease-out"
                sizes="(max-width: 1024px) 100vw, 45vw"
              />
              <div className="absolute inset-0 bg-gradient-to-t lg:bg-gradient-to-r from-zinc-900 via-transparent to-transparent opacity-90 lg:opacity-60" />
            </>
          ) : (
            <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-zinc-800 to-zinc-950">
              <span className="font-serif text-6xl text-zinc-800">THE JOURNAL</span>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
