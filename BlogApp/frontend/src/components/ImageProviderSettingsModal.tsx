'use client';

import React, { useState, useEffect } from 'react';
import {
  X,
  Key,
  ShieldCheck,
  HardDrive,
  ExternalLink,
  Eye,
  EyeOff,
  Check,
  Sparkles,
  Cpu,
  Globe,
  Info,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import {
  ImageProviderType,
  ImageProviderConfig,
  PROVIDER_METADATA,
  getImageProviderConfig,
  saveImageProviderConfig,
} from '@/lib/image-provider-config';

interface ImageProviderSettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSaved?: (config: ImageProviderConfig) => void;
  defaultProvider?: ImageProviderType;
}

export function ImageProviderSettingsModal({
  isOpen,
  onClose,
  onSaved,
  defaultProvider,
}: ImageProviderSettingsModalProps) {
  const [config, setConfig] = useState<ImageProviderConfig>(getImageProviderConfig());
  const [showKey, setShowKey] = useState<boolean>(false);
  const [saveSuccess, setSaveSuccess] = useState<boolean>(false);

  useEffect(() => {
    if (isOpen) {
      const existing = getImageProviderConfig();
      if (defaultProvider) {
        existing.provider = defaultProvider;
      }
      setConfig(existing);
      setShowKey(false);
      setSaveSuccess(false);
    }
  }, [isOpen, defaultProvider]);

  if (!isOpen) return null;

  const currentProvider = config.provider;
  const meta = PROVIDER_METADATA[currentProvider] || PROVIDER_METADATA.gemini;
  const currentKey = config.apiKeys[currentProvider] || '';
  const currentModel = config.models[currentProvider] || meta.defaultModel;

  const handleProviderChange = (provider: ImageProviderType) => {
    setConfig((prev) => ({
      ...prev,
      provider,
    }));
  };

  const handleKeyChange = (val: string) => {
    setConfig((prev) => ({
      ...prev,
      apiKeys: {
        ...prev.apiKeys,
        [currentProvider]: val,
      },
    }));
  };

  const handleModelChange = (modelId: string) => {
    setConfig((prev) => ({
      ...prev,
      models: {
        ...prev.models,
        [currentProvider]: modelId,
      },
    }));
  };

  const handleCustomEndpointChange = (val: string) => {
    setConfig((prev) => ({
      ...prev,
      customEndpoint: val,
    }));
  };

  const handleToggleSaveLocal = (val: boolean) => {
    setConfig((prev) => ({
      ...prev,
      saveLocal: val,
    }));
  };

  const handleSave = () => {
    saveImageProviderConfig(config);
    setSaveSuccess(true);
    if (onSaved) {
      onSaved(config);
    }
    setTimeout(() => {
      setSaveSuccess(false);
      onClose();
    }, 600);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/65 backdrop-blur-xs animate-in fade-in duration-150">
      <div
        className="w-full max-w-2xl bg-white dark:bg-[#121215] border border-zinc-200 dark:border-zinc-800 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[92vh]"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-200 dark:border-zinc-800/80">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-purple-100 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-zinc-900 dark:text-zinc-100">
                AI Image Engine & API Providers
              </h2>
              <p className="text-xs text-zinc-500">
                Manage credentials, models, and local caching across multiple image AI providers
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-200 hover:bg-zinc-100 dark:hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-5 overflow-y-auto">
          {/* Security Banner */}
          <div className="p-3.5 rounded-xl border border-emerald-200 dark:border-emerald-900/50 bg-emerald-50/60 dark:bg-emerald-950/20 flex items-start gap-3 text-xs text-emerald-900 dark:text-emerald-300">
            <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400 mt-0.5 shrink-0" />
            <div className="leading-relaxed">
              <span className="font-semibold">Client-Side Key Isolation: </span>
              Your API keys are stored strictly in your browser (`localStorage`) and sent ephemerally per generation request. They are <strong>never stored</strong> in any database or backend config.
            </div>
          </div>

          {/* Provider Selection Grid */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
                Select Active Provider
              </label>
              <span className="text-[11px] text-zinc-400">
                Pills indicate API keys already configured
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
              {(Object.keys(PROVIDER_METADATA) as ImageProviderType[]).map((prov) => {
                const item = PROVIDER_METADATA[prov];
                const isSelected = currentProvider === prov;
                const hasKey = prov === 'pollinations' || Boolean(config.apiKeys[prov]?.trim());

                return (
                  <button
                    key={prov}
                    type="button"
                    onClick={() => handleProviderChange(prov)}
                    className={`p-3 rounded-xl border text-left flex flex-col justify-between transition-all relative ${
                      isSelected
                        ? 'border-purple-600 bg-purple-50/50 dark:bg-purple-950/30 text-purple-950 dark:text-purple-200 ring-2 ring-purple-500/20'
                        : 'border-zinc-200 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-zinc-900/40 text-zinc-700 dark:text-zinc-300'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1.5 w-full">
                      <div className="flex items-center gap-1.5">
                        <span className="text-base">{item.icon}</span>
                        <span className="text-xs font-bold">{item.shortName}</span>
                      </div>
                      <span
                        className={`inline-flex items-center px-1.5 py-0.5 rounded-full text-[10px] font-mono font-medium ${
                          hasKey
                            ? 'bg-emerald-100 dark:bg-emerald-950/80 text-emerald-700 dark:text-emerald-300'
                            : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-400'
                        }`}
                      >
                        {hasKey ? 'Key Set' : 'No Key'}
                      </span>
                    </div>
                    <span className="text-[11px] text-zinc-500 dark:text-zinc-400 line-clamp-1">
                      {item.badge}
                    </span>
                  </button>
                );
              })}
            </div>
            <p className="text-xs text-zinc-500 dark:text-zinc-400 pt-0.5">
              {meta.description}
            </p>
          </div>

          {/* Custom Endpoint Field (if custom selected) */}
          {currentProvider === 'custom' && (
            <div className="space-y-1.5 p-3.5 rounded-xl border border-purple-200 dark:border-purple-900/40 bg-purple-50/20 dark:bg-purple-950/10">
              <label className="text-xs font-semibold uppercase tracking-wider text-zinc-700 dark:text-zinc-300 flex items-center gap-1.5">
                <Globe className="w-3.5 h-3.5 text-purple-500" />
                <span>Custom API Endpoint URL</span>
              </label>
              <input
                type="text"
                value={config.customEndpoint || ''}
                onChange={(e) => handleCustomEndpointChange(e.target.value)}
                placeholder="https://api.together.xyz/v1/images/generations or http://localhost:5000/generate"
                className="w-full px-3.5 py-2.5 rounded-xl text-xs font-mono bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              <p className="text-[11px] text-zinc-500">
                Supports OpenAI-compatible image endpoints (Together AI, Fal.ai, ComfyUI, etc.)
              </p>
            </div>
          )}

          {/* API Key Input */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400 flex items-center gap-1.5">
                <Key className="w-3.5 h-3.5 text-zinc-400" />
                <span>{meta.keyLabel}</span>
              </label>
              {meta.keyHelpUrl && (
                <a
                  href={meta.keyHelpUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="text-xs text-purple-600 dark:text-purple-400 hover:underline flex items-center gap-1"
                >
                  <span>Get API key</span>
                  <ExternalLink className="w-3 h-3" />
                </a>
              )}
            </div>
            <div className="relative">
              <input
                type={showKey ? 'text' : 'password'}
                value={currentKey}
                onChange={(e) => handleKeyChange(e.target.value)}
                placeholder={meta.keyPlaceholder}
                className="w-full pl-3.5 pr-10 py-2.5 rounded-xl text-xs font-mono bg-zinc-50 dark:bg-zinc-900/70 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              <button
                type="button"
                onClick={() => setShowKey(!showKey)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-200"
              >
                {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
            {meta.keyHelpText && (
              <p className="text-[11px] text-zinc-500 dark:text-zinc-400">
                {meta.keyHelpText}
              </p>
            )}
          </div>

          {/* Model Selection */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400 flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-zinc-400" />
              <span>Model Architecture</span>
            </label>
            <select
              value={currentModel}
              onChange={(e) => handleModelChange(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl text-xs bg-zinc-50 dark:bg-zinc-900/70 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-purple-500"
            >
              {meta.models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label} &mdash; {m.description}
                </option>
              ))}
            </select>
          </div>

          {/* Local Storage Toggle */}
          <div className="p-4 rounded-xl border border-zinc-200 dark:border-zinc-800/80 bg-zinc-50/50 dark:bg-zinc-900/30 flex items-start gap-3">
            <div className="p-2 rounded-lg bg-indigo-100 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 shrink-0 mt-0.5">
              <HardDrive className="w-4 h-4" />
            </div>
            <div className="flex-1 space-y-1">
              <div className="flex items-center justify-between">
                <label
                  htmlFor="toggle-save-local-modal"
                  className="text-xs font-semibold text-zinc-900 dark:text-zinc-100 cursor-pointer"
                >
                  Persist Image to Local Server Storage (Recommended)
                </label>
                <input
                  id="toggle-save-local-modal"
                  type="checkbox"
                  checked={config.saveLocal}
                  onChange={(e) => handleToggleSaveLocal(e.target.checked)}
                  className="w-4 h-4 rounded text-purple-600 focus:ring-purple-500 cursor-pointer"
                />
              </div>
              <p className="text-[11px] text-zinc-500 dark:text-zinc-400 leading-relaxed">
                Downloads image binary to <code>/uploads/hero_images/</code> tagged to the article. External URLs (such as OpenAI DALL-E) expire within 60 minutes.
              </p>
            </div>
          </div>

          {/* Note on Claude */}
          <div className="p-3 rounded-xl bg-zinc-50 dark:bg-zinc-900/60 border border-zinc-200 dark:border-zinc-800 flex items-start gap-2.5 text-zinc-500 dark:text-zinc-400 text-xs">
            <Info className="w-4 h-4 text-purple-500 shrink-0 mt-0.5" />
            <div className="leading-relaxed">
              <strong className="text-zinc-700 dark:text-zinc-300">Looking for Claude?</strong> Anthropic Claude is a language model and does not synthesize images. Claude can write cinematic image prompts, but image rendering requires Gemini, OpenAI, Flux, or Stability.
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3.5 border-t border-zinc-200 dark:border-zinc-800/80 flex items-center justify-end gap-3 bg-zinc-50/50 dark:bg-zinc-900/20">
          <Button type="button" variant="outline" size="sm" onClick={onClose}>
            Cancel
          </Button>
          <Button
            type="button"
            size="sm"
            onClick={handleSave}
            className="bg-purple-600 hover:bg-purple-700 text-white gap-1.5"
          >
            {saveSuccess ? (
              <>
                <Check className="w-4 h-4" />
                <span>Saved!</span>
              </>
            ) : (
              <span>Save Configuration</span>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
