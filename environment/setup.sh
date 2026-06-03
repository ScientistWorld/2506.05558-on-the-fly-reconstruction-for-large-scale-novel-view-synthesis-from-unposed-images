#!/bin/bash
# Install Python packages into the container overlay.
#
# This script is run by the system on the login node (which has internet)
# inside the container with a persistent overlay. Changes persist across
# job submissions without rebuilding the container.
#
# Put ALL pip installs here, NOT in container.def.
# Only use container.def for the base Docker image and apt-get packages.
#
# IMPORTANT: Install into the SYSTEM Python, not a virtual environment.
# The overlay may be recreated on container rebuilds — a venv inside
# it will be lost and all subsequent jobs will fail.
# Use: uv pip install --system <packages>
# Do NOT create a venv (python -m venv, virtualenv, etc.).

set -e

python -m pip install --upgrade pip uv

uv pip install --system \
    torch==2.7.0 torchvision==0.22.0 \
    --index-url https://download.pytorch.org/whl/cu128

uv pip install --system xformers==0.0.30 cupy-cuda12x

export TORCH_CUDA_ARCH_LIST="${TORCH_CUDA_ARCH_LIST:-6.0;6.1;7.0;7.5;8.0;8.6;8.9;9.0+PTX}"
export MAX_JOBS="${MAX_JOBS:-4}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
METHOD_DIR="$WORKSPACE_DIR/method/on-the-fly-nvs"

if [ ! -d "$METHOD_DIR" ]; then
    echo "Could not find method checkout at $METHOD_DIR" >&2
    exit 1
fi

cd "$METHOD_DIR"
echo "Rebuilding local CUDA extensions for TORCH_CUDA_ARCH_LIST=$TORCH_CUDA_ARCH_LIST"
uv pip uninstall --system diff-gaussian-rasterization fused-ssim simple-knn || true
uv pip install --system plyfile tqdm opencv-python lpips
uv pip install --system --no-cache --no-build-isolation --reinstall \
    submodules/diff-gaussian-rasterization \
    submodules/fused-ssim \
    submodules/simple-knn
