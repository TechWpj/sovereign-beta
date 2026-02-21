import { User, Bot } from 'lucide-react';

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
        <span className="whitespace-pre-wrap break-words">{message.content}</span>
        {isStreaming && !isUser && (
          <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-titan-text-muted align-middle" />
        )}
      </div>
    </div>
  );
}
