@echo off
REM Build llama-cpp-python with HIP/ROCm support for AMD GPUs
REM Requires: AMD HIP SDK 7.1 installed, Ninja, CMake

set PATH=C:\Program Files\AMD\ROCm\7.1\bin;%PATH%
set HIP_PATH=C:\Program Files\AMD\ROCm\7.1
set CC=clang
set CXX=clang++
set CMAKE_ARGS=-DGGML_HIP=ON -DAMDGPU_TARGETS=gfx1100 -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -G "Ninja Multi-Config"
set FORCE_CMAKE=1

echo === Building llama-cpp-python with HIP/ROCm ===
echo HIP_PATH: %HIP_PATH%
echo CC: %CC%
echo CXX: %CXX%
echo CMAKE_ARGS: %CMAKE_ARGS%
echo.

pip uninstall llama-cpp-python -y
pip install llama-cpp-python --force-reinstall --no-cache-dir --verbose
