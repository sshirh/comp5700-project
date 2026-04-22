"""
Task 2: Comparator Module
Compares YAML files to identify differences in key data elements
"""

import yaml
import os
import re
from typing import Dict, List, Tuple, Set


class YAMLComparator:
    """Handles comparison of YAML files containing key data elements"""

    def load_yaml_files(self, yaml1_path: str, yaml2_path: str) -> Tuple[Dict, Dict]:
        if not os.path.exists(yaml1_path):
            raise FileNotFoundError(f"YAML file not found: {yaml1_path}")
        if not os.path.exists(yaml2_path):
            raise FileNotFoundError(f"YAML file not found: {yaml2_path}")

        with open(yaml1_path, 'r', encoding='utf-8') as f:
            yaml1_data = yaml.safe_load(f)

        with open(yaml2_path, 'r', encoding='utf-8') as f:
            yaml2_data = yaml.safe_load(f)

        return yaml1_data or {}, yaml2_data or {}

    def compare_element_names(
        self,
        yaml1: Dict,
        yaml2: Dict,
        yaml1_name: str,
        yaml2_name: str,
        output_path: str
    ) -> str:

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        names1 = self._extract_element_names(yaml1)
        names2 = self._extract_element_names(yaml2)

        only_in_yaml1 = names1 - names2
        only_in_yaml2 = names2 - names1

        with open(output_path, 'w', encoding='utf-8') as f:
            if not only_in_yaml1 and not only_in_yaml2:
                f.write("NO DIFFERENCES IN REGARDS TO ELEMENT NAMES\n")
            else:
                f.write("ELEMENT NAME DIFFERENCES:\n\n")

                if only_in_yaml1:
                    f.write(f"Elements only in {yaml1_name}:\n")
                    for name in sorted(only_in_yaml1):
                        f.write(f"  - {name}\n")
                    f.write("\n")

                if only_in_yaml2:
                    f.write(f"Elements only in {yaml2_name}:\n")
                    for name in sorted(only_in_yaml2):
                        f.write(f"  - {name}\n")

        return output_path

    def compare_elements_and_requirements(
        self,
        yaml1: Dict,
        yaml2: Dict,
        yaml1_name: str,
        yaml2_name: str,
        output_path: str
    ) -> str:

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        differences = []

        names1 = self._extract_element_names(yaml1)
        names2 = self._extract_element_names(yaml2)
        all_names = names1.union(names2)

        for name in sorted(all_names):
            in_yaml1 = name in names1
            in_yaml2 = name in names2

            if in_yaml1 and not in_yaml2:
                differences.append(f"{name},ABSENT-IN-{yaml2_name},PRESENT-IN-{yaml1_name},NA")

            elif not in_yaml1 and in_yaml2:
                differences.append(f"{name},ABSENT-IN-{yaml1_name},PRESENT-IN-{yaml2_name},NA")

            else:
                reqs1 = self._get_requirements_for_element(yaml1, name)
                reqs2 = self._get_requirements_for_element(yaml2, name)

                only1 = reqs1 - reqs2
                only2 = reqs2 - reqs1

                for req in sorted(only1):
                    req = self._clean_text(req)
                    differences.append(f"{name},ABSENT-IN-{yaml2_name},PRESENT-IN-{yaml1_name},{req}")

                for req in sorted(only2):
                    req = self._clean_text(req)
                    differences.append(f"{name},ABSENT-IN-{yaml1_name},PRESENT-IN-{yaml2_name},{req}")

        with open(output_path, 'w', encoding='utf-8') as f:
            if not differences:
                f.write("NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS\n")
            else:
                for diff in differences:
                    f.write(diff + "\n")

        return output_path

    def _extract_element_names(self, yaml_data: Dict) -> Set[str]:
        names = set()

        if 'kdes' in yaml_data:
            yaml_data = yaml_data['kdes']

        for value in yaml_data.values():
            if isinstance(value, dict) and 'name' in value:
                names.add(value['name'])

        return names

    def _get_requirements_for_element(self, yaml_data: Dict, element_name: str) -> Set[str]:
        reqs = set()

        if 'kdes' in yaml_data:
            yaml_data = yaml_data['kdes']

        for value in yaml_data.values():
            if isinstance(value, dict) and value.get('name') == element_name:
                reqs.update(value.get('requirements', []))

        return reqs

    def _clean_text(self, text: str) -> str:
        # Remove problematic unicode characters
        text = re.sub(r"[^\x00-\x7F]+", "", text)
        text = text.replace(",", "")  # avoid CSV breakage
        return text.strip()