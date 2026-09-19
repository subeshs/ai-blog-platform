import React from 'react';
import { notFound } from 'next/navigation';
import Image from 'next/image';
import Link from 'next/link';
import type { Metadata } from 'next';
import { api } from '@/lib/api';
import { formatDate, formatReadingTime } from '@/lib/utils';
import { MarkdownRenderer } from '@/components/MarkdownRenderer';
import { ArticleCard } from '@/components/ArticleCard';
import { ArticleJsonLd } from '@/components/JsonLd';
import { Badge } from '@/components/ui/Badge';
import {
  Calendar,
  Clock,
  ExternalLink,
  ChevronRight,
  Bookmark,
  Share2,
  ArrowLeft,
} from 'lucide-react';

export const revalidate = 60;

interface ArticlePageProps {
  params: {
    slug: string;
  };
}

// Generate dynamic SEO metadata
export async function generateMetadata({ params }: ArticlePageProps): Promise<Metadata> {
  try {
    const article = await api.getArticleBySlug(params.slug);
    const title = article.seo_title || article.title;
    const description = article.seo_description || article.excerpt || '';
    const canonical = article.canonical_url || `/blog/${article.slug}`;

    return {
      title,
      description,
      alternates: {
        canonical,
      },
      openGraph: {
        title,
        description,
        type: 'article',
        publishedTime: article.published_at || article.created_at,
        modifiedTime: article.updated_at,
        images: article.hero_image_url ? [{ url: article.hero_image_url }] : [],
      },
      twitter: {
        card: 'summary_large_image',
        title,
        description,
        images: article.hero_image_url ? [article.hero_image_url] : [],
      },
    };
  } catch {
    return {
      title: 'Article Not Found',
    };
  }
}

export default async function ArticlePage({ params }: ArticlePageProps) {
  let article;
  try {
    article = await api.getArticleBySlug(params.slug);
  } catch (error) {
    notFound();
  }

  return (
    <article className="max-w-4xl mx-auto space-y-12">
      <ArticleJsonLd article={article} />

      {/* Breadcrumb & Navigation */}
      <nav className="flex items-center gap-2 text-xs text-zinc-500 dark:text-zinc-400">
        <Link href="/" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
          Home
        </Link>
        <ChevronRight className="w-3 h-3" />
        <Link href="/blog" className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors">
          Dispatches
        </Link>
        {article.category && (
          <>
            <ChevronRight className="w-3 h-3" />
            <Link
              href={`/category/${article.category.slug}`}
              className="hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors"
            >
              {article.category.name}
            </Link>
          </>
        )}
      </nav>

      {/* Article Header */}
      <header className="space-y-6">
        <div className="flex flex-wrap items-center gap-3">
          {article.category && (
            <Link href={`/category/${article.category.slug}`}>
              <Badge variant="accent" size="md">
                {article.category.name}
              </Badge>
            </Link>
          )}
          <span className="text-xs uppercase font-mono tracking-wider text-zinc-500">
            {formatReadingTime(article.reading_time_minutes)}
          </span>
        </div>

        <h1 className="font-serif text-3xl sm:text-5xl lg:text-6xl font-black tracking-tight text-zinc-900 dark:text-zinc-50 leading-tight">
          {article.title}
        </h1>

        {article.excerpt && (
          <p className="font-serif text-lg sm:text-2xl text-zinc-600 dark:text-zinc-300 leading-relaxed font-normal">
            {article.excerpt}
          </p>
        )}

        {/* Metadata Strip */}
        <div className="flex flex-wrap items-center justify-between border-y border-zinc-200 dark:border-zinc-800 py-4 gap-4 text-xs sm:text-sm text-zinc-600 dark:text-zinc-400">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-zinc-200 dark:bg-zinc-800 flex items-center justify-center font-bold text-zinc-700 dark:text-zinc-300">
              {article.author?.email ? article.author.email[0].toUpperCase() : 'E'}
            </div>
            <div>
              <div className="font-semibold text-zinc-900 dark:text-zinc-100">
                {article.author?.email ? article.author.email.split('@')[0] : 'Editorial Staff'}
              </div>
              <div className="flex items-center gap-2 text-xs text-zinc-500">
                <span className="flex items-center gap-1">
                  <Calendar className="w-3.5 h-3.5" />
                  <time dateTime={article.published_at || article.created_at}>
                    {formatDate(article.published_at || article.created_at)}
                  </time>
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link
              href="/blog"
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg border border-zinc-200 dark:border-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-800 transition-colors"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> All Dispatches
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Image */}
      {article.hero_image_url && (
        <div className="relative w-full h-[320px] sm:h-[480px] rounded-3xl overflow-hidden bg-zinc-100 dark:bg-zinc-800 shadow-lg">
          <Image
            src={article.hero_image_url}
            alt={article.hero_image_alt || article.title}
            fill
            priority
            className="object-cover"
            sizes="(max-width: 1024px) 100vw, 896px"
          />
        </div>
      )}

      {/* Main Content Body */}
      <div className="pt-2">
        <MarkdownRenderer content={article.content_markdown} />
      </div>

      {/* Tags */}
      {article.tags && article.tags.length > 0 && (
        <div className="border-t border-zinc-200 dark:border-zinc-800 pt-6 space-y-3">
          <h4 className="text-xs font-bold uppercase tracking-wider text-zinc-500">
            Categorized Under
          </h4>
          <div className="flex flex-wrap gap-2">
            {article.tags.map((tag) => (
              <Badge key={tag.id} variant="outline" size="sm">
                #{tag.name}
              </Badge>
            ))}
          </div>
        </div>
      )}

      {/* Sources & Citations Section */}
      {article.sources && article.sources.length > 0 && (
        <section className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-[#121215] p-6 sm:p-8 space-y-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
            <Bookmark className="w-4 h-4 text-indigo-500" />
            <span>Primary Sources & Citations</span>
          </div>

          <div className="divide-y divide-zinc-200 dark:divide-zinc-800">
            {article.sources.map((source, index) => (
              <div key={source.id || index} className="py-3 flex items-start justify-between gap-4">
                <div>
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-medium text-sm sm:text-base text-zinc-900 dark:text-zinc-100 hover:text-indigo-600 dark:hover:text-indigo-400 inline-flex items-center gap-1.5 transition-colors"
                  >
                    {source.title}
                    <ExternalLink className="w-3.5 h-3.5 text-zinc-400" />
                  </a>
                  {source.publisher && (
                    <div className="text-xs text-zinc-500 mt-0.5">
                      Published by <span className="font-medium text-zinc-700 dark:text-zinc-300">{source.publisher}</span>
                    </div>
                  )}
                </div>
                {source.published_at && (
                  <span className="text-xs text-zinc-500 font-mono flex-shrink-0">
                    {formatDate(source.published_at)}
                  </span>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Related Articles Section */}
      {article.related_articles && article.related_articles.length > 0 && (
        <section className="border-t border-zinc-200 dark:border-zinc-800 pt-12 space-y-6">
          <h3 className="font-serif text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
            Related Dispatches
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {article.related_articles.map((related) => (
              <ArticleCard key={related.id} article={related} />
            ))}
          </div>
        </section>
      )}
    </article>
  );
}
