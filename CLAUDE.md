# Sovereign Titan - Project Configuration

## GPU Backend: AMD HIP/ROCm (NOT Vulkan)

This system runs on an **AMD Radeon RX 7900 XT** (20GB VRAM). Always use **HIP/ROCm** for GPU acceleration, never Vulkan.

### ROCm Installation
- **ROCm Version**: 7.1
- **Path**: `C:/Program Files/AMD/ROCm/7.1/`
- **HIP Compiler**: `C:/Program Files/AMD/ROCm/7.1/bin/hipcc.exe`
- **Clang-CL**: `C:/Program Files/AMD/ROCm/7.1/bin/clang-cl.exe`

### Building llama-cpp-python with HIP
```bash
# Set environment for HIP build
export CMAKE_PREFIX_PATH="C:/Program Files/AMD/ROCm/7.1"
export HIP_PATH="C:/Program Files/AMD/ROCm/7.1"
export HIPCXX="C:/Program Files/AMD/ROCm/7.1/bin/clang++.exe"
export HIP_PLATFORM=amd

# Build with HIP support (NEVER use -DGGML_VULKAN=ON)
pip install llama-cpp-python --force-reinstall --no-cache-dir \
  -C cmake.args="-DGGML_HIP=ON;-DCMAKE_PREFIX_PATH=C:/Program Files/AMD/ROCm/7.1;-DAMDGPU_TARGETS=gfx1100"
```

### GPU Target
- **Architecture**: gfx1100 (RDNA 3, Navi 31)
- Always specify `-DAMDGPU_TARGETS=gfx1100` when building HIP code

### Flash Attention
- `TITAN_FLASH_ATTN=true` works on gfx1100 with HIP + **f16 KV cache** (default)
- **God-Tier Windows Patch** (Blueprint 7): Custom C++ bypass kernel in `fattn.cu` dequantizes q8_0/q4_0 KV → fp16 on-the-fly, preventing the WDDM segfault. Quantized KV cache now works with flash_attn on Windows ROCm.
- rocWMMA headers cloned to `C:\Users\treyd\rocwmma_include\` for future WMMA testing
- Performance: ~52 tokens/sec prompt eval, ~78 tokens/sec generation with flash_attn=true

### Important Rules
- **NEVER** build or install llama-cpp-python with Vulkan backend
- **NEVER** use `-DGGML_VULKAN=ON` — always use `-DGGML_HIP=ON`
- If llama-cpp-python is missing `ggml-hip.dll`, it needs to be rebuilt with HIP
- The presence of `ggml-vulkan.dll` without `ggml-hip.dll` means the wrong backend was used
- The patched llama-cpp-python build (with HIP bypass kernel) is installed system-wide — rebuilding from stock source will lose the q8_0 flash attention fix

## Project Structure
- `sovereign_titan/` — Main Python package
- `finetuned_models/` — GGUF model files and fine-tuning outputs
- `sovereign_titan/finetuning/` — Training pipeline (data gen, augmentation, training, validation)
- `sovereign_titan/tools/` — 19 registered tools for the ReAct agent
- `sovereign_titan/agents/react.py` — ReAct agent with planning and visual verification
- `sovereign_titan/cognitive/model_fleet.py` — Legacy multi-model fleet (disabled by default)
- `sovereign_titan/cognitive/model_nexus.py` — LlamaCppBackend wrapping llama-cpp-python

## Hardware
- **CPU**: AMD (MSI PRO B650-VC WIFI)
- **GPU**: AMD Radeon RX 7900 XT (20GB VRAM, gfx1100)
- **RAM**: 31.2 GB
- **Displays**: 2 (LG ULTRAGEAR+)
- **OS**: Windows 11

## Mandatory Architecture Documentation Rule

**EVERY code change MUST update `sovereign_titan/ARCHITECTURE.md`.**

This is not optional. When you add, modify, or remove any module, pipeline, tool, consciousness subsystem, or feature flag:

1. **Read `sovereign_titan/ARCHITECTURE.md` FIRST** — understand the current architecture before changing anything.
2. **Update the relevant section** after making code changes:
   - New module → add a subsection with: file path, purpose, public API, how it integrates with other modules, and future integration notes.
   - Modified module → update its description to reflect the changes.
   - New settings/feature flags → add to Section 11 (Settings).
   - New tools → add to the tool table in Section 6.
   - New wiring → update Section 12 (Wiring).
3. **Append to the Changelog** at the bottom with date, description, and files changed.
4. **Module descriptors must include**:
   - What the module does
   - What it depends on
   - What depends on it
   - How it could be improved or extended in the future
5. **All pipelines and loops** (consciousness modes, ReAct routing, self-improvement flow, DAG execution) must be documented with their full data flow.

The architecture doc is the single source of truth. If the code and the doc disagree, the doc is wrong and must be fixed.

## Self-Improvement Rules

When the system proposes autonomous self-improvements:

1. **Read local project files** — use `sovereign_titan/ARCHITECTURE.md`, `sovereign_titan/self_improvement/guidelines.py`, and the actual source files. Do NOT web search for project information.
2. **Check the GitHub repo** (`https://github.com/TechWpj/sovereign`) for recent commits and open issues using `gh` CLI.
3. **Follow the guidelines** in `sovereign_titan/self_improvement/guidelines.py` — every proposal must have WHAT, WHY, WHERE, HOW, TESTS, and SAFETY sections.
4. **Update `ARCHITECTURE.md`** as part of every self-improvement proposal.
5. **Run full test suite** (`pytest tests/ -x -q`) and ensure all 1055+ tests pass.
