#!/bin/bash

# COMP5700 Project Runner
# Processes all 9 input combinations

set -e  # Exit on error

echo "=================================="
echo "COMP5700 Project - Running All 9 Input Combinations"
echo "=================================="

# Check if virtual environment is activated
if [[ -z "${VIRTUAL_ENV}" ]]; then
    echo "Warning: Virtual environment not detected"
    echo "Activating comp5700-venv..."
    source comp5700-venv/bin/activate || {
        echo "Error: Could not activate virtual environment"
        echo "Please run: python3 -m venv comp5700-venv && source comp5700-venv/bin/activate"
        exit 1
    }
fi

# Verify dependencies
echo ""
echo "Checking dependencies..."
python -c "import transformers" || {
    echo "Error: transformers not installed"
    echo "Run: pip install -r requirements.txt"
    exit 1
}

# Verify Kubescape
command -v kubescape >/dev/null 2>&1 || {
    echo "Error: Kubescape not installed"
    echo "Run: curl -s https://raw.githubusercontent.com/kubescape/kubescape/master/install.sh | /bin/bash"
    exit 1
}

# Create directories
mkdir -p data/inputs
mkdir -p data/outputs

# Define input files
PDF1="data/inputs/cis-r1.pdf"
PDF2="data/inputs/cis-r2.pdf"
PDF3="data/inputs/cis-r3.pdf"
PDF4="data/inputs/cis-r4.pdf"
YAML_ZIP="data/inputs/project-yamls.zip"

# Check if input files exist
for file in "$PDF1" "$PDF2" "$PDF3" "$PDF4" "$YAML_ZIP"; do
    if [ ! -f "$file" ]; then
        echo "Error: Input file not found: $file"
        echo "Please ensure all PDF files and project-yamls.zip are in data/inputs/"
        exit 1
    fi
done

# Array of input combinations
declare -a combinations=(
    "$PDF1 $PDF1"
    "$PDF1 $PDF2"
    "$PDF1 $PDF3"
    "$PDF1 $PDF4"
    "$PDF2 $PDF2"
    "$PDF2 $PDF3"
    "$PDF2 $PDF4"
    "$PDF3 $PDF3"
    "$PDF3 $PDF4"
)

# Run each combination
total=${#combinations[@]}
current=0

for combo in "${combinations[@]}"; do
    current=$((current + 1))

    echo ""
    echo "=================================="
    echo "Processing Combination $current/$total"
    echo "Files: $combo"
    echo "=================================="

    # Run main.py with the combination
    python main.py $combo --yaml-zip "$YAML_ZIP" --output-dir data/outputs || {
        echo "Error processing combination: $combo"
        echo "Continuing with next combination..."
        continue
    }

    echo "✓ Combination $current/$total complete"
done

echo ""
echo "=================================="
echo "All Combinations Processed!"
echo "=================================="
echo ""
echo "Output files are in: data/outputs/"
echo ""
echo "Summary:"
echo "  - YAML files: $(ls data/outputs/*.yaml 2>/dev/null | wc -l)"
echo "  - TXT files: $(ls data/outputs/*.txt 2>/dev/null | wc -l)"
echo "  - CSV files: $(ls data/outputs/*.csv 2>/dev/null | wc -l)"
echo ""
echo "Done!"