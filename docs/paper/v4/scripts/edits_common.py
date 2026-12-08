# Edits shared by the LaTeX and Word versions. Each entry: (old, new) in plain text with LaTeX-isms
# written as in paper.tex; the Word script converts them. Kept as minimal phrase-level replacements.
import re
TOK = re.compile(r'(?:\\\(.*?\\\)|\{\[\}|\{\]\}|\S)+')
def mark(old, new, hl):
    """return new with the differing middle (whole tokens) wrapped by hl()"""
    a = [m for m in TOK.finditer(old)]; b = [m for m in TOK.finditer(new)]
    i = 0
    while i < min(len(a), len(b)) and a[i].group() == b[i].group(): i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j].group() == b[-1 - j].group(): j += 1
    if i >= len(b) - j: return new
    s, e = b[i].start(), b[len(b) - j - 1].end()
    return new[:s] + hl(new[s:e]) + new[e:]
