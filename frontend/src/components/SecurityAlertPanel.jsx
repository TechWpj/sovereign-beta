import { useState, useEffect, useMemo } from 'react';
import { Shield, AlertTriangle, XCircle, Info, RefreshCw } from 'lucide-react';
import { getSecurityEvents } from '../api/client';

const SEVERITY_CONFIG = {
  notable: {
    border: 'border-yellow-500',
    bg: 'bg-yellow-500/5',
    badge: 'bg-yellow-500/20 text-yellow-400',
    icon: <Info size={13} className="text-yellow-400" />,
    label: 'Notable',
  },
  concerning: {
    border: 'border-orange-500',
    bg: 'bg-orange-500/5',
    badge: 'bg-orange-500/20 text-orange-400',
    icon: <AlertTriangle size={13} className="text-orange-400" />,
    label: 'Concerning',
  },
  critical: {
    border: 'border-red-500',
    bg: 'bg-red-500/10',
    badge: 'bg-red-500/20 text-red-400',
    icon: <XCircle size={13} className="text-red-400" />,
    label: 'Critical',
  },
};

function formatTimestamp(ts) {
  if (!ts) return '';
  const d = typeof ts === 'number' ? new Date(ts * 1000) : new Date(ts);
  if (isNaN(d.getTime())) return '';
  return d.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });
}

function isRecentEvent(ts, thresholdSeconds) {
  if (!ts) return false;
  const eventTime = typeof ts === 'number' ? ts * 1000 : new Date(ts).getTime();
  return Date.now() - eventTime < thresholdSeconds * 1000;
}

export default function SecurityAlertPanel({ liveAlerts = [] }) {
  const [persistedEvents, setPersistedEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filterLevel, setFilterLevel] = useState('all');

  async function fetchEvents() {
    setLoading(true);
    try {
      const data = await getSecurityEvents(null, 100);
      setPersistedEvents(data.events || data || []);
    } catch {
      // Silently handle fetch errors; persisted list remains as-is
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchEvents();
    const interval = setInterval(fetchEvents, 60_000);
    return () => clearInterval(interval);
  }, []);

  // Merge live alerts with persisted events, dedup by id, sort descending by timestamp
  const mergedEvents = useMemo(() => {
    const byId = new Map();
    for (const evt of persistedEvents) {
      if (evt.id) byId.set(evt.id, evt);
    }
    for (const evt of liveAlerts) {
      if (evt.id) byId.set(evt.id, evt);
    }
    return Array.from(byId.values()).sort((a, b) => {
      const tsA = typeof a.timestamp === 'number' ? a.timestamp : new Date(a.timestamp).getTime() / 1000;
      const tsB = typeof b.timestamp === 'number' ? b.timestamp : new Date(b.timestamp).getTime() / 1000;
      return tsB - tsA;
    });
  }, [persistedEvents, liveAlerts]);

  // Apply filter
  const filteredEvents = useMemo(() => {
    if (filterLevel === 'all') return mergedEvents;
    return mergedEvents.filter((evt) => evt.level === filterLevel);
  }, [mergedEvents, filterLevel]);

  // Badge count: critical events in last 10 minutes
  const criticalRecentCount = useMemo(() => {
    return mergedEvents.filter(
      (evt) => evt.level === 'critical' && isRecentEvent(evt.timestamp, 600)
    ).length;
  }, [mergedEvents]);

  const filterButtons = [
    { key: 'all', label: 'All' },
    { key: 'notable', label: 'Notable' },
    { key: 'concerning', label: 'Concerning' },
    { key: 'critical', label: 'Critical' },
  ];

  return (
    <div className="flex flex-col h-full bg-titan-surface text-titan-text">
      {/* Header */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-titan-border">
        <Shield size={18} className="text-red-400" />
        <h2 className="text-sm font-semibold">Security Events</h2>
        {criticalRecentCount > 0 && (
          <span className="rounded-full bg-red-500/20 px-2 py-0.5 text-[10px] font-medium text-red-400">
            {criticalRecentCount} critical
          </span>
        )}
        <button
          onClick={fetchEvents}
          disabled={loading}
          className="ml-auto rounded-md p-1.5 text-titan-text-muted hover:text-titan-text hover:bg-titan-surface/80 transition-colors disabled:opacity-40"
          title="Refresh events"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      {/* Filter buttons */}
      <div className="flex gap-1 px-4 py-2 border-b border-titan-border">
        {filterButtons.map((btn) => (
          <button
            key={btn.key}
            onClick={() => setFilterLevel(btn.key)}
            className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors ${
              filterLevel === btn.key
                ? 'bg-titan-accent/20 text-titan-accent'
                : 'text-titan-text-muted hover:text-titan-text hover:bg-titan-surface/80'
            }`}
          >
            {btn.label}
          </button>
        ))}
      </div>

      {/* Event list */}
      <div className="flex-1 overflow-y-auto px-4 py-2 space-y-2">
        {filteredEvents.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-titan-text-muted">
            <Shield size={40} className="mb-3 opacity-30" />
            <p className="text-sm">No security events recorded</p>
          </div>
        ) : (
          filteredEvents.map((evt) => {
            const config = SEVERITY_CONFIG[evt.level] || SEVERITY_CONFIG.notable;
            const shouldPulse =
              evt.level === 'critical' && isRecentEvent(evt.timestamp, 60);

            return (
              <div
                key={evt.id}
                className={`rounded-md border-l-4 ${config.border} ${config.bg} ${
                  shouldPulse ? 'animate-pulse' : ''
                } px-3 py-2`}
              >
                {/* Top row: badge + timestamp */}
                <div className="flex items-center gap-2 mb-1">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium ${config.badge}`}
                  >
                    {config.icon}
                    {config.label}
                  </span>
                  <span className="text-[10px] text-titan-text-muted font-mono ml-auto">
                    {formatTimestamp(evt.timestamp)}
                  </span>
                </div>

                {/* Process + remote info */}
                {(evt.process_name || evt.remote_ip) && (
                  <div className="flex items-center gap-2 text-[11px] text-titan-text-muted mb-0.5">
                    {evt.process_name && (
                      <span className="font-mono">{evt.process_name}</span>
                    )}
                    {evt.remote_ip && (
                      <span className="font-mono text-titan-text-muted/70">
                        {evt.remote_ip}
                        {evt.remote_port ? `:${evt.remote_port}` : ''}
                      </span>
                    )}
                  </div>
                )}

                {/* Action taken */}
                {evt.action && (
                  <div className="text-[11px] text-titan-text-muted/80 mb-0.5">
                    <span className="font-medium text-titan-text-muted">Action:</span>{' '}
                    <span className="font-mono">{evt.action}</span>
                  </div>
                )}

                {/* Details */}
                {evt.details && (
                  <p className="text-[11px] leading-relaxed text-titan-text-muted/70">
                    {evt.details}
                  </p>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
