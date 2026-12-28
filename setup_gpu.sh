#!/bin/bash
# Installs what is needed to read new pages. Patram needs transformers 4.57.6, the second model needs 5.20.2, so Patram's goes in its own folder.
set -e
cd "$(dirname "$0")"
pip install -q "transformers==5.20.2" accelerate pillow numpy pypdfium2
pip install -q --target .patram_libs "transformers==4.57.6" "huggingface_hub<1.0" einops
pip install -q --no-deps --target .patram_libs "bitsandbytes==0.51.0"
python - <<'P'
from huggingface_hub import snapshot_download as get
get('bharatgenai/Patram1.5-7B', revision='02bef1fe7f87ee19288aacca852a7314567e3d96')
get('Qwen/Qwen3.5-4B', revision='851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a')
P
echo "Ready. Start with: bash run_gpu.sh --live"
