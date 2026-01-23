## 2024-05-23 - Regex Compilation in StructuralCleaner
**Learning:** `StructuralCleaner` derives regex patterns dynamically from page content. Previously, it re-compiled these regexes (via `re.sub` with string pattern) for every single page iteration. This caused significant overhead when processing large documents with many recurring structural patterns.
**Action:** Always pre-compile dynamic regexes into a list of `re.Pattern` objects before iterating over the content that needs cleaning, especially in `cleaner.py`.
