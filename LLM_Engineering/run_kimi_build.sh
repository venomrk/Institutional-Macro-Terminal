#!/bin/bash
# run_kimi_build.sh

echo "🚀 Starting Kimi Multi-Agent Build System"

# Step 1: Install dependencies if needed
# pip install numpy pandas pyyaml asyncio

# Step 2: Run meta-agent build
echo "Building component architecture..."
python build_with_kimi.py

# Step 3: Generate training data
echo "Generating training dataset..."
python src/training/kimi_dataset_generator.py

echo "✅ Build complete! Check output/ directory"
