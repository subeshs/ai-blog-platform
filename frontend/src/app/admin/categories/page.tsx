'use client';

import React, { useState, useEffect } from 'react';
import { api } from '@/lib/api';
import { Category, Tag } from '@/types';
import { Input, Textarea } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { FolderTree, Tags, Plus, Trash2 } from 'lucide-react';

export default function AdminCategoriesPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);
  const [loading, setLoading] = useState(true);

  // New Category State
  const [categoryName, setCategoryName] = useState('');
  const [categorySlug, setCategorySlug] = useState('');
  const [categoryDesc, setCategoryDesc] = useState('');
  const [categoryError, setCategoryError] = useState('');

  // New Tag State
  const [tagName, setTagName] = useState('');
  const [tagSlug, setTagSlug] = useState('');
  const [tagError, setTagError] = useState('');

  const loadTaxonomy = async () => {
    setLoading(true);
    try {
      const [cats, tgs] = await Promise.all([
        api.getCategories(),
        api.getTags(),
      ]);
      setCategories(cats);
      setTags(tgs);
    } catch (error) {
      console.error('Failed to load taxonomy:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTaxonomy();
  }, []);

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!categoryName.trim()) return;

    setCategoryError('');
    try {
      await api.admin.createCategory({
        name: categoryName.trim(),
        slug: categorySlug.trim() || undefined,
        description: categoryDesc.trim() || undefined,
      });
      setCategoryName('');
      setCategorySlug('');
      setCategoryDesc('');
      loadTaxonomy();
    } catch (error: any) {
      setCategoryError(error.message || 'Failed to create category');
    }
  };

  const handleDeleteCategory = async (id: number) => {
    if (!window.confirm('Delete this category? Associated articles will remain uncategorized.')) {
      return;
    }
    try {
      await api.admin.deleteCategory(id);
      loadTaxonomy();
    } catch (error: any) {
      alert(error.message || 'Failed to delete category');
    }
  };

  const handleCreateTag = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tagName.trim()) return;

    setTagError('');
    try {
      await api.admin.createTag({
        name: tagName.trim(),
        slug: tagSlug.trim() || undefined,
      });
      setTagName('');
      setTagSlug('');
      loadTaxonomy();
    } catch (error: any) {
      setTagError(error.message || 'Failed to create tag');
    }
  };

  const handleDeleteTag = async (id: number) => {
    if (!window.confirm('Delete this tag?')) return;
    try {
      await api.admin.deleteTag(id);
      loadTaxonomy();
    } catch (error: any) {
      alert(error.message || 'Failed to delete tag');
    }
  };

  return (
    <div className="space-y-12 max-w-5xl">
      {/* Header */}
      <div className="border-b border-zinc-200 dark:border-zinc-800 pb-6">
        <h1 className="font-serif text-2xl sm:text-3xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
          Taxonomy & Topic Classification
        </h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Organize your dispatches into high-level categories and granular topic tags.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-10">
        {/* Categories Section */}
        <section className="space-y-6">
          <div className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-zinc-900 dark:text-zinc-100">
            <FolderTree className="w-4 h-4 text-indigo-500" />
            <span>Categories ({categories.length})</span>
          </div>

          {/* New Category Form */}
          <form
            onSubmit={handleCreateCategory}
            className="p-5 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] space-y-4 shadow-xs"
          >
            <h3 className="font-serif font-bold text-sm text-zinc-900 dark:text-zinc-100">
              Create New Category
            </h3>
            {categoryError && (
              <div className="text-xs text-rose-500 bg-rose-50 dark:bg-rose-950/40 p-2.5 rounded-lg">
                {categoryError}
              </div>
            )}
            <Input
              label="Category Name *"
              placeholder="e.g. Cognitive Science"
              value={categoryName}
              onChange={(e) => setCategoryName(e.target.value)}
              required
            />
            <Input
              label="Slug (Optional)"
              placeholder="cognitive-science"
              value={categorySlug}
              onChange={(e) => setCategorySlug(e.target.value)}
            />
            <Textarea
              label="Description"
              placeholder="Brief summary of articles in this topic..."
              value={categoryDesc}
              onChange={(e) => setCategoryDesc(e.target.value)}
              rows={2}
            />
            <Button type="submit" size="sm" className="w-full gap-1.5">
              <Plus className="w-4 h-4" /> Add Category
            </Button>
          </form>

          {/* Existing Categories List */}
          <div className="space-y-2">
            {categories.map((cat) => (
              <div
                key={cat.id}
                className="p-3.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] flex items-center justify-between gap-3 hover:border-zinc-300 dark:hover:border-zinc-700 transition-colors"
              >
                <div>
                  <div className="font-medium text-sm text-zinc-900 dark:text-zinc-100">
                    {cat.name}
                  </div>
                  <div className="text-xs text-zinc-500 font-mono">
                    /category/{cat.slug} • {cat.article_count || 0} articles
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleDeleteCategory(cat.id)}
                  className="p-1.5 text-zinc-400 hover:text-rose-600 rounded-lg transition-colors"
                  title="Delete Category"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </section>

        {/* Tags Section */}
        <section className="space-y-6">
          <div className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-zinc-900 dark:text-zinc-100">
            <Tags className="w-4 h-4 text-purple-500" />
            <span>Tags ({tags.length})</span>
          </div>

          {/* New Tag Form */}
          <form
            onSubmit={handleCreateTag}
            className="p-5 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] space-y-4 shadow-xs"
          >
            <h3 className="font-serif font-bold text-sm text-zinc-900 dark:text-zinc-100">
              Create New Tag
            </h3>
            {tagError && (
              <div className="text-xs text-rose-500 bg-rose-50 dark:bg-rose-950/40 p-2.5 rounded-lg">
                {tagError}
              </div>
            )}
            <Input
              label="Tag Name *"
              placeholder="e.g. Autonomous Agents"
              value={tagName}
              onChange={(e) => setTagName(e.target.value)}
              required
            />
            <Input
              label="Slug (Optional)"
              placeholder="autonomous-agents"
              value={tagSlug}
              onChange={(e) => setTagSlug(e.target.value)}
            />
            <Button type="submit" size="sm" className="w-full gap-1.5">
              <Plus className="w-4 h-4" /> Add Tag
            </Button>
          </form>

          {/* Existing Tags Cloud */}
          <div className="p-5 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] space-y-3 shadow-xs">
            <div className="text-xs font-bold uppercase tracking-wider text-zinc-500">
              Active Tags Cloud
            </div>
            <div className="flex flex-wrap gap-2">
              {tags.map((tag) => (
                <div
                  key={tag.id}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs font-medium text-zinc-700 dark:text-zinc-300 group"
                >
                  <span>#{tag.name}</span>
                  <span className="text-[10px] text-zinc-400 font-mono">
                    ({tag.article_count || 0})
                  </span>
                  <button
                    type="button"
                    onClick={() => handleDeleteTag(tag.id)}
                    className="text-zinc-400 hover:text-rose-500 transition-colors ml-0.5"
                    title="Delete Tag"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
