#!/usr/bin/env python
"""
Test validation across different templates.

Tests that the template-aware validation system correctly applies
different rules for repository, topic, and app templates.
"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from cmrlab.core.template_config import TemplateConfig
from cmrlab.validators.docs_validator import DocsValidator
from cmrlab.types.template_rules import ValidationRules


def create_test_repo(tmp_path: Path, template: str) -> Path:
    """Create a test repository with specified template."""
    repo_path = tmp_path / f"test-{template}"
    repo_path.mkdir(exist_ok=True)
    
    # Create .chimera-lab structure
    chimera_dir = repo_path / ".chimera-lab"
    chimera_dir.mkdir(exist_ok=True)
    
    # Create meta.json
    meta_file = chimera_dir / "meta.json"
    meta_file.write_text(json.dumps({
        "repo": {"name": f"test-{template}"},
        "template": template
    }, indent=2))
    
    # Create README.md
    readme = repo_path / "README.md"
    readme.write_text("# Test Repository\n\nSome content.\n")
    
    return repo_path


def test_repository_template():
    """Test repository.template (strict rules)."""
    print("\n" + "=" * 70)
    print("📋 TEST 1: repository.template (STRICT MODE)")
    print("=" * 70)
    
    with TemporaryDirectory() as tmp:
        repo_path = create_test_repo(Path(tmp), "repository.template")
        config = TemplateConfig(repo_path)
        
        print(f"\n✓ Template detected: {config.template_name}")
        print(f"✓ Strict mode: {config.is_strict_template()}")
        
        rules = config.validation_rules
        print(f"\nValidation Rules:")
        print(f"  Headers require emoji: {rules.headers.require_emoji_prefix}")
        print(f"  Links require emoji: {rules.links.require_emoji_prefix}")
        print(f"  TOC required: {rules.toc.require_toc}")
        print(f"  Markdown checks: {rules.markdown.enabled}")
        
        assert config.template_name == "repository.template"
        assert config.is_strict_template() == True
        assert rules.headers.require_emoji_prefix == True
        assert rules.links.require_emoji_prefix == True
        assert rules.toc.require_toc == True
        
        print("\n✅ All assertions passed!")


def test_topic_template():
    """Test topic.template (strict + submodules)."""
    print("\n" + "=" * 70)
    print("📋 TEST 2: topic.template (STRICT + SUBMODULES)")
    print("=" * 70)
    
    with TemporaryDirectory() as tmp:
        repo_path = create_test_repo(Path(tmp), "topic.template")
        config = TemplateConfig(repo_path)
        
        print(f"\n✓ Template detected: {config.template_name}")
        print(f"✓ Strict mode: {config.is_strict_template()}")
        
        rules = config.validation_rules
        print(f"\nValidation Rules:")
        print(f"  Headers require emoji: {rules.headers.require_emoji_prefix}")
        print(f"  Links require emoji: {rules.links.require_emoji_prefix}")
        print(f"  TOC required: {rules.toc.require_toc}")
        print(f"  Submodules enabled: {rules.submodules.enabled}")
        print(f"  Submodules section required: {rules.submodules.require_submodules_section}")
        
        assert config.template_name == "topic.template"
        assert config.is_strict_template() == True
        assert rules.headers.require_emoji_prefix == True
        assert rules.submodules.enabled == True
        assert rules.submodules.require_submodules_section == True
        
        print("\n✅ All assertions passed!")


def test_app_template():
    """Test app.template (relaxed rules)."""
    print("\n" + "=" * 70)
    print("📋 TEST 3: app.template (RELAXED MODE)")
    print("=" * 70)
    
    with TemporaryDirectory() as tmp:
        repo_path = create_test_repo(Path(tmp), "app.template")
        config = TemplateConfig(repo_path)
        
        print(f"\n✓ Template detected: {config.template_name}")
        print(f"✓ Strict mode: {config.is_strict_template()}")
        
        rules = config.validation_rules
        print(f"\nValidation Rules:")
        print(f"  Headers require emoji: {rules.headers.require_emoji_prefix}")
        print(f"  Links require emoji: {rules.links.require_emoji_prefix}")
        print(f"  TOC required: {rules.toc.require_toc}")
        print(f"  Auto-fix TOC: {rules.toc.auto_generate}")
        
        assert config.template_name == "app.template"
        assert config.is_strict_template() == False
        assert rules.headers.require_emoji_prefix == False
        assert rules.links.require_emoji_prefix == False
        assert rules.toc.require_toc == False
        
        print("\n✅ All assertions passed!")


def test_backward_compatibility():
    """Test backward compatibility (no meta.json)."""
    print("\n" + "=" * 70)
    print("📋 TEST 4: Backward Compatibility (NO META.JSON)")
    print("=" * 70)
    
    with TemporaryDirectory() as tmp:
        repo_path = Path(tmp) / "test-no-meta"
        repo_path.mkdir(exist_ok=True)
        
        # Create README but NO .chimera-lab
        readme = repo_path / "README.md"
        readme.write_text("# Test Repository\n\nSome content.\n")
        
        config = TemplateConfig(repo_path)
        
        print(f"\n✓ Template detected: {config.template_name}")
        print(f"✓ Meta.json exists: {(repo_path / '.chimera-lab' / 'meta.json').exists()}")
        
        rules = config.validation_rules
        print(f"\nValidation Rules (defaults):")
        print(f"  Headers require emoji: {rules.headers.require_emoji_prefix}")
        print(f"  Links require emoji: {rules.links.require_emoji_prefix}")
        print(f"  TOC required: {rules.toc.require_toc}")
        
        # Should use default rules
        assert config.template_name == "repository.template"
        assert rules.headers.require_emoji_prefix == True
        assert rules.links.require_emoji_prefix == True
        
        print("\n✅ All assertions passed!")


def test_name_inference():
    """Test template detection from repository name."""
    print("\n" + "=" * 70)
    print("📋 TEST 5: Template Inference from Repository Name")
    print("=" * 70)
    
    with TemporaryDirectory() as tmp:
        # Test repo name ending with .app
        app_repo = Path(tmp) / "my-app.app"
        app_repo.mkdir(exist_ok=True)
        (app_repo / ".chimera-lab").mkdir()
        
        config = TemplateConfig(app_repo)
        print(f"\n✓ Repo: my-app.app → Template: {config.template_name}")
        assert config.template_name == "app.template"
        
        # Test repo name ending with .topic
        topic_repo = Path(tmp) / "my-topic.topic"
        topic_repo.mkdir(exist_ok=True)
        (topic_repo / ".chimera-lab").mkdir()
        
        config = TemplateConfig(topic_repo)
        print(f"✓ Repo: my-topic.topic → Template: {config.template_name}")
        assert config.template_name == "topic.template"
        
        print("\n✅ All assertions passed!")


if __name__ == "__main__":
    print("\n" + "╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "TEMPLATE-AWARE VALIDATION TESTS" + " " * 23 + "║")
    print("╚" + "=" * 68 + "╝")
    
    try:
        test_repository_template()
        test_topic_template()
        test_app_template()
        test_backward_compatibility()
        test_name_inference()
        
        print("\n" + "=" * 70)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 70)
        print("\n✅ Template-aware validation system working correctly!")
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
