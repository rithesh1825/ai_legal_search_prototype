# parser.py
# Basic parser that reads a plain-text judgment file and extracts case metadata.

import re
from utils import extract_date

def parse_case_text(raw_text: str):
    """Return a dict with keys: title, date, court, jurisdiction, decision, full_text
    This is a heuristic parser for demo purposes.
    """
    # Look for explicit labeled fields first
    metadata = {
        'title': None,
        'date': None,
        'court': None,
        'jurisdiction': None,
        'decision': None,
        'full_text': raw_text.strip()
    }

    # common labels
    labels = {
        'title': [r'Case Title[:\-]', r'Title[:\-]'],
        'date': [r'Date[:\-]'],
        'court': [r'Court[:\-]'],
        'jurisdiction': [r'Jurisdiction[:\-]', r'State[:\-]'],
        'decision': [r'Decision[:\-]', r'Order[:\-]']
    }

    for key, pats in labels.items():
        for p in pats:
            m = re.search(p + r"\s*(.+)", raw_text, flags=re.IGNORECASE)
            if m:
                metadata[key] = m.group(1).strip().split('\n')[0]
                break

    # fallback date extraction
    if not metadata['date']:
        metadata['date'] = extract_date(raw_text)

    # if title still None, take the first line or heuristic
    if not metadata['title']:
        first_lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
        if first_lines:
            metadata['title'] = first_lines[0][:200]

    # if court missing, try to find words like 'High Court' or 'Supreme Court'
    if not metadata['court']:
        m = re.search(r'(Supreme Court|High Court of [A-Za-z ]+|District Court of [A-Za-z ]+)', raw_text, flags=re.IGNORECASE)
        if m:
            metadata['court'] = m.group(1)

    # Try decision extraction heuristics if not present
    if not metadata['decision']:
        m = re.search(r'(ORDER|DECISION|JUDGMENT)([\s\S]{0,400})', raw_text, flags=re.IGNORECASE)
        if m:
            metadata['decision'] = m.group(0).strip()[:1000]

    return metadata
