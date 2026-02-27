# Clone Repository

**Goal:** Clone a git repository to a local directory for analysis, processing, or further operations.

## Inputs required from Orchestration
1. `repo_url`: The URL of the git repository to clone (e.g. `https://github.com/user/repo.git`).
2. `output_dir`: The local path where the repository should be cloned (e.g. `.tmp/repo`).
3. (Optional) `branch`: A specific branch to clone (default: default branch).
4. (Optional) `depth`: Shallow clone depth to limit history (default: full clone).

## Execution Script to Run
- `execution/clone_repository.py`

## Instructions
1. Run the script with the required inputs:
   ```bash
   python execution/clone_repository.py --repo-url "URL" --output-dir "PATH"
   ```
2. To clone a specific branch:
   ```bash
   python execution/clone_repository.py --repo-url "URL" --output-dir "PATH" --branch "BRANCH_NAME"
   ```
3. To do a shallow clone (faster, less disk space):
   ```bash
   python execution/clone_repository.py --repo-url "URL" --output-dir "PATH" --depth 1
   ```
4. The script prints the cloned path on success.

## Edge Cases
- **Directory already exists:** If `output_dir` already exists and is a git repo, the script will skip cloning and report the existing path. If it exists but is not a git repo, it will raise an error.
- **Authentication required:** Private repos require credentials in the URL (e.g. `https://token@github.com/user/repo.git`) or SSH keys configured in the environment.
- **Invalid URL:** The script will raise a clear error if the URL is unreachable or the repo doesn't exist.
- **Disk space:** Large repos may take time and space. Use `--depth 1` for shallow clones when full history isn't needed.
