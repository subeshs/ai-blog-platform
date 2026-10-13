'use client';

import React, { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import {
  Sparkles,
  RefreshCw,
  Search,
  ExternalLink,
  CheckCircle2,
  AlertCircle,
  Loader2,
  FileText,
  Sliders,
  Globe,
  Radio,
  BookOpen,
  Zap,
  Hammer,
  ArrowRight,
  ShieldCheck,
  Flame,
  Eye,
  Edit3,
  Save,
  Trash2,
  Check,
  Clock,
  Plus,
  X,
  ChevronDown,
  ChevronUp,
  ChevronRight,
  Image as ImageIcon,
  History,
  Layers,
  Settings,
  HardDrive,
} from 'lucide-react';
import { cn, formatLocalTime, formatLocalDateTime, formatDate } from '@/lib/utils';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { MarkdownRenderer } from '@/components/MarkdownRenderer';
import { ImageProviderSettingsModal } from '@/components/ImageProviderSettingsModal';
import { ImageProviderSelector } from '@/components/ImageProviderSelector';
import {
  getImageProviderConfig,
  getActiveApiKey,
  getActiveModel,
  PROVIDER_METADATA,
  ImageProviderConfig,
} from '@/lib/image-provider-config';
import { api } from '@/lib/api';
import { Category } from '@/types';

interface Topic {
  id: number;
  query_keyword: string;
  title: string;
  summary: string;
  source: string;
  source_url: string;
  score: number;
  category_suggestion: string;
  discovered_at: string;
}

interface SynthesizedDraft {
  title: string;
  excerpt: string;
  content_markdown: string;
  suggested_tags: string[];
  category_id?: number;
  category_name?: string;
  sources: { title: string; publisher?: string; url: string }[];
  status: string;
  hero_image_prompt?: string;
  hero_image_url?: string;
  seo_title?: string;
  seo_description?: string;
}

interface ExecutionLog {
  id: number;
  job_name: string;
  trigger_type: string;
  started_at: string;
  completed_at?: string;
  duration_seconds?: number;
  status: string;
  topics_count: number;
  error_message?: string;
  details?: {
    input?: {
      keywords?: string[];
      limit?: number;
      trigger_type?: string;
    };
    output?: {
      total_discovered?: number;
      topics?: Array<{
        title: string;
        source: string;
        score: number;
        url?: string;
      }>;
    };
    [key: string]: any;
  } | null;
}

type TonePreset = 'DEEP_DIVE' | 'EXECUTIVE' | 'TUTORIAL';

const AI_SERVICE_URL = process.env.NEXT_PUBLIC_AI_SERVICE_URL || 'http://localhost:8001';

/**
 * Authenticated fetch helper for BlogAI-Service endpoints.
 * Automatically injects the admin Bearer token from localStorage.
 */
const aiFetch = async (endpoint: string, options: RequestInit = {}) => {
  const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
  const headers: Record<string, string> = {
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...((options.headers as Record<string, string>) || {}),
  };
  return fetch(`${AI_SERVICE_URL}${endpoint}`, {
    ...options,
    headers,
  });
};

const SUGGESTED_KEYWORDS = [
  'Trending Headlines',
  'Artificial Intelligence',
  'Global Politics',
  'Clean Energy',
  'Quantum Computing',
  'Financial Markets',
  'Biotech & Health',
];

export default function AIStudioPage() {
  const router = useRouter();

  // State
  const [topics, setTopics] = useState<Topic[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string>('');
  const [selectedTone, setSelectedTone] = useState<TonePreset>('DEEP_DIVE');
  const [keywordQuery, setKeywordQuery] = useState<string>('');
  const [activeKeyword, setActiveKeyword] = useState<string>('Trending Headlines');
  const [customUrl, setCustomUrl] = useState<string>('');
  
  const [loadingTopics, setLoadingTopics] = useState<boolean>(true);
  const [serviceStatus, setServiceStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const [telegramStatus, setTelegramStatus] = useState<{ is_configured: boolean; is_polling_active: boolean } | null>(null);
  
  // Streaming & Draft State
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [generationStage, setGenerationStage] = useState<string>('idle');
  const [generationLogs, setGenerationLogs] = useState<{ stage: string; message: string }[]>([]);
  const [previewDraft, setPreviewDraft] = useState<SynthesizedDraft | null>(null);
  const [previewTab, setPreviewTab] = useState<'preview' | 'edit'>('preview');
  const [isSavingDraft, setIsSavingDraft] = useState<boolean>(false);
  const [savedSuccess, setSavedSuccess] = useState<boolean>(false);
  const [completedArticle, setCompletedArticle] = useState<{ id: number; slug: string; title: string } | null>(null);
  const [generationError, setGenerationError] = useState<string | null>(null);

  // Scheduler State
  const [schedulerConfig, setSchedulerConfig] = useState<{
    is_enabled: boolean;
    interval_minutes: number;
    keywords: string[];
    last_run_at: string | null;
    next_run_at: string | null;
    last_status: string;
    last_error?: string | null;
  }>({
    is_enabled: false,
    interval_minutes: 360,
    keywords: ['trending', 'Artificial Intelligence', 'Clean Energy', 'Quantum Computing'],
    last_run_at: null,
    next_run_at: null,
    last_status: 'IDLE',
  });
  const [isTogglingScheduler, setIsTogglingScheduler] = useState<boolean>(false);
  const [isTriggeringScheduler, setIsTriggeringScheduler] = useState<boolean>(false);
  const [newKeywordInput, setNewKeywordInput] = useState<string>('');
  const [showAddKeyword, setShowAddKeyword] = useState<boolean>(false);
  const [showSchedulerDetails, setShowSchedulerDetails] = useState<boolean>(false);
  const [showHistoryModal, setShowHistoryModal] = useState<boolean>(false);
  const [executionLogs, setExecutionLogs] = useState<ExecutionLog[]>([]);
  const [selectedAuditLog, setSelectedAuditLog] = useState<ExecutionLog | null>(null);
  const [loadingLogs, setLoadingLogs] = useState<boolean>(false);
  const [isGeneratingImage, setIsGeneratingImage] = useState<boolean>(false);
  const [imageGenStatus, setImageGenStatus] = useState<string | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(false);
  const [providerConfig, setProviderConfig] = useState<ImageProviderConfig>(getImageProviderConfig());
  const [imageError, setImageError] = useState<boolean>(false);

  const abortControllerRef = useRef<AbortController | null>(null);

  const handleClosePreviewModal = () => {
    if (abortControllerRef.current) abortControllerRef.current.abort();
    setIsGenerating(false);
    setPreviewDraft(null);
    setSavedSuccess(false);
    setCompletedArticle(null);
    setGenerationError(null);
  };

  // Close preview modal on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isGenerating && previewDraft) {
        handleClosePreviewModal();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isGenerating, previewDraft]);

  // Fetch Scheduler Config
  const fetchSchedulerConfig = async () => {
    try {
      const res = await aiFetch('/api/scheduler/config');
      if (res.ok) {
        const data = await res.json();
        setSchedulerConfig(data);
        return data;
      }
    } catch (err) {
      console.error('Failed to load scheduler config:', err);
    }
    return null;
  };

  // Toggle Scheduler ON/OFF
  const handleToggleScheduler = async () => {
    setIsTogglingScheduler(true);
    try {
      const nextState = !schedulerConfig.is_enabled;
      const res = await aiFetch('/api/scheduler/toggle', {
        method: 'POST',
        body: JSON.stringify({ is_enabled: nextState }),
      });
      if (res.ok) {
        const data = await res.json();
        setSchedulerConfig(data);
      }
    } catch (err) {
      console.error('Failed to toggle scheduler:', err);
    } finally {
      setIsTogglingScheduler(false);
    }
  };

  // Update Scheduler Interval
  const handleUpdateInterval = async (minutes: number) => {
    try {
      const res = await aiFetch('/api/scheduler/config', {
        method: 'POST',
        body: JSON.stringify({ interval_minutes: minutes }),
      });
      if (res.ok) {
        const data = await res.json();
        setSchedulerConfig(data);
      }
    } catch (err) {
      console.error('Failed to update scheduler interval:', err);
    }
  };

  // Add Keyword to Scheduler
  const handleAddSchedulerKeyword = async (kw: string) => {
    const trimmed = kw.trim();
    if (!trimmed || schedulerConfig.keywords.includes(trimmed)) return;
    const updated = [...schedulerConfig.keywords, trimmed];
    try {
      const res = await aiFetch('/api/scheduler/config', {
        method: 'POST',
        body: JSON.stringify({ keywords: updated }),
      });
      if (res.ok) {
        const data = await res.json();
        setSchedulerConfig(data);
        setNewKeywordInput('');
        setShowAddKeyword(false);
      }
    } catch (err) {
      console.error('Failed to add keyword:', err);
    }
  };

  // Remove Keyword from Scheduler
  const handleRemoveSchedulerKeyword = async (kw: string) => {
    const updated = schedulerConfig.keywords.filter((k) => k !== kw);
    if (updated.length === 0) return;
    try {
      const res = await aiFetch('/api/scheduler/config', {
        method: 'POST',
        body: JSON.stringify({ keywords: updated }),
      });
      if (res.ok) {
        const data = await res.json();
        setSchedulerConfig(data);
      }
    } catch (err) {
      console.error('Failed to remove keyword:', err);
    }
  };

  // Fetch Execution Audit History
  const fetchExecutionLogs = async () => {
    setLoadingLogs(true);
    try {
      const res = await aiFetch('/api/scheduler/history?limit=10');
      if (res.ok) {
        const data = await res.json();
        setExecutionLogs(data);
      }
    } catch (err) {
      console.error('Failed to load scheduler execution history:', err);
    } finally {
      setLoadingLogs(false);
    }
  };

  // Trigger Immediate Run Now
  const handleTriggerSchedulerNow = async () => {
    setIsTriggeringScheduler(true);
    try {
      const res = await aiFetch('/api/scheduler/trigger', {
        method: 'POST',
      });
      if (res.ok) {
        // Poll for completion to properly update status and avoid frozen RUNNING badge
        let attempts = 0;
        const maxAttempts = 25;
        const intervalId = setInterval(async () => {
          attempts++;
          const config = await fetchSchedulerConfig();
          if ((config && config.last_status !== 'RUNNING') || attempts >= maxAttempts) {
            clearInterval(intervalId);
            setIsTriggeringScheduler(false);
            if (config?.keywords) {
              await fetchTopics(config.keywords);
            }
            await fetchExecutionLogs();
          }
        }, 1000);
      } else {
        setIsTriggeringScheduler(false);
      }
    } catch (err) {
      console.error('Failed to trigger scheduler:', err);
      setIsTriggeringScheduler(false);
    }
  };

  // Check AI Service Health
  const checkServiceHealth = async () => {
    try {
      const res = await aiFetch('/health', { method: 'GET' });
      if (res.ok) {
        setServiceStatus('online');
      } else {
        setServiceStatus('offline');
      }
    } catch {
      setServiceStatus('offline');
    }

    try {
      const tgRes = await aiFetch('/api/telegram/status');
      if (tgRes.ok) {
        const tgData = await tgRes.json();
        setTelegramStatus(tgData);
      }
    } catch {
      // Ignored
    }
  };

  // Load Categories from BlogApp
  const loadCategories = async () => {
    try {
      const cats = await api.getCategories();
      setCategories(cats);
      if (cats.length > 0) {
        setSelectedCategory(cats[0].name);
      }
    } catch (err) {
      console.error('Failed to load categories:', err);
    }
  };

  // Fetch Topics
  const fetchTopics = async (query: string | string[] = '') => {
    setLoadingTopics(true);
    try {
      let queryParam = '';
      if (Array.isArray(query)) {
        if (query.length > 0) {
          queryParam = '?' + query.map((k) => `keywords=${encodeURIComponent(k)}`).join('&');
        }
      } else if (query && query !== 'Trending Headlines') {
        queryParam = `?query=${encodeURIComponent(query)}`;
      }
      const res = await aiFetch(`/api/topics${queryParam}`);
      if (res.ok) {
        const data: Topic[] = await res.json();
        setTopics(data);
      } else {
        console.error('Error fetching topics:', res.statusText);
      }
    } catch (err) {
      console.error('Failed to fetch topics from AI Service:', err);
    } finally {
      setLoadingTopics(false);
    }
  };

  // Trigger Manual Discovery
  const handleDiscover = async (keyword: string) => {
    setActiveKeyword(keyword);
    setLoadingTopics(true);

    // Sync active keyword in browser URL query params
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      if (keyword && keyword !== 'Trending Headlines') {
        url.searchParams.set('keyword', keyword);
      } else {
        url.searchParams.delete('keyword');
      }
      window.history.replaceState({}, '', url.toString());
    }

    try {
      const cleanKeyword = keyword === 'Trending Headlines' ? null : keyword;
      const res = await aiFetch('/api/discover', {
        method: 'POST',
        body: JSON.stringify({ query: cleanKeyword }),
      });
      if (res.ok) {
        const data: Topic[] = await res.json();
        setTopics(data);
      }
    } catch (err) {
      console.error('Discovery failed:', err);
    } finally {
      setLoadingTopics(false);
    }
  };

  useEffect(() => {
    checkServiceHealth();
    loadCategories();

    // Restore active keyword from URL query param if present
    let initialKw = '';
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      const urlKw = params.get('keyword');
      if (urlKw) {
        initialKw = urlKw;
        setActiveKeyword(urlKw);
        setKeywordQuery(urlKw === 'Trending Headlines' ? '' : urlKw);
      }
    }

    fetchTopics(initialKw);
    fetchSchedulerConfig();
    fetchExecutionLogs();
  }, []);


  // Trigger Live SSE Generation (Preview-First by default)
  const startSynthesis = async (topicTitle: string, referenceUrls: string[] = []) => {
    setIsGenerating(true);
    setGenerationStage('scraping');
    setGenerationLogs([{ stage: 'scraping', message: 'Initializing parallel ingestion pipeline...' }]);
    setPreviewDraft(null);
    setSavedSuccess(false);
    setCompletedArticle(null);
    setGenerationError(null);

    abortControllerRef.current = new AbortController();

    try {
      const response = await aiFetch('/api/generate-stream', {
        method: 'POST',
        body: JSON.stringify({
          topic_title: topicTitle,
          reference_urls: referenceUrls,
          tone_preset: selectedTone,
          category_name: selectedCategory || undefined,
          auto_save: false,
        }),
        signal: abortControllerRef.current.signal,
      });

      if (!response.ok) {
        throw new Error(`Service returned status ${response.status}: ${response.statusText}`);
      }

      const reader = response.body?.getReader();
      if (!reader) throw new Error('ReadableStream not supported by browser.');

      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split('\n\n');
        buffer = events.pop() || ''; // Keep incomplete trailing chunk

        for (const rawEvent of events) {
          if (!rawEvent.trim()) continue;

          let eventType = 'message';
          let eventData: any = {};

          for (const line of rawEvent.split('\n')) {
            if (line.startsWith('event: ')) {
              eventType = line.replace('event: ', '').trim();
            } else if (line.startsWith('data: ')) {
              try {
                eventData = JSON.parse(line.replace('data: ', '').trim());
              } catch {
                eventData = { message: line.replace('data: ', '').trim() };
              }
            }
          }

          setGenerationStage(eventType);
          if (eventData.message) {
            setGenerationLogs((prev) => [...prev, { stage: eventType, message: eventData.message }]);
          }

          if (eventType === 'preview' && eventData.draft) {
            setPreviewDraft(eventData.draft);
            setGenerationStage('preview');
          } else if (eventType === 'completed' && eventData.article_id) {
            setCompletedArticle({
              id: eventData.article_id,
              slug: eventData.slug || '',
              title: eventData.title || topicTitle,
            });
            setSavedSuccess(true);
            setGenerationStage('completed');
          } else if (eventType === 'error') {
            setGenerationError(eventData.message || 'An error occurred during synthesis.');
          }
        }
      }
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        setGenerationError(err.message || 'Connection failed.');
      }
    }
  };

  // Generate AI Hero Image On-Demand
  const handleGenerateHeroImage = async () => {
    if (!previewDraft) return;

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
      const res = await aiFetch('/api/generate-image', {
        method: 'POST',
        body: JSON.stringify({
          prompt: previewDraft.hero_image_prompt || previewDraft.title,
          provider: providerConfig.provider,
          api_key: currentKey || undefined,
          model: getActiveModel(providerConfig),
          save_local: providerConfig.saveLocal,
          article_title: previewDraft.title,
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
        setImageError(false);
        setPreviewDraft((prev) =>
          prev
            ? {
                ...prev,
                hero_image_url: data.image_url,
                hero_image_prompt: data.prompt || prev.hero_image_prompt,
              }
            : null
        );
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

  // Save Reviewed Draft to Database
  const handleSaveDraft = async () => {
    if (!previewDraft) return;
    setIsSavingDraft(true);
    setGenerationError(null);

    try {
      const res = await aiFetch('/api/save-draft', {
        method: 'POST',
        body: JSON.stringify({
          title: previewDraft.title,
          excerpt: previewDraft.excerpt,
          content_markdown: previewDraft.content_markdown,
          category_id: previewDraft.category_id,
          sources: previewDraft.sources,
          status: 'AI_DRAFT',
          hero_image_url: previewDraft.hero_image_url,
          hero_image_prompt: previewDraft.hero_image_prompt,
          seo_title: previewDraft.seo_title,
          seo_description: previewDraft.seo_description,
          tag_names: previewDraft.suggested_tags,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to save draft (${res.status})`);
      }

      const saved = await res.json();
      setCompletedArticle({
        id: saved.id,
        slug: saved.slug,
        title: saved.title,
      });
      setSavedSuccess(true);
    } catch (err: any) {
      setGenerationError(err.message || 'Failed to save draft.');
    } finally {
      setIsSavingDraft(false);
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 85) return 'text-emerald-600 bg-emerald-50 dark:bg-emerald-950/50 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800';
    if (score >= 70) return 'text-indigo-600 bg-indigo-50 dark:bg-indigo-950/50 dark:text-indigo-400 border-indigo-200 dark:border-indigo-800';
    return 'text-zinc-600 bg-zinc-100 dark:bg-zinc-800 dark:text-zinc-400 border-zinc-200 dark:border-zinc-700';
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Studio Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-200 dark:border-zinc-800 pb-6">
        <div>
          <div className="flex items-center gap-2.5 mb-1.5">
            <div className="p-1.5 rounded-lg bg-purple-600 text-white shadow-xs">
              <Sparkles className="w-5 h-5" />
            </div>
            <h1 className="font-serif text-2xl sm:text-3xl font-extrabold tracking-tight text-zinc-900 dark:text-zinc-100">
              AI Editorial Web Studio
            </h1>
          </div>
          <p className="text-sm text-zinc-600 dark:text-zinc-400">
            Autonomous multi-domain trend ingestion, two-tier model synthesis, and human-in-the-loop review.
          </p>
        </div>

        {/* Service Status Badge & Quick Refresh */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 text-xs">
            <span
              className={`w-2 h-2 rounded-full ${
                serviceStatus === 'online'
                  ? 'bg-emerald-500 animate-pulse'
                  : serviceStatus === 'offline'
                  ? 'bg-rose-500'
                  : 'bg-amber-500'
              }`}
            />
            <span className="font-mono text-zinc-600 dark:text-zinc-400">
              AI Engine: <strong className="text-zinc-900 dark:text-zinc-200 uppercase">{serviceStatus}</strong>
            </span>
          </div>

          <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 text-xs">
            <span
              className={`w-2 h-2 rounded-full ${
                telegramStatus?.is_configured
                  ? 'bg-blue-500 animate-pulse'
                  : 'bg-zinc-400'
              }`}
            />
            <span className="font-mono text-zinc-600 dark:text-zinc-400">
              Telegram Bot: <strong className="text-zinc-900 dark:text-zinc-200 uppercase">{telegramStatus?.is_configured ? 'ACTIVE' : 'STANDBY'}</strong>
            </span>
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={() => handleDiscover(activeKeyword)}
            disabled={loadingTopics}
            className="gap-1.5"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loadingTopics ? 'animate-spin' : ''}`} />
            <span>Refresh Feeds</span>
          </Button>
        </div>
      </div>

      {/* Autonomous Discovery Scheduler Card */}
      <div className="p-5 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] shadow-xs space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-start sm:items-center gap-3.5">
            <div className={`p-2.5 rounded-xl border transition-colors ${
              schedulerConfig.is_enabled
                ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800/60'
                : 'bg-zinc-100 dark:bg-zinc-900 text-zinc-500 border-zinc-200 dark:border-zinc-800'
            }`}>
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-bold text-zinc-900 dark:text-zinc-100">
                  Autonomous Discovery Scheduler
                </h2>
                <Badge
                  variant={schedulerConfig.is_enabled ? 'default' : 'outline'}
                  className={`text-[10px] font-semibold uppercase tracking-wider ${
                    schedulerConfig.is_enabled
                      ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border-emerald-300 dark:border-emerald-800'
                      : 'text-zinc-500 border-zinc-300 dark:border-zinc-700'
                  }`}
                >
                  {schedulerConfig.is_enabled ? 'Active' : 'Paused'}
                </Badge>
                {schedulerConfig.is_enabled && schedulerConfig.next_run_at && (
                  <span className="text-xs text-zinc-400 dark:text-zinc-500 hidden sm:inline">
                    Next run: {formatLocalTime(schedulerConfig.next_run_at)}
                  </span>
                )}
              </div>
              <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5">
                Automatically scrapes news & synthesizes trends into the cache at zero extra hosting cost.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-2 lg:pt-0 border-t lg:border-t-0 border-zinc-100 dark:border-zinc-800/80">
            {/* Frequency Selector & Quick Chips */}
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-zinc-500 dark:text-zinc-400 whitespace-nowrap">
                Every:
              </span>
              <select
                value={schedulerConfig.interval_minutes}
                onChange={(e) => handleUpdateInterval(Number(e.target.value))}
                disabled={!schedulerConfig.is_enabled}
                className="text-xs px-2.5 py-1.5 rounded-lg font-medium bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-200 focus:outline-none focus:ring-1 focus:ring-purple-500 disabled:opacity-50 transition-colors cursor-pointer"
              >
                <option value={5}>5 mins (Dev / Test)</option>
                <option value={15}>15 mins</option>
                <option value={30}>30 mins</option>
                <option value={60}>1 hour</option>
                <option value={180}>3 hours</option>
                <option value={360}>6 hours</option>
                <option value={720}>12 hours</option>
                <option value={1440}>24 hours</option>
              </select>

              {/* Quick Preset Buttons */}
              <div className="hidden xl:flex items-center gap-1 pl-1">
                {[5, 15, 30, 60, 360].map((mins) => (
                  <button
                    key={mins}
                    type="button"
                    onClick={() => handleUpdateInterval(mins)}
                    disabled={!schedulerConfig.is_enabled}
                    className={`text-[10px] font-mono px-2 py-1 rounded-md border transition-colors cursor-pointer ${
                      schedulerConfig.interval_minutes === mins
                        ? 'bg-purple-100 dark:bg-purple-950/60 border-purple-300 dark:border-purple-800 text-purple-700 dark:text-purple-300 font-bold'
                        : 'border-zinc-200 dark:border-zinc-800 text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200'
                    } disabled:opacity-40 disabled:cursor-not-allowed`}
                    title={`Set interval to ${mins === 5 ? '5 minutes (Dev)' : mins < 60 ? `${mins}m` : `${mins / 60}h`}`}
                  >
                    {mins === 5 ? '⏱️ 5m' : mins < 60 ? `${mins}m` : `${mins / 60}h`}
                  </button>
                ))}
              </div>
            </div>

            {/* Run Now Button */}
            <Button
              variant="outline"
              size="sm"
              onClick={handleTriggerSchedulerNow}
              disabled={isTriggeringScheduler}
              className="gap-1.5 text-xs h-8"
            >
              <RefreshCw className={`w-3 h-3 ${isTriggeringScheduler ? 'animate-spin text-purple-600' : ''}`} />
              <span>{isTriggeringScheduler ? 'Triggering...' : 'Run Now'}</span>
            </Button>

            {/* Main Toggle Switch */}
            <div className="flex items-center gap-2 pl-1">
              <button
                type="button"
                onClick={handleToggleScheduler}
                disabled={isTogglingScheduler}
                aria-pressed={schedulerConfig.is_enabled}
                title={schedulerConfig.is_enabled ? 'Pause Scheduler' : 'Activate Scheduler'}
                className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-purple-500 focus:ring-offset-2 ${
                  schedulerConfig.is_enabled ? 'bg-emerald-500' : 'bg-zinc-300 dark:bg-zinc-700'
                } ${isTogglingScheduler ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                <span className="sr-only">Toggle Autonomous Scheduler</span>
                <span
                  className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-xs ring-0 transition duration-200 ease-in-out ${
                    schedulerConfig.is_enabled ? 'translate-x-5' : 'translate-x-0'
                  }`}
                />
              </button>
            </div>
          </div>
        </div>

        {/* Collapsible Watchlist & Execution Telemetry */}
        <div className="pt-2 border-t border-zinc-100 dark:border-zinc-800/60">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <button
                type="button"
                onClick={() => setShowSchedulerDetails(!showSchedulerDetails)}
                className="flex items-center gap-1.5 text-xs font-medium text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200 transition-colors"
              >
                <span>Watchlist ({schedulerConfig.keywords.length})</span>
                {showSchedulerDetails ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              </button>

              <button
                type="button"
                onClick={() => {
                  setShowHistoryModal(!showHistoryModal);
                  if (!showHistoryModal) fetchExecutionLogs();
                }}
                className="flex items-center gap-1.5 text-xs font-medium text-purple-600 dark:text-purple-400 hover:underline transition-colors"
              >
                <History className="w-3.5 h-3.5" />
                <span>Audit History ({executionLogs.length})</span>
                {showHistoryModal ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              </button>
            </div>

            <div className="flex items-center gap-2 text-[11px] text-zinc-400">
              <span>Status:</span>
              <span className={`font-mono font-semibold uppercase ${
                schedulerConfig.last_status === 'SUCCESS' ? 'text-emerald-500' :
                schedulerConfig.last_status === 'RUNNING' ? 'text-blue-500' :
                schedulerConfig.last_status === 'ERROR' ? 'text-rose-500' : 'text-zinc-400'
              }`}>
                {schedulerConfig.last_status}
              </span>
              {schedulerConfig.last_run_at && (
                <span className="hidden sm:inline">
                  • Last run: {formatLocalTime(schedulerConfig.last_run_at)}
                </span>
              )}
            </div>
          </div>

          {showSchedulerDetails && (
            <div className="mt-3 pt-3 border-t border-dashed border-zinc-200 dark:border-zinc-800 space-y-3 animate-in fade-in-50">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                    Scheduled Keyword Watchlist
                  </span>
                  {!showAddKeyword && (
                    <button
                      type="button"
                      onClick={() => setShowAddKeyword(true)}
                      className="flex items-center gap-1 text-xs text-purple-600 dark:text-purple-400 hover:underline font-medium"
                    >
                      <Plus className="w-3 h-3" />
                      <span>Add Keyword</span>
                    </button>
                  )}
                </div>

                <div className="flex items-center gap-1.5 flex-wrap">
                  {schedulerConfig.keywords.map((kw) => (
                    <span
                      key={kw}
                      className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg bg-zinc-100 dark:bg-zinc-800/80 text-zinc-700 dark:text-zinc-300 font-medium"
                    >
                      <span>{kw}</span>
                      <button
                        type="button"
                        onClick={() => handleRemoveSchedulerKeyword(kw)}
                        className="p-0.5 rounded hover:bg-zinc-200 dark:hover:bg-zinc-700 text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-200 transition-colors"
                        title={`Remove "${kw}"`}
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </span>
                  ))}

                  {showAddKeyword && (
                    <div className="inline-flex items-center gap-1 bg-zinc-50 dark:bg-zinc-900 border border-purple-400 dark:border-purple-600 rounded-lg px-2 py-0.5">
                      <input
                        type="text"
                        autoFocus
                        value={newKeywordInput}
                        onChange={(e) => setNewKeywordInput(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') handleAddSchedulerKeyword(newKeywordInput);
                          if (e.key === 'Escape') {
                            setShowAddKeyword(false);
                            setNewKeywordInput('');
                          }
                        }}
                        placeholder="Keyword or domain..."
                        className="text-xs bg-transparent border-none outline-none text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 w-32"
                      />
                      <button
                        type="button"
                        onClick={() => handleAddSchedulerKeyword(newKeywordInput)}
                        className="p-0.5 rounded text-purple-600 hover:text-purple-700"
                      >
                        <Plus className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setShowAddKeyword(false);
                          setNewKeywordInput('');
                        }}
                        className="p-0.5 rounded text-zinc-400 hover:text-zinc-600"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  )}
                </div>
              </div>

              {schedulerConfig.last_error && (
                <div className="p-2.5 rounded-lg bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 text-xs text-rose-700 dark:text-rose-400 flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <div>
                    <strong className="font-semibold">Last Execution Error: </strong>
                    <span className="font-mono">{schedulerConfig.last_error}</span>
                  </div>
                </div>
              )}
            </div>
          )}

          {showHistoryModal && (
            <div className="mt-3 pt-3 border-t border-dashed border-zinc-200 dark:border-zinc-800 space-y-2.5 animate-in fade-in-50">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                  Discovery Run Audit History
                </span>
                <button
                  type="button"
                  onClick={fetchExecutionLogs}
                  disabled={loadingLogs}
                  className="flex items-center gap-1 text-[11px] text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200"
                >
                  <RefreshCw className={`w-3 h-3 ${loadingLogs ? 'animate-spin' : ''}`} />
                  <span>Refresh</span>
                </button>
              </div>

              {executionLogs.length === 0 ? (
                <div className="text-xs text-zinc-400 italic py-2">
                  No automated runs logged yet. Trigger "Run Now" or let the scheduler execute.
                </div>
              ) : (
                <div className="divide-y divide-zinc-100 dark:divide-zinc-800/60 max-h-56 overflow-y-auto rounded-xl border border-zinc-200/80 dark:border-zinc-800/80 bg-zinc-50/50 dark:bg-zinc-900/30">
                  {executionLogs.map((log) => (
                    <div
                      key={log.id}
                      onClick={() => setSelectedAuditLog(log)}
                      className="p-2.5 flex items-center justify-between text-xs gap-3 hover:bg-zinc-100 dark:hover:bg-zinc-800/60 transition-colors cursor-pointer group"
                      title="Click to inspect execution details & discovered topics"
                    >
                      <div className="flex items-center gap-2">
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold uppercase ${
                          log.trigger_type === 'MANUAL'
                            ? 'bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300'
                            : 'bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300'
                        }`}>
                          {log.trigger_type}
                        </span>
                        <span className={`w-1.5 h-1.5 rounded-full ${
                          log.status === 'SUCCESS' ? 'bg-emerald-500' :
                          log.status === 'RUNNING' ? 'bg-blue-500 animate-pulse' :
                          log.status === 'INTERRUPTED' ? 'bg-amber-500' :
                          'bg-rose-500'
                        }`} />
                        <span className="font-medium text-zinc-800 dark:text-zinc-200">
                          {log.topics_count} {log.topics_count === 1 ? 'topic' : 'topics'} discovered
                        </span>
                        {log.duration_seconds !== undefined && log.duration_seconds !== null && (
                          <span className="text-[11px] text-zinc-400 font-mono">
                            ({log.duration_seconds}s)
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-2.5 text-[11px] text-zinc-500 dark:text-zinc-400">
                        <span>{formatLocalDateTime(log.started_at)}</span>
                        {log.error_message && (
                          <span className="text-rose-500 truncate max-w-xs" title={log.error_message}>
                            • {log.error_message}
                          </span>
                        )}
                        <span className="text-[10px] font-medium text-purple-600 dark:text-purple-400 opacity-0 group-hover:opacity-100 transition-opacity flex items-center gap-0.5">
                          Inspect <ChevronRight className="w-3 h-3" />
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Control Bar: Keyword Search, Category, and Tone Presets */}
      <div className="p-5 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] shadow-xs space-y-4">
        {/* Dynamic Keyword Bar */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-400" />
            <input
              type="text"
              value={keywordQuery}
              onChange={(e) => setKeywordQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && keywordQuery.trim()) {
                  handleDiscover(keywordQuery.trim());
                }
              }}
              placeholder="Search any domain or trending topic (e.g. US Politics, Clean Energy, LLM Inference, Global Trade)..."
              className="w-full pl-10 pr-4 py-2.5 rounded-xl text-sm bg-zinc-50 dark:bg-zinc-900/80 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-purple-500 transition-colors"
            />
          </div>
          <Button
            onClick={() => handleDiscover(keywordQuery.trim() || 'Trending Headlines')}
            disabled={loadingTopics}
            className="bg-purple-600 hover:bg-purple-700 text-white gap-2 font-medium"
          >
            <Globe className="w-4 h-4" />
            <span>Discover Headlines</span>
          </Button>
        </div>

        {/* Quick Keyword Pills */}
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="text-xs font-semibold text-zinc-400 uppercase tracking-wider mr-1">Trending:</span>
          {SUGGESTED_KEYWORDS.map((kw) => (
            <button
              key={kw}
              onClick={() => {
                setKeywordQuery(kw === 'Trending Headlines' ? '' : kw);
                handleDiscover(kw);
              }}
              className={`text-xs px-2.5 py-1 rounded-lg font-medium transition-colors ${
                activeKeyword === kw
                  ? 'bg-purple-100 text-purple-800 dark:bg-purple-950/70 dark:text-purple-300 font-semibold shadow-2xs'
                  : 'bg-zinc-100 text-zinc-600 dark:bg-zinc-900 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-200'
              }`}
            >
              {kw}
            </button>
          ))}
        </div>

        {/* Tone Presets & Category Dropdown */}
        <div className="pt-4 border-t border-zinc-200 dark:border-zinc-800/80 flex flex-col md:flex-row md:items-center justify-between gap-4">
          {/* Tone Presets */}
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">Editorial Tone:</span>
            <div className="flex items-center gap-1 bg-zinc-100 dark:bg-zinc-900 p-1 rounded-xl">
              {[
                { id: 'DEEP_DIVE', label: 'Deep Dive', icon: BookOpen, desc: 'Rigorous Architecture & Data' },
                { id: 'EXECUTIVE', label: 'Executive', icon: Zap, desc: 'High-Level Strategic Briefing' },
                { id: 'TUTORIAL', label: 'Tutorial', icon: Hammer, desc: 'Hands-On Step-by-Step Guide' },
              ].map((tone) => {
                const Icon = tone.icon;
                const isSelected = selectedTone === tone.id;
                return (
                  <button
                    key={tone.id}
                    onClick={() => setSelectedTone(tone.id as TonePreset)}
                    title={tone.desc}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                      isSelected
                        ? 'bg-white dark:bg-zinc-800 text-zinc-900 dark:text-white shadow-xs font-semibold'
                        : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    <span>{tone.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Category Dropdown */}
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">Target Category:</span>
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="px-3 py-1.5 rounded-xl text-xs bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-purple-500"
            >
              {categories.map((cat) => (
                <option key={cat.id} value={cat.name}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Direct URL Synthesis Bar */}
      <div className="p-4 rounded-2xl border border-dashed border-zinc-300 dark:border-zinc-700/80 bg-zinc-50/50 dark:bg-zinc-900/30 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-zinc-600 dark:text-zinc-400 whitespace-nowrap">
          <Radio className="w-4 h-4 text-purple-500" />
          <span>Synthesize Specific URL:</span>
        </div>
        <input
          type="url"
          value={customUrl}
          onChange={(e) => setCustomUrl(e.target.value)}
          placeholder="Paste arXiv link, technical paper, or blog URL (e.g. https://arxiv.org/abs/2501.12345)..."
          className="flex-1 px-3 py-2 rounded-xl text-xs bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
        />
        <Button
          size="sm"
          onClick={() => {
            if (customUrl.trim()) {
              startSynthesis(customUrl.trim(), [customUrl.trim()]);
            }
          }}
          disabled={!customUrl.trim() || isGenerating}
          className="gap-1.5 bg-zinc-900 dark:bg-white text-white dark:text-zinc-900"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>Synthesize URL</span>
        </Button>
      </div>

      {/* Topic Grid */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-serif text-lg font-bold text-zinc-900 dark:text-zinc-100 flex items-center gap-2">
              <Flame className="w-5 h-5 text-amber-500" />
              <span>Curated Topic Feed ({topics.length})</span>
            </h2>
            <p className="text-xs text-zinc-500">
              Ranked on authority, novelty, and substance. Sub-100ms SQLite cached with 6h TTL.
            </p>
          </div>
        </div>

        {loadingTopics ? (
          <div className="p-16 text-center space-y-3 border border-zinc-200 dark:border-zinc-800 rounded-2xl bg-white dark:bg-[#111114]">
            <Loader2 className="w-8 h-8 animate-spin text-purple-600 mx-auto" />
            <p className="text-sm text-zinc-500">Querying live frontier news and scoring candidates...</p>
          </div>
        ) : topics.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {topics.map((topic) => (
              <div
                key={topic.id}
                className="group border border-zinc-200 dark:border-zinc-800/80 rounded-2xl bg-white dark:bg-[#111114] p-5 hover:border-purple-300 dark:hover:border-purple-800 transition-all flex flex-col justify-between space-y-4 shadow-2xs hover:shadow-xs"
              >
                <div className="space-y-2.5">
                  {/* Card Badges */}
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span
                        className={`text-xs px-2.5 py-0.5 rounded-full font-mono font-bold border ${getScoreColor(
                          topic.score
                        )}`}
                      >
                        {topic.score} PTS
                      </span>
                      <Badge variant="outline" size="sm" className="font-mono text-[11px]">
                        {topic.source}
                      </Badge>
                      <Badge variant="secondary" size="sm" className="text-[11px]">
                        {topic.category_suggestion}
                      </Badge>
                    </div>

                    <a
                      href={topic.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      title="View original source"
                      className="text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-200 transition-colors"
                    >
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  </div>

                  {/* Title */}
                  <h3 className="font-serif font-bold text-base text-zinc-900 dark:text-zinc-100 group-hover:text-purple-600 dark:group-hover:text-purple-400 transition-colors line-clamp-2">
                    {topic.title}
                  </h3>

                  {/* Summary */}
                  <p className="text-xs text-zinc-600 dark:text-zinc-400 line-clamp-3 leading-relaxed">
                    {topic.summary}
                  </p>
                </div>

                {/* Bottom Action */}
                <div className="pt-3 border-t border-zinc-100 dark:border-zinc-900 flex items-center justify-between">
                  <span className="text-[11px] font-mono text-zinc-400">
                    Discovered: {formatLocalDateTime(topic.discovered_at)}
                  </span>

                  <Button
                    size="sm"
                    onClick={() => startSynthesis(topic.title, [topic.source_url])}
                    disabled={isGenerating}
                    className="bg-purple-50 hover:bg-purple-100 text-purple-700 dark:bg-purple-950/40 dark:hover:bg-purple-900/60 dark:text-purple-300 border border-purple-200 dark:border-purple-800 gap-1.5 font-semibold text-xs"
                  >
                    <Sparkles className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
                    <span>Synthesize Article</span>
                  </Button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="p-16 text-center border border-zinc-200 dark:border-zinc-800 rounded-2xl bg-white dark:bg-[#111114] space-y-3">
            <p className="text-sm text-zinc-500">No topics found for this keyword.</p>
            <Button size="sm" variant="outline" onClick={() => handleDiscover('Trending Headlines')}>
              Reset to Trending Headlines
            </Button>
          </div>
        )}
      </div>

      {/* Live SSE Progress & Draft Preview Modal */}
      {isGenerating && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-xs p-4"
          onClick={(e) => {
            if (e.target === e.currentTarget && !isSavingDraft) {
              handleClosePreviewModal();
            }
          }}
        >
          {!previewDraft ? (
            /* 1. Progress Stepper Modal (While Scraping / Extracting / Synthesizing) */
            <div className="w-full max-w-xl rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] p-6 shadow-2xl space-y-6">
              <div className="flex items-center justify-between border-b border-zinc-200 dark:border-zinc-800 pb-4">
                <div className="flex items-center gap-2.5">
                  <div className="p-2 rounded-xl bg-purple-600 text-white shadow-xs">
                    <Sparkles className="w-5 h-5 animate-spin" />
                  </div>
                  <div>
                    <h3 className="font-serif font-bold text-lg text-zinc-900 dark:text-zinc-100">
                      Live Synthesis Pipeline
                    </h3>
                    <p className="text-xs text-zinc-500 font-mono">Server-Sent Events (SSE) Stream Active</p>
                  </div>
                </div>
              </div>

              {/* Stepper Steps */}
              <div className="space-y-3">
                {[
                  { stage: 'scraping', label: 'Scraping reference sources (httpx + BS4)' },
                  { stage: 'extracting', label: 'Extracting verified facts & metrics (Tier 1)' },
                  { stage: 'synthesizing', label: 'Synthesizing technical essay & code (Tier 2)' },
                  { stage: 'preview', label: 'Preparing interactive draft preview' },
                ].map((step) => {
                  const stagesOrder = ['scraping', 'extracting', 'synthesizing', 'preview'];
                  const currentIdx = stagesOrder.indexOf(generationStage);
                  const stepIdx = stagesOrder.indexOf(step.stage);

                  const isDone = currentIdx > stepIdx || generationStage === 'preview';
                  const isCurrent = currentIdx === stepIdx && generationStage !== 'preview';

                  return (
                    <div
                      key={step.stage}
                      className={`flex items-center gap-3 p-3 rounded-xl border transition-colors ${
                        isDone
                          ? 'border-emerald-200 bg-emerald-50/50 dark:border-emerald-900/50 dark:bg-emerald-950/20'
                          : isCurrent
                          ? 'border-purple-300 bg-purple-50/50 dark:border-purple-800 dark:bg-purple-950/20'
                          : 'border-zinc-100 dark:border-zinc-800/60 opacity-40'
                      }`}
                    >
                      {isDone ? (
                        <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 flex-shrink-0" />
                      ) : isCurrent ? (
                        <Loader2 className="w-5 h-5 text-purple-600 animate-spin flex-shrink-0" />
                      ) : (
                        <div className="w-5 h-5 rounded-full border-2 border-zinc-300 dark:border-zinc-700 flex-shrink-0" />
                      )}
                      <span className="text-xs font-medium text-zinc-900 dark:text-zinc-100">
                        {step.label}
                      </span>
                    </div>
                  );
                })}
              </div>

              {/* Live Logs Terminal */}
              <div className="p-3 rounded-xl bg-zinc-950 text-zinc-300 font-mono text-xs max-h-36 overflow-y-auto space-y-1">
                {generationLogs.map((log, i) => (
                  <div key={i} className="flex items-start gap-2">
                    <span className="text-purple-400 font-bold">&gt;</span>
                    <span>{log.message}</span>
                  </div>
                ))}
                {generationError && (
                  <div className="flex items-start gap-2 text-rose-400">
                    <AlertCircle className="w-3.5 h-3.5 mt-0.5" />
                    <span>{generationError}</span>
                  </div>
                )}
              </div>

              {/* Actions */}
              <div className="flex items-center justify-between pt-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    if (abortControllerRef.current) abortControllerRef.current.abort();
                    setIsGenerating(false);
                  }}
                >
                  Cancel
                </Button>
              </div>
            </div>
          ) : (
            /* 2. Interactive Draft Preview & Review Panel */
            <div className="w-full max-w-4xl max-h-[92vh] flex flex-col rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#111114] shadow-2xl overflow-hidden">
              {/* Modal Header */}
              <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/50">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-xl bg-purple-600 text-white shadow-xs">
                    <Sparkles className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="font-serif font-bold text-lg text-zinc-900 dark:text-zinc-100">
                        AI Draft Preview & Review
                      </h3>
                      <span className="px-2 py-0.5 text-[11px] font-semibold rounded-full bg-purple-100 text-purple-800 dark:bg-purple-950/70 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                        AI_DRAFT
                      </span>
                    </div>
                    <p className="text-xs text-zinc-500">
                      Review and adjust the generated article before saving to your database.
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  {/* View Tabs */}
                  <div className="flex items-center gap-1 bg-zinc-200/70 dark:bg-zinc-800 p-1 rounded-xl">
                    <button
                      onClick={() => setPreviewTab('preview')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
                        previewTab === 'preview'
                          ? 'bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100 shadow-2xs'
                          : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-200'
                      }`}
                    >
                      <Eye className="w-3.5 h-3.5" />
                      <span>Formatted Preview</span>
                    </button>
                    <button
                      onClick={() => setPreviewTab('edit')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
                        previewTab === 'edit'
                          ? 'bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100 shadow-2xs'
                          : 'text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-200'
                      }`}
                    >
                      <Edit3 className="w-3.5 h-3.5" />
                      <span>Edit Markdown</span>
                    </button>
                  </div>

                  {/* Close (X) Cross Button */}
                  <button
                    type="button"
                    onClick={handleClosePreviewModal}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold text-zinc-600 dark:text-zinc-300 hover:text-zinc-900 dark:hover:text-white bg-zinc-200/80 hover:bg-zinc-300 dark:bg-zinc-800 dark:hover:bg-zinc-700 border border-zinc-300 dark:border-zinc-700 transition-all shadow-xs"
                    title="Close preview (Esc)"
                    aria-label="Close preview modal"
                  >
                    <X className="w-4 h-4" />
                    <span>Close</span>
                  </button>
                </div>
              </div>

              {/* Modal Body (Scrollable) */}
              <div className="flex-1 overflow-y-auto p-6 space-y-5">
                {/* Title Input */}
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
                    Article Title
                  </label>
                  <input
                    type="text"
                    value={previewDraft.title}
                    onChange={(e) => setPreviewDraft({ ...previewDraft, title: e.target.value })}
                    className="w-full px-4 py-2 rounded-xl text-base font-serif font-bold bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  />
                </div>

                {/* Excerpt Input */}
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
                    Excerpt (Teaser Summary)
                  </label>
                  <textarea
                    rows={2}
                    value={previewDraft.excerpt}
                    onChange={(e) => setPreviewDraft({ ...previewDraft, excerpt: e.target.value })}
                    className="w-full px-4 py-2 rounded-xl text-sm bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-800 dark:text-zinc-200 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  />
                </div>

                {/* Hero Image & AI Visual Identity */}
                <div className="p-4 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/40 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <ImageIcon className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                      <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300 uppercase tracking-wider">
                        Hero Image & Generation Prompt
                      </label>
                    </div>
                    {previewDraft.hero_image_url && (
                      <div className="flex items-center gap-2 text-[11px] font-medium">
                        {previewDraft.hero_image_url.includes('/uploads/hero_images/') && (
                          <span className="text-indigo-600 dark:text-indigo-400 font-mono flex items-center gap-1">
                            <HardDrive className="w-3 h-3" /> Stored Locally
                          </span>
                        )}
                        <span className="text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
                          <Check className="w-3 h-3" /> Image Attached
                        </span>
                      </div>
                    )}
                  </div>

                  {/* Image Loading State */}
                  {isGeneratingImage && (
                    <div className="relative rounded-lg overflow-hidden border border-purple-300 dark:border-purple-900 bg-purple-50/20 dark:bg-purple-950/20 h-44 flex flex-col items-center justify-center gap-2 animate-pulse text-purple-600 dark:text-purple-400">
                      <Loader2 className="w-6 h-6 animate-spin" />
                      <span className="text-xs font-medium">Generating & downloading image to local storage...</span>
                    </div>
                  )}

                  {!isGeneratingImage && previewDraft.hero_image_url && (
                    <div className="relative rounded-lg overflow-hidden border border-zinc-200 dark:border-zinc-800 max-h-48 group bg-zinc-950 flex items-center justify-center">
                      {imageError ? (
                        <div className="p-4 text-center space-y-1.5">
                          <AlertCircle className="w-5 h-5 text-amber-500 mx-auto" />
                          <p className="text-xs text-zinc-300">
                            Image failed to render from this URL.
                          </p>
                          <div className="flex items-center justify-center gap-2 pt-1">
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              onClick={() => setImageError(false)}
                              className="text-[11px] h-6 px-2"
                            >
                              Retry
                            </Button>
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              onClick={() => setIsSettingsOpen(true)}
                              className="text-[11px] h-6 px-2 text-purple-400"
                            >
                              Settings
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <img
                            src={previewDraft.hero_image_url}
                            alt={previewDraft.title}
                            onError={() => setImageError(true)}
                            className="w-full h-44 object-cover object-center"
                          />
                          <button
                            type="button"
                            onClick={() => {
                              setPreviewDraft({ ...previewDraft, hero_image_url: undefined });
                              setImageError(false);
                            }}
                            className="absolute top-2 right-2 p-1.5 rounded-lg bg-black/60 hover:bg-rose-600 text-white transition-colors opacity-0 group-hover:opacity-100"
                            title="Remove image"
                          >
                            <X className="w-3.5 h-3.5" />
                          </button>
                        </>
                      )}
                    </div>
                  )}

                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] text-zinc-500">
                        Prompt synthesized by Tier 2 AI (stored with article for future regeneration):
                      </span>
                    </div>
                    <textarea
                      rows={2}
                      value={previewDraft.hero_image_prompt || ''}
                      onChange={(e) => setPreviewDraft({ ...previewDraft, hero_image_prompt: e.target.value })}
                      placeholder="Photorealistic cinematic scene description for AI image generation..."
                      className="w-full px-3 py-2 rounded-lg text-xs font-mono bg-white dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-zinc-800 dark:text-zinc-200 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>

                  <div className="flex items-center justify-between pt-1">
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
                        disabled={isGeneratingImage || !previewDraft.hero_image_prompt}
                        className="gap-1.5 text-xs text-purple-600 dark:text-purple-400 border-purple-200 dark:border-purple-800 hover:bg-purple-50 dark:hover:bg-purple-950/30"
                      >
                        {isGeneratingImage ? (
                          <>
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            <span>Generating AI Image...</span>
                          </>
                        ) : (
                          <>
                            <Sparkles className="w-3.5 h-3.5" />
                            <span>{previewDraft.hero_image_url ? 'Regenerate AI Hero Image' : 'Generate AI Hero Image'}</span>
                          </>
                        )}
                      </Button>
                    </div>

                    {imageGenStatus && (
                      <span className="text-xs text-zinc-500 font-mono">
                        {imageGenStatus}
                      </span>
                    )}
                  </div>
                </div>

                {/* Content View: Formatted Preview vs Raw Edit */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
                      Article Content
                    </label>
                    <span className="text-[11px] text-zinc-400 font-mono">
                      {previewDraft.content_markdown.split(/\s+/).filter(Boolean).length} words
                    </span>
                  </div>

                  {previewTab === 'preview' ? (
                    <div className="p-6 border border-zinc-200 dark:border-zinc-800 rounded-xl bg-zinc-50/40 dark:bg-zinc-900/20 max-h-[380px] overflow-y-auto">
                      <MarkdownRenderer content={previewDraft.content_markdown} />
                    </div>
                  ) : (
                    <textarea
                      rows={14}
                      value={previewDraft.content_markdown}
                      onChange={(e) => setPreviewDraft({ ...previewDraft, content_markdown: e.target.value })}
                      className="w-full p-4 rounded-xl font-mono text-xs leading-relaxed bg-[#141417] text-zinc-100 border border-zinc-800 focus:outline-none focus:ring-2 focus:ring-purple-500 max-h-[380px] overflow-y-auto"
                    />
                  )}
                </div>

                {/* SEO Metadata */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
                      SEO Title
                    </label>
                    <input
                      type="text"
                      value={previewDraft.seo_title || ''}
                      onChange={(e) => setPreviewDraft({ ...previewDraft, seo_title: e.target.value })}
                      placeholder={previewDraft.title}
                      className="w-full px-3 py-1.5 rounded-lg text-xs bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
                      SEO Meta Description
                    </label>
                    <input
                      type="text"
                      value={previewDraft.seo_description || ''}
                      onChange={(e) => setPreviewDraft({ ...previewDraft, seo_description: e.target.value })}
                      placeholder={previewDraft.excerpt}
                      className="w-full px-3 py-1.5 rounded-lg text-xs bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                </div>

                {/* Tags & Sources Summary */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-zinc-200 dark:border-zinc-800/80">
                  {/* Tags */}
                  <div className="space-y-1.5">
                    <span className="text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
                      Suggested Tags:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {previewDraft.suggested_tags?.map((tag, idx) => (
                        <span
                          key={idx}
                          className="px-2 py-0.5 text-xs rounded-md bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 font-medium"
                        >
                          #{tag}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Sources */}
                  <div className="space-y-1.5">
                    <span className="text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
                      Reference Sources:
                    </span>
                    <div className="space-y-1">
                      {previewDraft.sources?.map((src, idx) => (
                        <a
                          key={idx}
                          href={src.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-1.5 text-xs text-indigo-600 dark:text-indigo-400 hover:underline truncate"
                        >
                          <ExternalLink className="w-3 h-3 flex-shrink-0" />
                          <span className="truncate">{src.title || src.url}</span>
                        </a>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Error Banner */}
                {generationError && (
                  <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 flex items-center gap-2.5 text-rose-700 dark:text-rose-300 text-xs">
                    <AlertCircle className="w-4 h-4 flex-shrink-0" />
                    <span>{generationError}</span>
                  </div>
                )}
              </div>

              {/* Modal Footer Actions */}
              <div className="flex items-center justify-between px-6 py-4 border-t border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/50">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleClosePreviewModal}
                  className="text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200 gap-1.5"
                >
                  {savedSuccess ? (
                    <>
                      <X className="w-3.5 h-3.5" />
                      <span>Close Preview</span>
                    </>
                  ) : (
                    <>
                      <Trash2 className="w-3.5 h-3.5" />
                      <span>Discard Draft</span>
                    </>
                  )}
                </Button>

                <div className="flex items-center gap-3">
                  {!savedSuccess ? (
                    <Button
                      onClick={handleSaveDraft}
                      disabled={isSavingDraft}
                      className="bg-purple-600 hover:bg-purple-700 text-white gap-2 font-semibold shadow-md"
                    >
                      {isSavingDraft ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          <span>Saving Draft...</span>
                        </>
                      ) : (
                        <>
                          <Save className="w-4 h-4" />
                          <span>Save as AI Draft</span>
                        </>
                      )}
                    </Button>
                  ) : (
                    <div className="flex items-center gap-3">
                      <div className="flex flex-col items-start gap-0.5">
                        <div className="flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400 font-semibold">
                          <CheckCircle2 className="w-4 h-4" />
                          <span>Saved to Database!</span>
                        </div>
                        <span className="text-[11px] text-zinc-500 dark:text-zinc-400">
                          Review card dispatched to Telegram Bot for 1-click review
                        </span>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleClosePreviewModal}
                        className="text-xs font-semibold"
                      >
                        Done
                      </Button>
                      {completedArticle && (
                        <Link href={`/admin/articles/${completedArticle.id}/edit`}>
                          <Button className="bg-emerald-600 hover:bg-emerald-700 text-white gap-2 font-semibold shadow-md">
                            <span>Open in Full Editor</span>
                            <ArrowRight className="w-4 h-4" />
                          </Button>
                        </Link>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Image Provider Settings Modal */}
      <ImageProviderSettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSaved={(cfg) => setProviderConfig(cfg)}
      />

      {/* Slide-over Drawer / Modal Inspector for Audit History */}
      {selectedAuditLog && (
        <div className="fixed inset-0 z-50 overflow-hidden">
          {/* Backdrop */}
          <div
            className="fixed inset-0 bg-black/50 backdrop-blur-xs transition-opacity animate-in fade-in duration-200"
            onClick={() => setSelectedAuditLog(null)}
          />

          <div className="fixed inset-y-0 right-0 max-w-full flex pl-10">
            <div className="w-screen max-w-lg sm:max-w-xl bg-white dark:bg-[#141417] border-l border-zinc-200 dark:border-zinc-800 shadow-2xl flex flex-col animate-in slide-in-from-right duration-200">
              
              {/* Header */}
              <div className="px-6 py-5 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between bg-zinc-50/70 dark:bg-zinc-900/50">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-serif font-bold text-lg text-zinc-900 dark:text-zinc-100">
                      Discovery Run #{selectedAuditLog.id}
                    </span>
                    <Badge
                      variant="outline"
                      className={`text-[10px] font-mono font-bold uppercase tracking-wider ${
                        selectedAuditLog.status === 'SUCCESS' ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-300 dark:border-emerald-800' :
                        selectedAuditLog.status === 'RUNNING' ? 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-300 dark:border-blue-800 animate-pulse' :
                        selectedAuditLog.status === 'INTERRUPTED' ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-300 dark:border-amber-800' :
                        'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-300 dark:border-rose-800'
                      }`}
                    >
                      {selectedAuditLog.status}
                    </Badge>
                  </div>
                  <p className="text-xs text-zinc-500 dark:text-zinc-400">
                    Job: <span className="font-mono">{selectedAuditLog.job_name}</span> • Trigger: <span className="font-semibold text-zinc-700 dark:text-zinc-300">{selectedAuditLog.trigger_type}</span>
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedAuditLog(null)}
                  className="p-2 rounded-xl text-zinc-400 hover:text-zinc-700 dark:hover:text-zinc-200 hover:bg-zinc-100 dark:hover:bg-zinc-800 transition-colors"
                  aria-label="Close Inspector"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Drawer Content */}
              <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {/* Error Banner if any */}
                {selectedAuditLog.error_message && (
                  <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 text-xs text-rose-700 dark:text-rose-400 space-y-1">
                    <div className="flex items-center gap-1.5 font-semibold">
                      <AlertCircle className="w-4 h-4 text-rose-500 flex-shrink-0" />
                      <span>Execution Error</span>
                    </div>
                    <p className="font-mono pl-5 text-[11px] leading-relaxed break-all">
                      {selectedAuditLog.error_message}
                    </p>
                  </div>
                )}

                {/* Execution Telemetry Grid */}
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-1">
                    <span className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">Started At</span>
                    <p className="text-xs font-medium text-zinc-800 dark:text-zinc-200 font-mono">
                      {formatLocalDateTime(selectedAuditLog.started_at)}
                    </p>
                  </div>
                  <div className="p-3.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-1">
                    <span className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">Completed At</span>
                    <p className="text-xs font-medium text-zinc-800 dark:text-zinc-200 font-mono">
                      {selectedAuditLog.completed_at ? formatLocalDateTime(selectedAuditLog.completed_at) : (
                        selectedAuditLog.status === 'RUNNING' ? 'In progress...' : 'Interrupted'
                      )}
                    </p>
                  </div>
                  <div className="p-3.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-1">
                    <span className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">Duration</span>
                    <p className="text-xs font-medium text-zinc-800 dark:text-zinc-200 font-mono">
                      {selectedAuditLog.duration_seconds !== undefined && selectedAuditLog.duration_seconds !== null
                        ? `${selectedAuditLog.duration_seconds}s`
                        : '—'}
                    </p>
                  </div>
                  <div className="p-3.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-1">
                    <span className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">Total Discovered</span>
                    <p className="text-xs font-medium text-zinc-800 dark:text-zinc-200 font-mono">
                      {selectedAuditLog.topics_count} {selectedAuditLog.topics_count === 1 ? 'topic' : 'topics'}
                    </p>
                  </div>
                </div>

                {/* Input Parameters */}
                <div className="space-y-2">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                    <Sliders className="w-3.5 h-3.5" />
                    <span>Input Parameters</span>
                  </div>
                  <div className="p-3.5 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-2">
                    <div className="text-xs">
                      <span className="text-zinc-400 font-medium">Keywords Watched: </span>
                      <div className="flex flex-wrap gap-1.5 mt-1.5">
                        {selectedAuditLog.details?.input?.keywords && selectedAuditLog.details.input.keywords.length > 0 ? (
                          selectedAuditLog.details.input.keywords.map((kw, i) => (
                            <span
                              key={i}
                              className="text-[11px] px-2 py-0.5 rounded-md bg-zinc-200/70 dark:bg-zinc-800 text-zinc-800 dark:text-zinc-200 font-medium"
                            >
                              {kw}
                            </span>
                          ))
                        ) : (
                          <span className="text-zinc-400 italic text-[11px]">Autonomous Default Watchlist</span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Output Topics */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                      <Layers className="w-3.5 h-3.5" />
                      <span>
                        Discovered Topics ({selectedAuditLog.details?.output?.topics?.length || (selectedAuditLog.status === 'SUCCESS' ? selectedAuditLog.topics_count : 0)})
                      </span>
                    </div>
                  </div>

                  {selectedAuditLog.details?.output?.topics && selectedAuditLog.details.output.topics.length > 0 ? (
                    <div className="space-y-2.5">
                      {selectedAuditLog.details.output.topics.map((t, idx) => (
                        <div
                          key={idx}
                          className="p-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900/60 hover:border-purple-300 dark:hover:border-purple-800/80 transition-colors space-y-2"
                        >
                          <div className="flex items-start justify-between gap-3">
                            <h4 className="font-serif font-bold text-xs text-zinc-900 dark:text-zinc-100 leading-snug line-clamp-2">
                              {t.title}
                            </h4>
                            <span className="flex-shrink-0 text-[10px] font-mono font-bold px-1.5 py-0.5 rounded bg-purple-100 dark:bg-purple-950/60 text-purple-700 dark:text-purple-300">
                              Score: {t.score}
                            </span>
                          </div>

                          <div className="flex items-center justify-between text-[11px] pt-1 border-t border-zinc-100 dark:border-zinc-800/60 text-zinc-500 dark:text-zinc-400">
                            <span className="font-medium text-zinc-600 dark:text-zinc-300">
                              {t.source}
                            </span>
                            <div className="flex items-center gap-2">
                              {t.url && (
                                <a
                                  href={t.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="inline-flex items-center gap-1 text-purple-600 dark:text-purple-400 hover:underline text-[11px]"
                                >
                                  <span>Source Link</span>
                                  <ExternalLink className="w-3 h-3" />
                                </a>
                              )}
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => {
                                  setSelectedAuditLog(null);
                                  startSynthesis(t.title, t.url ? [t.url] : []);
                                }}
                                className="h-6 px-2 text-[10px] text-purple-600 dark:text-purple-400 hover:bg-purple-50 dark:hover:bg-purple-950/50 font-semibold cursor-pointer"
                              >
                                <Sparkles className="w-3 h-3 mr-1" />
                                Synthesize
                              </Button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="p-8 text-center rounded-xl border border-dashed border-zinc-200 dark:border-zinc-800 text-xs text-zinc-400 italic">
                      {selectedAuditLog.topics_count > 0
                        ? `${selectedAuditLog.topics_count} topics were discovered (itemized summaries stored in main feed cache).`
                        : 'No topics were discovered in this execution cycle.'}
                    </div>
                  )}
                </div>
              </div>

              {/* Drawer Footer */}
              <div className="p-4 border-t border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-900/50 flex justify-end">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setSelectedAuditLog(null)}
                  className="text-xs cursor-pointer"
                >
                  Close Inspector
                </Button>
              </div>

            </div>
          </div>
        </div>
      )}
    </div>
  );
}

