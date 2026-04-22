"""
Task 1: Extractor Module
Extracts key data elements from security requirements PDFs using LLM
"""

import os
import re
from typing import Dict, List

import pdfplumber
import torch
import yaml
from transformers import pipeline


class RequirementsExtractor:
    """Handles extraction of key data elements from security requirements documents"""

    FALLBACK_KDE_KEYWORDS = {
        "access control": [
            "access control", "rbac", "role-based", "least privilege",
            "iam", "service account", "authentication", "authorization",
            "multi-factor", "mfa"
        ],
        "encryption": [
            "encryption", "encrypt", "kms", "tls", "ssl", "certificate",
            "key management", "secret", "secrets"
        ],
        "logging and monitoring": [
            "logging", "audit", "audit log", "cloudwatch", "monitoring",
            "alerting", "events", "log retention"
        ],
        "network security": [
            "network", "network policy", "security group", "ingress",
            "egress", "segmentation", "vpc", "hostnetwork", "dns"
        ],
        "pod and container security": [
            "container", "pod", "image", "image registry", "privileged",
            "capabilities", "non-root", "hostpid", "hostipc"
        ],
        "vulnerability management": [
            "vulnerability", "scanning", "threat", "incident response",
            "compliance", "hardening", "security testing"
        ],
    }

    def __init__(self, model_name: str = "google/gemma-3-1b-it"):
        """Initialize the LLM pipeline"""
        self.model_name = model_name
        self.pipe = pipeline(
            "text-generation",
            model=model_name,
            device="cpu",
            dtype=torch.bfloat16
        )

    def validate_and_load_pdfs(self, pdf1_path: str, pdf2_path: str) -> Dict[str, str]:
        """
        Validate and load text from two PDF files
        """
        result = {}

        pdf1_path = os.path.normpath(pdf1_path)
        pdf2_path = os.path.normpath(pdf2_path)

        if not os.path.exists(pdf1_path):
            raise FileNotFoundError(f"PDF file not found: {pdf1_path}")
        if not os.path.exists(pdf2_path):
            raise FileNotFoundError(f"PDF file not found: {pdf2_path}")

        try:
            with pdfplumber.open(pdf1_path) as pdf:
                text1 = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text1 += page_text + "\n"

                if not text1.strip():
                    raise ValueError(f"No text extracted from {pdf1_path}")

                result["pdf1_text"] = text1
                result["pdf1_name"] = os.path.basename(pdf1_path)
        except Exception as e:
            raise ValueError(f"Error reading {pdf1_path}: {str(e)}")

        try:
            with pdfplumber.open(pdf2_path) as pdf:
                text2 = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text2 += page_text + "\n"

                if not text2.strip():
                    raise ValueError(f"No text extracted from {pdf2_path}")

                result["pdf2_text"] = text2
                result["pdf2_name"] = os.path.basename(pdf2_path)
        except Exception as e:
            raise ValueError(f"Error reading {pdf2_path}: {str(e)}")

        return result

    def _clean_pdf_text(self, pdf_text: str) -> str:
        """
        Remove front matter and noisy lines so the LLM sees actual security content.
        """
        lines = pdf_text.splitlines()
        cleaned_lines = []

        skip_patterns = [
            r"^\s*page\s+\d+\s*$",
            r"^\s*table of contents\s*$",
            r"^\s*terms of use\s*$",
            r"^\s*overview\s*$",
            r"^\s*intended audience\s*$",
            r"^\s*recommendation definitions\s*$",
            r"^\s*typographical conventions\s*$",
            r"^\s*consensus guidance\s*$",
            r"^\s*profile\s*$",
            r"^\s*description\s*$",
            r"^\s*title\s*$",
            r"^\s*automated\s*$",
            r"^\s*manual\s*$",
            r"^\s*default value\s*$",
            r"^\s*references\s*$",
        ]

        for raw_line in lines:
            line = re.sub(r"\s+", " ", raw_line).strip()

            if not line:
                continue
            if len(line) < 8:
                continue
            if line.startswith("http://") or line.startswith("https://"):
                continue
            if re.fullmatch(r"[\d\.\-]+", line):
                continue
            if re.search(r"v\d+\.\d+(\.\d+)?", line.lower()):
                continue

            lower_line = line.lower()
            if any(re.match(pattern, lower_line) for pattern in skip_patterns):
                continue

            # Drop obvious dot leaders from TOC-style lines.
            if "....." in line or "................................................................" in line:
                continue

            cleaned_lines.append(line)

        # Prefer more informative lines.
        informative = []
        keywords = (
            "must", "should", "ensure", "configure", "enable", "disable", "restrict",
            "encrypt", "audit", "logging", "network", "policy", "access", "role",
            "container", "pod", "privileged", "root", "secret", "certificate",
            "token", "authentication", "authorization", "security"
        )

        for line in cleaned_lines:
            if any(k in line.lower() for k in keywords):
                informative.append(line)

        # Use informative lines if available; otherwise use cleaned lines.
        selected = informative if informative else cleaned_lines

        # Keep the input bounded and focused.
        selected = selected[:120]
        return "\n".join(selected)

    def construct_zero_shot_prompt(self, pdf_text: str) -> str:
        cleaned_text = self._clean_pdf_text(pdf_text)

        return f"""
Extract 5 to 7 Key Data Elements (KDEs) from this security requirements document.

Rules:
- KDEs must be high-level security domains.
- Each KDE must have 3 to 5 short requirements.
- Ignore introductory product descriptions, legal text, URLs, page numbers, and table of contents.
- Do not repeat the same KDE.
- Do not output paragraphs.
- Follow the format exactly.

Format:
1. **Key Data Element:** Access Control
   **Requirements:**
   * role-based access control
   * least privilege
   * multi-factor authentication

2. **Key Data Element:** Encryption
   **Requirements:**
   * encryption at rest
   * encryption in transit
   * key management

Document:
{cleaned_text[:3500]}
"""

    def construct_few_shot_prompt(self, pdf_text: str) -> str:
        cleaned_text = self._clean_pdf_text(pdf_text)

        return f"""
You are extracting structured security Key Data Elements (KDEs) from a benchmark document.

Return only KDEs and requirements in the exact format shown below.

Good example:
1. **Key Data Element:** Access Control
   **Requirements:**
   * role-based access control
   * least privilege
   * multi-factor authentication

2. **Key Data Element:** Encryption
   **Requirements:**
   * encryption at rest
   * encryption in transit
   * key management

3. **Key Data Element:** Logging and Monitoring
   **Requirements:**
   * audit logging
   * log retention
   * security monitoring

Rules:
- Extract 5 to 7 KDEs.
- Each KDE should be a major security domain.
- Each KDE should include 3 to 5 concise requirements.
- No paragraphs.
- No explanations.
- No introductory text.
- No generic KDE named only "Security".
- Ignore legal notices, table of contents, and product overview text.

Document:
{cleaned_text[:3500]}
"""

    def construct_chain_of_thought_prompt(self, pdf_text: str) -> str:
        cleaned_text = self._clean_pdf_text(pdf_text)

        return f"""
Identify the major security domains in the document and output them as Key Data Elements (KDEs).

Return only the final answer in this exact format:
1. **Key Data Element:** <name>
   **Requirements:**
   * <requirement 1>
   * <requirement 2>
   * <requirement 3>

Document:
{cleaned_text[:3500]}
"""

    def extract_kdes_with_llm(
        self,
        prompt: str,
        pdf_text: str,
        prompt_type: str
    ) -> Dict[str, Dict[str, List[str]]]:
        """
        Use LLM to extract key data elements from PDF text.
        Falls back to heuristic extraction if the model ignores the format.
        """
        try:
            output = self.pipe(
                prompt,
                max_new_tokens=220,
                do_sample=False,
                pad_token_id=self.pipe.tokenizer.eos_token_id,
                return_full_text=False
            )

            print("\n=== RAW PIPELINE OUTPUT ===")
            print(output)
            print("===========================\n")

            if isinstance(output, list) and len(output) > 0:
                llm_response = output[0].get("generated_text", "")
            else:
                llm_response = str(output)

            print("\n=== LLM RESPONSE TEXT ===")
            print(llm_response[:1000])
            print("========================\n")

            kdes = self._parse_llm_response(llm_response)

            if not kdes:
                print("⚠ LLM output was not in KDE format. Using heuristic fallback extraction.")
                kdes = self._fallback_extract_from_text(pdf_text)

            kdes = self._postprocess_kdes(kdes)

            return {
                "kdes": kdes,
                "raw_output": llm_response,
                "prompt_type": prompt_type
            }

        except Exception as e:
            print(f"Error during LLM extraction: {type(e).__name__}: {e}")
            print("⚠ Falling back to heuristic extraction.")
            fallback_kdes = self._fallback_extract_from_text(pdf_text)
            fallback_kdes = self._postprocess_kdes(fallback_kdes)

            return {
                "kdes": fallback_kdes,
                "raw_output": f"FALLBACK USED DUE TO ERROR: {e}",
                "prompt_type": f"{prompt_type}-fallback"
            }

    def _parse_llm_response(self, response: str) -> Dict[str, Dict[str, List[str]]]:
        """
        Parse the intended KDE format.
        """
        kdes = {}

        pattern = (
            r"(?:^|\n)\s*\d+\.\s+\*\*Key Data Element:\*\*\s*(.*?)\n"
            r"\s*\*\*Requirements:\*\*(.*?)(?=(?:\n\s*\d+\.\s+\*\*Key Data Element:\*\*)|\Z)"
        )

        matches = re.findall(pattern, response, re.DOTALL | re.IGNORECASE)

        for i, (name, req_block) in enumerate(matches, 1):
            reqs = re.findall(r"^\s*\*\s+(.*)$", req_block, re.MULTILINE)
            cleaned_reqs = self._clean_requirement_list(reqs)

            if name.strip() and cleaned_reqs:
                kdes[f"element{i}"] = {
                    "name": self._normalize_name(name),
                    "requirements": cleaned_reqs[:5]
                }

        return kdes

    def _fallback_extract_from_text(self, pdf_text: str) -> Dict[str, Dict[str, List[str]]]:
        """
        Heuristic fallback extraction when the LLM output is unusable.
        """
        cleaned_text = self._clean_pdf_text(pdf_text)
        lines = [line.strip() for line in cleaned_text.splitlines() if line.strip()]

        kdes = {}
        element_counter = 1

        for kde_name, keyword_list in self.FALLBACK_KDE_KEYWORDS.items():
            matched_requirements = []

            for line in lines:
                lower_line = line.lower()
                if any(keyword in lower_line for keyword in keyword_list):
                    req = self._normalize_requirement(line)

                    if (
                        req
                        and req not in matched_requirements
                        and len(req.split()) >= 2
                    ):
                        matched_requirements.append(req)

                if len(matched_requirements) >= 5:
                    break

            if len(matched_requirements) >= 2:
                kdes[f"element{element_counter}"] = {
                    "name": kde_name,
                    "requirements": matched_requirements[:5]
                }
                element_counter += 1

        # Last-resort fallback so YAML is never empty.
        if not kdes:
            generic_lines = []
            for line in lines:
                if any(term in line.lower() for term in (
                    "security", "access", "audit", "network", "container",
                    "pod", "secret", "encrypt", "policy", "logging"
                )):
                    generic_lines.append(self._normalize_requirement(line))
                if len(generic_lines) >= 5:
                    break

            if not generic_lines:
                generic_lines = ["security configuration requirements identified from document text"]

            kdes["element1"] = {
                "name": "security configuration",
                "requirements": generic_lines[:5]
            }

        return kdes

    def _postprocess_kdes(self, kdes: Dict[str, Dict[str, List[str]]]) -> Dict[str, Dict[str, List[str]]]:
        """
        Final cleanup to keep structure stable for downstream comparison.
        """
        cleaned = {}
        used_names = set()
        element_counter = 1

        for _, value in kdes.items():
            name = self._normalize_name(value.get("name", ""))
            requirements = self._clean_requirement_list(value.get("requirements", []))

            if not name or name in used_names:
                continue
            if not requirements:
                continue
            if name == "security":
                continue

            cleaned[f"element{element_counter}"] = {
                "name": name,
                "requirements": requirements[:5]
            }
            used_names.add(name)
            element_counter += 1

        return cleaned

    def _normalize_name(self, name: str) -> str:
        name = re.sub(r"\s+", " ", name).strip().lower()
        name = re.sub(r"^[\-\*\d\.\)\s]+", "", name)
        return name

    def _normalize_requirement(self, req: str) -> str:
        req = re.sub(r"\s+", " ", req).strip().lower()
        req = re.sub(r"^[\-\*\d\.\)\s]+", "", req)
        return req

    def _clean_requirement_list(self, requirements: List[str]) -> List[str]:
        cleaned = []
        seen = set()

        for req in requirements:
            normalized = self._normalize_requirement(req)

            if not normalized:
                continue
            if len(normalized) < 4:
                continue
            if normalized in seen:
                continue

            # Filter obvious garbage / headings.
            if normalized in {
                "requirements:", "document:", "overview", "summary",
                "terms of use", "table of contents"
            }:
                continue

            seen.add(normalized)
            cleaned.append(normalized)

        return cleaned

    def save_kdes_to_yaml(
        self,
        kdes: Dict,
        filename: str,
        output_dir: str = "data/outputs"
    ) -> str:
        """
        Save extracted KDEs to YAML file
        """
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, filename)

        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(kdes, f, default_flow_style=False, sort_keys=False)

        return output_path

    def save_llm_outputs(
        self,
        llm_name: str,
        prompt: str,
        prompt_type: str,
        output: str,
        filename: str,
        output_dir: str = "data/outputs"
    ) -> str:
        """
        Save LLM outputs to formatted TEXT file
        """
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, filename)

        content = f"""*LLM Name*
{llm_name}

*Prompt Used*
{prompt}

*Prompt Type*
{prompt_type}

*LLM Output*
{output}
"""

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return output_path


def main():
    """Example usage"""
    extractor = RequirementsExtractor()

    pdf_data = extractor.validate_and_load_pdfs(
        "data/inputs/cis-r1.pdf",
        "data/inputs/cis-r2.pdf"
    )

    prompt = extractor.construct_few_shot_prompt(pdf_data["pdf1_text"])
    result = extractor.extract_kdes_with_llm(
        prompt,
        pdf_data["pdf1_text"],
        "few-shot"
    )

    print("Prompt constructed successfully.")
    print("\nExtracted KDEs:")
    print(result["kdes"])


if __name__ == "__main__":
    main()