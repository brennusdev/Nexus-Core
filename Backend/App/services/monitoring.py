import json
import logging
import threading
import time
from collections import defaultdict, deque
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import App.core.config as config

logger = logging.getLogger("nexus.monitoring")
_lock = threading.Lock()
_request_counts = defaultdict(int)
_duration_totals = defaultdict(float)
_duration_counts = defaultdict(int)
_recent_server_errors = deque()
_last_alert_at = 0.0
_ALERT_WINDOW_SECONDS = 300
_ALERT_COOLDOWN_SECONDS = 300


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def record_request(method: str, path: str, status: int, duration_seconds: float) -> bool:
    global _last_alert_at
    labels = (method, path, status)
    duration_labels = (method, path)
    now = time.monotonic()
    with _lock:
        _request_counts[labels] += 1
        _duration_counts[duration_labels] += 1
        _duration_totals[duration_labels] += duration_seconds
        if status < 500:
            return False

        _recent_server_errors.append(now)
        while _recent_server_errors and now - _recent_server_errors[0] > _ALERT_WINDOW_SECONDS:
            _recent_server_errors.popleft()
        threshold = config.ALERT_5XX_THRESHOLD
        if len(_recent_server_errors) < threshold or now - _last_alert_at < _ALERT_COOLDOWN_SECONDS:
            return False
        _last_alert_at = now
        return True


def prometheus_metrics() -> str:
    with _lock:
        requests = sorted(_request_counts.items())
        duration_counts = sorted(_duration_counts.items())
        duration_totals = sorted(_duration_totals.items())

    lines = [
        "# HELP nexus_http_requests_total Total HTTP requests handled by this process.",
        "# TYPE nexus_http_requests_total counter",
    ]
    for (method, path, status), count in requests:
        lines.append(
            f'nexus_http_requests_total{{method="{_escape_label(method)}",'
            f'path="{_escape_label(path)}",status="{status}"}} {count}'
        )
    lines.extend([
        "# HELP nexus_http_request_duration_seconds_sum Total HTTP request duration.",
        "# TYPE nexus_http_request_duration_seconds_sum counter",
    ])
    for (method, path), duration in duration_totals:
        lines.append(
            f'nexus_http_request_duration_seconds_sum{{method="{_escape_label(method)}",'
            f'path="{_escape_label(path)}"}} {duration:.6f}'
        )
    lines.extend([
        "# HELP nexus_http_request_duration_seconds_count Number of HTTP request durations.",
        "# TYPE nexus_http_request_duration_seconds_count counter",
    ])
    for (method, path), count in duration_counts:
        lines.append(
            f'nexus_http_request_duration_seconds_count{{method="{_escape_label(method)}",'
            f'path="{_escape_label(path)}"}} {count}'
        )
    return "\n".join(lines) + "\n"


def send_server_error_alert() -> None:
    message = (
        f"Nexus Core production alert: at least {config.ALERT_5XX_THRESHOLD} "
        f"HTTP 5xx responses occurred within {_ALERT_WINDOW_SECONDS} seconds."
    )
    logger.error(message)
    for provider, url in (
        ("slack", config.SLACK_WEBHOOK_URL),
        ("discord", config.DISCORD_WEBHOOK_URL),
    ):
        if not url:
            continue
        payload = {"text": message} if provider == "slack" else {"content": message}
        request = Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=3) as response:
                if not 200 <= response.status < 300:
                    logger.error("Webhook de alerta %s respondeu HTTP %s.", provider, response.status)
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            logger.error("Falha ao enviar alerta para %s: %s", provider, error)
