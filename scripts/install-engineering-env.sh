#!/usr/bin/env bash
# Idempotent setup for the ED-IBS unified engineering, FEA, optics, CAD, and
# SolidCraft parity toolchain. No interactive prompts.
#
# Target platform: Ubuntu/Debian Linux x86_64 (Cursor cloud devboxes and GitHub
# Actions ubuntu-latest). macOS and non-x86_64 contributors should install
# gmsh/calculix-ccx via their package manager, install the pinned Python wheels
# into a venv, and download the matching SolidCraft CLI release archive.
#
# Installs:
# 1. sim/ dependencies via scripts/cloud-install.sh (npm ci + analysis numpy/scipy)
# 2. System packages: python3-venv, gmsh, calculix-ccx
# 3. Unified engineering venv at $ED_IBS_ENGINEERING_VENV (default:
#    $HOME/.local/share/ed-ibs/engineering-venv) with pinned versions.
#    Do NOT install build123d here because of cadquery-ocp version pin conflicts.
# 4. Pinned SolidCraft CLI v0.69.0 in $ED_IBS_SOLIDCRAFT_CACHE (default:
#    $HOME/.cache/ed-ibs/solidcraft/v0.69.0) verified against a hardcoded SHA-256.
set -euo pipefail

OS_NAME="$(uname -s)"
ARCH_NAME="$(uname -m)"
if [ "$OS_NAME" != "Linux" ] || [ "$ARCH_NAME" != "x86_64" ]; then
  echo "install-engineering-env: supports Ubuntu/Debian Linux x86_64 only (detected ${OS_NAME} ${ARCH_NAME})." >&2
  echo "Install gmsh, calculix-ccx, the pinned Python packages, and the matching SolidCraft release binary manually." >&2
  exit 1
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENG_VENV="${ED_IBS_ENGINEERING_VENV:-$HOME/.local/share/ed-ibs/engineering-venv}"
SC_VERSION="0.69.0"
SC_CACHE="${ED_IBS_SOLIDCRAFT_CACHE:-$HOME/.cache/ed-ibs/solidcraft/v${SC_VERSION}}"
SC_BASE_URL="https://github.com/tangency-labs/solidcraft/releases/download/v${SC_VERSION}"
SC_ARCHIVE="solidcraft-cli-${SC_VERSION}-linux-x86_64.tar.gz"
SC_SHA256="75d004defb771c5d93f77529f68646dfcf52db4fe8417fc0f99a33057a8f1c3f"

echo "=== [1/4] sim/ dependencies + analysis venv ==="
bash "$ROOT/scripts/cloud-install.sh"

echo "=== [2/4] System packages (python3-venv, gmsh, calculix-ccx) ==="
if ! command -v gmsh >/dev/null 2>&1 || ! command -v ccx >/dev/null 2>&1 || ! python3 -c 'import ensurepip' >/dev/null 2>&1; then
  if command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1 && command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv gmsh calculix-ccx
  else
    echo "install-engineering-env: need python3-venv, gmsh, and calculix-ccx installed." >&2
    exit 1
  fi
fi
gmsh --version
(ccx -v || true) | head -n 2

echo "=== [3/4] Engineering Python venv at $ENG_VENV ==="
if [ ! -x "$ENG_VENV/bin/python" ]; then
  python3 -m venv "$ENG_VENV"
fi
"$ENG_VENV/bin/python" -m pip install --upgrade --disable-pip-version-check pip
"$ENG_VENV/bin/python" -m pip install --disable-pip-version-check \
  "setuptools==84.2.1" \
  "cadquery==2.8.0" \
  "ezdxf==1.4.5" \
  "numpy==2.5.5" \
  "scipy==1.18.1" \
  "scikit-fem==12.0.2" \
  "optiland==0.7.0" \
  "pytest==9.2.0"

# Install local packages in editable mode when present.
if [ -f "$ROOT/hardware/engine/pyproject.toml" ]; then
  "$ENG_VENV/bin/python" -m pip install --disable-pip-version-check --no-deps --no-build-isolation -e "$ROOT/hardware/engine"
fi
if [ -f "$ROOT/hardware/cad/pyproject.toml" ]; then
  "$ENG_VENV/bin/python" -m pip install --disable-pip-version-check --no-deps --no-build-isolation -e "$ROOT/hardware/cad"
fi

"$ENG_VENV/bin/python" -c '
import cadquery, OCP, ezdxf, numpy, scipy, skfem, optiland, pytest
print("cadquery", cadquery.__version__)
print("ezdxf", ezdxf.__version__)
print("numpy", numpy.__version__)
print("scipy", scipy.__version__)
print("skfem", skfem.__version__)
print("optiland", getattr(optiland, "__version__", "unknown"))
print("pytest", pytest.__version__)
'

echo "=== [4/4] Pinned SolidCraft CLI v${SC_VERSION} ==="
mkdir -p "$SC_CACHE"
if [ ! -x "$SC_CACHE/solidcraft-cli" ]; then
  curl -fsSL -o "$SC_CACHE/${SC_ARCHIVE}" "${SC_BASE_URL}/${SC_ARCHIVE}"
  actual="$(sha256sum "$SC_CACHE/${SC_ARCHIVE}" | awk '{print $1}')"
  if [ "$actual" != "$SC_SHA256" ]; then
    rm -f "$SC_CACHE/${SC_ARCHIVE}"
    echo "install-engineering-env: SolidCraft SHA-256 mismatch: got $actual, expected $SC_SHA256" >&2
    exit 1
  fi
  tar -xzf "$SC_CACHE/${SC_ARCHIVE}" -C "$SC_CACHE"
  # Locate binary if nested in a release subdirectory.
  found="$(find "$SC_CACHE" -maxdepth 3 -type f -name 'solidcraft-cli' | head -n 1)"
  if [ -z "$found" ]; then
    echo "install-engineering-env: solidcraft-cli not found in extracted archive" >&2
    exit 1
  fi
  if [ "$found" != "$SC_CACHE/solidcraft-cli" ]; then
    cp "$found" "$SC_CACHE/solidcraft-cli"
  fi
  chmod +x "$SC_CACHE/solidcraft-cli"
fi
"$SC_CACHE/solidcraft-cli" --version
echo "SolidCraft CLI ready: $SC_CACHE/solidcraft-cli"
echo "Engineering venv ready: $ENG_VENV"
