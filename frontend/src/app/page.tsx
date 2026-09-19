import Link from 'next/link';
import { api } from '@/lib/api';
import { FeaturedArticle } from '@/components/FeaturedArticle';
import { ArticleCard } from '@/components/ArticleCard';
import { Badge } from '@/components/ui/Badge';
import { ArrowRight, BookOpen, Layers } from 'lucide-react';

export const revalidate = 60; // ISR revalidation every 60 seconds

export default async function HomePage() {
  let articles: any[] = [];
  let categories: any[] = [];
  let errorOccurred = false;

  try {
    const [articlesRes, categoriesRes] = await Promise.all([
      api.getArticles({ page: 1, page_size: 9 }),
      api.getCategories(),
    ]);
    articles = articlesRes.items || [];
    categories = categoriesRes || [];
  } catch (err) {
    console.error('Error fetching homepage data:', err);
    errorOccurred = true;
  }

  const featured = articles.length > 0 ? articles[0] : null;
  const secondaryArticles = articles.slice(1, 4);
  const remainingArticles = articles.slice(4);

  return (
    <div className="space-y-16 sm:space-y-20">
      {/* Featured Hero Article */}
      {featured ? (
        <FeaturedArticle article={featured} />
      ) : errorOccurred ? (
        <div className="p-12 text-center border border-dashed border-zinc-300 dark:border-zinc-800 rounded-3xl bg-zinc-50 dark:bg-zinc-900/30">
          <h2 className="font-serif text-2xl font-bold mb-2">Connecting to Knowledge Engine</h2>
          <p className="text-zinc-600 dark:text-zinc-400 text-sm max-w-md mx-auto">
            Please make sure the backend server is running at <code className="font-mono text-xs px-1.5 py-0.5 rounded bg-zinc-200 dark:bg-zinc-800">http://localhost:8000</code>.
          </p>
        </div>
      ) : (
        <div className="p-12 text-center border border-dashed border-zinc-300 dark:border-zinc-800 rounded-3xl">
          <p className="font-serif text-lg text-zinc-600 dark:text-zinc-400">No published dispatches available yet.</p>
        </div>
      )}

      {/* Category Pills Strip */}
      {categories.length > 0 && (
        <section className="border-y border-zinc-200 dark:border-zinc-800/80 py-4 flex items-center justify-between gap-4 overflow-x-auto">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-zinc-500 whitespace-nowrap">
            <Layers className="w-3.5 h-3.5" />
            <span>Topics:</span>
          </div>
          <div className="flex items-center gap-2 overflow-x-auto scrollbar-none py-1">
            {categories.map((cat) => (
              <Link key={cat.id} href={`/category/${cat.slug}`}>
                <Badge
                  variant="outline"
                  size="sm"
                  className="hover:border-zinc-500 dark:hover:border-zinc-400 hover:text-zinc-900 dark:hover:text-white transition-colors cursor-pointer whitespace-nowrap"
                >
                  {cat.name} ({cat.article_count || 0})
                </Badge>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Secondary Highlights (Horizontal Cards) */}
      {secondaryArticles.length > 0 && (
        <section className="space-y-6">
          <div className="flex items-center justify-between border-b border-zinc-200 dark:border-zinc-800 pb-3">
            <h2 className="font-serif text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
              Editorial Selections
            </h2>
            <Link
              href="/blog"
              className="inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors"
            >
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>

          <div className="space-y-4">
            {secondaryArticles.map((article) => (
              <ArticleCard key={article.id} article={article} layout="horizontal" />
            ))}
          </div>
        </section>
      )}

      {/* Remaining Grid Articles */}
      {remainingArticles.length > 0 && (
        <section className="space-y-8">
          <div className="flex items-center justify-between border-b border-zinc-200 dark:border-zinc-800 pb-3">
            <h2 className="font-serif text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
              Latest Dispatches
            </h2>
            <Link
              href="/blog"
              className="inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors"
            >
              Browse catalog <ArrowRight className="w-3 h-3" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {remainingArticles.map((article) => (
              <ArticleCard key={article.id} article={article} />
            ))}
          </div>
        </section>
      )}

      {/* Editorial Mission Statement Box */}
      <section className="rounded-3xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#121215] p-8 sm:p-12">
        <div className="max-w-3xl mx-auto text-center space-y-4">
          <span className="text-xs font-bold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">
            About The Publication
          </span>
          <h3 className="font-serif text-2xl sm:text-3xl font-extrabold text-zinc-900 dark:text-zinc-100">
            Rigorous technical reporting on autonomous reasoning and modern systems.
          </h3>
          <p className="text-sm sm:text-base text-zinc-600 dark:text-zinc-400 leading-relaxed">
            Every analysis published in The Synthesis incorporates full source citations, reproducible code blocks, and transparent editorial review.
          </p>
          <div className="pt-2">
            <Link
              href="/about"
              className="inline-flex items-center gap-2 text-sm font-semibold text-zinc-900 dark:text-zinc-100 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
            >
              Read our editorial manifesto <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
