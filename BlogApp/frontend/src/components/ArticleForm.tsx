'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { ArticleDetail, Category, Tag, Source, ArticleFormData } from '@/types';
import { MarkdownEditor } from './MarkdownEditor';
import { Input, Textarea } from './ui/Input';
import { Button } from './ui/Button';
import {
  Save,
  Send,
  Plus,
  Trash2,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  Image as ImageIcon,
  Sparkles,
  Loader2,
  Settings,
  AlertCircle,
  HardDrive,
} from 'lucide-react';
import { ImageProviderSettingsModal } from './ImageProviderSettingsModal';
import { ImageProviderSelector } from './ImageProviderSelector';
import {
  getImageProviderConfig,
  getActiveApiKey,
  getActiveModel,
  PROVIDER_METADATA,
  ImageProviderConfig,
} from '@/lib/image-provider-config';

interface ArticleFormProps {
  initialArticle?: ArticleDetail;
  isEditing?: boolean;
}

export function ArticleForm({ initialArticle, isEditing = false }: ArticleFormProps) {
  const router = useRouter();

  const [title, setTitle] = useState(initialArticle?.title || '');
  const [slug, setSlug] = useState(initialArticle?.slug || '');
  const [excerpt, setExcerpt] = useState(initialArticle?.excerpt || '');
  const [contentMarkdown, setContentMarkdown] = useState(
    initialArticle?.content_markdown || '# Introduction\n\nWrite your analysis here...\n'
  );
  const [heroImageUrl, setHeroImageUrl] = useState(initialArticle?.hero_image_url || '');
  const [heroImageAlt, setHeroImageAlt] = useState(initialArticle?.hero_image_alt || '');
  const [heroImagePrompt, setHeroImagePrompt] = useState(initialArticle?.hero_image_prompt || '');
  const [isGeneratingImage, setIsGeneratingImage] = useState(false);
  const [imageGenStatus, setImageGenStatus] = useState<string | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [providerConfig, setProviderConfig] = useState<ImageProviderConfig>(getImageProviderConfig());
  const [imageError, setImageError] = useState(false);
  const [categoryId, setCategoryId] = useState<number | ''>(
    initialArticle?.category?.id || ''
  );
  const [selectedTagIds, setSelectedTagIds] = useState<number[]>(
    initialArticle?.tags?.map((t) => t.id) || []
  );
  const [sources, setSources] = useState<Source[]>(
    initialArticle?.sources || []
  );

  const [seoTitle, setSeoTitle] = useState(initialArticle?.seo_title || '');
  const [seoDescription, setSeoDescription] = useState(initialArticle?.seo_description || '');
  const [canonicalUrl, setCanonicalUrl] = useState(initialArticle?.canonical_url || '');

  const [categories, setCategories] = useState<Category[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);
  const [showSeo, setShowSeo] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    // Load categories and tags for selectors
    Promise.all([api.getCategories(), api.getTags()])
      .then(([cats, tgs]) => {
        setCategories(cats);
        setTags(tgs);
      })
      .catch((err) => console.error('Failed to load categories/tags:', err));
  }, []);

  const handleAddSource = () => {
    setSources([
      ...sources,
      { title: '', publisher: '', url: 'https://', published_at: '' },
    ]);
  };

  const handleRemoveSource = (index: number) => {
    setSources(sources.filter((_, i) => i !== index));
  };

  const handleSourceChange = (index: number, field: string, value: string) => {
    const updated = [...sources];
    updated[index] = { ...updated[index], [field]: value };
    setSources(updated);
  };

  const toggleTag = (tagId: number) => {
    if (selectedTagIds.includes(tagId)) {
      setSelectedTagIds(selectedTagIds.filter((id) => id !== tagId));
    } else {
      setSelectedTagIds([...selectedTagIds, tagId]);
    }
  };

  const handleGenerateHeroImage = async () => {
    const promptToUse = heroImagePrompt.trim() || title.trim();
    if (!promptToUse) {
      setErrorMessage('Please provide a title or hero image prompt first.');
      return;
    }

    const currentKey = getActiveApiKey(providerConfig);
    if (!currentKey && providerConfig.provider !== 'pollinations') {
      setIsSettingsOpen(true);
      setImageGenStatus(
        `Please configure your ${PROVIDER_METADATA[providerConfig.provider].name} API key first.`
      );
      return;
    }

    setIsGeneratingImage(true);
    setImageError(false);
    const meta = PROVIDER_METADATA[providerConfig.provider];
    setImageGenStatus(`Synthesizing with ${meta.badge}...`);

    try {
      const aiUrl = process.env.NEXT_PUBLIC_AI_SERVICE_URL || 'http://localhost:8001';
      const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
      const res = await fetch(`${aiUrl}/api/generate-image`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          prompt: promptToUse,
          provider: providerConfig.provider,
          api_key: currentKey || undefined,
          model: getActiveModel(providerConfig),
          save_local: providerConfig.saveLocal,
          article_title: title.trim() || 'article',
          width: 1200,
          height: 630,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to generate image (${res.status})`);
      }

      const data = await res.json();
      if (data.image_url) {
        setHeroImageUrl(data.image_url);
        setImageError(false);
        if (!heroImagePrompt && data.prompt) {
          setHeroImagePrompt(data.prompt);
        }
        setImageGenStatus(
          `Image ready via ${data.provider}${data.is_local ? ' (Saved to Server Media 💾)' : ''}`
        );
      }
    } catch (err: any) {
      setImageGenStatus(err.message || 'Image generation failed.');
    } finally {
      setIsGeneratingImage(false);
      setTimeout(() => setImageGenStatus(null), 5000);
    }
  };

  const handleSubmit = async (targetStatus: 'DRAFT' | 'PUBLISHED') => {
    if (!title.trim()) {
      setErrorMessage('Please provide an article title.');
      return;
    }
    if (!contentMarkdown.trim()) {
      setErrorMessage('Article content cannot be empty.');
      return;
    }

    setErrorMessage('');
    setIsSubmitting(true);

    const payload: ArticleFormData = {
      title,
      slug: slug.trim() || undefined,
      excerpt: excerpt.trim() || undefined,
      content_markdown: contentMarkdown,
      hero_image_url: heroImageUrl.trim() || undefined,
      hero_image_alt: heroImageAlt.trim() || undefined,
      hero_image_prompt: heroImagePrompt.trim() || undefined,
      category_id: categoryId === '' ? null : Number(categoryId),
      tag_ids: selectedTagIds,
      status: targetStatus,
      sources: sources
        .filter((s) => s.title.trim() && s.url.trim())
        .map((s) => ({
          title: s.title.trim(),
          publisher: s.publisher?.trim() || undefined,
          url: s.url.trim(),
          published_at: s.published_at ? new Date(s.published_at).toISOString() : undefined,
        })),
      seo_title: seoTitle.trim() || undefined,
      seo_description: seoDescription.trim() || undefined,
      canonical_url: canonicalUrl.trim() || undefined,
    };

    try {
      if (isEditing && initialArticle) {
        await api.admin.updateArticle(initialArticle.id, payload);
      } else {
        await api.admin.createArticle(payload);
      }
      router.push('/admin/articles');
      router.refresh();
    } catch (error: any) {
      setErrorMessage(error.message || 'Failed to save article. Please check your inputs.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-zinc-200 dark:border-zinc-800 pb-6">
        <div>
          <h1 className="font-serif text-2xl sm:text-3xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
            {isEditing ? 'Edit Dispatch' : 'Compose New Dispatch'}
          </h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400">
            Author and preview your long-form publication in clean Markdown.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Button
            type="button"
            variant="outline"
            disabled={isSubmitting}
            onClick={() => handleSubmit('DRAFT')}
            className="gap-2"
          >
            <Save className="w-4 h-4" />
            <span>Save Draft</span>
          </Button>

          <Button
            type="button"
            variant="primary"
            disabled={isSubmitting}
            onClick={() => handleSubmit('PUBLISHED')}
            className="gap-2"
          >
            <Send className="w-4 h-4" />
            <span>{isEditing ? 'Update & Publish' : 'Publish Dispatch'}</span>
          </Button>
        </div>
      </div>

      {errorMessage && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          {errorMessage}
        </div>
      )}

      {/* Main Form Fields */}
      <div className="space-y-6">
        {/* Title */}
        <Input
          label="Dispatch Title *"
          placeholder="e.g. The Architecture of Synthetic Reasoning..."
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
        />

        {/* Slug and Category */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          <Input
            label="URL Slug (Optional)"
            placeholder="auto-generated-from-title-if-blank"
            value={slug}
            onChange={(e) => setSlug(e.target.value)}
            helperText="Leave blank to automatically slugify the title."
          />

          <div className="space-y-1.5">
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
              Topic Category
            </label>
            <select
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value ? Number(e.target.value) : '')}
              className="w-full px-3.5 py-2 rounded-lg text-sm bg-white dark:bg-zinc-900 border border-zinc-300 dark:border-zinc-700 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-zinc-500 transition-colors"
            >
              <option value="">Select Category (None)</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Excerpt */}
        <Textarea
          label="Editorial Excerpt / Abstract"
          placeholder="A brief summary for cards and search results..."
          value={excerpt}
          onChange={(e) => setExcerpt(e.target.value)}
          rows={2}
          helperText="If omitted, an excerpt will be generated automatically from the first paragraph."
        />

        {/* Hero Image */}
        <div className="p-5 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/40 space-y-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
            <ImageIcon className="w-4 h-4 text-indigo-500" />
            <span>Hero Image Settings</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Hero Image URL"
              placeholder="https://images.unsplash.com/photo-..."
              value={heroImageUrl}
              onChange={(e) => setHeroImageUrl(e.target.value)}
            />
            <Input
              label="Hero Image Alt Text"
              placeholder="Descriptive alt text for accessibility..."
              value={heroImageAlt}
              onChange={(e) => setHeroImageAlt(e.target.value)}
            />
          </div>

          {/* AI Image Generation Prompt & Action */}
          <div className="space-y-2 pt-1 border-t border-zinc-200 dark:border-zinc-800">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <label className="text-xs font-semibold text-zinc-600 dark:text-zinc-400 uppercase tracking-wider">
                AI Hero Image Prompt
              </label>
              <div className="flex items-center gap-2 flex-wrap">
                <ImageProviderSelector
                  config={providerConfig}
                  onChange={(cfg) => setProviderConfig(cfg)}
                  onOpenSettings={() => setIsSettingsOpen(true)}
                  disabled={isGeneratingImage}
                />

                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={handleGenerateHeroImage}
                  disabled={isGeneratingImage || (!heroImagePrompt.trim() && !title.trim())}
                  className="gap-1.5 text-xs text-purple-600 dark:text-purple-400 border-purple-200 dark:border-purple-800 hover:bg-purple-50 dark:hover:bg-purple-950/30"
                >
                  {isGeneratingImage ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>Generating Image...</span>
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>{heroImageUrl ? 'Regenerate AI Hero Image' : 'Generate AI Hero Image'}</span>
                    </>
                  )}
                </Button>
              </div>
            </div>
            <textarea
              rows={2}
              value={heroImagePrompt}
              onChange={(e) => setHeroImagePrompt(e.target.value)}
              placeholder="Photorealistic cinematic scene description for AI image generation..."
              className="w-full px-3 py-2 rounded-lg text-xs font-mono bg-white dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-zinc-800 dark:text-zinc-200 focus:outline-none focus:ring-2 focus:ring-purple-500"
            />
            {imageGenStatus && (
              <span className="text-xs text-zinc-500 font-mono block">
                {imageGenStatus}
              </span>
            )}
          </div>

          {/* Image Loading State */}
          {isGeneratingImage && (
            <div className="pt-2">
              <span className="text-xs text-zinc-500 block mb-1">Image Preview:</span>
              <div className="relative w-full sm:w-80 h-44 rounded-xl overflow-hidden border border-purple-300 dark:border-purple-900 bg-purple-50/30 dark:bg-purple-950/30 flex flex-col items-center justify-center gap-2 animate-pulse text-purple-600 dark:text-purple-400">
                <Loader2 className="w-6 h-6 animate-spin" />
                <span className="text-xs font-medium">Synthesizing image & persisting to storage...</span>
              </div>
            </div>
          )}

          {/* Image Preview */}
          {!isGeneratingImage && heroImageUrl && (
            <div className="pt-2 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500 block">Image Preview:</span>
                <div className="flex items-center gap-2.5">
                  {heroImageUrl.includes('/uploads/hero_images/') && (
                    <span className="text-[11px] font-mono text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
                      <HardDrive className="w-3 h-3" /> Saved to Server Storage
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setHeroImageUrl('');
                      setImageError(false);
                    }}
                    className="text-[11px] text-rose-500 hover:underline"
                  >
                    Clear Image
                  </button>
                </div>
              </div>

              <div className="relative w-full sm:w-80 h-44 rounded-xl overflow-hidden border border-zinc-300 dark:border-zinc-700 bg-zinc-950 flex items-center justify-center">
                {imageError ? (
                  <div className="p-4 text-center space-y-2">
                    <AlertCircle className="w-6 h-6 text-amber-500 mx-auto" />
                    <p className="text-xs text-zinc-300">
                      Preview image could not be loaded.
                    </p>
                    <div className="flex items-center justify-center gap-2 pt-1">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => setImageError(false)}
                        className="text-[11px] h-7 px-2.5"
                      >
                        Retry
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => setIsSettingsOpen(true)}
                        className="text-[11px] h-7 px-2.5 text-purple-400"
                      >
                        Settings
                      </Button>
                    </div>
                  </div>
                ) : (
                  <img
                    src={heroImageUrl}
                    alt={heroImageAlt || 'Hero Image Preview'}
                    onError={() => setImageError(true)}
                    className="w-full h-full object-cover"
                  />
                )}
              </div>
            </div>
          )}
        </div>

        {/* Markdown Content & Live Preview Editor */}
        <div className="space-y-2">
          <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
            Article Content (Markdown) *
          </label>
          <MarkdownEditor
            value={contentMarkdown}
            onChange={setContentMarkdown}
            placeholder="Write your article in Markdown..."
          />
        </div>

        {/* Tags Selector */}
        {tags.length > 0 && (
          <div className="space-y-2">
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
              Tags
            </label>
            <div className="flex flex-wrap gap-2">
              {tags.map((tag) => {
                const isSelected = selectedTagIds.includes(tag.id);
                return (
                  <button
                    key={tag.id}
                    type="button"
                    onClick={() => toggleTag(tag.id)}
                    className={`text-xs px-3 py-1 rounded-full border transition-colors ${
                      isSelected
                        ? 'bg-zinc-900 text-white dark:bg-white dark:text-zinc-900 border-transparent font-semibold'
                        : 'border-zinc-300 dark:border-zinc-700 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800'
                    }`}
                  >
                    #{tag.name}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Sources and Citations Manager */}
        <div className="p-5 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/40 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
              <ExternalLink className="w-4 h-4 text-indigo-500" />
              <span>Primary Sources & Citations</span>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleAddSource}
              className="gap-1 text-xs"
            >
              <Plus className="w-3.5 h-3.5" /> Add Citation
            </Button>
          </div>

          {sources.length > 0 ? (
            <div className="space-y-3">
              {sources.map((source, index) => (
                <div
                  key={index}
                  className="p-3 rounded-xl bg-white dark:bg-[#151518] border border-zinc-200 dark:border-zinc-800 flex flex-col sm:flex-row items-center gap-3"
                >
                  <input
                    type="text"
                    placeholder="Citation Title *"
                    value={source.title}
                    onChange={(e) => handleSourceChange(index, 'title', e.target.value)}
                    className="w-full sm:w-1/3 px-3 py-1.5 rounded-lg text-xs bg-transparent border border-zinc-300 dark:border-zinc-700 text-zinc-900 dark:text-zinc-100"
                    required
                  />
                  <input
                    type="text"
                    placeholder="Publisher (e.g. Nature)"
                    value={source.publisher || ''}
                    onChange={(e) => handleSourceChange(index, 'publisher', e.target.value)}
                    className="w-full sm:w-1/4 px-3 py-1.5 rounded-lg text-xs bg-transparent border border-zinc-300 dark:border-zinc-700 text-zinc-900 dark:text-zinc-100"
                  />
                  <input
                    type="url"
                    placeholder="Source URL (https://...)"
                    value={source.url}
                    onChange={(e) => handleSourceChange(index, 'url', e.target.value)}
                    className="w-full sm:w-1/3 px-3 py-1.5 rounded-lg text-xs bg-transparent border border-zinc-300 dark:border-zinc-700 text-zinc-900 dark:text-zinc-100"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => handleRemoveSource(index)}
                    className="text-rose-500 hover:text-rose-700 p-1 rounded-lg"
                    title="Remove Citation"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-zinc-500 italic">
              No citations added yet. Click 'Add Citation' to link primary research or literature.
            </p>
          )}
        </div>

        {/* Collapsible SEO Section */}
        <div className="border border-zinc-200 dark:border-zinc-800 rounded-2xl overflow-hidden">
          <button
            type="button"
            onClick={() => setShowSeo(!showSeo)}
            className="w-full px-5 py-4 bg-zinc-50 dark:bg-zinc-900/60 flex items-center justify-between text-xs font-bold uppercase tracking-wider text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-900 transition-colors"
          >
            <span>Search Engine Optimization (SEO) & Metadata</span>
            {showSeo ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>

          {showSeo && (
            <div className="p-5 space-y-4 bg-white dark:bg-[#111114]">
              <Input
                label="SEO Meta Title"
                placeholder="Custom title tag (defaults to Article Title)"
                value={seoTitle}
                onChange={(e) => setSeoTitle(e.target.value)}
              />
              <Textarea
                label="SEO Meta Description"
                placeholder="Custom meta description for search snippets..."
                value={seoDescription}
                onChange={(e) => setSeoDescription(e.target.value)}
                rows={2}
              />
              <Input
                label="Canonical URL"
                placeholder="https://journal.io/blog/..."
                value={canonicalUrl}
                onChange={(e) => setCanonicalUrl(e.target.value)}
              />
            </div>
          )}
        </div>

        {/* Bottom Actions */}
        <div className="flex items-center justify-end gap-3 pt-4 border-t border-zinc-200 dark:border-zinc-800">
          <Button
            type="button"
            variant="outline"
            disabled={isSubmitting}
            onClick={() => handleSubmit('DRAFT')}
            className="gap-2"
          >
            <Save className="w-4 h-4" />
            <span>Save Draft</span>
          </Button>

          <Button
            type="button"
            variant="primary"
            disabled={isSubmitting}
            onClick={() => handleSubmit('PUBLISHED')}
            className="gap-2"
          >
            <Send className="w-4 h-4" />
            <span>{isEditing ? 'Update & Publish' : 'Publish Dispatch'}</span>
          </Button>
        </div>
      </div>

      <ImageProviderSettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSaved={(cfg) => setProviderConfig(cfg)}
      />
    </div>
  );
}
