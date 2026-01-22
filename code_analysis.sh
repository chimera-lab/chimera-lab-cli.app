#!/bin/bash

echo "════════════════════════════════════════════════════════════"
echo "  Code Analysis Report - chimera-lab-cli"
echo "  Date: $(date)"
echo "════════════════════════════════════════════════════════════"

echo ""
echo "1. VULTURE - Dead Code Detection"
echo "────────────────────────────────────────────────────────────"
vulture src/cmrlab/ --min-confidence 80 --sort-by-size || true

echo ""
echo "2. UNUSED IMPORTS - autoflake scan"
echo "────────────────────────────────────────────────────────────"
autoflake --check --remove-all-unused-imports src/cmrlab/ -r 2>&1 | grep "Unused imports" | wc -l | xargs -I {} echo "Files with unused imports: {}"

echo ""
echo "3. CODE METRICS"
echo "────────────────────────────────────────────────────────────"
echo "Total Python files: $(find src/cmrlab -name '*.py' | wc -l)"
echo "Total lines of code: $(find src/cmrlab -name '*.py' -exec wc -l {} + | tail -1 | awk '{print $1}')"
echo "Total functions: $(grep -r "^def " src/cmrlab --include="*.py" | wc -l)"
echo "Total classes: $(grep -r "^class " src/cmrlab --include="*.py" | wc -l)"

echo ""
echo "4. TYPE HINTS COVERAGE"
echo "────────────────────────────────────────────────────────────"
total_funcs=$(grep -r "^def " src/cmrlab --include="*.py" | wc -l)
typed_funcs=$(grep -r "^def.*->.*:" src/cmrlab --include="*.py" | wc -l)
echo "Functions with return type: $typed_funcs / $total_funcs ($(echo "scale=1; $typed_funcs * 100 / $total_funcs" | bc)%)"

echo ""
echo "════════════════════════════════════════════════════════════"

