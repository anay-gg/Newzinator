#!/bin/bash

echo "========================================================================"
echo "🔧 AI Deduplicator Fix Verification"
echo "========================================================================"
echo ""

# Check if Python is available
if ! command -v python &> /dev/null; then
    echo "❌ Python not found"
    exit 1
fi

echo "1️⃣  Running quick verification test..."
echo "------------------------------------------------------------------------"
python test_ai_deduplicator_fix.py

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================================================"
    echo "✅ SUCCESS! Your AI deduplicator is fixed and working!"
    echo "========================================================================"
    echo ""
    echo "You can now run your main script:"
    echo "  python newz-ai.py"
    echo ""
    echo "Or run the full debug script to see all available models:"
    echo "  python debug_ai_deduplicator.py"
    echo ""
else
    echo ""
    echo "========================================================================"
    echo "❌ There might be an issue. Running full diagnostic..."
    echo "========================================================================"
    echo ""
    python debug_ai_deduplicator.py
fi
