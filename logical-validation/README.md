# Logical validation

Audits an answer against evidence. Claude extracts claims and evidence rules, a script proves them, and Claude reports supported, refuted, unknown or conflicting claims.

Adapted from https://github.com/bgalitsky/LLM-logical-validation-plugin

## Use

Type `/` and pick logical-validation, or ask: "Validate this answer against the evidence."

## Data and limits

No OpenAI key or local server. If web search is used for evidence, search queries leave the chat. Claude does the extraction itself, so checking its own answer is not independent verification. SWI-Prolog is used when installed; otherwise a Python evaluator covers the same rule fragment.
