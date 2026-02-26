from __future__ import annotations

from sovereign_titan._version import VERSION, CODENAME, BUILD_DATE

CONFIG = {
    "version": VERSION,
    "codename": CODENAME,
    "build_date": BUILD_DATE,

    "cybernetic_physics": {
        "holographic_memory": {
            "dimension": 10000,
            "max_memories": 100000,
            "similarity_threshold": 0.65,
            "decay_rate": 0.001,
            "binding_strength": 0.85,
            "recall_top_k": 10,
            "use_gpu": True
        },
        "metabolism": {
            "max_energy": 1000,
            "initial_energy": 850,
            "regeneration_rate": 5.0,
            "base_consumption": 10,
            "complexity_multiplier": 50,
            "entropy_decay": 0.02,
            "entropy_rise_on_error": 0.05,
            "conservation_threshold": 200,
            "critical_threshold": 100,
            "sleep_entropy_threshold": 0.8,
            "fatigue_threshold": 0.5
        },
        "active_inference": {
            "base_temperature": 0.7,
            "min_temperature": 0.1,
            "max_temperature": 1.5,
            "surprisal_sensitivity": 0.3,
            "entropy_weight": 0.5,
            "prediction_horizon": 5
        },
        "persona": {
            "name": "Titan",
            "voice": "confident_precise",
            "self_reference": "I",
            "show_energy_bar": True,
            "few_shot_window": 10
        },
        "immune_system": {
            "max_retries": 3,
            "base_backoff": 1.0,
            "max_backoff": 30.0,
            "quarantine_duration": 300,
            "threat_memory_size": 1000
        }
    },

    "autodidactic": {
        "training_data_file": "titan_instruct_dataset.jsonl",
        "alternate_files": [
            "sovereign_titan_training_data.jsonl",
            "training_data.jsonl",
            "instruct.jsonl"
        ],
        "embedding_batch_size": 32,
        "calibration_samples": 50,
        "persona_examples": 20,
        "auto_load_on_startup": True
    },

    "cognitive_engines": {
        "model_nexus": {
            "vram_profiles": {
                "enterprise": {"min_vram": 96, "models": ["llama-3.1-70b", "qwen-2.5-72b"]},
                "enterprise_quantized": {"min_vram": 48, "models": ["llama-3.1-70b-4bit"]},
                "standard": {"min_vram": 20, "models": ["mixtral-8x7b-4bit"]},
                "consumer": {"min_vram": 8, "models": ["mistral-7b-4bit"]}
            }
        },
        "truth_engine": {
            "z3_timeout": 30,
            "max_workers": 4,
            "cache_size": 1000
        },
        "engineering_engine": {
            "sandbox_timeout": 60,
            "max_memory_mb": 512,
            "max_cpu_time": 30,
            "allowed_imports": [
                "math", "json", "re", "datetime", "collections",
                "itertools", "functools", "typing", "dataclasses"
            ]
        },
        "discovery_engine": {
            "population_size": 16,
            "generations": 10,
            "mutation_rate": 0.15,
            "crossover_rate": 0.7,
            "elitism": 2
        },
        "consciousness_engine": {
            "workspace_size": 7,
            "broadcast_threshold": 0.6,
            "attention_decay": 0.1
        },
        "reality_engine": {
            "prediction_window": 10,
            "surprise_threshold": 0.5
        },
        "autonomy_engine": {
            "max_depth": 5,
            "rate_limit": 30,
            "require_approval_threshold": 0.8
        }
    },

    "safety": {
        "kill_switch_file": "EMERGENCY_STOP",
        "rate_limit_actions_per_minute": 30,
        "max_plan_depth": 10,
        "require_human_approval": False,
        "log_all_actions": True
    },

    "hardware": {
        "cuda_visible_devices": "all",
        "cpu_threads": None,
        "memory_limit_gb": None
    }
}

# ---------------------------------------------------------------------------
# KNOWN_APPS — static alias-to-path mapping for frequently used programs.
#
# Small models shouldn't waste context tokens guessing Windows file paths.
# This dict lets SystemControlTool resolve "rsi launcher" → full .exe path
# without any LLM calls or file-system scanning.
#
# Keys are lowercase aliases; values are absolute Windows paths.
# The AI can update this map by running a Program Files scan.
# ---------------------------------------------------------------------------
KNOWN_APPS: dict[str, str] = {
    "rsi launcher": r"C:\Program Files\Roberts Space Industries\RSI Launcher\RSI Launcher.exe",
    "rsi": r"C:\Program Files\Roberts Space Industries\RSI Launcher\RSI Launcher.exe",
    "star citizen": r"C:\Program Files\Roberts Space Industries\RSI Launcher\RSI Launcher.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "discord": r"C:\Users\treyd\AppData\Local\Discord\Update.exe",
    "steam": r"C:\Program Files (x86)\Steam\steam.exe",
    "spotify": r"C:\Users\treyd\AppData\Roaming\Spotify\Spotify.exe",
    "vlc": r"C:\Program Files\VideoLAN\VLC\vlc.exe",
    "obs": r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
    "notepad++": r"C:\Program Files\Notepad++\notepad++.exe",
    "vscode": r"C:\Users\treyd\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "code": r"C:\Users\treyd\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "firefox": r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "brave": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "msedge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "blender": r"C:\Program Files\Blender Foundation\Blender\blender.exe",
    "gimp": r"C:\Program Files\GIMP 2\bin\gimp-2.10.exe",
    "audacity": r"C:\Program Files\Audacity\audacity.exe",
    "7zip": r"C:\Program Files\7-Zip\7z.exe",
    "winrar": r"C:\Program Files\WinRAR\WinRAR.exe",
}
