"""Template configuration and validation rules loader.

This module provides TemplateConfig, which detects which template a repository
uses and loads its validation rules from the template's manifest.json file.
"""

from pathlib import Path
from typing import Optional
import json

from cmrlab.types.template_rules import ValidationRules
from cmrlab.services.template_service import TemplateService


class TemplateConfig:
    """Loads and manages template-specific validation rules.
    
    This class is responsible for:
    1. Detecting which template a repository uses (from .chimera-lab/meta.json)
    2. Discovering the template's manifest.json file
    3. Loading validation rules from the manifest
    4. Providing defaults if no template is found
    
    Example usage:
    
        from pathlib import Path
        from cmrlab.core.template_config import TemplateConfig
        
        config = TemplateConfig(Path("/path/to/repo"))
        
        print(f"Template: {config.template_name}")
        print(f"Require emoji: {config.validation_rules.headers.require_emoji}")
        
        # Use in validators
        if config.validation_rules.headers.require_emoji:
            validate_header_emojis()
    """
    
    def __init__(self, repo_path: Path):
        """Initialize template configuration for a repository.
        
        Args:
            repo_path: Absolute path to the repository root
        """
        self.repo_path = repo_path.resolve()
        self.template_name = self._detect_template()
        self.validation_rules = self._load_validation_rules()
    
    def _detect_template(self) -> str:
        """Detect which template this repository uses.
        
        Detection order:
        1. Check .chimera-lab/meta.json for "template" field
        2. Infer from repository name suffix (e.g., "myrepo.app" → "app.template")
        3. Default to "repository.template"
        
        Returns:
            Template name (e.g., "repository.template", "app.template")
        """
        # Try to read from meta.json
        meta_path = self.repo_path / ".chimera-lab" / "meta.json"
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                template = meta.get("template")
                if template:
                    return template
            except Exception:
                pass  # Fall through to inference
        
        # Infer from repository name
        repo_name = self.repo_path.name
        if "." in repo_name:
            suffix = repo_name.split(".")[-1]
            # Check if it's a known template type
            if suffix in ["topic", "project", "app", "package", "scaffold", "template", "overview"]:
                return f"{suffix}.template"
        
        # Default to repository.template
        return "repository.template"
    
    def _load_validation_rules(self) -> ValidationRules:
        """Load validation rules from template manifest.
        
        This method:
        1. Uses TemplateService to discover the template manifest
        2. Loads the manifest and extracts "validation" section
        3. Validates and parses using Pydantic
        4. Falls back to defaults if template not found
        
        Returns:
            ValidationRules instance with template-specific or default rules
        """
        # Try to discover template manifest
        try:
            template_service = TemplateService()
            template_root, manifest_path = template_service.discover(self.repo_path)
            
            if manifest_path and manifest_path.exists():
                # Load and resolve manifest (handles inheritance)
                manifest = template_service.resolve_manifest(manifest_path)
                
                # Extract validation rules from manifest
                # Manifests may have a "validation" key with custom rules
                validation_data = {}
                
                # Check if manifest has extra data with validation
                if hasattr(manifest, 'extra') and isinstance(manifest.extra, dict):
                    validation_data = manifest.extra.get("validation", {})
                
                # If we got validation data, parse it
                if validation_data:
                    # Merge with defaults
                    base_rules = self._get_template_defaults()
                    return self._merge_rules(base_rules, validation_data)
        
        except Exception:
            pass  # Fall through to defaults
        
        # Return template-specific defaults
        return self._get_template_defaults()
    
    def _get_template_defaults(self) -> ValidationRules:
        """Get default validation rules for the detected template.
        
        Different templates have different default rules:
        - repository.template: Strict (all validations enabled)
        - topic.template: Strict + submodule validation
        - app.template: Relaxed (emoji optional, TOC optional)
        - project.template: Same as repository.template
        - etc.
        
        Returns:
            ValidationRules with appropriate defaults for template type
        """
        template_name = self.template_name.lower()
        
        if "topic" in template_name:
            return ValidationRules.for_topic_template()
        elif "app" in template_name:
            return ValidationRules.for_app_template()
        else:
            # Default: repository.template strict rules
            return ValidationRules.default()
    
    def _merge_rules(
        self, 
        base_rules: ValidationRules, 
        overrides: dict
    ) -> ValidationRules:
        """Merge custom validation rules with base rules.
        
        This allows templates to selectively override specific rules
        while keeping others at their default values.
        
        Args:
            base_rules: Base ValidationRules instance
            overrides: Dictionary with custom rule overrides
        
        Returns:
            ValidationRules with merged configuration
        """
        # Convert base rules to dict
        rules_dict = base_rules.model_dump()
        
        # Deep merge overrides
        for category, category_rules in overrides.items():
            if category in rules_dict and isinstance(category_rules, dict):
                rules_dict[category].update(category_rules)
        
        # Create new ValidationRules from merged dict
        return ValidationRules.model_validate(rules_dict)
    
    def is_strict_template(self) -> bool:
        """Check if this template requires strict validation.
        
        Returns:
            True if template requires strict validation (emoji, TOC, etc.)
        """
        return (
            self.validation_rules.headers.require_emoji_prefix and
            self.validation_rules.toc.require_toc
        )
    
    def get_approved_emojis(self) -> list[str]:
        """Get list of approved emoji codes for headers.
        
        Returns:
            List of emoji codes (e.g., [":book:", ":wrench:"]) or
            empty list if any emoji is allowed
        """
        return self.validation_rules.headers.approved_emojis
    
    def should_validate_links(self) -> bool:
        """Check if link validation is enabled.
        
        Returns:
            True if links should be validated for emoji prefixes
        """
        return self.validation_rules.links.require_emoji_prefix
    
    def __repr__(self) -> str:
        """String representation for debugging.
        
        Returns:
            Human-readable description of configuration
        """
        return (
            f"TemplateConfig(template={self.template_name}, "
            f"strict={self.is_strict_template()})"
        )
