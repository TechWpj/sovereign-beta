"""Legacy Bridge default configuration constants.

Extracted from sovereign_titan_v101_unified.py lines 6672-6778.
"""
from __future__ import annotations

from datetime import datetime

VERSION = "1.0.0"
BUILD_DATE = datetime.now().isoformat()

# Default configuration -- can be overridden at runtime
DEFAULT_CONFIG = {
    "version": VERSION,
    "build_date": BUILD_DATE,

    "screen_reader": {
        "ocr_engine": "tesseract",  # "tesseract" or "easyocr"
        "ocr_language": "eng",
        "screenshot_format": "png",
        "text_confidence_threshold": 0.7,
        "number_confidence_threshold": 0.85,
        "max_ocr_retries": 3,
        "ocr_timeout_seconds": 30,
        "preprocessing": {
            "grayscale": True,
            "denoise": True,
            "threshold": True,
            "scale_factor": 2.0,
        },
        "cache_enabled": True,
        "cache_ttl_seconds": 5,
    },

    "action_controller": {
        "mouse": {
            "move_duration": 0.1,
            "click_delay": 0.05,
            "double_click_interval": 0.1,
            "drag_duration": 0.3,
            "scroll_amount": 3,
            "failsafe_enabled": True,
            "failsafe_corner": "top-left",
        },
        "keyboard": {
            "typing_interval": 0.02,
            "key_press_duration": 0.05,
            "verification_enabled": True,
            "verification_timeout": 2.0,
            "clipboard_fallback": True,
            "special_char_delay": 0.1,
        },
        "image_matching": {
            "default_confidence": 0.8,
            "min_confidence": 0.5,
            "max_confidence": 0.99,
            "grayscale_matching": True,
            "multi_scale_search": True,
            "scale_range": [0.8, 1.2],
            "scale_steps": 5,
        },
        "retry_policy": {
            "max_retries": 3,
            "base_delay": 0.5,
            "max_delay": 5.0,
            "exponential_backoff": True,
        },
    },

    "governance": {
        "mode": "standard",  # "low_latency", "standard", "strict"
        "review_queue": {
            "enabled": True,
            "max_queue_size": 1000,
            "auto_approve_timeout": None,  # None = manual only
            "commit_actions": [
                "submit", "send", "save", "confirm", "delete", "execute",
            ],
            "require_approval_patterns": [
                "*order*", "*payment*", "*delete*", "*transfer*",
            ],
        },
        "decision_matrix": {
            "enabled": True,
            "rules_file": None,  # Path to external rules JSON
            "strict_validation": True,
        },
        "audit_logging": {
            "enabled": True,
            "log_screenshots": True,
            "log_ocr_results": True,
            "log_all_actions": True,
            "retention_days": 90,
            "log_directory": "./audit_logs",
        },
        "rate_limiting": {
            "enabled": True,
            "max_actions_per_minute": 120,
            "max_commits_per_minute": 10,
            "cooldown_on_error": 5.0,
        },
        "safety": {
            "emergency_stop_key": "escape",
            "pause_key": "f12",
            "max_consecutive_errors": 5,
            "error_screenshot": True,
            "rollback_on_failure": True,
        },
    },

    "high_frequency_mode": {
        "enabled": False,
        "batch_size": 100,
        "parallel_ocr": True,
        "predictive_caching": True,
        "skip_visual_verification": False,
        "optimized_typing": True,
    },
}
