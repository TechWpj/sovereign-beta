import { useState, useEffect, useRef, useCallback } from 'react';
import { getApiKey } from '../lib/storage';
import { submitTask as apiSubmitTask, cancelTask as apiCancelTask } from '../api/client';

export function useEventStream() {
  const [thoughts, setThoughts] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [timeContext, setTimeContext] = useState(null);
  const [securityAlerts, setSecurityAlerts] = useState([]);
  const [dialogueMessages, setDialogueMessages] = useState([]);
  const esRef = useRef(null);
  const reconnectTimer = useRef(null);
  const seenThoughtIds = useRef(new Set());

  useEffect(() => {
    function connect() {
      // Build URL with API key if set
      let url = '/v1/events';
      const key = getApiKey();
      if (key) {
        url += `?api_key=${encodeURIComponent(key)}`;
      }

      const es = new EventSource(url);
      esRef.current = es;

      es.addEventListener('consciousness_thought', (e) => {
        try {
          const thought = JSON.parse(e.data);
          // Dedup: skip if we've already seen this thought (React strict mode can double-mount)
          const id = thought.timestamp || thought.text;
          if (seenThoughtIds.current.has(id)) return;
          seenThoughtIds.current.add(id);
          // Prune dedup set to prevent unbounded growth in long sessions
          if (seenThoughtIds.current.size > 200) {
            const entries = Array.from(seenThoughtIds.current);
            seenThoughtIds.current = new Set(entries.slice(-100));
          }
          setThoughts((prev) => [...prev.slice(-49), thought]);
        } catch {}
      });

      es.addEventListener('task_queued', (e) => {
        try {
          const data = JSON.parse(e.data);
          setTasks((prev) => {
            const existing = prev.find((t) => t.id === data.task_id);
            if (existing) return prev;
            return [{ id: data.task_id, description: data.description, status: 'queued', progress: [] }, ...prev];
          });
        } catch {}
      });

      es.addEventListener('task_running', (e) => {
        try {
          const data = JSON.parse(e.data);
          setTasks((prev) =>
            prev.map((t) =>
              t.id === data.task_id ? { ...t, status: 'running' } : t
            )
          );
        } catch {}
      });

      es.addEventListener('task_thought', (e) => {
        try {
          const data = JSON.parse(e.data);
          setTasks((prev) =>
            prev.map((t) =>
              t.id === data.task_id
                ? { ...t, progress: [...(t.progress || []), data] }
                : t
            )
          );
        } catch {}
      });

      es.addEventListener('task_tool_call', (e) => {
        try {
          const data = JSON.parse(e.data);
          setTasks((prev) =>
            prev.map((t) =>
              t.id === data.task_id
                ? { ...t, progress: [...(t.progress || []), data] }
                : t
            )
          );
        } catch {}
      });

      es.addEventListener('task_tool_result', (e) => {
        try {
          const data = JSON.parse(e.data);
          setTasks((prev) =>
            prev.map((t) =>
              t.id === data.task_id
                ? { ...t, progress: [...(t.progress || []), data] }
                : t
            )
          );
        } catch {}
      });

      es.addEventListener('task_answer', (e) => {
        try {
          const data = JSON.parse(e.data);
          setTasks((prev) =>
            prev.map((t) =>
              t.id === data.task_id
                ? { ...t, progress: [...(t.progress || []), data] }
                : t
            )
          );
        } catch {}
      });

      es.addEventListener('task_completed', (e) => {
        try {
          const task = JSON.parse(e.data);
          setTasks((prev) =>
            prev.map((t) => (t.id === task.id ? { ...t, ...task } : t))
          );
        } catch {}
      });

      es.addEventListener('task_failed', (e) => {
        try {
          const task = JSON.parse(e.data);
          setTasks((prev) =>
            prev.map((t) => (t.id === task.id ? { ...t, ...task } : t))
          );
        } catch {}
      });

      es.addEventListener('security_alert', (e) => {
        try {
          const alert = JSON.parse(e.data);
          setSecurityAlerts((prev) => [alert, ...prev.slice(-99)]);
        } catch {}
      });

      es.addEventListener('consciousness_question', (e) => {
        try {
          const msg = JSON.parse(e.data);
          setDialogueMessages((prev) => [...prev, msg]);
        } catch {}
      });

      es.addEventListener('heartbeat', (e) => {
        try {
          const ctx = JSON.parse(e.data);
          if (ctx && ctx.current_time) setTimeContext(ctx);
        } catch {}
      });

      es.onerror = () => {
        es.close();
        esRef.current = null;
        // Clear any pending reconnect to avoid stacking multiple timers
        if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
        // Reconnect after 5 seconds
        reconnectTimer.current = setTimeout(connect, 5000);
      };
    }

    connect();

    return () => {
      if (esRef.current) esRef.current.close();
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
    };
  }, []);

  const submitTask = useCallback(async (description) => {
    const task = await apiSubmitTask(description);
    setTasks((prev) => [{ ...task, progress: [] }, ...prev.filter((t) => t.id !== task.id)]);
    return task;
  }, []);

  const cancelTask = useCallback(async (taskId) => {
    await apiCancelTask(taskId);
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, status: 'cancelled' } : t))
    );
  }, []);

  return { thoughts, tasks, timeContext, securityAlerts, dialogueMessages, submitTask, cancelTask };
}
