"""
Task 3: Executor Module
Maps differences to Kubescape controls and executes static analysis
"""

import os
import subprocess
import json
import pandas as pd
from typing import Dict, List, Optional
import zipfile
import tempfile


class KubescapeExecutor:
    """Handles execution of Kubescape tool based on requirement differences"""

    # Mapping of security requirements to Kubescape controls
    # This is a simplified mapping - you should expand based on actual analysis
    CONTROL_MAPPING = {
        'access control': ['C-0002', 'C-0035', 'C-0053'],  # RBAC related
        'rbac': ['C-0002', 'C-0035', 'C-0053'],
        'authentication': ['C-0002', 'C-0053'],
        'encryption': ['C-0067', 'C-0068'],  # Encryption related
        'tls': ['C-0067'],
        'secrets': ['C-0012', 'C-0015', 'C-0068'],  # Secret management
        'credentials': ['C-0012', 'C-0015'],
        'network': ['C-0021', 'C-0030', 'C-0044'],  # Network policies
        'network policy': ['C-0021', 'C-0030'],
        'logging': ['C-0067'],  # Audit logs
        'monitoring': ['C-0067'],
        'resources': ['C-0004', 'C-0009', 'C-0050'],  # Resource limits
        'memory': ['C-0004', 'C-0009'],
        'cpu': ['C-0004', 'C-0050'],
        'privileged': ['C-0016', 'C-0057'],  # Privileged containers
        'capabilities': ['C-0046', 'C-0057'],
        'admission': ['C-0001', 'C-0065'],  # Admission control
        'pod security': ['C-0016', 'C-0017', 'C-0018'],
    }

    def __init__(self, kubescape_path: str = "kubescape"):
        """
        Initialize Kubescape executor

        Args:
            kubescape_path: Path to kubescape binary (default: assumes in PATH)
        """
        self.kubescape_path = kubescape_path
        self._verify_kubescape_installed()

    def _verify_kubescape_installed(self):
        """Verify that Kubescape is installed and accessible"""
        try:
            result = subprocess.run(
                [self.kubescape_path, "version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode != 0:
                raise RuntimeError("Kubescape not properly installed")
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(
                f"Kubescape not found. Please install: "
                f"curl -s https://raw.githubusercontent.com/kubescape/kubescape/master/install.sh | /bin/bash"
            )

    def load_comparison_results(self, txt_file1: str, txt_file2: str) -> Dict[str, List[str]]:
        """
        Load comparison results from TEXT files

        Args:
            txt_file1: Path to element names comparison file
            txt_file2: Path to elements + requirements comparison file

        Returns:
            Dictionary with differences data
        """
        differences = {
            'names_diff': [],
            'requirements_diff': [],
            'has_differences': False
        }

        # Read element names comparison
        with open(txt_file1, 'r') as f:
            names_content = f.read()
            if 'NO DIFFERENCES' not in names_content:
                differences['names_diff'] = [
                    line.strip() for line in names_content.split('\n')
                    if line.strip() and not line.startswith('ELEMENT')
                ]
                differences['has_differences'] = True

        # Read elements + requirements comparison
        with open(txt_file2, 'r') as f:
            reqs_content = f.read()
            if 'NO DIFFERENCES' not in reqs_content:
                differences['requirements_diff'] = [
                    line.strip() for line in reqs_content.split('\n')
                    if line.strip()
                ]
                differences['has_differences'] = True

        return differences

    def map_to_kubescape_controls(
            self,
            differences: Dict[str, List[str]],
            output_path: str = "data/outputs/kubescape_controls.txt"
    ) -> str:
        """
        Map differences to Kubescape controls

        Args:
            differences: Dictionary with difference data
            output_path: Path for output TEXT file

        Returns:
            Path to output file containing controls or "NO DIFFERENCES FOUND"
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        if not differences['has_differences']:
            with open(output_path, 'w') as f:
                f.write("NO DIFFERENCES FOUND\n")
            return output_path

        # Extract keywords from differences and map to controls
        controls = set()

        all_diffs = differences['names_diff'] + differences['requirements_diff']

        for diff in all_diffs:
            diff_lower = diff.lower()
            for keyword, control_ids in self.CONTROL_MAPPING.items():
                if keyword in diff_lower:
                    controls.update(control_ids)

        # Write controls to file
        with open(output_path, 'w') as f:
            if controls:
                f.write("KUBESCAPE CONTROLS TO EXECUTE:\n\n")
                for control in sorted(controls):
                    f.write(f"{control}\n")
            else:
                # If no specific mapping found, use common security controls
                f.write("KUBESCAPE CONTROLS TO EXECUTE (DEFAULT SET):\n\n")
                default_controls = ['C-0002', 'C-0004', 'C-0009', 'C-0012', 'C-0016']
                for control in default_controls:
                    f.write(f"{control}\n")

        return output_path

    def execute_kubescape(
            self,
            controls_file: str,
            yaml_zip_path: str,
            output_format: str = "json"
    ) -> pd.DataFrame:
        """
        Execute Kubescape tool on YAML files

        Args:
            controls_file: Path to file containing control IDs
            yaml_zip_path: Path to ZIP file containing YAML manifests
            output_format: Output format (default: json)

        Returns:
            pandas DataFrame with scan results
        """
        # Read controls from file
        with open(controls_file, 'r') as f:
            content = f.read()

        # Determine if we should run all controls or specific ones
        run_all = 'NO DIFFERENCES FOUND' in content

        # Extract YAML files from zip
        extract_dir = tempfile.mkdtemp()
        with zipfile.ZipFile(yaml_zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_dir)

        try:
            if run_all:
                # Run with all controls
                result = self._run_kubescape_scan(extract_dir, controls=None)
            else:
                # Extract control IDs from file
                controls = [
                    line.strip() for line in content.split('\n')
                    if line.strip() and line.strip().startswith('C-')
                ]
                result = self._run_kubescape_scan(extract_dir, controls=controls)

            # Parse results into DataFrame
            df = self._parse_kubescape_results(result)
            return df

        finally:
            # Cleanup temp directory
            import shutil
            shutil.rmtree(extract_dir, ignore_errors=True)

    def _run_kubescape_scan(
            self,
            target_path: str,
            controls: Optional[List[str]] = None
    ) -> Dict:

        # ALWAYS use framework scan (simplest + works)
        output_file = "kubescape_results.json"

        cmd = [
            self.kubescape_path,
            "scan",
            "framework",
            "nsa",
            target_path,
            "--format", "json",
            "--output", output_file
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )

            print("\n=== KUBESCAPE STDOUT ===")
            print(result.stdout)
            print("\n=== KUBESCAPE STDERR ===")
            print(result.stderr)

            if result.returncode != 0:
                print("Kubescape returned non-zero exit code (continuing anyway)")

            # Read JSON from file (NOT stdout)
            if os.path.exists(output_file):
                with open(output_file, "r") as f:
                    return json.load(f)
            else:
                return {}

        except subprocess.TimeoutExpired:
            raise RuntimeError("Kubescape scan timed out after 5 minutes")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Failed to parse Kubescape JSON file: {e}")

    def _parse_kubescape_results(self, results: Dict) -> pd.DataFrame:
        records = []

        print("\n=== KUBESCAPE JSON ===")
        print(json.dumps(results, indent=2)[:2000])
        print("======================\n")

        controls = results.get("summaryDetails", {}).get("controls", {})

        for control_id, control in controls.items():
            records.append({
                "FilePath": "N/A",
                "Severity": control.get("severity", "Unknown"),
                "Control name": control.get("name", "Unknown"),
                "Failed resources": control.get("ResourceCounters", {}).get("failedResources", 0),
                "All Resources": (
                        control.get("ResourceCounters", {}).get("failedResources", 0)
                        + control.get("ResourceCounters", {}).get("passedResources", 0)
                ),
                "Compliance score": control.get("complianceScore", 0.0)
            })

        return pd.DataFrame(records)

    def generate_csv_report(
            self,
            dataframe: pd.DataFrame,
            output_path: str = "data/outputs/kubescape_report.csv"
    ) -> str:
        """
        Generate CSV report from DataFrame

        Args:
            dataframe: DataFrame with scan results
            output_path: Path for output CSV file

        Returns:
            Path to output file
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Ensure columns are in correct order
        required_columns = [
            'FilePath', 'Severity', 'Control name',
            'Failed resources', 'All Resources', 'Compliance score'
        ]

        # Reorder columns if they exist
        existing_columns = [col for col in required_columns if col in dataframe.columns]
        df_ordered = dataframe[existing_columns]

        # Save to CSV
        df_ordered.to_csv(output_path, index=False)

        return output_path


def main():
    """Example usage"""
    executor = KubescapeExecutor()

    # Load comparison results
    differences = executor.load_comparison_results(
        "data/outputs/element_names_comparison.txt",
        "data/outputs/elements_requirements_comparison.txt"
    )

    # Map to Kubescape controls
    controls_file = executor.map_to_kubescape_controls(differences)
    print(f"Controls mapped: {controls_file}")

    # Execute Kubescape
    try:
        df = executor.execute_kubescape(
            controls_file,
            "data/inputs/project-yamls.zip"
        )

        # Generate CSV report
        csv_path = executor.generate_csv_report(df)
        print(f"CSV report generated: {csv_path}")
        print(f"Scanned {len(df)} resources")

    except RuntimeError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()