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

### Important Rules
- **NEVER** build or install llama-cpp-python with Vulkan backend
- **NEVER** use `-DGGML_VULKAN=ON` — always use `-DGGML_HIP=ON`
- If llama-cpp-python is missing `ggml-hip.dll`, it needs to be rebuilt with HIP
- The presence of `ggml-vulkan.dll` without `ggml-hip.dll` means the wrong backend was used

## Project Structure
- `sovereign_titan/` — Main Python package
- `finetuned_models/` — GGUF model files for 3 specialists (tool_calling, reasoning, coding)
- `sovereign_titan/finetuning/` — Training pipeline (data gen, augmentation, training, validation)
- `sovereign_titan/tools/` — 19 registered tools for the ReAct agent
- `sovereign_titan/agents/react.py` — ReAct agent with planning and visual verification
- `sovereign_titan/cognitive/model_fleet.py` — Loads and manages the 3 specialist GGUF models
- `sovereign_titan/cognitive/model_nexus.py` — LlamaCppBackend wrapping llama-cpp-python

## Hardware
- **CPU**: AMD (MSI PRO B650-VC WIFI)
- **GPU**: AMD Radeon RX 7900 XT (20GB VRAM, gfx1100)
- **RAM**: 31.2 GB
- **Displays**: 2 (LG ULTRAGEAR+)
- **OS**: Windows 11
