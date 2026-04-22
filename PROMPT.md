# Prompts for Key Data Element (KDE) Extraction

This document contains all prompts used for extracting Key Data Elements (KDEs) from security requirements documents using the **Gemma-3-1B LLM**.

---

## Zero-Shot Prompt

### Zero-Shot Prompt v1

```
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
{PDF_CONTENT}
```

---

## Few-Shot Prompt

### Few-Shot Prompt v1

```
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
{PDF_CONTENT}
```

---

## Chain-of-Thought Prompt

### Chain-of-Thought Prompt v1

```
Identify the major security domains in the document and output them as Key Data Elements (KDEs).

Return only the final answer in this exact format:
1. **Key Data Element:** <name>
   **Requirements:**
   * <requirement 1>
   * <requirement 2>
   * <requirement 3>

Document:
{PDF_CONTENT}
```

---

## Usage Notes

* Replace `{PDF_CONTENT}` with cleaned text extracted from the PDF files.
* Text is preprocessed to remove:

  * Table of contents
  * Page numbers
  * Legal disclaimers
  * URLs and formatting noise
* Input is truncated to improve LLM focus and performance.

---

## Prompt Strategy

Three prompting strategies were implemented:

### Zero-Shot

* Direct instruction without examples
* Simple and fast
* Less reliable for strict formatting

### Few-Shot

* Provides structured examples
* Produces the most consistent and usable outputs
* Selected for the main pipeline

### Chain-of-Thought

* Encourages reasoning about document structure
* Useful for identifying domains
* Output is simplified to ensure parser compatibility

---

## Model Configuration

The system uses the following model:

```
google/gemma-3-1b-it
```

Example configuration:

```python
pipeline(
    "text-generation",
    model="google/gemma-3-1b-it"
)
```

---

## Expected Output Format

The LLM output is parsed into the following YAML structure:

```yaml
element1:
  name: "access control"
  requirements:
    - "role-based access control"
    - "least privilege"
    - "multi-factor authentication"

element2:
  name: "encryption"
  requirements:
    - "encryption at rest"
    - "encryption in transit"
    - "key management"
```

---

## Notes on Robustness

* If the LLM does not follow the required format, a fallback extraction method is used.
* The fallback ensures:

  * Non-empty output
  * Consistent structure
  * Reliable downstream comparison

This design ensures the pipeline remains stable even when LLM outputs are inconsistent.
