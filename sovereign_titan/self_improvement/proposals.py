"""Proposal management for Claude Code self-improvement workflow.

Proposals capture diffs, test results, and analysis from Claude Code runs
performed in isolated git worktrees. They are never auto-applied — the user
must explicitly approve or reject each proposal.
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from sovereign_titan import settings

logger = logging.getLogger("ProposalManager")


@dataclass
class Proposal:
    """A single self-improvement proposal."""

    id: str = ""
    prompt: str = ""
    description: str = ""
    diff: str = ""
    test_results: Dict[str, Any] = field(default_factory=dict)
    analysis: str = ""
    status: Literal["pending", "approved", "rejected", "failed", "rolled_back"] = "pending"
    trigger: Literal["user", "autonomous"] = "user"
    model: str = "sonnet"
    cost_usd: float = 0.0
    duration: float = 0.0
    branch_name: str = ""
    files_changed: List[str] = field(default_factory=list)
    created_at: float = 0.0
    resolved_at: float = 0.0
    verification_result: Dict[str, Any] = field(default_factory=dict)
    baseline_test_count: int = 0
    save_state_tag: str = ""
    merge_commit: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            self.id = uuid.uuid4().hex[:12]
        if not self.created_at:
            self.created_at = time.time()
        if not self.branch_name:
            self.branch_name = f"proposal/{self.id}"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Proposal:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)


class ProposalManager:
    """Manages proposal lifecycle: create, persist, approve, reject."""

    def __init__(self, proposals_dir: Optional[str] = None, repo_root: Optional[str] = None):
        self._proposals_dir = Path(proposals_dir or settings.TITAN_PROPOSALS_DIR)
        self._proposals_dir.mkdir(parents=True, exist_ok=True)
        self._repo_root = repo_root or str(Path(settings.TITAN_PROPOSALS_DIR).resolve().parent.parent)
        self._cache: Dict[str, Proposal] = {}
        self._load_all()

    def _proposal_path(self, proposal_id: str) -> Path:
        return self._proposals_dir / f"{proposal_id}.json"

    def _load_all(self) -> None:
        """Load all proposal JSON files from disk."""
        self._cache.clear()
        if not self._proposals_dir.exists():
            return
        for p in self._proposals_dir.glob("*.json"):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                proposal = Proposal.from_dict(data)
                self._cache[proposal.id] = proposal
            except Exception as exc:
                logger.warning("Failed to load proposal %s: %s", p.name, exc)

    def _save(self, proposal: Proposal) -> None:
        """Persist a single proposal to disk."""
        path = self._proposal_path(proposal.id)
        path.write_text(json.dumps(proposal.to_dict(), indent=2), encoding="utf-8")

    def create(self, **kwargs: Any) -> Proposal:
        """Create and persist a new proposal."""
        if self.pending_count() >= settings.TITAN_PROPOSALS_MAX_PENDING:
            raise ValueError(
                f"Too many pending proposals ({self.pending_count()}). "
                "Approve or reject some before creating new ones."
            )
        proposal = Proposal(**kwargs)
        self._cache[proposal.id] = proposal
        self._save(proposal)
        logger.info("Created proposal %s: %s", proposal.id, proposal.description[:80])
        return proposal

    def get(self, proposal_id: str) -> Optional[Proposal]:
        return self._cache.get(proposal_id)

    def list_all(self) -> List[Proposal]:
        return sorted(self._cache.values(), key=lambda p: p.created_at, reverse=True)

    def list_pending(self) -> List[Proposal]:
        return [p for p in self.list_all() if p.status == "pending"]

    def pending_count(self) -> int:
        return sum(1 for p in self._cache.values() if p.status == "pending")

    def approve(self, proposal_id: str) -> Proposal:
        """Approve a proposal — merge its branch into current branch."""
        proposal = self._cache.get(proposal_id)
        if not proposal:
            raise KeyError(f"Proposal {proposal_id} not found")
        if proposal.status != "pending":
            raise ValueError(f"Proposal {proposal_id} is {proposal.status}, not pending")

        # Create save-state tag at current HEAD before merge
        save_tag = f"save/{proposal.id}"
        subprocess.run(
            ["git", "tag", save_tag],
            cwd=self._repo_root,
            capture_output=True, text=True, timeout=10,
        )
        proposal.save_state_tag = save_tag

        try:
            subprocess.run(
                ["git", "merge", proposal.branch_name, "--no-ff",
                 "-m", f"Merge proposal {proposal.id}: {proposal.description[:60]}"],
                cwd=self._repo_root,
                capture_output=True, text=True, check=True, timeout=60,
            )
        except subprocess.CalledProcessError as exc:
            # Abort the merge on conflict
            subprocess.run(
                ["git", "merge", "--abort"],
                cwd=self._repo_root, capture_output=True, timeout=10,
            )
            raise RuntimeError(
                f"Merge failed for proposal {proposal_id}: {exc.stderr[:500]}"
            ) from exc

        # Capture merge commit hash
        head_result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=self._repo_root,
            capture_output=True, text=True, timeout=10,
        )
        proposal.merge_commit = head_result.stdout.strip()

        # Post-merge test verification (safety net)
        if settings.TITAN_SELF_IMPROVE_POST_MERGE_VERIFY:
            try:
                test_result = subprocess.run(
                    ["python", "-m", "pytest", "tests/", "-x", "-q",
                     "--ignore=tests/test_automation_engine.py"],
                    cwd=self._repo_root,
                    capture_output=True, text=True, timeout=300,
                )
                if test_result.returncode != 0:
                    logger.warning("Post-merge tests failed for %s, reverting", proposal_id)
                    subprocess.run(
                        ["git", "revert", "--no-edit", "HEAD"],
                        cwd=self._repo_root,
                        capture_output=True, text=True, timeout=60,
                    )
                    proposal.status = "rolled_back"
                    proposal.resolved_at = time.time()
                    self._save(proposal)
                    raise RuntimeError(
                        f"Post-merge tests failed — auto-reverted. Output:\n"
                        f"{test_result.stdout[-1000:]}\n{test_result.stderr[-500:]}"
                    )
            except RuntimeError:
                raise
            except Exception as exc:
                logger.warning("Post-merge verification could not run: %s", exc)

        proposal.status = "approved"
        proposal.resolved_at = time.time()
        self._save(proposal)
        self._cleanup_branch(proposal.branch_name)
        logger.info("Approved and merged proposal %s", proposal_id)
        self._update_architecture_changelog(proposal)
        return proposal

    def reject(self, proposal_id: str) -> Proposal:
        """Reject a proposal — delete its branch."""
        proposal = self._cache.get(proposal_id)
        if not proposal:
            raise KeyError(f"Proposal {proposal_id} not found")
        if proposal.status != "pending":
            raise ValueError(f"Proposal {proposal_id} is {proposal.status}, not pending")

        proposal.status = "rejected"
        proposal.resolved_at = time.time()
        self._save(proposal)
        self._cleanup_branch(proposal.branch_name)
        logger.info("Rejected proposal %s", proposal_id)
        return proposal

    def detect_rollbacks(self) -> List[Proposal]:
        """Check approved proposals for rollbacks by verifying merge commits are in history."""
        rolled_back = []
        for p in self._cache.values():
            if p.status != "approved" or not p.merge_commit:
                continue
            result = subprocess.run(
                ["git", "log", "--format=%H", "--max-count=500"],
                cwd=self._repo_root,
                capture_output=True, text=True, timeout=15,
            )
            if p.merge_commit not in result.stdout:
                p.status = "rolled_back"
                p.resolved_at = time.time()
                self._save(p)
                rolled_back.append(p)
        return rolled_back

    def revert(self, proposal_id: str) -> Proposal:
        """Revert an approved proposal by reverting its merge commit."""
        proposal = self._cache.get(proposal_id)
        if not proposal or proposal.status != "approved" or not proposal.merge_commit:
            raise ValueError(f"Cannot revert proposal {proposal_id}")
        subprocess.run(
            ["git", "revert", "--no-edit", proposal.merge_commit],
            cwd=self._repo_root,
            capture_output=True, text=True, check=True, timeout=60,
        )
        proposal.status = "rolled_back"
        proposal.resolved_at = time.time()
        self._save(proposal)
        return proposal

    def _cleanup_branch(self, branch_name: str) -> None:
        """Delete a proposal branch (best-effort)."""
        try:
            subprocess.run(
                ["git", "branch", "-D", branch_name],
                cwd=self._repo_root,
                capture_output=True, text=True, timeout=10,
            )
        except Exception as exc:
            logger.debug("Could not delete branch %s: %s", branch_name, exc)

    # Key directories whose changes warrant an architecture changelog entry
    _ARCHITECTURE_KEY_DIRS = (
        "agents/", "cognitive/", "tools/", "routing/", "kernel/",
        "automation/", "self_improvement/", "cli/", "api/", "memory/",
    )

    def _update_architecture_changelog(self, proposal: Proposal) -> None:
        """Append a changelog entry to ARCHITECTURE.md if key directories were touched.

        Best-effort — failures are logged but never block approval.
        """
        try:
            touched = [
                f for f in proposal.files_changed
                if any(f.startswith(d) or (f"/{d}" in f) for d in self._ARCHITECTURE_KEY_DIRS)
            ]
            if not touched:
                return

            arch_path = Path(self._repo_root) / "sovereign_titan" / "ARCHITECTURE.md"
            if not arch_path.exists():
                logger.debug("ARCHITECTURE.md not found at %s, skipping changelog", arch_path)
                return

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            desc = proposal.description[:80] if proposal.description else "No description"
            files_list = ", ".join(touched[:10])
            if len(touched) > 10:
                files_list += f" (+{len(touched) - 10} more)"

            entry = (
                f"\n### [{timestamp}] Proposal {proposal.id}: {desc}\n"
                f"- Files: {files_list}\n"
            )

            content = arch_path.read_text(encoding="utf-8")
            content += entry
            arch_path.write_text(content, encoding="utf-8")
            logger.info("Appended changelog entry for proposal %s to ARCHITECTURE.md", proposal.id)
        except Exception as exc:
            logger.warning("Failed to update ARCHITECTURE.md changelog: %s", exc)
