# Prompts for Key Data Element Extraction

This document contains all prompts used for extracting key data elements (KDEs) from security requirements documents.

## Zero-Shot Prompts

### Zero-Shot Prompt v1
```
Extract key data elements (KDEs) from this security requirements document.

For each key data element, provide:
1. The name of the element
2. A list of specific requirements associated with that element

Format your response as a structured list.

Document text:
{PDF_CONTENT}

Please extract all key data elements and their requirements.
```

---

## Few-Shot Prompts

### Few-Shot Prompt v1
```
Extract key data elements (KDEs) from security requirements documents.

Here are examples of how to extract KDEs:

Example 1:
Element: Access Control
Requirements:
- Implement multi-factor authentication for all users
- Use role-based access control (RBAC)
- Enforce least privilege principle

Example 2:
Element: Data Encryption
Requirements:
- Encrypt data at rest using AES-256
- Use TLS 1.3 for data in transit
- Implement proper key management

Example 3:
Element: Logging and Monitoring
Requirements:
- Enable audit logging for all security events
- Retain logs for at least 90 days
- Implement real-time alerting for suspicious activities

Now extract KDEs from this document:

{PDF_CONTENT}

Provide the element names and their associated requirements.
```

---

## Chain-of-Thought Prompts

### Chain-of-Thought Prompt v1
```
Let's extract key data elements (KDEs) from this security requirements document step by step.

Step 1: Read through the document and identify the main security domains mentioned.
Step 2: For each security domain, identify what specific security requirements are described.
Step 3: Group related requirements under their corresponding data element name.
Step 4: Format each data element with its name and list of requirements.

Document to analyze:
{PDF_CONTENT}

Now, let's work through this systematically:

First, what are the main security domains or categories in this document?
Then, for each domain, what are the specific requirements?
Finally, structure this as key data elements with their requirements.
```

---

## Usage Notes

- Replace `{PDF_CONTENT}` with the actual text extracted from the PDF files
- The prompts are designed to work with the Gemma-3-1B model
- For long documents, consider truncating to the first 3000 characters or using summarization
- Adjust `max_new_tokens` parameter based on expected output length
- Post-process LLM output to structure into YAML format

## Prompt Engineering Considerations

1. **Zero-Shot**: Direct instruction without examples
   - Best for: Simple, well-defined extraction tasks
   - Advantage: No need to create examples
   - Disadvantage: May miss nuances

2. **Few-Shot**: Provides concrete examples
   - Best for: When you want specific output format
   - Advantage: Shows exact desired structure
   - Disadvantage: Examples may bias results

3. **Chain-of-Thought**: Step-by-step reasoning
   - Best for: Complex analysis requiring reasoning
   - Advantage: More thorough analysis
   - Disadvantage: Longer response time

## Model Parameters

```python
pipe = pipeline(
    "text-generation",
    model="google/gemma-3-1b-it",
    device="cpu",
    torch_dtype=torch.bfloat16
)

output = pipe(messages, max_new_tokens=800)
```

## Expected Output Format

The LLM should produce output that can be parsed into this structure:

```yaml
element1:
  name: "Access Control"
  requirements:
    - "Implement role-based access control"
    - "Use multi-factor authentication"
    - "Apply least privilege principle"

element2:
  name: "Data Encryption"
  requirements:
    - "Use AES-256 for data at rest"
    - "Implement TLS 1.3 for data in transit"
```