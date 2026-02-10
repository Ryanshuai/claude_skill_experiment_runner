#!/usr/bin/env python3
"""Capture current environment info and save to environment.yaml."""

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml


def run_cmd(cmd: str) -> str:
    """Run a shell command and return stripped stdout, or empty string on failure."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return result.stdout.strip()
    except Exception:
        return ""


def get_gpu_info() -> str:
    info = run_cmd("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits")
    if info:
        parts = info.split("\n")[0].split(", ")
        if len(parts) == 2:
            return f"{parts[0]} {parts[1]}MB"
    return "N/A"


def get_cuda_version() -> str:
    version = run_cmd("nvcc --version | grep 'release' | sed 's/.*release //' | sed 's/,.*//'")
    if not version:
        version = run_cmd("nvidia-smi | grep 'CUDA Version' | sed 's/.*CUDA Version: //' | sed 's/ .*//'")
    return version or "N/A"


def get_git_commit() -> str:
    return run_cmd("git rev-parse --short HEAD") or "N/A"


def get_git_remote() -> str:
    return run_cmd("git remote get-url origin") or "N/A"


def get_key_packages() -> dict:
    """Get versions of commonly used ML packages."""
    packages = [
        "torch", "torchvision", "numpy", "scipy", "opencv-python",
        "colmap", "open3d", "trimesh", "pillow", "matplotlib",
        "tensorboard", "wandb", "hiplot",
    ]
    result = {}
    for pkg in packages:
        try:
            mod = __import__(pkg.replace("-", "_").replace("opencv_python", "cv2"))
            version = getattr(mod, "__version__", None)
            if version:
                result[pkg] = version
        except ImportError:
            pass
    return result


def save_git_patch(output_dir: Path):
    try:
        result = subprocess.run(
            ["git", "diff", "HEAD"],
            capture_output=True, text=True, timeout=30,
        )
        if result.stdout.strip():
            (output_dir / "uncommitted.patch").write_text(result.stdout)
            return True
    except Exception:
        pass
    return False


def capture_environment() -> dict:
    return {
        "gpu": get_gpu_info(),
        "cuda_version": get_cuda_version(),
        "python_version": sys.version.split()[0],
        "key_packages": get_key_packages(),
        "git_remote": get_git_remote(),
        "git_commit": get_git_commit(),
        "captured_at": datetime.now(timezone.utc).isoformat(),
    }


def main():
    parser = argparse.ArgumentParser(description="Capture environment info")
    parser.add_argument("--output", required=True, help="Output path for environment.yaml")
    args = parser.parse_args()

    env = capture_environment()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        yaml.dump(env, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    has_patch = save_git_patch(output_path.parent)

    print(f"Environment captured → {output_path}")
    if has_patch:
        print(f"Uncommitted changes saved → {output_path.parent / 'uncommitted.patch'}")


if __name__ == "__main__":
    main()
