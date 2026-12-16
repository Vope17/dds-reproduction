# Source this file from Bash or Zsh; no system Python/CUDA changes.
DDS_RUNTIME_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd)"
export LD_LIBRARY_PATH="$DDS_RUNTIME_DIR/compat/usr/lib:$DDS_RUNTIME_DIR/compat/cuda10/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export UV_CACHE_DIR="$DDS_RUNTIME_DIR/.uv-cache"
export VIRTUAL_ENV="$DDS_RUNTIME_DIR/.venv"
export PATH="$DDS_RUNTIME_DIR/bin:$VIRTUAL_ENV/bin:$PATH"
