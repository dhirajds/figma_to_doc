# figma-doc-sync

Synchronize product design changes in Figma directly with Word documentation (`.docx`).

## How it works
1. **Figma API Ingestion:** Fetches two versioned snapshots of a Figma file.
2. **ID-Based Diffing:** Compares node trees across versions using stable Figma Node IDs (`1:23`), bypassing fuzzy text matching.
3. **Word Documentation Mapping:** Parses an existing Word document (`.docx`), discovering hyperlinks pointing to Figma frames.
4. **LLM Synthesis (`gpt-4o`):** Summarizes semantic layout/text changes per screen and proposes updated wording.
5. **Report & Write-back:** Generates a structured Markdown report and optionally writes non-destructive callouts/comments back into the Word document.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Fill in your FIGMA_TOKEN and FIGMA_FILE_KEY