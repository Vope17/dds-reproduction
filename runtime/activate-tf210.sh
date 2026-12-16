# Source from Bash or Zsh. The TF1.14 environment is kept separately.
DDS_RUNTIME_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd)"
export VIRTUAL_ENV="$DDS_RUNTIME_DIR/.venv-tf210"
export UV_CACHE_DIR="$DDS_RUNTIME_DIR/.uv-cache"
export LD_LIBRARY_PATH="$DDS_RUNTIME_DIR/compat/cuda112/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PATH="$DDS_RUNTIME_DIR/bin:$VIRTUAL_ENV/bin:$PATH"
export TF_ENABLE_ONEDNN_OPTS=0
# Keep FP32 arithmetic for the cross-runtime reproduction check.
export NVIDIA_TF32_OVERRIDE=0
