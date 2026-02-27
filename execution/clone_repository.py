#!/usr/bin/env python3
"""Clone a git repository to a local directory."""

import argparse
import os
import subprocess
import sys


def clone_repository(repo_url: str, output_dir: str, branch: str = None, depth: int = None) -> str:
    """
    Clone a git repository to the specified directory.

    Returns the absolute path to the cloned repository.
    """
    abs_output_dir = os.path.abspath(output_dir)

    # If directory exists, check if it's already a git repo
    if os.path.exists(abs_output_dir):
        git_dir = os.path.join(abs_output_dir, ".git")
        if os.path.exists(git_dir):
            print(f"Repository already exists at {abs_output_dir}, skipping clone.")
            return abs_output_dir
        elif os.listdir(abs_output_dir):
            print(f"Error: {abs_output_dir} exists and is not empty but is not a git repository.", file=sys.stderr)
            sys.exit(1)

    cmd = ["git", "clone"]

    if depth is not None:
        cmd += ["--depth", str(depth)]

    if branch is not None:
        cmd += ["--branch", branch]

    cmd += [repo_url, abs_output_dir]

    print(f"Cloning {repo_url} into {abs_output_dir} ...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"Error cloning repository:\n{result.stderr}", file=sys.stderr)
        sys.exit(result.returncode)

    print(f"Successfully cloned to {abs_output_dir}")
    return abs_output_dir


def main():
    parser = argparse.ArgumentParser(description="Clone a git repository to a local directory.")
    parser.add_argument("--repo-url", required=True, help="URL of the git repository to clone")
    parser.add_argument("--output-dir", required=True, help="Local path to clone the repository into")
    parser.add_argument("--branch", default=None, help="Specific branch to clone (default: default branch)")
    parser.add_argument("--depth", type=int, default=None, help="Shallow clone depth (default: full clone)")
    args = parser.parse_args()

    path = clone_repository(args.repo_url, args.output_dir, branch=args.branch, depth=args.depth)
    print(path)


if __name__ == "__main__":
    main()
