"""Collect store-read failures from the reader logs, with anything sensitive removed.

The repository and its run pages are public, so only a short, scrubbed message is kept."""
import ast
import glob
import json
import os
import re

PATTERNS = (
    # URLs keep scheme, host and path only: no credentials, query or fragment
    (re.compile(r'\b([a-z][a-z0-9+.-]*://)(?:[^/\s\'"@]*@)?([^\s\'"?#]*)(?:[?#][^\s\'"]*)?', re.I), r'\1\2'),
    (re.compile(r'\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]+', re.I), r'\1 [redacted]'),
    (re.compile(r'([\w-]*(?:token|secret|passw(?:or)?d|api[_-]?key|authorization|cookie|session)[\w-]*["\']?\s*[:=]\s*)[^,;\n}]+', re.I), r'\1[redacted]'),
    (re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+'), '[email]'),
    (re.compile(r'\b(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{24,}\b'), '[redacted]'),
)


def sanitize(value, limit=200):
    text = ' '.join(str(value).split())
    for pattern, replacement in PATTERNS:
        text = pattern.sub(replacement, text)
    return text.replace('::', ':').replace('|', '/')[:limit]


def _records(line):
    """Readers print JSON, or a Python dict/list repr. Anything else is ignored."""
    if not line.startswith(('{', '[{')):
        return []
    for parse in (json.loads, ast.literal_eval):
        try:
            value = parse(line)
        except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError):
            continue
        return [row for row in (value if isinstance(value, list) else [value]) if isinstance(row, dict)]
    return []


def collect(projects_dir):
    found, seen = [], set()
    paths = [p for pattern in ('daily_*.log', 'fetch_v2_*.log')
             for p in glob.glob(os.path.join(projects_dir, '*', pattern))]
    for path in sorted(paths):
        project = os.path.basename(os.path.dirname(path))
        reader = os.path.basename(path)[:-4]
        try:
            with open(path, errors='replace') as f:
                lines = [line.strip() for line in f if line.strip()]
        except OSError:
            continue
        errors = [(row.get('store') or row.get('key') or reader, row['error'])
                  for line in lines for row in _records(line) if row.get('error')]
        # a reader that died without reporting: keep the last line of its traceback
        if not errors and any(line.startswith('Traceback ') for line in lines):
            errors = [(reader, lines[-1])]
        for store, error in errors:
            item = {'project': project, 'store': sanitize(store, 60), 'error': sanitize(error)}
            key = tuple(item.values())
            if key not in seen:
                seen.add(key)
                found.append(item)
    return found
