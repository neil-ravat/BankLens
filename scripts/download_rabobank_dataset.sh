#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
target_dir="$repo_root/demo/datasets/rabobank/raw"
source_url="https://drive.google.com/drive/folders/1D2nHBcCLiuNwN7c-BA6FjbHIHs5b28mH"

mkdir -p "$target_dir"

if ! command -v gdown >/dev/null 2>&1; then
  printf '%s\n' "gdown is required to download the Google Drive folder."
  printf '%s\n' "Install it with: python3 -m pip install --user gdown"
  exit 1
fi

printf '%s\n' "Downloading the Rabobank dataset into $target_dir"
gdown --folder "$source_url" --output "$target_dir"

printf '%s\n' "Download complete. Review demo/datasets/rabobank/README.md before using the raw files."
