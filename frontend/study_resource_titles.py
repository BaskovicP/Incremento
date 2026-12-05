"""Display-only cleanup for imported bibliographic filenames; stored titles stay intact."""
from html import unescape
import re

_HTML_TAG_RE = re.compile(r'<[^>]*>')


def display_title(raw, *, collapse=True):
    """Turn an Anki HTML title into plain text, optionally preserving spacing."""
    text = _HTML_TAG_RE.sub(' ', str(raw or ''))
    text = unescape(text)
    return ' '.join(text.split()) if collapse else text


def display_resource_title(raw):
    text = display_title(raw)
    clean = re.sub(r'\s+libgen\.[a-z.]+\s*$', '', text, flags=re.I)
    if clean != text:
        clean = re.sub(r'(?:\s*(?:\{[^{}]{0,240}\}|\([^()]{0,240}\))){2,8}\s*$', '', clean).strip()
        if clean.startswith('[') and ']' in clean:
            candidate = clean.split(']', 1)[1].strip(' -·')
            if len(candidate) >= 3:
                clean = candidate
    return clean or text
