'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { api } from '@/lib/api';
import { formatDate } from '@/lib/utils';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import {
  FileText,
  CheckCircle2,
  Clock,
  Archive,
  FolderTree,
  Tags,
  Users,
  PlusCircle,
  ArrowRight,
  Edit,
  Loader2,
} from 'lucide-react';

export default function AdminDashboardPage() {
  const [stats, setStats] = useState({
    total_articles: 0,
    published_articles: 0,
    draft_articles: 0,
    archived_articles: 0,
    total_categories: 0,
    total_tags: 0,
    total_users: 0,
  });
  const [recentArticles, setRecentArticles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadDashboardData() {
      setLoading(true);
      try {
        const [statsRes, articlesRes] = await Promise.all([
          api.admin.getStats(),
          api.admin.getArticles({ page: 1, page_size: 5 }),
        ]);
        setStats(statsRes);
        setRecentArticles(articlesRes.items || []);
      } catch (error) {
        console.error('Failed to load admin stats:', error);
      } finally {
        setLoading(false);
      }
    }
    loadDashboardData();
  }, []);

  const statCards = [
    {
      label: 'Total Dispatches',
      value: stats.total_articles,
      icon: FileText,
      color: 'text-blue-500 bg-blue-50 dark:bg-blue-950/50',
    },
    {
      label: 'Published',
      value: stats.published_articles,
      icon: CheckCircle2,
      color: 'text-emerald-500 bg-emerald-50 dark:bg-emerald-950/50',
    },
    {
      label: 'Drafts',
      value: stats.draft_articles,
      icon: Clock,
      color: 'text-amber-500 bg-amber-50 dark:bg-amber-950/50',
    },
    {
      label: 'Archived',
      value: stats.archived_articles,
      icon: Archive,
      color: 'text-zinc-500 bg-zinc-100 dark:bg-zinc-800',
    },
    {
      label: 'Categories',
      value: stats.total_categories,
      icon: FolderTree,
      color: 'text-indigo-500 bg-indigo-50 dark:bg-indigo-950/50',
    },
    {
      label: 'Tags',
      value: stats.total_tags,
      icon: Tags,
      color: 'text-purple-500 bg-purple-50 dark:bg-purple-950/50',
    },
    {
      label: 'Staff Users',
      value: stats.total_users,
      icon: Users,
      color: 'text-rose-500 bg-rose-50 dark:bg-rose-950/50',
    },
  ];

  return (
    <div className="space-y-10">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-zinc-200 dark:border-zinc-800 pb-6">
        <div>
          <h1 className="font-serif text-2xl sm:text-3xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
            Editorial Overview
          </h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400">
            Manage your publication, oversee staff users, and monitor content status.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link href="/admin/users">
            <Button variant="outline" className="gap-2">
              <Users className="w-4 h-4" />
              <span>Users ({stats.total_users})</span>
            </Button>
          </Link>
          <Link href="/admin/articles/new">
            <Button className="gap-2">
              <PlusCircle className="w-4 h-4" />
              <span>Draft New Dispatch</span>
            </Button>
          </Link>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-7 gap-4">
        {statCards.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.label}
              className="p-4 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] space-y-2 shadow-xs"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-zinc-600 dark:text-zinc-400">
                  {stat.label}
                </span>
                <div className={`p-1.5 rounded-lg ${stat.color}`}>
                  <Icon className="w-3.5 h-3.5" />
                </div>
              </div>
              <div className="font-serif text-2xl font-bold text-zinc-900 dark:text-zinc-100">
                {stat.value}
              </div>
            </div>
          );
        })}
      </div>

      {/* Recent Dispatches Table */}
      <div className="border border-zinc-200 dark:border-zinc-800 rounded-2xl bg-white dark:bg-[#111114] overflow-hidden shadow-xs">
        <div className="p-6 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between">
          <div>
            <h2 className="font-serif text-lg font-bold text-zinc-900 dark:text-zinc-100">
              Recent Dispatches
            </h2>
            <p className="text-xs text-zinc-600 dark:text-zinc-400">
              Latest created or modified articles in the publication.
            </p>
          </div>
          <Link
            href="/admin/articles"
            className="text-xs font-semibold text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100 inline-flex items-center gap-1 transition-colors"
          >
            View all articles <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {recentArticles.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-50 dark:bg-zinc-900/60 text-xs font-bold uppercase tracking-wider text-zinc-600 dark:text-zinc-400 border-b border-zinc-200 dark:border-zinc-800">
                <tr>
                  <th className="px-6 py-3">Title</th>
                  <th className="px-6 py-3">Category</th>
                  <th className="px-6 py-3">Status</th>
                  <th className="px-6 py-3">Date</th>
                  <th className="px-6 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800">
                {recentArticles.map((article) => {
                  const statusVariants: Record<string, 'default' | 'accent' | 'secondary' | 'outline'> = {
                    PUBLISHED: 'default',
                    DRAFT: 'secondary',
                    ARCHIVED: 'outline',
                  };

                  return (
                    <tr
                      key={article.id}
                      className="hover:bg-zinc-50 dark:hover:bg-zinc-900/30 transition-colors"
                    >
                      <td className="px-6 py-4 font-serif font-bold text-zinc-900 dark:text-zinc-100 max-w-xs truncate">
                        <Link
                          href={`/admin/articles/${article.id}/edit`}
                          className="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
                        >
                          {article.title}
                        </Link>
                      </td>
                      <td className="px-6 py-4 text-xs text-zinc-600 dark:text-zinc-400">
                        {article.category?.name || '—'}
                      </td>
                      <td className="px-6 py-4">
                        <Badge variant={statusVariants[article.status] || 'default'} size="sm">
                          {article.status}
                        </Badge>
                      </td>
                      <td className="px-6 py-4 text-xs font-mono text-zinc-600 dark:text-zinc-400">
                        {formatDate(article.published_at || article.created_at)}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <Link href={`/admin/articles/${article.id}/edit`}>
                          <Button variant="outline" size="sm" className="gap-1 text-xs">
                            <Edit className="w-3 h-3" /> Edit
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center text-zinc-500 text-sm">
            No articles found.
          </div>
        )}
      </div>
    </div>
  );
}
