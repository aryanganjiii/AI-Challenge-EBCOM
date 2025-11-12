from __future__ import annotations
import re
from readability import Document
from bs4 import BeautifulSoup

def html_to_text(html: str) -> str:
    try:
        doc = Document(html)
        cleaned_html = doc.summary() or html
    except Exception:
        cleaned_html = html
    soup = BeautifulSoup(cleaned_html, "lxml")
    text = soup.get_text("\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
