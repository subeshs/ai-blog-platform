import React from 'react';
import Link from 'next/link';
import { api } from '@/lib/api';
import { ArticleCard } from '@/components/ArticleCard';
import { Pagination } from '@/components/Pagination';
import { EmptyState } from '@/components/ui/EmptyState';
import { Badge } from '@/components/ui/Badge';
import { Search, Filter } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Article, PaginatedResponse } from '@/types';
import { BlogSearch } from '@/components/BlogSearch';

export const revalidate = 30;

interface BlogPageProps {
  searchParams: {
    page?: string;
    category?: string;
    search?: string;
  };
}

export default async function BlogPage({ searchParams }: BlogPageProps) {
  const currentPage = Number(searchParams.page) || 1;
  const categorySlug = searchParams.category;
  const searchTerm = searchParams.search;

  let articlesRes: PaginatedResponse<Article> = { items: [], total: 0, page: 1, page_size: 9, total_pages: 1 };
  let categories: any[] = [];

  try {
    const [resArticles, resCategories] = await Promise.all([
      api.getArticles({
        page: currentPage,
        page_size: 9,
        category_slug: categorySlug,
        search: searchTerm,
      }),
      api.getCategories(),
    ]);
    articlesRes = resArticles;
    categories = resCategories;
  } catch (error) {
    console.error('Failed to load blog directory:', error);
  }

  const activeCategory = categories.find((c) => c.slug === categorySlug);

  return (
    <div className="space-y-12">
      {/* Header Banner */}
      <div className="border-b border-zinc-200 dark:border-zinc-800 pb-8 space-y-4">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">
          <span>Editorial Index</span>
          <span>•</span>
          <span>{articlesRes.total} Dispatches</span>
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
          {activeCategory ? activeCategory.name : 'All Published Dispatches'}
        </h1>
        <p className="text-zinc-600 dark:text-zinc-400 max-w-2xl text-base sm:text-lg">
          {activeCategory?.description ||
            'Explore our catalog of technical essays, deep-dives into neural architectures, and distributed systems engineering.'}
        </p>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        {/* Category Pills */}
        <div className="flex items-center gap-2 overflow-x-auto pb-2 md:pb-0 scrollbar-none">
          <Link href="/blog">
            <Badge
              variant={!categorySlug ? 'default' : 'outline'}
              size="md"
              className={cn(
                'cursor-pointer whitespace-nowrap transition-colors',
                !categorySlug && 'bg-zinc-900 text-white dark:bg-white dark:text-zinc-900'
              )}
            >
              All Topics
            </Badge>
          </Link>
          {categories.map((cat) => {
            const isSelected = cat.slug === categorySlug;
            return (
              <Link key={cat.id} href={`/blog?category=${cat.slug}`}>
                <Badge
                  variant={isSelected ? 'default' : 'outline'}
                  size="md"
                  className={cn(
                    'cursor-pointer whitespace-nowrap transition-colors',
                    isSelected && 'bg-zinc-900 text-white dark:bg-white dark:text-zinc-900'
                  )}
                >
                  {cat.name}
                </Badge>
              </Link>
            );
          })}
        </div>

        {/* Search form */}
        <BlogSearch defaultValue={searchTerm} categorySlug={categorySlug} />
      </div>

      {/* Article Grid */}
      {articlesRes.items.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {articlesRes.items.map((article) => (
            <ArticleCard key={article.id} article={article} />
          ))}
        </div>
      ) : (
        <EmptyState
          title="No dispatches found"
          description={
            searchTerm
              ? `No articles matched your search for "${searchTerm}".`
              : 'There are currently no articles in this category.'
          }
          actionLabel="Clear Filters"
          actionHref="/blog"
        />
      )}

      {/* Pagination */}
      <Pagination
        currentPage={articlesRes.page}
        totalPages={articlesRes.total_pages}
        baseUrl={categorySlug ? `/blog?category=${categorySlug}` : '/blog'}
      />
    </div>
  );
}
