# utils.py
# Small helper utilities used across modules.

import re
from datetime import datetime

LANG_MAP = {
    'en': 'English',
    'hi': 'Hindi',
    'mr': 'Marathi'
}

DATE_PATTERNS = [
    r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
    r"(\d{1,2}\s+[A-Za-z]+\s+\d{4})",
    r"([A-Za-z]+\s+\d{1,2},\s+\d{4})",
]

def extract_date(text: str):
    """Try to extract a date string from a judgment text using common patterns."""
    for pat in DATE_PATTERNS:
        m = re.search(pat, text)
        if m:
            s = m.group(1)
            # try parsing
            for fmt in ('%d/%m/%Y', '%d-%m-%Y', '%d/%m/%y', '%d-%m-%y', '%d %B %Y', '%B %d, %Y'):
                try:
                    return datetime.strptime(s, fmt).date().isoformat()
                except Exception:
                    continue
            return s
    return None
