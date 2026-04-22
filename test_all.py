"""
Test Suite for COMP5700 Project
Tests for Tasks 1, 2, and 3
"""

import pytest
import os
import tempfile
import yaml
from extractor import RequirementsExtractor
from comparator import YAMLComparator
from executor import KubescapeExecutor


class TestTask1Extractor:
    """Tests for Task 1: Extractor functions"""

    @pytest.fixture
    def extractor(self):
        """Create extractor instance"""
        return RequirementsExtractor(load_model=False)

    @pytest.fixture
    def sample_pdfs(self):
        """Paths to sample PDF files"""
        return {
            'pdf1': 'data/inputs/cis-r1.pdf',
            'pdf2': 'data/inputs/cis-r2.pdf'
        }

    def test_validate_and_load_pdfs(self, extractor, sample_pdfs):
        """Test PDF validation and loading"""
        result = extractor.validate_and_load_pdfs(
            sample_pdfs['pdf1'],
            sample_pdfs['pdf2']
        )

        assert result is not None
        assert 'pdf1_text' in result
        assert 'pdf2_text' in result
        assert len(result['pdf1_text']) > 0
        assert len(result['pdf2_text']) > 0
        assert 'pdf1_name' in result
        assert 'pdf2_name' in result

    def test_construct_zero_shot_prompt(self, extractor):
        """Test zero-shot prompt construction"""
        sample_text = "Sample security requirements document with access control policies."
        prompt = extractor.construct_zero_shot_prompt(sample_text)

        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert 'key data element' in prompt.lower() or 'kde' in prompt.lower()

    def test_construct_few_shot_prompt(self, extractor):
        """Test few-shot prompt construction"""
        sample_text = "Sample security requirements document."
        prompt = extractor.construct_few_shot_prompt(sample_text)

        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert 'example' in prompt.lower()

    def test_construct_chain_of_thought_prompt(self, extractor):
        """Test chain-of-thought prompt construction"""
        sample_text = "Sample security requirements document."
        prompt = extractor.construct_chain_of_thought_prompt(sample_text)

        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert 'identify the major security domains' in prompt.lower()

    def test_extract_kdes_with_llm(self, extractor):
        """Test KDE extraction with LLM"""
        # Note: This test may take time due to LLM inference
        # You may want to mock this in actual testing
        sample_text = "Access control requirements: implement RBAC and MFA."
        prompt = extractor.construct_zero_shot_prompt(sample_text)

        result = extractor.extract_kdes_with_llm(prompt, sample_text, "zero-shot")

        assert result is not None
        assert 'kdes' in result
        assert 'raw_output' in result
        assert 'prompt_type' in result

    def test_save_llm_outputs(self, extractor):
        """Test saving LLM outputs to file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = extractor.save_llm_outputs(
                llm_name="google/gemma-3-1b-it",
                prompt="Test prompt",
                prompt_type="zero-shot",
                output="Test output",
                filename="test_output.txt",
                output_dir=tmpdir
            )

            assert os.path.exists(output_file)
            with open(output_file, 'r') as f:
                content = f.read()
                assert '*LLM Name*' in content
                assert '*Prompt Used*' in content
                assert '*Prompt Type*' in content
                assert '*LLM Output*' in content


class TestTask2Comparator:
    """Tests for Task 2: Comparator functions"""

    @pytest.fixture
    def comparator(self):
        """Create comparator instance"""
        return YAMLComparator()

    @pytest.fixture
    def sample_yaml_files(self):
        """Create sample YAML files for testing"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yaml1_path = os.path.join(tmpdir, "test1.yaml")
            yaml2_path = os.path.join(tmpdir, "test2.yaml")

            yaml1_data = {
                'element1': {
                    'name': 'Access Control',
                    'requirements': ['RBAC', 'MFA']
                }
            }

            yaml2_data = {
                'element1': {
                    'name': 'Access Control',
                    'requirements': ['RBAC', 'SSO']
                },
                'element2': {
                    'name': 'Encryption',
                    'requirements': ['AES-256']
                }
            }

            with open(yaml1_path, 'w') as f:
                yaml.dump(yaml1_data, f)

            with open(yaml2_path, 'w') as f:
                yaml.dump(yaml2_data, f)

            yield yaml1_path, yaml2_path

    def test_load_yaml_files(self, comparator, sample_yaml_files):
        """Test YAML file loading"""
        yaml1_path, yaml2_path = sample_yaml_files
        yaml1, yaml2 = comparator.load_yaml_files(yaml1_path, yaml2_path)

        assert yaml1 is not None
        assert yaml2 is not None
        assert isinstance(yaml1, dict)
        assert isinstance(yaml2, dict)

    def test_compare_element_names(self, comparator, sample_yaml_files):
        """Test element name comparison"""
        yaml1_path, yaml2_path = sample_yaml_files
        yaml1, yaml2 = comparator.load_yaml_files(yaml1_path, yaml2_path)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "names_comparison.txt")
            result_path = comparator.compare_element_names(
                yaml1, yaml2,
                "test1.yaml", "test2.yaml",
                output_path
            )

            assert os.path.exists(result_path)
            with open(result_path, 'r') as f:
                content = f.read()
                # Should find that 'Encryption' is only in yaml2
                assert len(content) > 0

    def test_compare_elements_and_requirements(self, comparator, sample_yaml_files):
        """Test elements and requirements comparison"""
        yaml1_path, yaml2_path = sample_yaml_files
        yaml1, yaml2 = comparator.load_yaml_files(yaml1_path, yaml2_path)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "requirements_comparison.txt")
            result_path = comparator.compare_elements_and_requirements(
                yaml1, yaml2,
                "test1.yaml", "test2.yaml",
                output_path
            )

            assert os.path.exists(result_path)
            with open(result_path, 'r') as f:
                content = f.read()
                assert len(content) > 0


class TestTask3Executor:
    """Tests for Task 3: Executor functions"""

    @pytest.fixture
    def executor(self):
        """Create executor instance"""
        # Note: This requires Kubescape to be installed
        try:
            return KubescapeExecutor()
        except RuntimeError:
            pytest.skip("Kubescape not installed")

    @pytest.fixture
    def sample_comparison_files(self):
        """Create sample comparison result files"""
        with tempfile.TemporaryDirectory() as tmpdir:
            file1 = os.path.join(tmpdir, "names.txt")
            file2 = os.path.join(tmpdir, "requirements.txt")

            with open(file1, 'w') as f:
                f.write("Elements only in test1.yaml:\n  - Access Control\n")

            with open(file2, 'w') as f:
                f.write("Access Control,ABSENT-IN-test2.yaml,PRESENT-IN-test1.yaml,RBAC\n")

            yield file1, file2

    def test_load_comparison_results(self, executor, sample_comparison_files):
        """Test loading comparison results"""
        file1, file2 = sample_comparison_files
        differences = executor.load_comparison_results(file1, file2)

        assert differences is not None
        assert 'names_diff' in differences
        assert 'requirements_diff' in differences
        assert 'has_differences' in differences

    def test_map_to_kubescape_controls(self, executor, sample_comparison_files):
        """Test mapping to Kubescape controls"""
        file1, file2 = sample_comparison_files
        differences = executor.load_comparison_results(file1, file2)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "controls.txt")
            result_path = executor.map_to_kubescape_controls(differences, output_path)

            assert os.path.exists(result_path)
            with open(result_path, 'r') as f:
                content = f.read()
                assert len(content) > 0

    def test_execute_kubescape(self, executor):
        """Test Kubescape execution"""
        # This test requires actual YAML files and Kubescape installation
        # You may want to skip this in CI/CD or mock it
        pytest.skip("Requires Kubescape installation and YAML files")

    def test_generate_csv_report(self, executor):
        """Test CSV report generation"""
        import pandas as pd

        # Create sample DataFrame
        df = pd.DataFrame({
            'FilePath': ['test.yaml'],
            'Severity': ['High'],
            'Control name': ['C-0001'],
            'Failed resources': [1],
            'All Resources': [10],
            'Compliance score': [90.0]
        })

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "report.csv")
            result_path = executor.generate_csv_report(df, output_path)

            assert os.path.exists(result_path)
            # Verify CSV can be read back
            df_read = pd.read_csv(result_path)
            assert len(df_read) == 1
            assert 'FilePath' in df_read.columns


if __name__ == "__main__":
    pytest.main([__file__, "-v"])