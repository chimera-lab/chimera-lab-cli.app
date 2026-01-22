#!/usr/bin/env python3

import sys
sys.path.insert(0, 'src')

from cmrlab.validators.docs_validator import DocsValidator
from pathlib import Path

# Monkey patch HeaderEmojiRulesValidator para debug
original_validate = None
original_validate_file = None
validate_call_count = 0
validate_file_call_count = 0
validate_issues_count = 0
validate_file_issues_count = 0

def debug_validate(self):
    global original_validate, validate_call_count, validate_issues_count
    validate_call_count += 1
    print(f"HeaderEmojiRulesValidator.validate() called #{validate_call_count}")
    issues = original_validate(self)
    validate_issues_count += len(issues)
    print(f"  -> returned {len(issues)} issues (total so far: {validate_issues_count})")
    return issues

def debug_validate_file(self, file_path):
    global original_validate_file, validate_file_call_count, validate_file_issues_count
    validate_file_call_count += 1
    print(f"HeaderEmojiRulesValidator.validate_file({file_path.name}) called #{validate_file_call_count}")
    issues = original_validate_file(self, file_path)
    validate_file_issues_count += len(issues)
    print(f"  -> returned {len(issues)} issues for {file_path.name} (validate_file total so far: {validate_file_issues_count})")
    return issues

def patch_validator():
    from cmrlab.validators.header_emoji_rules import HeaderEmojiRulesValidator
    global original_validate, original_validate_file
    
    original_validate = HeaderEmojiRulesValidator.validate
    original_validate_file = HeaderEmojiRulesValidator.validate_file
    
    HeaderEmojiRulesValidator.validate = debug_validate
    HeaderEmojiRulesValidator.validate_file = debug_validate_file

if __name__ == "__main__":
    patch_validator()
    
    # Test DocsValidator
    print("=== Testing DocsValidator.validate_all() ===")
    validator = DocsValidator(Path('.'))
    issues = validator.validate_all()
    
    # Filter only HeaderEmojiRulesValidator issues
    header_emoji_issues = [issue for issue in issues if issue.validator == "header_emoji_rules"]
    
    print(f"\n=== Summary ===")
    print(f"validate() called: {validate_call_count} times")
    print(f"validate_file() called: {validate_file_call_count} times")
    print(f"Total issues from validate(): {validate_issues_count}")
    print(f"Total issues from validate_file(): {validate_file_issues_count}")
    print(f"Total header_emoji_rules issues in final result: {len(header_emoji_issues)}")
    
    if len(header_emoji_issues) > validate_issues_count + validate_file_issues_count:
        print(f"❌ PROBLEM: Final result has more issues than sum of calls!")
    elif validate_call_count > 0 and validate_file_call_count > 0:
        print(f"❌ PROBLEM: Both validate() and validate_file() were called!")
    else:
        print(f"✅ Looks normal")
