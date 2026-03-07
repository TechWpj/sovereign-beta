"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 29).

Nums 3560-3579 (20 examples).
Focus: container management, Docker, WSL, software installation.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 3560: list Docker containers
    _tc(3560, "Show me all my Docker containers",
        "THOUGHT: G:list Docker containers | H:none | N:container list | T:container_control\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"list\", \"target\": \"docker\"}\n"
        "OBSERVATION: CONTAINER ID  IMAGE              STATUS          PORTS                   NAMES\na1b2c3d4e5f6  postgres:16        Up 3 hours      0.0.0.0:5432->5432/tcp  titan-db\nf6e5d4c3b2a1  redis:7-alpine     Up 3 hours      0.0.0.0:6379->6379/tcp  titan-cache\n1a2b3c4d5e6f  nginx:latest       Exited (0) 2d   -                       web-proxy\n"
        "ANSWER: Your Docker containers:\n\n| Name | Image | Status | Ports |\n|------|-------|--------|-------|\n| titan-db | postgres:16 | Running (3h) | 5432 |\n| titan-cache | redis:7-alpine | Running (3h) | 6379 |\n| web-proxy | nginx:latest | Stopped (2 days) | — |"),

    # 3561: start a Docker container
    _tc(3561, "Start the web-proxy container",
        "THOUGHT: G:start web-proxy container | H:stopped container | N:start | T:container_control\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"start\", \"target\": \"web-proxy\"}\n"
        "OBSERVATION: Started container web-proxy (nginx:latest)\nPorts: 0.0.0.0:80->80/tcp, 0.0.0.0:443->443/tcp\n"
        "ANSWER: Started **web-proxy** — nginx is now serving on ports 80 and 443."),

    # 3562: stop a Docker container
    _tc(3562, "Stop the Redis container",
        "THOUGHT: G:stop Redis container | H:running container | N:stop | T:container_control\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"stop\", \"target\": \"titan-cache\"}\n"
        "OBSERVATION: Stopped container titan-cache (redis:7-alpine)\n"
        "ANSWER: Stopped **titan-cache** (Redis). Port 6379 is now free."),

    # 3563: run a command in Docker
    _tc(3563, "Check the PostgreSQL version in my database container",
        "THOUGHT: G:check postgres version in container | H:running container | N:exec command | T:container_control\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"exec\", \"target\": \"titan-db\", \"command\": \"psql --version\"}\n"
        "OBSERVATION: psql (PostgreSQL) 16.2 (Debian 16.2-1.pgdg120+2)\n"
        "ANSWER: Your database container is running **PostgreSQL 16.2** (Debian-based image)."),

    # 3564: Docker logs
    _tc(3564, "Show me the last few logs from the database container",
        "THOUGHT: G:view container logs | H:container name | N:recent logs | T:container_control\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"logs\", \"target\": \"titan-db\", \"command\": \"--tail 10\"}\n"
        "OBSERVATION: 2025-03-07 15:30:00.123 UTC [1] LOG:  database system is ready to accept connections\n2025-03-07 15:30:01.456 UTC [28] LOG:  autovacuum launcher started\n2025-03-07 16:00:00.789 UTC [28] LOG:  automatic vacuum of table \"myapp.users\": index scans: 0\n2025-03-07 16:15:32.012 UTC [145] LOG:  connection received: host=172.17.0.1 port=54322\n2025-03-07 16:15:32.015 UTC [145] LOG:  connection authorized: user=postgres database=myapp\n"
        "ANSWER: Recent logs from titan-db:\n\n- Database is ready and accepting connections\n- Autovacuum ran on `myapp.users` table\n- Last connection from Docker host at 16:15 (user: postgres, db: myapp)\n\nNo errors — everything looks healthy."),

    # 3565: WSL command
    _tc(3565, "Run htop in WSL to check Linux processes",
        "THOUGHT: G:run htop in WSL | H:WSL installed | N:process viewer | T:container_control\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"exec\", \"target\": \"wsl\", \"command\": \"ps aux --sort=-%mem | head -10\"}\n"
        "OBSERVATION: USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND\nroot         1  0.0  0.0    904   520 ?        Sl   Mar06   0:00 /init\nroot        10  0.0  0.0    904    80 ?        Ss   Mar06   0:00 /init\nuser       123  2.1  1.2 524288 48000 pts/0    S    15:00   0:45 node server.js\nuser       456  0.5  0.8 212480 32000 pts/1    S    14:30   0:12 python3 app.py\nroot       789  0.1  0.2  45000  8400 ?        Ss   Mar06   0:05 /usr/sbin/sshd\n"
        "ANSWER: Top processes in WSL by memory:\n\n| Process | PID | CPU% | MEM% | RSS |\n|---------|-----|------|------|-----|\n| node server.js | 123 | 2.1% | 1.2% | 48 MB |\n| python3 app.py | 456 | 0.5% | 0.8% | 32 MB |\n| sshd | 789 | 0.1% | 0.2% | 8 MB |\n\nWSL init processes are minimal. Node.js server is using the most resources."),

    # 3566: install software with winget
    _tc(3566, "Install Visual Studio Code",
        "THOUGHT: G:install VS Code | H:none | N:winget install | T:software_control\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"install\", \"package\": \"Microsoft.VisualStudioCode\"}\n"
        "OBSERVATION: Found Visual Studio Code [Microsoft.VisualStudioCode] Version 1.96.2\nStarting installation...\nSuccessfully installed Microsoft.VisualStudioCode v1.96.2\n"
        "ANSWER: **Visual Studio Code 1.96.2** installed successfully. You can launch it with `code` from the terminal."),

    # 3567: search for software
    _tc(3567, "Search for a good terminal emulator to install",
        "THOUGHT: G:find terminal emulators | H:none | N:winget search | T:software_control\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"search\", \"package\": \"terminal\"}\n"
        "OBSERVATION: Name                    Id                              Version\nWindows Terminal         Microsoft.WindowsTerminal       1.21.3231\nWindows Terminal Preview Microsoft.WindowsTerminal.Prev  1.22.3232\nHyper                   Hyper.Hyper                     3.4.1\nTabby                   Eugeny.Tabby                    1.0.209\nAlacritty               Alacritty.Alacritty             0.14.0\nWezTerm                 wez.wezterm                     20240203\n"
        "ANSWER: Terminal emulators available via winget:\n\n| Name | Version | Notes |\n|------|---------|-------|\n| Windows Terminal | 1.21 | Microsoft's official, GPU-accelerated |\n| Hyper | 3.4.1 | Electron-based, extensible |\n| Tabby | 1.0.209 | Cross-platform with SSH manager |\n| Alacritty | 0.14.0 | GPU-accelerated, minimal, fast |\n| WezTerm | 20240203 | Rust-based, multiplexer built-in |\n\nI'd recommend **Windows Terminal** (pre-installed on Win 11) or **Alacritty** if you want raw speed."),

    # 3568: uninstall software
    _tc(3568, "Uninstall Hyper terminal",
        "THOUGHT: G:uninstall Hyper | H:installed package | N:winget uninstall | T:software_control\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"uninstall\", \"package\": \"Hyper.Hyper\"}\n"
        "OBSERVATION: Found Hyper [Hyper.Hyper]\nStarting uninstall...\nSuccessfully uninstalled Hyper.Hyper\n"
        "ANSWER: **Hyper** has been uninstalled."),

    # 3569: update all software
    _tc(3569, "Check for software updates",
        "THOUGHT: G:check for software updates | H:none | N:winget upgrade | T:software_control\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"upgrade\", \"package\": \"--all\"}\n"
        "OBSERVATION: Name                    Id                          Current    Available\nGit                     Git.Git                     2.44.0     2.45.0\nPython 3.10             Python.Python.3.10          3.10.10    3.10.14\nNode.js LTS             OpenJS.NodeJS.LTS           22.13.0    22.14.0\n3 packages have updates available.\n"
        "ANSWER: **3 updates available:**\n\n| Package | Current | Available |\n|---------|---------|----------|\n| Git | 2.44.0 | 2.45.0 |\n| Python 3.10 | 3.10.10 | 3.10.14 |\n| Node.js LTS | 22.13.0 | 22.14.0 |\n\nWant me to install all updates?"),

    # 3570: Docker compose up
    _tc(3570, "Start my Docker Compose stack",
        "THOUGHT: G:start docker compose | H:compose file | N:compose up | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker compose up -d\"}\n"
        "OBSERVATION: [+] Running 3/3\n ✔ Container titan-db       Started  0.8s\n ✔ Container titan-cache    Started  0.6s\n ✔ Container titan-api      Started  1.2s\n"
        "ANSWER: Docker Compose stack is up:\n\n| Container | Status |\n|-----------|--------|\n| titan-db | Started |\n| titan-cache | Started |\n| titan-api | Started |\n\nAll 3 services running."),

    # 3571: check Docker disk usage
    _tc(3571, "How much disk space is Docker using?",
        "THOUGHT: G:Docker disk usage | H:none | N:system df | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker system df\"}\n"
        "OBSERVATION: TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE\nImages          8         3         4.2GB     2.8GB (66%)\nContainers      3         2         125MB     45MB (36%)\nLocal Volumes   5         3         1.8GB     600MB (33%)\nBuild Cache     12        0         890MB     890MB (100%)\n"
        "ANSWER: Docker disk usage:\n\n| Type | Size | Reclaimable |\n|------|------|------------|\n| Images | 4.2 GB | 2.8 GB (66%) |\n| Containers | 125 MB | 45 MB |\n| Volumes | 1.8 GB | 600 MB |\n| Build Cache | 890 MB | 890 MB (100%) |\n| **Total** | **7.0 GB** | **4.3 GB** |\n\nYou could free up **4.3 GB** with `docker system prune -a`."),

    # 3572: list WSL distros
    _tc(3572, "What WSL distributions do I have?",
        "THOUGHT: G:list WSL distros | H:none | N:WSL list | T:container_control\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"list\", \"target\": \"wsl\"}\n"
        "OBSERVATION: NAME            STATE      VERSION\nUbuntu-22.04    Running    2\nDebian          Stopped    2\nArchLinux       Stopped    2\n"
        "ANSWER: Your WSL distributions:\n\n| Distro | State | WSL Version |\n|--------|-------|-------------|\n| Ubuntu 22.04 | Running | WSL 2 |\n| Debian | Stopped | WSL 2 |\n| Arch Linux | Stopped | WSL 2 |\n\nUbuntu is currently active."),

    # 3573: install a specific software version
    _tc(3573, "Install Python 3.12",
        "THOUGHT: G:install Python 3.12 | H:none | N:winget install specific version | T:software_control\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"install\", \"package\": \"Python.Python.3.12\"}\n"
        "OBSERVATION: Found Python 3.12 [Python.Python.3.12] Version 3.12.6\nStarting installation...\nSuccessfully installed Python.Python.3.12 v3.12.6\nNote: You may need to restart your terminal for PATH changes to take effect.\n"
        "ANSWER: **Python 3.12.6** installed. Restart your terminal, then verify with `python3.12 --version`."),

    # 3574: Docker image pull
    _tc(3574, "Pull the latest Ubuntu Docker image",
        "THOUGHT: G:pull Ubuntu Docker image | H:none | N:docker pull | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker pull ubuntu:latest\"}\n"
        "OBSERVATION: latest: Pulling from library/ubuntu\n29202e855b20: Pull complete\nDigest: sha256:ab1234567890\nStatus: Downloaded newer image for ubuntu:latest\ndocker.io/library/ubuntu:latest\n"
        "ANSWER: Pulled **ubuntu:latest** image. Ready to use with `docker run -it ubuntu`."),

    # 3575: run a one-off Docker container
    _tc(3575, "Run a quick Ubuntu container and check its kernel version",
        "THOUGHT: G:run Ubuntu container, check kernel | H:image available | N:docker run | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker run --rm ubuntu:latest uname -a\"}\n"
        "OBSERVATION: Linux 4a5b6c7d8e9f 5.15.153.1-microsoft-standard-WSL2 #1 SMP x86_64 GNU/Linux\n"
        "ANSWER: Ubuntu container kernel: **5.15.153.1-microsoft-standard-WSL2** — it's using the WSL2 kernel since Docker runs on WSL2 backend on Windows."),

    # 3576: multi-step: set up a dev container
    _mt(3576, "Set up a PostgreSQL container with a custom database",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create PostgreSQL container with custom DB | H:Docker | N:run + init | T:shell S:1/2\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker run -d --name dev-postgres -e POSTGRES_DB=devdb -e POSTGRES_USER=devuser -e POSTGRES_PASSWORD=devpass123 -p 5433:5432 -v pgdata_dev:/var/lib/postgresql/data postgres:16\"}\n"
        "OBSERVATION: 8f7e6d5c4b3a2190876543210fedcba987654321\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: container started | S:2/2 verify database is ready\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Sleep 3; docker exec dev-postgres pg_isready -U devuser -d devdb\"}\n"
        "OBSERVATION: /var/run/postgresql:5432 - accepting connections\n"
        "ANSWER: PostgreSQL dev container is ready:\n\n| Setting | Value |\n|---------|-------|\n| Container | dev-postgres |\n| Database | devdb |\n| User | devuser |\n| Port | 5433 (host) → 5432 (container) |\n| Volume | pgdata_dev (persistent) |\n\nConnect with: `psql -h localhost -p 5433 -U devuser -d devdb`\n"
        "<|im_end|>"),

    # 3577: check installed software list
    _tc(3577, "List all software installed via winget",
        "THOUGHT: G:list installed software | H:none | N:winget list | T:software_control\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"list\", \"package\": \"\"}\n"
        "OBSERVATION: Name                      Id                            Version\nGit                       Git.Git                       2.44.0\nPython 3.10               Python.Python.3.10            3.10.10\nNode.js LTS               OpenJS.NodeJS.LTS             22.13.0\nVisual Studio Code        Microsoft.VisualStudioCode    1.96.2\nDiscord                   Discord.Discord               1.0.9042\nSteam                     Valve.Steam                   2.0\n7-Zip                     7zip.7zip                     24.05\nVLC media player          VideoLAN.VLC                  3.0.20\n"
        "ANSWER: Winget-managed software:\n\n| Package | Version |\n|---------|--------|\n| Git | 2.44.0 |\n| Python 3.10 | 3.10.10 |\n| Node.js LTS | 22.13.0 |\n| VS Code | 1.96.2 |\n| Discord | 1.0.9042 |\n| Steam | 2.0 |\n| 7-Zip | 24.05 |\n| VLC | 3.0.20 |"),

    # 3578: Docker container stats
    _tc(3578, "Show me resource usage for my Docker containers",
        "THOUGHT: G:Docker container resource stats | H:none | N:docker stats | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker stats --no-stream --format 'table {{.Name}}\\t{{.CPUPerc}}\\t{{.MemUsage}}\\t{{.NetIO}}\\t{{.BlockIO}}'\"}\n"
        "OBSERVATION: NAME          CPU %   MEM USAGE / LIMIT     NET I/O           BLOCK I/O\ntitan-db      1.25%   128MiB / 31.2GiB      24.5MB / 12.1MB   45.2MB / 120MB\ntitan-cache   0.15%   12MiB / 31.2GiB       8.1MB / 3.2MB     1.2MB / 0B\ntitan-api     3.42%   256MiB / 31.2GiB      102MB / 85MB      12MB / 2.1MB\n"
        "ANSWER: Docker container resource usage:\n\n| Container | CPU | Memory | Net I/O | Disk I/O |\n|-----------|-----|--------|---------|----------|\n| titan-api | 3.42% | 256 MB | 102/85 MB | 12/2 MB |\n| titan-db | 1.25% | 128 MB | 24/12 MB | 45/120 MB |\n| titan-cache | 0.15% | 12 MB | 8/3 MB | 1.2/0 MB |\n\nThe API container uses the most CPU and memory."),

    # 3579: install software silently
    _tc(3579, "Install FFmpeg for video processing",
        "THOUGHT: G:install FFmpeg | H:none | N:winget install | T:software_control\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"install\", \"package\": \"Gyan.FFmpeg\"}\n"
        "OBSERVATION: Found FFmpeg [Gyan.FFmpeg] Version 7.0\nStarting installation...\nSuccessfully installed Gyan.FFmpeg v7.0\n"
        "ANSWER: **FFmpeg 7.0** installed. Verify with `ffmpeg -version`. Ready for video/audio processing."),
]
