from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Dict

try:
    from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    Counter = Histogram = Gauge = Info = None  # type: ignore[assignment,misc]
    generate_latest = None  # type: ignore[assignment]


class MetricsCollector:
    """
    Prometheus-compatible metrics collection.

    Tracks:
    - Request counts and latencies
    - Token throughput
    - Memory usage
    - Error rates
    - Component health
    """

    def __init__(self, namespace: str = "sovereign_titan"):
        self.namespace = namespace
        self.logger = logging.getLogger("Metrics")

        # Initialize metrics if Prometheus available
        self.enabled = PROMETHEUS_AVAILABLE

        if self.enabled:
            self._init_prometheus_metrics()
        else:
            self._init_fallback_metrics()

        self.logger.info(f"Metrics collector initialized (prometheus={self.enabled})")

    def _init_prometheus_metrics(self):
        """Initialize Prometheus metrics."""
        ns = self.namespace

        # Counters
        self.requests_total = Counter(
            f'{ns}_requests_total',
            'Total requests processed',
            ['endpoint', 'status']
        )
        self.tokens_total = Counter(
            f'{ns}_tokens_total',
            'Total tokens processed',
            ['type']  # input, output
        )
        self.errors_total = Counter(
            f'{ns}_errors_total',
            'Total errors',
            ['component', 'error_type']
        )
        self.tool_calls_total = Counter(
            f'{ns}_tool_calls_total',
            'Total tool calls',
            ['tool_name', 'status']
        )

        # Histograms
        self.request_latency = Histogram(
            f'{ns}_request_latency_seconds',
            'Request latency in seconds',
            ['endpoint'],
            buckets=[.01, .05, .1, .25, .5, 1, 2.5, 5, 10, 30, 60]
        )
        self.inference_latency = Histogram(
            f'{ns}_inference_latency_seconds',
            'Model inference latency',
            buckets=[.1, .25, .5, 1, 2.5, 5, 10, 30]
        )
        self.tokens_per_second = Histogram(
            f'{ns}_tokens_per_second',
            'Token generation rate',
            buckets=[1, 5, 10, 25, 50, 100, 200, 500]
        )

        # Gauges
        self.active_requests = Gauge(
            f'{ns}_active_requests',
            'Currently active requests'
        )
        self.memory_usage_bytes = Gauge(
            f'{ns}_memory_usage_bytes',
            'Memory usage in bytes',
            ['type']  # rss, vms, gpu
        )
        self.energy_level = Gauge(
            f'{ns}_energy_level',
            'Metabolic energy level'
        )
        self.component_health = Gauge(
            f'{ns}_component_health',
            'Component health status',
            ['component']
        )

        # Info
        self.build_info = Info(
            f'{ns}_build_info',
            'Build information'
        )

    def _init_fallback_metrics(self):
        """Initialize fallback in-memory metrics."""
        self._metrics = {
            "requests_total": defaultdict(int),
            "tokens_total": {"input": 0, "output": 0},
            "errors_total": defaultdict(int),
            "tool_calls_total": defaultdict(int),
            "latencies": [],
            "active_requests": 0
        }

    def record_request(self, endpoint: str, status: str, latency: float):
        """Record a request."""
        if self.enabled:
            self.requests_total.labels(endpoint=endpoint, status=status).inc()
            self.request_latency.labels(endpoint=endpoint).observe(latency)
        else:
            self._metrics["requests_total"][(endpoint, status)] += 1
            self._metrics["latencies"].append(latency)

    def record_tokens(self, input_tokens: int, output_tokens: int):
        """Record token counts."""
        if self.enabled:
            self.tokens_total.labels(type="input").inc(input_tokens)
            self.tokens_total.labels(type="output").inc(output_tokens)
        else:
            self._metrics["tokens_total"]["input"] += input_tokens
            self._metrics["tokens_total"]["output"] += output_tokens

    def record_inference(self, latency: float, tokens_generated: int):
        """Record inference metrics."""
        if self.enabled:
            self.inference_latency.observe(latency)
            if latency > 0:
                self.tokens_per_second.observe(tokens_generated / latency)
        else:
            self._metrics["latencies"].append(latency)

    def record_error(self, component: str, error_type: str):
        """Record an error."""
        if self.enabled:
            self.errors_total.labels(component=component, error_type=error_type).inc()
        else:
            self._metrics["errors_total"][(component, error_type)] += 1

    def record_tool_call(self, tool_name: str, success: bool):
        """Record a tool call."""
        status = "success" if success else "failure"
        if self.enabled:
            self.tool_calls_total.labels(tool_name=tool_name, status=status).inc()
        else:
            self._metrics["tool_calls_total"][(tool_name, status)] += 1

    def set_active_requests(self, count: int):
        """Set active request count."""
        if self.enabled:
            self.active_requests.set(count)
        else:
            self._metrics["active_requests"] = count

    def set_memory_usage(self, rss: int, vms: int, gpu: int = 0):
        """Set memory usage metrics."""
        if self.enabled:
            self.memory_usage_bytes.labels(type="rss").set(rss)
            self.memory_usage_bytes.labels(type="vms").set(vms)
            self.memory_usage_bytes.labels(type="gpu").set(gpu)

    def set_energy_level(self, energy: float):
        """Set metabolic energy level."""
        if self.enabled:
            self.energy_level.set(energy)

    def set_component_health(self, component: str, healthy: bool):
        """Set component health status."""
        if self.enabled:
            self.component_health.labels(component=component).set(1 if healthy else 0)

    def set_build_info(self, version: str, codename: str, build_date: str):
        """Set build information."""
        if self.enabled:
            self.build_info.info({
                'version': version,
                'codename': codename,
                'build_date': build_date
            })

    def get_metrics_text(self) -> str:
        """Get metrics in Prometheus text format."""
        if self.enabled:
            return generate_latest().decode('utf-8')
        else:
            # Generate simple text format for fallback
            lines = []
            for key, value in self._metrics.items():
                if isinstance(value, dict):
                    for k, v in value.items():
                        lines.append(f"{self.namespace}_{key}{{labels=\"{k}\"}} {v}")
                else:
                    lines.append(f"{self.namespace}_{key} {value}")
            return "\n".join(lines)
