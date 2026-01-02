"""Shared utilities for repository state management (issues, milestones, labels)."""

from __future__ import annotations

from json import loads
from pathlib import Path
from typing import Optional

from cmrlab.types.state import (
    IssueStateCollection,
    MilestoneStateCollection,
    LabelStateCollection,
)
from cmrlab.utils.console import console, ensure_chimera_lab_dir


# Issues --------------------------------------------------------------------

def load_issue_collection(repo_path: Path) -> IssueStateCollection:
    """Load issue collection from .chimera-lab/issues.json (returns empty if missing)."""
    issues_file = repo_path / ".chimera-lab" / "issues.json"
    if not issues_file.exists():
        return IssueStateCollection()
    try:
        data = loads(issues_file.read_text())
        return IssueStateCollection.model_validate(data)
    except Exception as exc:  # pragma: no cover - defensive
        console.print(f"[bold red]Error loading issues.json:[/bold red] {exc}")
        console.print("[yellow]Starting with empty collection[/yellow]")
        return IssueStateCollection()


def save_issue_collection(repo_path: Path, collection: IssueStateCollection) -> None:
    """Persist issue collection to .chimera-lab/issues.json."""
    ensure_chimera_lab_dir(repo_path)
    issues_file = repo_path / ".chimera-lab" / "issues.json"
    collection.touch()
    issues_file.write_text(collection.model_dump_json(indent=2))


# Milestones ----------------------------------------------------------------

def load_milestone_collection(repo_path: Path) -> MilestoneStateCollection:
    """Load milestone collection from .chimera-lab/milestones.json (returns empty if missing)."""
    milestones_file = repo_path / ".chimera-lab" / "milestones.json"
    if not milestones_file.exists():
        return MilestoneStateCollection()
    try:
        data = loads(milestones_file.read_text())
        return MilestoneStateCollection.model_validate(data)
    except Exception as exc:  # pragma: no cover - defensive
        console.print(f"[bold red]Error loading milestones.json:[/bold red] {exc}")
        console.print("[yellow]Starting with empty collection[/yellow]")
        return MilestoneStateCollection()


def save_milestone_collection(repo_path: Path, collection: MilestoneStateCollection) -> None:
    """Persist milestone collection to .chimera-lab/milestones.json."""
    ensure_chimera_lab_dir(repo_path)
    milestones_file = repo_path / ".chimera-lab" / "milestones.json"
    collection.touch()
    milestones_file.write_text(collection.model_dump_json(indent=2))


# Labels --------------------------------------------------------------------

def load_label_collection(repo_path: Path) -> LabelStateCollection:
    """Load label collection from .chimera-lab/labels.json (returns empty if missing)."""
    labels_file = repo_path / ".chimera-lab" / "labels.json"
    if not labels_file.exists():
        return LabelStateCollection()
    try:
        data = loads(labels_file.read_text())
        return LabelStateCollection.model_validate(data)
    except Exception as exc:  # pragma: no cover - defensive
        console.print(f"[bold red]Error loading labels.json:[/bold red] {exc}")
        console.print("[yellow]Starting with empty collection[/yellow]")
        return LabelStateCollection()


def save_label_collection(repo_path: Path, collection: LabelStateCollection) -> None:
    """Persist label collection to .chimera-lab/labels.json."""
    ensure_chimera_lab_dir(repo_path)
    labels_file = repo_path / ".chimera-lab" / "labels.json"
    collection.touch()
    labels_file.write_text(collection.model_dump_json(indent=2))
