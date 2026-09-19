import React from 'react';
import { notFound } from 'next/navigation';
import type { Metadata } from 'next';
import { api } from '@/lib/api';
import { ArticleCard } from '@/components/ArticleCard';
import { Pagination } from '@/components/Pagination';
import { EmptyState } from '@/components/ui/EmptyState';
import { Layers } from 'lucide-react';

export const revalidate = 60;

interface CategoryPageProps {
  params: {
    slug: string;
  };
  searchParams: {
    page?: string;
  };
}

export async function generateMetadata({ params }: CategoryPageProps): Promise<Metadata> {
  try {
    const category = await api.getCategoryBySlug(params.slug);
    return {
      title: `${category.name} Dispatches`,
      description: category.description || `Articles in ${category.name}`,
    };
  } catch {
    return {
      title: 'Category Not Found',
    };
  }
}

export default async function CategoryPage({ params, searchParams }: CategoryPageProps) {
  const currentPage = Number(searchParams.page) || 1;

  let category;
  let articlesRes;

  try {
    [category, articlesRes] = await Promise.all([
      api.getCategoryBySlug(params.slug),
      api.getArticlesByCategory(params.slug, { page: currentPage, page_size: 9 }),
    ]);
  } catch (error) {
    notFound();
  }

  if (!category || !articlesRes) {
    notFound();
  }

  return (
    <div className="space-y-12">
      {/* Header */}
      <div className="border-b border-zinc-200 dark:border-zinc-800 pb-8 space-y-3">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">
          <Layers className="w-4 h-4" />
          <span>Topic Dispatches</span>
          <span>•</span>
          <span>{articlesRes.total} Articles</span>
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
          {category.name}
        </h1>
        {category.description && (
          <p className="text-zinc-600 dark:text-zinc-400 text-base sm:text-lg max-w-2xl">
            {category.description}
          </p>
        )}
      </div>

      {/* Articles Grid */}
      {articlesRes.items.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {articlesRes.items.map((article) => (
            <ArticleCard key={article.id} article={article} />
          ))}
        </div>
      ) : (
        <EmptyState
          title="No articles in this topic yet"
          description="Check back soon for new dispatches published under this category."
          actionLabel="View All Dispatches"
          actionHref="/blog"
        />
      )}

      {/* Pagination */}
      <Pagination
        currentPage={articlesRes.page}
        totalPages={articlesRes.total_pages}
        baseUrl={`/category/${category.slug}`}
      />
    </div>
  );
}
