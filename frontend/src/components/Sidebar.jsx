import { useState } from 'react';
import { Plus, Trash2, MessageSquare, Key } from 'lucide-react';
import { getApiKey, saveApiKey } from '../lib/storage';
import ConsciousnessPanel from './ConsciousnessPanel';
import BackgroundTaskPanel from './BackgroundTaskPanel';
import VoicePanel from './VoicePanel';
import ProfilePanel from './ProfilePanel';

export default function Sidebar({
  conversations,
  activeId,
  onSelect,
  onCreate,
  onDelete,
  thoughts,
  tasks,
  onSubmitTask,
  onCancelTask,
}) {
  const [apiKey, setApiKey] = useState(() => getApiKey());
  const [hoveredId, setHoveredId] = useState(null);

  function handleApiKeyChange(e) {
    const val = e.target.value;
    setApiKey(val);
    saveApiKey(val);
  }

  const sorted = [...conversations].sort((a, b) => b.updatedAt - a.updatedAt);

  return (
    <div className="flex h-full w-64 shrink-0 flex-col border-r border-titan-border bg-titan-sidebar">
      {/* Header */}
      <div className="flex items-center gap-2 border-b border-titan-border px-4 py-4">
        <div className="h-7 w-7 rounded-lg bg-titan-accent flex items-center justify-center">
          <MessageSquare size={14} className="text-white" />
        </div>
        <span className="text-sm font-semibold tracking-wide">Sovereign Titan</span>
      </div>

      {/* New chat button */}
      <div className="px-3 py-2">
        <button
          onClick={onCreate}
          className="flex w-full items-center gap-2 rounded-lg border border-titan-border px-3 py-2 text-sm text-titan-text-muted transition-colors hover:bg-titan-surface hover:text-titan-text"
        >
          <Plus size={16} />
          New Chat
        </button>
      </div>

      {/* Conversation list */}
      <div className="flex-1 overflow-y-auto px-2 py-1">
        {sorted.map((conv) => (
          <button
            key={conv.id}
            onClick={() => onSelect(conv.id)}
            onMouseEnter={() => setHoveredId(conv.id)}
            onMouseLeave={() => setHoveredId(null)}
            className={`group mb-0.5 flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm transition-colors ${
              conv.id === activeId
                ? 'bg-titan-surface text-titan-text'
                : 'text-titan-text-muted hover:bg-titan-surface/50 hover:text-titan-text'
            }`}
          >
            <span className="truncate">{conv.title}</span>
            {hoveredId === conv.id && (
              <span
                role="button"
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(conv.id);
                }}
                className="ml-1 shrink-0 rounded p-0.5 text-titan-text-muted hover:text-red-400"
              >
                <Trash2 size={14} />
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Consciousness panel */}
      <ConsciousnessPanel thoughts={thoughts} />

      {/* Background tasks panel */}
      <BackgroundTaskPanel tasks={tasks} onSubmit={onSubmitTask} onCancel={onCancelTask} />

      {/* Voice control panel */}
      <VoicePanel />

      {/* User profile panel */}
      <ProfilePanel />

      {/* API key */}
      <div className="border-t border-titan-border p-3">
        <div className="flex items-center gap-1.5 mb-1.5 text-xs text-titan-text-muted">
          <Key size={12} />
          API Key
        </div>
        <input
          type="password"
          value={apiKey}
          onChange={handleApiKeyChange}
          placeholder="Optional"
          className="w-full rounded-lg border border-titan-border bg-titan-surface px-3 py-1.5 text-xs text-titan-text placeholder-titan-text-muted outline-none focus:border-titan-accent"
        />
      </div>
    </div>
  );
}
