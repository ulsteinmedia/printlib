import subprocess
import os
from pathlib import Path
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class GitError(Exception):
    """Custom exception for Git operations"""
    pass


class GitEngine:
    """Git operations engine using git CLI"""

    def __init__(self, repo_path: Path):
        self.repo_path = repo_path

    def _run_git(self, *args, env: Optional[dict] = None) -> Tuple[int, str, str]:
        """
        Run git command and return (returncode, stdout, stderr)
        """
        cmd = ["git", "-C", str(self.repo_path)] + list(args)

        # Merge with system environment
        full_env = os.environ.copy()
        if env:
            full_env.update(env)

        logger.debug(f"Running git command: {' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=full_env
            )
            return result.returncode, result.stdout, result.stderr
        except Exception as e:
            logger.error(f"Git command failed: {e}")
            raise GitError(f"Failed to execute git command: {e}")

    def clone(self, repo_url: str, token: Optional[str] = None, ssh_key_path: Optional[str] = None) -> None:
        """
        Clone a repository
        """
        if self.repo_path.exists() and any(self.repo_path.iterdir()):
            raise GitError(f"Directory {self.repo_path} already exists and is not empty")

        self.repo_path.mkdir(parents=True, exist_ok=True)

        env = {}

        # Setup authentication
        if token and repo_url.startswith("https://"):
            # Inject token into URL
            parts = repo_url.split("://", 1)
            if len(parts) == 2:
                repo_url = f"{parts[0]}://oauth2:{token}@{parts[1]}"

        if ssh_key_path:
            # Use SSH key
            env["GIT_SSH_COMMAND"] = f"ssh -i {ssh_key_path} -o StrictHostKeyChecking=no"

        # Clone
        returncode, stdout, stderr = self._run_git(
            "clone", repo_url, ".",
            env=env if env else None
        )

        if returncode != 0:
            raise GitError(f"Clone failed: {stderr}")

        logger.info(f"Successfully cloned {repo_url} to {self.repo_path}")

    def pull(self, token: Optional[str] = None, ssh_key_path: Optional[str] = None) -> str:
        """
        Pull latest changes (fetch + fast-forward merge)
        Returns the new HEAD commit hash
        """
        if not (self.repo_path / ".git").exists():
            raise GitError(f"Not a git repository: {self.repo_path}")

        env = {}

        if token:
            # For HTTPS, we need to configure credential helper
            # This is a workaround - store token temporarily in config
            self._run_git("config", "credential.helper", "store")
            # Better approach: use GIT_ASKPASS or credential helper

        if ssh_key_path:
            env["GIT_SSH_COMMAND"] = f"ssh -i {ssh_key_path} -o StrictHostKeyChecking=no"

        # Fetch
        returncode, stdout, stderr = self._run_git("fetch", "origin", env=env if env else None)
        if returncode != 0:
            raise GitError(f"Fetch failed: {stderr}")

        # Get current branch
        returncode, branch, stderr = self._run_git("rev-parse", "--abbrev-ref", "HEAD")
        if returncode != 0:
            # If HEAD doesn't exist, the repo might be empty
            if "unknown revision" in stderr or "ambiguous argument 'HEAD'" in stderr:
                logger.warning("Repository appears to be empty (no commits). Skipping pull.")
                # Return empty commit hash for empty repo
                return ""
            raise GitError(f"Failed to get current branch: {stderr}")
        branch = branch.strip()

        # Fast-forward merge
        returncode, stdout, stderr = self._run_git("merge", "--ff-only", f"origin/{branch}")
        if returncode != 0:
            logger.warning(f"Fast-forward merge failed: {stderr}")
            # Try regular merge
            returncode, stdout, stderr = self._run_git("merge", f"origin/{branch}")
            if returncode != 0:
                raise GitError(f"Merge failed: {stderr}")

        # Get new HEAD
        returncode, commit, stderr = self._run_git("rev-parse", "HEAD")
        if returncode != 0:
            raise GitError(f"Failed to get HEAD commit: {stderr}")

        commit_hash = commit.strip()
        logger.info(f"Successfully pulled changes. New HEAD: {commit_hash}")
        return commit_hash

    def status(self) -> Tuple[str, bool]:
        """
        Get repository status
        Returns (head_commit_hash, is_dirty)
        """
        if not (self.repo_path / ".git").exists():
            raise GitError(f"Not a git repository: {self.repo_path}")

        # Get HEAD commit
        returncode, commit, stderr = self._run_git("rev-parse", "HEAD")
        if returncode != 0:
            raise GitError(f"Failed to get HEAD commit: {stderr}")
        commit_hash = commit.strip()

        # Check if working tree is dirty
        returncode, stdout, stderr = self._run_git("status", "--porcelain")
        if returncode != 0:
            raise GitError(f"Failed to get status: {stderr}")

        is_dirty = len(stdout.strip()) > 0

        return commit_hash, is_dirty

    def commit_and_push(
        self,
        message: str,
        paths: list[str],
        token: Optional[str] = None,
        ssh_key_path: Optional[str] = None
    ) -> str:
        """
        Add files, commit, and push to remote
        Returns the new commit hash
        """
        if not (self.repo_path / ".git").exists():
            raise GitError(f"Not a git repository: {self.repo_path}")

        # Add files
        for path in paths:
            returncode, stdout, stderr = self._run_git("add", path)
            if returncode != 0:
                raise GitError(f"Failed to add {path}: {stderr}")

        # Commit
        returncode, stdout, stderr = self._run_git("commit", "-m", message)
        if returncode != 0:
            # Check if there's nothing to commit
            if "nothing to commit" in stderr or "nothing to commit" in stdout:
                logger.info("Nothing to commit")
                # Return current HEAD
                commit_hash, _ = self.status()
                return commit_hash
            raise GitError(f"Commit failed: {stderr}")

        # Get commit hash
        returncode, commit, stderr = self._run_git("rev-parse", "HEAD")
        if returncode != 0:
            raise GitError(f"Failed to get commit hash: {stderr}")
        commit_hash = commit.strip()

        # Push
        env = {}
        if ssh_key_path:
            env["GIT_SSH_COMMAND"] = f"ssh -i {ssh_key_path} -o StrictHostKeyChecking=no"

        # Get current branch
        returncode, branch, stderr = self._run_git("rev-parse", "--abbrev-ref", "HEAD")
        if returncode != 0:
            raise GitError(f"Failed to get current branch: {stderr}")
        branch = branch.strip()

        returncode, stdout, stderr = self._run_git("push", "origin", branch, env=env if env else None)

        if returncode != 0:
            # Try pull with rebase and retry once
            logger.warning(f"Push failed: {stderr}. Attempting pull --rebase and retry...")

            try:
                returncode, stdout, stderr = self._run_git("pull", "--rebase", "origin", branch, env=env if env else None)
                if returncode != 0:
                    raise GitError(f"Pull --rebase failed: {stderr}")

                # Retry push
                returncode, stdout, stderr = self._run_git("push", "origin", branch, env=env if env else None)
                if returncode != 0:
                    raise GitError(f"Push failed after rebase: {stderr}")

            except GitError as e:
                # Check for conflicts
                returncode, status_out, _ = self._run_git("status", "--porcelain")
                if "UU" in status_out:  # Unmerged paths
                    raise GitError(f"Merge conflict detected. Repository needs attention: {e}")
                raise

        logger.info(f"Successfully committed and pushed. Commit: {commit_hash}")
        return commit_hash

    def get_file_content(self, file_path: str) -> bytes:
        """
        Get content of a file in the repository
        """
        full_path = self.repo_path / file_path
        if not full_path.exists():
            raise GitError(f"File not found: {file_path}")

        return full_path.read_bytes()

    def write_file(self, file_path: str, content: bytes) -> None:
        """
        Write content to a file in the repository
        """
        full_path = self.repo_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(content)
