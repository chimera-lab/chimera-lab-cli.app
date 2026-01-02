"""File operation utilities for consistent directory and file handling.

Provides safe file operations with automatic parent directory creation,
consolidating repeated patterns across the codebase.
"""

import shutil
from pathlib import Path
from typing import Union

from cmrlab.exceptions import FileOperationError


class FileOperations:
    """Utility class for safe file operations with automatic directory creation."""
    
    @staticmethod
    def ensure_parent_dir(path: Path) -> None:
        """Ensure parent directory exists for given path.
        
        Creates all parent directories if they don't exist.
        
        Args:
            path: File or directory path
            
        Raises:
            FileOperationError: If directory creation fails
        """
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise FileOperationError(
                f"Failed to create parent directory for {path}: {e}",
                hint="Check file permissions and disk space"
            ) from e
    
    @staticmethod
    def safe_write(
        path: Path,
        content: Union[str, bytes],
        create_parents: bool = True,
        encoding: str = 'utf-8'
    ) -> None:
        """Write content to file with automatic parent directory creation.
        
        Args:
            path: Target file path
            content: Content to write (str or bytes)
            create_parents: Create parent directories if needed (default: True)
            encoding: Text encoding for string content (default: utf-8)
            
        Raises:
            FileOperationError: If write operation fails
        """
        try:
            if create_parents:
                FileOperations.ensure_parent_dir(path)
            
            if isinstance(content, str):
                path.write_text(content, encoding=encoding)
            else:
                path.write_bytes(content)
        except OSError as e:
            raise FileOperationError(
                f"Failed to write file {path}: {e}",
                hint="Check file permissions and disk space"
            ) from e
    
    @staticmethod
    def safe_copy(
        src: Path,
        dst: Path,
        create_parents: bool = True,
        overwrite: bool = True
    ) -> None:
        """Copy file with automatic parent directory creation.
        
        Args:
            src: Source file path
            dst: Destination file path
            create_parents: Create parent directories if needed (default: True)
            overwrite: Overwrite destination if it exists (default: True)
            
        Raises:
            FileOperationError: If copy operation fails
        """
        try:
            if not src.exists():
                raise FileOperationError(
                    f"Source file does not exist: {src}",
                    hint="Check source path spelling"
                )
            
            if dst.exists() and not overwrite:
                raise FileOperationError(
                    f"Destination file already exists: {dst}",
                    hint="Use overwrite=True to replace existing file"
                )
            
            if create_parents:
                FileOperations.ensure_parent_dir(dst)
            
            shutil.copy2(src, dst)
        except (OSError, shutil.Error) as e:
            raise FileOperationError(
                f"Failed to copy {src} to {dst}: {e}",
                hint="Check file permissions and disk space"
            ) from e
    
    @staticmethod
    def safe_move(
        src: Path,
        dst: Path,
        create_parents: bool = True,
        overwrite: bool = True
    ) -> None:
        """Move file with automatic parent directory creation.
        
        Args:
            src: Source file path
            dst: Destination file path
            create_parents: Create parent directories if needed (default: True)
            overwrite: Overwrite destination if it exists (default: True)
            
        Raises:
            FileOperationError: If move operation fails
        """
        try:
            if not src.exists():
                raise FileOperationError(
                    f"Source file does not exist: {src}",
                    hint="Check source path spelling"
                )
            
            if dst.exists():
                if not overwrite:
                    raise FileOperationError(
                        f"Destination file already exists: {dst}",
                        hint="Use overwrite=True to replace existing file"
                    )
                dst.unlink()
            
            if create_parents:
                FileOperations.ensure_parent_dir(dst)
            
            shutil.move(str(src), str(dst))
        except (OSError, shutil.Error) as e:
            raise FileOperationError(
                f"Failed to move {src} to {dst}: {e}",
                hint="Check file permissions and disk space"
            ) from e
    
    @staticmethod
    def ensure_directory(path: Path) -> None:
        """Ensure directory exists, creating it if necessary.
        
        Args:
            path: Directory path to ensure
            
        Raises:
            FileOperationError: If directory creation fails
        """
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise FileOperationError(
                f"Failed to create directory {path}: {e}",
                hint="Check file permissions and disk space"
            ) from e
