#!/bin/bash
# Runs the app with the models. Example: bash run_gpu.sh --live
cd "$(dirname "$0")" && PATRAM_PYTHONPATH="$PWD/.patram_libs" exec python app.py "$@"
