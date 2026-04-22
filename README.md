# COMP5700 Security Requirements Change Detector

## Team Members
- [Spencer Shirah] - [sms0195@auburn.edu]

## LLM Used
- **Model**: google/gemma-3-1b-it
- **Framework**: HuggingFace Transformers
- **Device**: CPU
- **Precision**: bfloat16

## Project Overview

This project automatically detects changes in security requirements documents and executes static analysis using Kubescape accordingly. The system consists of three main components:

1. **Extractor**: Extracts key data elements (KDEs) from PDF documents using LLM
2. **Comparator**: Compares extracted KDEs to identify differences
3. **Executor**: Maps differences to Kubescape controls and runs security scans

## Installation

### Prerequisites
- Python 3.9 or higher
- pip package manager
- Kubescape CLI tool

### Setup Instructions

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd <repo-directory>

# 2. Create virtual environment
python3 -m venv comp5700-venv
source comp5700-venv/bin/activate  # On Windows: comp5700-venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Install Kubescape (Linux/Mac)
curl -s https://raw.githubusercontent.com/kubescape/kubescape/master/install.sh | /bin/bash

# For Windows, download from: https://github.com/kubescape/kubescape/releases
```

## Usage

### Command Line

```bash
# Basic usage
python main.py <pdf1> <pdf2>

# Example
python main.py data/inputs/cis-r1.pdf data/inputs/cis-r2.pdf

# With custom output directory
python main.py data/inputs/cis-r1.pdf data/inputs/cis-r2.pdf --output-dir results/
```

### Using the Binary (PyInstaller)

```bash
# Run the binary
./dist/security-analyzer data/inputs/cis-r1.pdf data/inputs/cis-r2.pdf
```

### Running All 9 Input Combinations

```bash
# Use the provided shell script
bash run_all.sh
```

## Project Structure

```
project/
├── data/
│   ├── inputs/           # Input PDF files
│   │   ├── cis-r1.pdf
│   │   ├── cis-r2.pdf
│   │   ├── cis-r3.pdf
│   │   ├── cis-r4.pdf
│   │   └── project-yamls.zip
│   └── outputs/          # Generated outputs
│       ├── *.yaml        # KDE YAML files
│       ├── *_names.txt   # Element name comparisons
│       ├── *_requirements.txt  # Requirement comparisons
│       ├── *_controls.txt      # Kubescape control mappings
│       └── *_report.csv        # Final CSV reports
├── extractor.py          # Task 1: PDF extraction & LLM
├── comparator.py         # Task 2: YAML comparison
├── executor.py           # Task 3: Kubescape execution
├── main.py              # Main entry point
├── test_all.py          # Test suite
├── requirements.txt     # Python dependencies
├── PROMPT.md           # Prompt documentation
└── README.md           # This file
```

## Testing

Run all tests:
```bash
pytest test_all.py -v
```

Run specific test:
```bash
pytest test_all.py::TestTask1Extractor::test_validate_and_load_pdfs -v
```

With coverage:
```bash
pytest test_all.py --cov=. --cov-report=html
```

## GitHub Actions

This repository includes automated testing via GitHub Actions. Tests run automatically on every push and pull request.

## Input Combinations

The project processes 9 input combinations as specified:

1. cis-r1.pdf and cis-r1.pdf
2. cis-r1.pdf and cis-r2.pdf
3. cis-r1.pdf and cis-r3.pdf
4. cis-r1.pdf and cis-r4.pdf
5. cis-r2.pdf and cis-r2.pdf
6. cis-r2.pdf and cis-r3.pdf
7. cis-r2.pdf and cis-r4.pdf
8. cis-r3.pdf and cis-r3.pdf
9. cis-r3.pdf and cis-r4.pdf

## Output Files

For each input combination, the system generates:

1. **YAML files** (2 per run):
   - `<pdf1-name>-kdes.yaml`
   - `<pdf2-name>-kdes.yaml`

2. **LLM output files** (2 per run):
   - `<pdf1-name>-llm-output.txt`
   - `<pdf2-name>-llm-output.txt`

3. **Comparison files** (2 per run):
   - `<pdf1>_vs_<pdf2>_names.txt`
   - `<pdf1>_vs_<pdf2>_requirements.txt`

4. **Kubescape files** (2 per run):
   - `<pdf1>_vs_<pdf2>_controls.txt`
   - `<pdf1>_vs_<pdf2>_report.csv`

## Troubleshooting

### Common Issues

1. **LLM Model Download**
   - First run will download ~2GB model from HuggingFace
   - Ensure stable internet connection

2. **Memory Issues**
   - Gemma-3-1B requires ~4GB RAM
   - Close other applications if needed

3. **Kubescape Not Found**
   - Verify installation: `kubescape version`
   - Add to PATH if necessary

4. **PDF Extraction Errors**
   - Ensure PDFs are not password-protected
   - Check file permissions

## Performance Notes

- LLM inference takes ~30-60 seconds per PDF on CPU
- Kubescape scan takes ~2-5 minutes depending on YAML count
- Total runtime for one combination: ~5-10 minutes

## References

- [Gemma-3 Tutorial](https://huggingface.co/blog/proflead/gemma-3-tutorial)
- [Kubescape Documentation](https://kubescape.io/docs/)
- [Kubescape Controls](https://kubescape.io/docs/controls/)
- [PyInstaller Documentation](https://pyinstaller.org/en/stable/)

## License

This project is for educational purposes as part of COMP5700 at Auburn University.

## Submission

- **Deadline**: April 24, 2026, 11:59 PM CST
- **Form**: https://forms.office.com/r/fMQeqiUbK3