import { useState, useRef, useCallback } from 'react';
import { chatStream } from '../api/client';
import { DEFAULT_MODEL } from '../lib/constants';

export function useChat({ addMessage, updateLastMessage }) {
  const [isStreaming, setIsStreaming] = useState(false);
  const abortRef = useRef(null);

  const sendMessage = useCallback(
    async (content, conversation) => {
      if (!conversation || isStreaming) return;

      const convId = conversation.id;

      const userMsg = {
        id: crypto.randomUUID(),
        role: 'user',
        content,
        timestamp: Date.now(),
      };
      addMessage(convId, userMsg);

      const apiMessages = [
        ...conversation.messages.map((m) => ({
          role: m.role,
          content: m.content,
        })),
        { role: 'user', content },
      ];

      const assistantMsg = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: '',
        timestamp: Date.now(),
      };
      addMessage(convId, assistantMsg);

      setIsStreaming(true);
      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const stream = chatStream(apiMessages, DEFAULT_MODEL, controller.signal);
        for await (const token of stream) {
          updateLastMessage(convId, (prev) => prev + token);
        }
      } catch (err) {
        if (err.name !== 'AbortError') {
          updateLastMessage(convId, (prev) =>
            prev + (prev ? '\n\n' : '') + `[Error: ${err.message}]`,
          );
        }
      } finally {
        setIsStreaming(false);
        abortRef.current = null;
      }
    },
    [isStreaming, addMessage, updateLastMessage],
  );

  const stopStreaming = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  return { isStreaming, sendMessage, stopStreaming };
}
