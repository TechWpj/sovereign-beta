"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 29).

Nums 3560-3579 (20 examples).
Focus: container management, Docker, WSL, software installation.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3560: list Docker containers
    _tc(3560, "Show me all my Docker containers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- container state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control list docker. (Risk: Low, Time: Fast)\n"
        "Option B: shell with docker ps -a. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- container_control is the dedicated container management tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of containers with IDs, images, status, ports, and names.\n\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"list\", \"target\": \"docker\"}"),

    # 3561: start a Docker container
    _tc(3561, "Start the web-proxy container",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- container exists but current state unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control start web-proxy. (Risk: Low, Time: Fast)\n"
        "Option B: shell with docker start web-proxy. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- container_control provides structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container starts and returns port mappings.\n\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"start\", \"target\": \"web-proxy\"}"),

    # 3562: stop a Docker container
    _tc(3562, "Stop the Redis container",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- container exists, stop is straightforward\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control stop titan-cache. (Risk: Low, Time: Fast)\n"
        "Option B: shell with docker stop. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- container_control is the dedicated tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container stops gracefully and confirms shutdown.\n\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"stop\", \"target\": \"titan-cache\"}"),

    # 3563: run a command in Docker
    _tc(3563, "Check the PostgreSQL version in my database container",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- container's postgres version is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control exec with psql --version. (Risk: Low, Time: Fast)\n"
        "Option B: shell with docker exec. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- container_control exec is the dedicated path.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PostgreSQL version string from inside the container.\n\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"exec\", \"target\": \"titan-db\", \"command\": \"psql --version\"}"),

    # 3564: Docker logs
    _tc(3564, "Show me the last few logs from the database container",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- container logs are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control logs with --tail 10. (Risk: Low, Time: Fast)\n"
        "Option B: shell with docker logs --tail 10. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- container_control provides structured log access.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last 10 log lines showing database startup and recent activity.\n\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"logs\", \"target\": \"titan-db\", \"command\": \"--tail 10\"}"),

    # 3565: WSL command
    _tc(3565, "Run htop in WSL to check Linux processes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- WSL process state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control exec wsl with ps aux. (Risk: Low, Time: Fast)\n"
        "Option B: shell with wsl ps aux. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- container_control handles WSL execution.\n\n"
        "[INTEGRITY CHECK]\n"
        "htop requires a TTY; using ps aux instead for non-interactive output.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top processes sorted by memory usage.\n\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"exec\", \"target\": \"wsl\", \"command\": \"ps aux --sort=-%mem | head -10\"}"),

    # 3566: install software with winget
    _tc(3566, "Install Visual Studio Code",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VS Code package ID is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control install Microsoft.VisualStudioCode. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with winget install. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- software_control is the dedicated package manager tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Downloads and installs VS Code, returns version number.\n\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"install\", \"package\": \"Microsoft.VisualStudioCode\"}"),

    # 3567: search for software
    _tc(3567, "Search for a good terminal emulator to install",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- I know common terminal emulators but versions change\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control search terminal. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for terminal emulators. (Risk: Low, less actionable)\n"
        "Selection: Option A --- shows installable packages directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of terminal emulators available via winget.\n\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"search\", \"package\": \"terminal\"}"),

    # 3568: uninstall software
    _tc(3568, "Uninstall Hyper terminal",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Hyper package ID is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control uninstall Hyper.Hyper. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with winget uninstall. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- software_control is the dedicated tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Uninstalls Hyper and confirms removal.\n\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"uninstall\", \"package\": \"Hyper.Hyper\"}"),

    # 3569: update all software
    _tc(3569, "Check for software updates",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- available updates are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control upgrade --all to check for updates. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with winget upgrade. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- software_control provides structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of packages with current and available versions.\n\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"upgrade\", \"package\": \"--all\"}"),

    # 3570: Docker compose up
    _tc(3570, "Start my Docker Compose stack",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- docker compose syntax is standard, but stack contents vary\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker compose up -d. (Risk: Low, Time: Moderate)\n"
        "Option B: container_control for each service individually. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- docker compose up handles the full stack at once.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All services defined in docker-compose.yml start successfully.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker compose up -d\"}"),

    # 3571: check Docker disk usage
    _tc(3571, "How much disk space is Docker using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- Docker disk usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker system df. (Risk: Low, Time: Fast)\n"
        "Option B: system_map storage query. (Risk: Low but doesn't show Docker details)\n"
        "Selection: Option A --- docker system df breaks down images, containers, volumes, and cache.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns breakdown of images, containers, volumes, and build cache sizes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker system df\"}"),

    # 3572: list WSL distros
    _tc(3572, "What WSL distributions do I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed WSL distros are system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control list wsl. (Risk: Low, Time: Fast)\n"
        "Option B: shell with wsl -l -v. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- container_control handles WSL listing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of WSL distros with state and version.\n\n"
        "ACTION: container_control\n"
        "ACTION_INPUT: {\"action\": \"list\", \"target\": \"wsl\"}"),

    # 3573: install a specific software version
    _tc(3573, "Install Python 3.12",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Python.Python.3.12 is a known winget package\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control install Python.Python.3.12. (Risk: Low, Time: Moderate)\n"
        "Option B: web_fetch python.org installer. (Risk: Medium, manual install)\n"
        "Selection: Option A --- winget handles download and PATH setup.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Installs Python 3.12.x and confirms version.\n\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"install\", \"package\": \"Python.Python.3.12\"}"),

    # 3574: Docker image pull
    _tc(3574, "Pull the latest Ubuntu Docker image",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- docker pull syntax is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker pull ubuntu:latest. (Risk: Low, Time: Moderate)\n"
        "Option B: container_control pull. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- direct docker pull is the most standard approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Downloads ubuntu:latest image layers and confirms digest.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker pull ubuntu:latest\"}"),

    # 3575: run a one-off Docker container
    _tc(3575, "Run a quick Ubuntu container and check its kernel version",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- docker run syntax is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker run --rm ubuntu uname -a. (Risk: Low, Time: Fast)\n"
        "Option B: container_control exec. (Risk: Medium, needs running container)\n"
        "Selection: Option A --- docker run --rm creates and removes container in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Linux kernel version from the WSL2 backend.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker run --rm ubuntu:latest uname -a\"}"),

    # 3576: multi-step: set up a dev container
    _tc(3576, "Set up a PostgreSQL container with a custom database",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- PostgreSQL Docker setup is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker run + env vars for DB config. (Risk: Low, Time: Fast)\n"
        "Option B: container_control with multiple steps. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- single docker run command with all env vars.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container starts with custom DB, user, and password configured.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker run -d --name dev-postgres -e POSTGRES_DB=devdb -e POSTGRES_USER=devuser -e POSTGRES_PASSWORD=devpass123 -p 5433:5432 -v pgdata_dev:/var/lib/postgresql/data postgres:16\"}"),

    # 3577: check installed software list
    _tc(3577, "List all software installed via winget",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed software is system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control list. (Risk: Low, Time: Fast)\n"
        "Option B: shell with winget list. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- software_control provides structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of installed packages with IDs and versions.\n\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"list\", \"package\": \"\"}"),

    # 3578: Docker container stats
    _tc(3578, "Show me resource usage for my Docker containers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- container resource usage is live data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker stats --no-stream. (Risk: Low, Time: Fast)\n"
        "Option B: container_control with stats action. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- docker stats with --no-stream gives snapshot without blocking.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU%, memory, network I/O, and block I/O per container.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker stats --no-stream --format 'table {{.Name}}\\t{{.CPUPerc}}\\t{{.MemUsage}}\\t{{.NetIO}}\\t{{.BlockIO}}'\"}"),

    # 3579: install software silently
    _tc(3579, "Install FFmpeg for video processing",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Gyan.FFmpeg is the known winget package ID\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control install Gyan.FFmpeg. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with winget install. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- software_control handles the installation cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Installs FFmpeg and returns version number.\n\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"install\", \"package\": \"Gyan.FFmpeg\"}"),
]
