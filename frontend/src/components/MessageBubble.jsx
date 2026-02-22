import { useState, useEffect, useRef } from 'react';
import { User, Bot, Brain, Wrench, CheckCircle, XCircle, ChevronDown, ChevronRight } from 'lucide-react';

function ToolActivity({ toolCalls, isStreaming }) {
  const [expanded, setExpanded] = useState(true);
  const wasStreaming = useRef(isStreaming);

  // Auto-collapse when streaming finishes
  useEffect(() => {
    if (wasStreaming.current && !isStreaming) {
      setExpanded(false);
    }
    wasStreaming.current = isStreaming;
  }, [isStreaming]);

  if (!toolCalls || toolCalls.length === 0) return null;

  return (
    <div className="mb-2 rounded-lg border border-titan-border bg-titan-bg/50 text-xs">
      <button
        onClick={() => setExpanded((v) => !v)}
        className="flex w-full items-center gap-1.5 px-3 py-1.5 text-titan-text-muted hover:text-titan-text transition-colors"
      >
        {expanded ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
        <Wrench size={12} />
        <span>Tool Activity ({toolCalls.length} step{toolCalls.length !== 1 ? 's' : ''})</span>
        {isStreaming && (
          <span className="ml-auto inline-block h-2 w-2 animate-pulse rounded-full bg-titan-accent" />
        )}
      </button>

      {expanded && (
        <div className="flex flex-col gap-1 px-3 pb-2">
          {toolCalls.map((tc, i) => (
            <ToolStep key={i} step={tc} />
          ))}
        </div>
      )}
    </div>
  );
}

function ToolStep({ step }) {
  const [detailOpen, setDetailOpen] = useState(false);

  if (step.type === 'thought') {
    return (
      <div className="flex items-start gap-1.5 text-titan-text-muted italic">
        <Brain size={12} className="mt-0.5 shrink-0 text-purple-400" />
        <span>{step.content}</span>
      </div>
    );
  }

  if (step.type === 'tool_call') {
    return (
      <div>
        <button
          onClick={() => setDetailOpen((v) => !v)}
          className="flex items-center gap-1.5 text-titan-text hover:text-titan-accent transition-colors"
        >
          <Wrench size={12} className="shrink-0 text-blue-400" />
          <span className="rounded-full bg-blue-500/20 px-2 py-0.5 text-blue-300 font-mono">
            {step.tool}
          </span>
          {step.input && Object.keys(step.input).length > 0 && (
            detailOpen ? <ChevronDown size={10} /> : <ChevronRight size={10} />
          )}
        </button>
        {detailOpen && step.input && (
          <pre className="mt-1 ml-5 max-h-32 overflow-auto rounded bg-titan-bg p-2 text-titan-text-muted font-mono text-[10px] leading-tight">
            {JSON.stringify(step.input, null, 2)}
          </pre>
        )}
      </div>
    );
  }

  if (step.type === 'tool_result') {
    const success = step.success !== false;
    return (
      <div>
        <button
          onClick={() => setDetailOpen((v) => !v)}
          className="flex items-center gap-1.5 text-titan-text-muted hover:text-titan-text transition-colors"
        >
          {success ? (
            <CheckCircle size={12} className="shrink-0 text-green-400" />
          ) : (
            <XCircle size={12} className="shrink-0 text-red-400" />
          )}
          <span className="font-mono">{step.tool}</span>
          <span className="truncate max-w-[300px]">
            {String(step.output || '').slice(0, 80)}
            {String(step.output || '').length > 80 ? '...' : ''}
          </span>
          {detailOpen ? <ChevronDown size={10} /> : <ChevronRight size={10} />}
        </button>
        {detailOpen && (
          <pre className="mt-1 ml-5 max-h-48 overflow-auto rounded bg-titan-bg p-2 text-titan-text-muted font-mono text-[10px] leading-tight whitespace-pre-wrap break-words">
            {step.output}
          </pre>
        )}
      </div>
    );
  }

  return null;
}

export default function MessageBubble({ message, isStreaming }) {
  const isUser = message.role === 'user';

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
          isUser ? 'bg-titan-accent' : 'bg-titan-surface'
        }`}
      >
        {isUser ? <User size={16} /> : <Bot size={16} />}
      </div>

      <div
        className={`max-w-[75%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
          isUser
            ? 'bg-titan-accent text-white'
            : 'bg-titan-surface text-titan-text'
        }`}
      >
        {!isUser && message.toolCalls && message.toolCalls.length > 0 && (
          <ToolActivity toolCalls={message.toolCalls} isStreaming={isStreaming} />
        )}
        <span className="whitespace-pre-wrap break-words">{message.content}</span>
        {isStreaming && !isUser && (
          <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-titan-text-muted align-middle" />
        )}
      </div>
    </div>
  );
}
