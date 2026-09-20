'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { api } from '@/lib/api';
import { Article, ArticleStatus } from '@/types';
import { formatDate, formatReadingTime } from '@/lib/utils';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Pagination } from '@/components/Pagination';
import {
  PlusCircle,
  Search,
  Edit,
  Trash2,
  CheckCircle,
  Archive,
  ExternalLink,
  Eye,
  Sparkles,
} from 'lucide-react';

export default function AdminArticlesPage() {
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  const loadArticles = async (page: number = 1, statusFilter: string = 'ALL', search: string = '') => {
    setLoading(true);
    try {
      const res = await api.admin.getArticles({
        page,
        page_size: 10,
        status: statusFilter === 'ALL' ? undefined : statusFilter,
        search: search.trim() || undefined,
      });
      setArticles(res.items);
      setCurrentPage(res.page);
      setTotalPages(res.total_pages);
      setTotalCount(res.total);
    } catch (error) {
      console.error('Failed to load articles:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadArticles(currentPage, selectedStatus, searchQuery);
  }, [currentPage, selectedStatus]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setCurrentPage(1);
    loadArticles(1, selectedStatus, searchQuery);
  };

  const handlePublish = async (id: number) => {
    try {
      await api.admin.publishArticle(id);
      loadArticles(currentPage, selectedStatus, searchQuery);
    } catch (error: any) {
      alert(error.message || 'Failed to publish article');
    }
  };

  const handleArchive = async (id: number) => {
    try {
      await api.admin.archiveArticle(id);
      loadArticles(currentPage, selectedStatus, searchQuery);
    } catch (error: any) {
      alert(error.message || 'Failed to archive article');
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Are you sure you want to permanently delete this article?')) {
      return;
    }
    try {
      await api.admin.deleteArticle(id);
      loadArticles(currentPage, selectedStatus, searchQuery);
    } catch (error: any) {
      alert(error.message || 'Failed to delete article');
    }
  };

  const statusBadgeVariant = (status: ArticleStatus) => {
    switch (status) {
      case 'PUBLISHED':
        return 'accent';
      case 'DRAFT':
        return 'secondary';
      case 'ARCHIVED':
        return 'outline';
      default:
        return 'default';
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-zinc-200 dark:border-zinc-800 pb-6">
        <div>
          <h1 className="font-serif text-2xl sm:text-3xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
            Article Management
          </h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400">
            {totalCount} total dispatches across all editorial statuses.
          </p>
        </div>

        <Link href="/admin/articles/new">
          <Button className="gap-2">
            <PlusCircle className="w-4 h-4" />
            <span>Write New Dispatch</span>
          </Button>
        </Link>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4">
        {/* Status Tabs */}
        <div className="flex items-center space-x-1 bg-zinc-100 dark:bg-zinc-900 p-1 rounded-xl">
          {['ALL', 'PUBLISHED', 'DRAFT', 'AI_DRAFT', 'ARCHIVED'].map((status) => (
            <button
              key={status}
              onClick={() => {
                setSelectedStatus(status);
                setCurrentPage(1);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold uppercase tracking-wider transition-colors flex items-center gap-1.5 ${
                selectedStatus === status
                  ? 'bg-white dark:bg-zinc-800 text-zinc-900 dark:text-white shadow-xs'
                  : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100'
              }`}
            >
              {status === 'AI_DRAFT' && <Sparkles className="w-3 h-3 text-purple-500" />}
              <span>{status === 'AI_DRAFT' ? 'AI Drafts' : status}</span>
            </button>
          ))}
        </div>

        {/* Search */}
        <form onSubmit={handleSearchSubmit} className="relative w-full sm:w-72">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search titles or excerpts..."
            className="w-full pl-10 pr-4 py-2 rounded-xl text-sm bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-zinc-400 transition-colors"
          />
        </form>
      </div>

      {/* Table */}
      <div className="border border-zinc-200 dark:border-zinc-800 rounded-2xl bg-white dark:bg-[#111114] overflow-hidden shadow-xs">
        {loading ? (
          <div className="p-12 text-center text-sm text-zinc-500">Loading articles...</div>
        ) : articles.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-50 dark:bg-zinc-900/60 text-xs font-bold uppercase tracking-wider text-zinc-600 dark:text-zinc-400 border-b border-zinc-200 dark:border-zinc-800">
                <tr>
                  <th className="px-6 py-3.5">Title</th>
                  <th className="px-6 py-3.5">Category</th>
                  <th className="px-6 py-3.5">Status</th>
                  <th className="px-6 py-3.5">Date</th>
                  <th className="px-6 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800">
                {articles.map((article) => (
                  <tr
                    key={article.id}
                    className="hover:bg-zinc-50/70 dark:hover:bg-zinc-900/40 transition-colors"
                  >
                    <td className="px-6 py-4">
                      <div className="space-y-1">
                        <Link
                          href={`/admin/articles/${article.id}/edit`}
                          className="font-serif font-bold text-zinc-900 dark:text-zinc-100 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors block"
                        >
                          {article.title}
                        </Link>
                        <div className="text-xs text-zinc-500 font-mono">
                          /blog/{article.slug}
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-xs text-zinc-600 dark:text-zinc-400">
                      {article.category?.name || '—'}
                    </td>
                    <td className="px-6 py-4">
                      {article.status === 'AI_DRAFT' ? (
                        <Badge
                          className="bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-950/50 dark:text-purple-300 dark:border-purple-800 gap-1 font-semibold"
                          size="sm"
                        >
                          <Sparkles className="w-3 h-3 text-purple-600 dark:text-purple-400" />
                          <span>AI DRAFT</span>
                        </Badge>
                      ) : (
                        <Badge variant={statusBadgeVariant(article.status)} size="sm">
                          {article.status}
                        </Badge>
                      )}
                    </td>
                    <td className="px-6 py-4 text-xs font-mono text-zinc-500 whitespace-nowrap">
                      {formatDate(article.published_at || article.created_at)}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        {article.status === 'PUBLISHED' ? (
                          <>
                            <Link href={`/blog/${article.slug}`} target="_blank" title="View live">
                              <Button variant="ghost" size="sm" className="p-2">
                                <Eye className="w-3.5 h-3.5" />
                              </Button>
                            </Link>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleArchive(article.id)}
                              title="Archive article"
                              className="p-2 text-zinc-500 hover:text-zinc-900"
                            >
                              <Archive className="w-3.5 h-3.5" />
                            </Button>
                          </>
                        ) : (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handlePublish(article.id)}
                            title="Publish article"
                            className="p-2 text-emerald-600 hover:text-emerald-700"
                          >
                            <CheckCircle className="w-3.5 h-3.5" />
                          </Button>
                        )}

                        <Link href={`/admin/articles/${article.id}/edit`} title="Edit">
                          <Button variant="ghost" size="sm" className="p-2">
                            <Edit className="w-3.5 h-3.5" />
                          </Button>
                        </Link>

                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(article.id)}
                          title="Delete"
                          className="p-2 text-rose-500 hover:text-rose-700 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-12 text-center text-zinc-500 text-sm">
            No articles found matching the current criteria.
          </div>
        )}
      </div>

      {/* Pagination */}
      <Pagination
        currentPage={currentPage}
        totalPages={totalPages}
        onPageChange={(p) => setCurrentPage(p)}
      />
    </div>
  );
}
