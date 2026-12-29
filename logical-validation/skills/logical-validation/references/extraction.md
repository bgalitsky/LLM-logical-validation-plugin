# Extraction rules

**claims** (1 to 24): `{"fragment","meaning","scope","day","target":{"key","sign"}}`
- Cover every material assertion. `fragment` is an exact contiguous piece of the answer.

**clauses** (0 to 80): `{"quote","scope","day","head":{"key","sign"},"body":[{"key","sign"}]}`
- Built only from evidence. `quote` is an exact contiguous piece of the evidence.
- Empty body = fact. Otherwise up to 6 necessary premises, all in the same scope and day.

**Shared**
- `scope` and `key`: lowercase snake_case. Scope names the entity and population or route.
- `day`: YYYYMMDD, or 0 if timeless. `sign`: "yes" or "no".
- An assertion and its negation share scope, day and key, and differ only in sign.
- Keep thresholds, units, quantifiers, modality, dates and exceptions exact.
- A counterexample may negate a universal. Never infer a negative from silence or from another population.
- No variables or Prolog code.

## Example
Evidence: "All members pay a fee. Ann is a member."
`{"quote":"All members pay a fee.","scope":"ann","day":0,"head":{"key":"pays_fee","sign":"yes"},"body":[{"key":"member","sign":"yes"}]}`
`{"quote":"Ann is a member.","scope":"ann","day":0,"head":{"key":"member","sign":"yes"},"body":[]}`
