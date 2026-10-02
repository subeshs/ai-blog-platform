'use client';

import React from 'react';
import { Settings, Sparkles } from 'lucide-react';
import {
  ImageProviderType,
  ImageProviderConfig,
  PROVIDER_METADATA,
  hasApiKey,
  saveImageProviderConfig,
} from '@/lib/image-provider-config';

interface ImageProviderSelectorProps {
  config: ImageProviderConfig;
  onChange: (config: ImageProviderConfig) => void;
  onOpenSettings: (provider?: ImageProviderType) => void;
  disabled?: boolean;
}

export function ImageProviderSelector({
  config,
  onChange,
  onOpenSettings,
  disabled = false,
}: ImageProviderSelectorProps) {
  const currentProvider = config.provider;
  const currentMeta = PROVIDER_METADATA[currentProvider] || PROVIDER_METADATA.gemini;
  const currentHasKey = hasApiKey(config, currentProvider);

  const handleSelectProvider = (prov: ImageProviderType) => {
    const updated: ImageProviderConfig = {
      ...config,
      provider: prov,
    };
    onChange(updated);
    saveImageProviderConfig(updated);
  };

  return (
    <div className="flex items-center gap-2 flex-wrap">
      {/* Provider Selector Dropdown */}
      <div className="flex items-center gap-1.5 bg-zinc-100 dark:bg-zinc-900/90 p-1 rounded-xl border border-zinc-200 dark:border-zinc-800 text-xs">
        <span className="text-[11px] font-semibold text-zinc-400 pl-1 uppercase tracking-wider hidden sm:inline">
          Provider:
        </span>
        <select
          value={currentProvider}
          onChange={(e) => handleSelectProvider(e.target.value as ImageProviderType)}
          disabled={disabled}
          className="bg-white dark:bg-zinc-950 font-medium px-2 py-1 rounded-lg border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-1 focus:ring-purple-500 cursor-pointer text-xs"
        >
          {(Object.keys(PROVIDER_METADATA) as ImageProviderType[]).map((p) => {
            const m = PROVIDER_METADATA[p];
            const ready = hasApiKey(config, p);
            return (
              <option key={p} value={p}>
                {m.icon} {m.shortName} &mdash; {ready ? '🟢 Key Ready' : '⚪ Needs Key'}
              </option>
            );
          })}
        </select>

        {/* Current Key Indicator Badge */}
        <span
          className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[10px] font-medium font-mono ${
            currentHasKey
              ? 'bg-emerald-100 dark:bg-emerald-950/70 text-emerald-700 dark:text-emerald-300'
              : 'bg-amber-100 dark:bg-amber-950/70 text-amber-700 dark:text-amber-300'
          }`}
          title={currentHasKey ? 'API key active for this provider' : 'Click settings to add API key'}
        >
          <span className={`w-1.5 h-1.5 rounded-full ${currentHasKey ? 'bg-emerald-500' : 'bg-amber-500'}`} />
          {currentHasKey ? 'Ready' : 'No Key'}
        </span>
      </div>

      {/* Settings Gear Button */}
      <button
        type="button"
        onClick={() => onOpenSettings(currentProvider)}
        disabled={disabled}
        className="p-1.5 rounded-xl border border-zinc-200 dark:border-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200 transition-colors"
        title="Manage API Keys & Models"
      >
        <Settings className="w-3.5 h-3.5 text-purple-500" />
      </button>
    </div>
  );
}
