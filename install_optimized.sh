#!/bin/bash

echo "========================================================================"
echo "🚀 Installing Optimized News Aggregator"
echo "========================================================================"
echo ""

# Check Python
if ! command -v python &> /dev/null; then
    echo "❌ Python not found. Please install Python 3.7+"
    exit 1
fi

echo "✓ Python found: $(python --version)"
echo ""

# Install dependencies
echo "📦 Installing required packages..."
echo "   This will install:"
echo "   - sentence-transformers (~150MB)"
echo "   - scikit-learn"
echo "   - torch (PyTorch)"
echo ""
echo "   First time setup may take 2-5 minutes..."
echo ""

pip install sentence-transformers scikit-learn

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Installation failed. Trying alternative method..."
    pip install --upgrade pip
    pip install sentence-transformers==2.2.2 scikit-learn==1.3.0
fi

echo ""
echo "========================================================================"
echo "✅ Installation Complete!"
echo "========================================================================"
echo ""
echo "Next steps:"
echo "  1. Test the optimized version:"
echo "     python test_optimized.py"
echo ""
echo "  2. Run your news aggregator:"
echo "     python newz-ai-optimized.py"
echo ""
echo "First run will download the AI model (~80MB) - happens only once!"
echo ""
