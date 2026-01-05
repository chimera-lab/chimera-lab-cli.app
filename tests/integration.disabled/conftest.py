"""Shared fixtures for integration tests."""

import json
import shutil
from pathlib import Path
from typing import Generator

import pytest


@pytest.fixture
def test_repo_path() -> Path:
    """Path to test.repository directory."""
    return Path(__file__).parent.parent.parent / "test.repository"


@pytest.fixture
def temp_test_repo(test_repo_path: Path, tmp_path: Path) -> Generator[Path, None, None]:
    """Create a temporary copy of test.repository for isolated testing."""
    temp_repo = tmp_path / "test.repository"
    shutil.copytree(test_repo_path, temp_repo)
    yield temp_repo
    # Cleanup is automatic with tmp_path


@pytest.fixture
def chimera_lab_dir(temp_test_repo: Path) -> Path:
    """Path to .chimera-lab directory in temp test repository."""
    return temp_test_repo / ".chimera-lab"


@pytest.fixture
def issues_file(chimera_lab_dir: Path) -> Path:
    """Path to issues.json file."""
    return chimera_lab_dir / "issues.json"


@pytest.fixture
def labels_file(chimera_lab_dir: Path) -> Path:
    """Path to labels.json file."""
    return chimera_lab_dir / "labels.json"


@pytest.fixture
def milestones_file(chimera_lab_dir: Path) -> Path:
    """Path to milestones.json file."""
    return chimera_lab_dir / "milestones.json"


@pytest.fixture
def backup_original_files(chimera_lab_dir: Path) -> Generator[None, None, None]:
    """Backup and restore original files after test."""
    backup_dir = chimera_lab_dir / "backup_test"
    backup_dir.mkdir(exist_ok=True)
    
    files_to_backup = ["issues.json", "labels.json", "milestones.json"]
    for filename in files_to_backup:
        src = chimera_lab_dir / filename
        if src.exists():
            dst = backup_dir / filename
            shutil.copy2(src, dst)
    
    yield
    
    # Restore
    for filename in files_to_backup:
        src = backup_dir / filename
        if src.exists():
            dst = chimera_lab_dir / filename
            shutil.copy2(src, dst)
    
    if backup_dir.exists():
        shutil.rmtree(backup_dir)
