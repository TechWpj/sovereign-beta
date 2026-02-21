from __future__ import annotations

import time
from typing import Any, Dict

from sovereign_titan.observability.metrics import MetricsCollector
from sovereign_titan.observability.structured_logging import StructuredLogger
from sovereign_titan.observability.health import HealthChecker


class ObservabilityStack:
    """
    Complete observability stack combining metrics, logging, and health checks.
    """

    def __init__(self, namespace: str = "sovereign_titan"):
        self.metrics = MetricsCollector(namespace)
        self.logger = StructuredLogger(namespace)
        self.health = HealthChecker()

        # Request context
        self._request_context: Dict[str, Any] = {}

    def start_request(self, request_id: str, endpoint: str) -> Dict[str, Any]:
        """Start tracking a request."""
        context = {
            "request_id": request_id,
            "endpoint": endpoint,
            "start_time": time.time()
        }
        self._request_context[request_id] = context
        self.metrics.set_active_requests(len(self._request_context))
        self.logger.bind(request_id=request_id).info("Request started", endpoint=endpoint)
        return context

    def end_request(self, request_id: str, status: str):
        """End tracking a request."""
        context = self._request_context.pop(request_id, None)
        if context:
            latency = time.time() - context["start_time"]
            self.metrics.record_request(context["endpoint"], status, latency)
            self.metrics.set_active_requests(len(self._request_context))
            self.logger.bind(request_id=request_id).info(
                "Request completed",
                status=status,
                latency=latency
            )

    def get_prometheus_metrics(self) -> str:
        """Get Prometheus metrics."""
        return self.metrics.get_metrics_text()
