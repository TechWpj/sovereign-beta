import { getApiKey } from '../lib/storage';

function headers() {
  const h = { 'Content-Type': 'application/json' };
  const key = getApiKey();
  if (key) h['Authorization'] = `Bearer ${key}`;
  return h;
}

export async function fetchModels() {
  const res = await fetch('/v1/models', { headers: headers() });
  if (!res.ok) throw new Error(`Models request failed: ${res.status}`);
  const json = await res.json();
  return json.data || [];
}

export async function fetchTools() {
  try {
    const res = await fetch('/v1/tools', { headers: headers() });
    if (!res.ok) return [];
    const json = await res.json();
    return json.schemas || [];
  } catch {
    return [];
  }
}

export async function checkHealth() {
  try {
    const res = await fetch('/health', { signal: AbortSignal.timeout(5000) });
    return res.ok;
  } catch {
    return false;
  }
}

export async function speakText(text) {
  const res = await fetch('/v1/voice/speak', {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ text }),
  });
  if (!res.ok) throw new Error(`Speak request failed: ${res.status}`);
  return res.blob();
}

export async function transcribeAudio(audioBlob) {
  const form = new FormData();
  form.append('audio', audioBlob, 'recording.wav');
  const h = {};
  const key = getApiKey();
  if (key) h['Authorization'] = `Bearer ${key}`;
  const res = await fetch('/v1/voice/transcribe', {
    method: 'POST',
    headers: h,
    body: form,
  });
  if (!res.ok) throw new Error(`Transcribe request failed: ${res.status}`);
  const json = await res.json();
  return json.text || '';
}

export async function submitTask(description) {
  const res = await fetch('/v1/tasks', {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ description }),
  });
  if (!res.ok) throw new Error(`Submit task failed: ${res.status}`);
  return res.json();
}

export async function listTasks(status) {
  const url = status ? `/v1/tasks?status=${status}` : '/v1/tasks';
  const res = await fetch(url, { headers: headers() });
  if (!res.ok) throw new Error(`List tasks failed: ${res.status}`);
  const json = await res.json();
  return json.tasks || [];
}

export async function cancelTask(taskId) {
  const res = await fetch(`/v1/tasks/${taskId}`, {
    method: 'DELETE',
    headers: headers(),
  });
  if (!res.ok) throw new Error(`Cancel task failed: ${res.status}`);
  return res.json();
}

export async function getThoughts(n = 10) {
  try {
    const res = await fetch(`/v1/consciousness/thoughts?n=${n}`, { headers: headers() });
    if (!res.ok) return [];
    const json = await res.json();
    return json.thoughts || [];
  } catch {
    return [];
  }
}

export async function getConsciousnessLedgers() {
  try {
    const res = await fetch('/v1/consciousness/ledgers', { headers: headers() });
    if (!res.ok) return {};
    const json = await res.json();
    return json.ledgers || {};
  } catch {
    return {};
  }
}

export async function getConsciousnessModes() {
  try {
    const res = await fetch('/v1/consciousness/modes', { headers: headers() });
    if (!res.ok) return { mode_weights: {}, mode_history: [] };
    return res.json();
  } catch {
    return { mode_weights: {}, mode_history: [] };
  }
}

export async function fetchVoiceStatus() {
  try {
    const res = await fetch('/v1/voice/status', { headers: headers() });
    if (!res.ok) return { continuous_listening: false, auto_respond: false, wake_word: 'titan' };
    return res.json();
  } catch {
    return { continuous_listening: false, auto_respond: false, wake_word: 'titan' };
  }
}

export async function toggleVoiceListen() {
  const res = await fetch('/v1/voice/listen/toggle', {
    method: 'POST',
    headers: headers(),
  });
  if (!res.ok) throw new Error(`Voice listen toggle failed: ${res.status}`);
  return res.json();
}

export async function fetchVoiceEvents() {
  try {
    const res = await fetch('/v1/voice/events', { headers: headers() });
    if (!res.ok) return [];
    const json = await res.json();
    return json.events || [];
  } catch {
    return [];
  }
}

export async function speakVoiceResponse(text) {
  const res = await fetch('/v1/voice/speak-response', {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ text }),
  });
  if (!res.ok) throw new Error(`Voice speak-response failed: ${res.status}`);
  return res.json();
}

export async function stopVoiceSpeaking() {
  const res = await fetch('/v1/voice/stop-speaking', {
    method: 'POST',
    headers: headers(),
  });
  if (!res.ok) throw new Error(`Voice stop speaking failed: ${res.status}`);
  return res.json();
}

export async function updateVoiceSettings(settings) {
  const res = await fetch('/v1/voice/settings', {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify(settings),
  });
  if (!res.ok) throw new Error(`Voice settings update failed: ${res.status}`);
  return res.json();
}

export async function toggleVoiceAutoRespond() {
  const res = await fetch('/v1/voice/auto-respond/toggle', {
    method: 'POST',
    headers: headers(),
  });
  if (!res.ok) throw new Error(`Voice auto-respond toggle failed: ${res.status}`);
  return res.json();
}

export async function getProfile(adminKey) {
  const h = { 'Content-Type': 'application/json' };
  if (adminKey) h['Authorization'] = `Bearer ${adminKey}`;
  const res = await fetch('/v1/user/profile', { headers: h });
  if (res.status === 401) throw new Error('unauthorized');
  if (!res.ok) throw new Error(`Get profile failed: ${res.status}`);
  return res.json();
}

export async function updateProfile(profile, adminKey) {
  const h = { 'Content-Type': 'application/json' };
  if (adminKey) h['Authorization'] = `Bearer ${adminKey}`;
  const res = await fetch('/v1/user/profile', {
    method: 'PUT',
    headers: h,
    body: JSON.stringify(profile),
  });
  if (res.status === 401) throw new Error('unauthorized');
  if (!res.ok) throw new Error(`Update profile failed: ${res.status}`);
  return res.json();
}

// --- Automation endpoints ---

export async function startAutomation(description, { headless = false } = {}) {
  const res = await fetch('/v1/automation/start', {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ description, headless }),
  });
  if (!res.ok) throw new Error(`Start automation failed: ${res.status}`);
  return res.json();
}

export async function confirmAutomation(taskId, fieldOverrides) {
  const body = {};
  if (fieldOverrides) body.field_overrides = fieldOverrides;
  const res = await fetch(`/v1/automation/${taskId}/confirm`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Confirm automation failed: ${res.status}`);
  return res.json();
}

export async function cancelAutomation(taskId) {
  const res = await fetch(`/v1/automation/${taskId}/cancel`, {
    method: 'POST',
    headers: headers(),
  });
  if (!res.ok) throw new Error(`Cancel automation failed: ${res.status}`);
  return res.json();
}

export async function listAutomations() {
  const res = await fetch('/v1/automation/tasks', { headers: headers() });
  if (!res.ok) throw new Error(`List automations failed: ${res.status}`);
  return res.json();
}

// --- Security Events ---

export async function getSecurityEvents(level = null, limit = 100) {
  const params = new URLSearchParams();
  if (level) params.set('level', level);
  if (limit) params.set('limit', String(limit));
  const qs = params.toString();
  const res = await fetch(`/v1/security/events${qs ? '?' + qs : ''}`, { headers: headers() });
  if (!res.ok) return { events: [] };
  return res.json();
}

// --- Security scan/report ---

export async function triggerSecurityScan() {
  const res = await fetch('/v1/security/scan', {
    method: 'POST',
    headers: headers(),
  });
  if (!res.ok) throw new Error(`Security scan failed: ${res.status}`);
  return res.json();
}

export async function getSecurityReport() {
  const res = await fetch('/v1/security/report', { headers: headers() });
  if (!res.ok) throw new Error(`Security report failed: ${res.status}`);
  return res.json();
}

// --- Chat streaming ---

export async function* chatStream(messages, model, signal) {
  const res = await fetch('/v1/chat/completions', {
    method: 'POST',
    headers: headers(),
    signal,
    body: JSON.stringify({
      model,
      messages,
      stream: true,
    }),
  });

  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`Chat request failed (${res.status}): ${text}`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop();

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || !trimmed.startsWith('data:')) continue;

      const payload = trimmed.slice(5).trim();
      if (payload === '[DONE]') return;

      try {
        const parsed = JSON.parse(payload);
        const delta = parsed.choices?.[0]?.delta;
        if (!delta) continue;

        // Intermediate agent steps (thought, tool_call, tool_result, phase events)
        if (delta.tool_meta) {
          yield delta.tool_meta;
          continue;
        }

        // Normal text content
        if (delta.content) {
          yield { type: 'token', content: delta.content };
        }
      } catch {
        // skip malformed chunks
      }
    }
  }
}
