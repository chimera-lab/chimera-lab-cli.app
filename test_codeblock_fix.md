# Test Code Block Fixer

## Test 1: Block with language (should not change)

```python
print("hello")
```

## Test 2: Block without language but detectable (should add python)

```
def hello():
    return "world"
```

## Test 3: JSON block (already has language, should not change)

```json
{
  "test": true,
  "value": 42
}
```

## Test 4: Empty closing after JSON (should NOT add language to closing)

After this text

## Test 5: Bash block without language (should add bash)

```
#!/bin/bash
echo "test"
ls -la
```

## Done
