#!/usr/bin/env python3
"""
COMP5700 Security Requirements Change Detector
Main entry point for the project

Usage:
    python main.py <pdf1> <pdf2>

Example:
    python main.py data/inputs/cis-r1.pdf data/inputs/cis-r2.pdf
"""

import sys
import os
import argparse
from extractor import RequirementsExtractor
from comparator import YAMLComparator
from executor import KubescapeExecutor


def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(
        description='Security Requirements Change Detector'
    )
    parser.add_argument('pdf1', help='Path to first PDF file')
    parser.add_argument('pdf2', help='Path to second PDF file')
    parser.add_argument('--yaml-zip', default='data/inputs/project-yamls.zip',
                        help='Path to YAML files ZIP')
    parser.add_argument('--output-dir', default='data/outputs',
                        help='Output directory for results')

    args = parser.parse_args()

    # Ensure output directory exists
    os.makedirs(args.output_dir, exist_ok=True)

    print("=" * 60)
    print("COMP5700 Security Requirements Change Detector")
    print("=" * 60)

    # Task 1: Extract KDEs
    print("\n[Task 1] Extracting Key Data Elements...")
    extractor = RequirementsExtractor()

    try:
        # Load PDFs
        pdf_data = extractor.validate_and_load_pdfs(args.pdf1, args.pdf2)
        print(f"✓ Loaded {args.pdf1}")
        print(f"✓ Loaded {args.pdf2}")

        # Generate filenames
        pdf1_base = os.path.splitext(os.path.basename(args.pdf1))[0]
        pdf2_base = os.path.splitext(os.path.basename(args.pdf2))[0]

        # Process PDF 1 with all three prompt types
        prompts = {
            'zero-shot': extractor.construct_zero_shot_prompt(pdf_data['pdf1_text']),
            'few-shot': extractor.construct_few_shot_prompt(pdf_data['pdf1_text']),
            'chain-of-thought': extractor.construct_chain_of_thought_prompt(pdf_data['pdf1_text'])
        }

        print(f"\n[Task 1] Processing {pdf1_base}.pdf with LLM...")

        # Use zero-shot for this run (you can iterate over all three)
        result1 = extractor.extract_kdes_with_llm(
            prompts['few-shot'],
            pdf_data['pdf1_text'],
            'few-shot'
        )
        # After: result1 = extractor.extract_kdes_with_llm(...)

        print("\n" + "=" * 60)
        print("DEBUG: LLM Raw Output")
        print("=" * 60)
        print(result1['raw_output'])
        print("=" * 60)
        print("\nParsed KDEs:")
        print(result1['kdes'])
        print("=" * 60 + "\n")

        # Save YAML
        yaml1_file = f"{pdf1_base}-kdes.yaml"
        yaml1_path = extractor.save_kdes_to_yaml(
            result1['kdes'],
            yaml1_file,
            args.output_dir
        )
        print(f"✓ Saved {yaml1_path}")

        # Save LLM output
        llm_output1_file = f"{pdf1_base}-llm-output.txt"
        extractor.save_llm_outputs(
            "google/gemma-3-1b-it",
            prompts['few-shot'],
            'few-shot',
            result1['raw_output'],
            llm_output1_file,
            args.output_dir
        )

        # Process PDF 2
        print(f"\n[Task 1] Processing {pdf2_base}.pdf with LLM...")
        prompt2 = extractor.construct_few_shot_prompt(pdf_data['pdf2_text'])

        result2 = extractor.extract_kdes_with_llm(
            prompt2,
            pdf_data['pdf2_text'],
            'few-shot'
        )

        # Save YAML
        yaml2_file = f"{pdf2_base}-kdes.yaml"
        yaml2_path = extractor.save_kdes_to_yaml(
            result2['kdes'],
            yaml2_file,
            args.output_dir
        )
        print(f"✓ Saved {yaml2_path}")

        # Save LLM output
        llm_output2_file = f"{pdf2_base}-llm-output.txt"
        extractor.save_llm_outputs(
            "google/gemma-3-1b-it",
            prompt2,
            'few-shot',
            result2['raw_output'],
            llm_output2_file,
            args.output_dir
        )

    except Exception as e:
        print(f"✗ Error in Task 1: {e}")
        return 1

    # Task 2: Compare KDEs
    print("\n[Task 2] Comparing Key Data Elements...")
    comparator = YAMLComparator()

    try:
        # Load YAML files
        yaml1, yaml2 = comparator.load_yaml_files(yaml1_path, yaml2_path)

        # Compare element names
        names_output = comparator.compare_element_names(
            yaml1, yaml2,
            yaml1_file,
            yaml2_file,
            os.path.join(args.output_dir, f"{pdf1_base}_vs_{pdf2_base}_names.txt")
        )
        print(f"✓ Element names comparison: {names_output}")

        # Compare elements and requirements
        reqs_output = comparator.compare_elements_and_requirements(
            yaml1, yaml2,
            yaml1_file,
            yaml2_file,
            os.path.join(args.output_dir, f"{pdf1_base}_vs_{pdf2_base}_requirements.txt")
        )
        print(f"✓ Requirements comparison: {reqs_output}")

    except Exception as e:
        print(f"✗ Error in Task 2: {e}")
        return 1

    # Task 3: Execute Kubescape
    print("\n[Task 3] Executing Kubescape Analysis...")

    try:
        executor = KubescapeExecutor()

        # Load comparison results
        differences = executor.load_comparison_results(names_output, reqs_output)
        print(f"✓ Loaded comparison results")

        # Map to Kubescape controls
        controls_file = executor.map_to_kubescape_controls(
            differences,
            os.path.join(args.output_dir, f"{pdf1_base}_vs_{pdf2_base}_controls.txt")
        )
        print(f"✓ Mapped to controls: {controls_file}")

        # Execute Kubescape
        print("  Running Kubescape scan (this may take a few minutes)...")
        df = executor.execute_kubescape(controls_file, args.yaml_zip)
        print(f"✓ Scanned {len(df)} resources")

        # Generate CSV report
        csv_path = executor.generate_csv_report(
            df,
            os.path.join(args.output_dir, f"{pdf1_base}_vs_{pdf2_base}_report.csv")
        )
        print(f"✓ CSV report: {csv_path}")

    except RuntimeError as e:
        print(f"✗ Error in Task 3: {e}")
        print("  Note: Make sure Kubescape is installed")
        return 1
    except Exception as e:
        print(f"✗ Error in Task 3: {e}")
        return 1

    print("\n" + "=" * 60)
    print("✓ Analysis Complete!")
    print("=" * 60)
    print(f"\nOutput files in: {args.output_dir}")

    return 0


if __name__ == "__main__":
    sys.exit(main())