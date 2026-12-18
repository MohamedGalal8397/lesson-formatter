"""Offline, rule-based formatter: messy pasted lesson text (Arabic + English) -> clean Markdown.

It does not rewrite sentences; it rebuilds the structure that got lost when the text was copied:
headings, tables (tab-separated rows), code lines, "Term: explanation" lists, inline code.
"""
import re

LESSON_RE = re.compile(r'^\s*(الدرس|درس|lesson|chapter|الفصل|الوحدة|module)\b', re.I)
PART_RE = re.compile(r'^\s*(الجزء|جزء|part|section|القسم)\b', re.I)
NUM_LIST_RE = re.compile(r'^\s*(\d+|[٠-٩]+)\s*[.)\-–]\s+(.*)$')
BULLET_RE = re.compile(r'^\s*[-*•●▪◦]\s+(.*)$')
CODE_START_RE = re.compile(
    r'^\s*([{}\[\]]|db\.|//|/\*|#include|import\s|package\s|public\s|private\s|class\s|def\s|'
    r'SELECT\s|INSERT\s|UPDATE\s|DELETE\s|CREATE\s|mongosh|\$\s|>\s|npm\s|mvn\s|docker\s|git\s|'
    r'curl\s|java\s|python\s|const\s|let\s|var\s|function\s|return\s|@\w+)', re.I)
ARABIC_RE = re.compile(r'[؀-ۿ]')
# English-looking technical tokens that read better as inline code.
INLINE_CODE_RE = re.compile(
    r'(?<![`\w$])('
    r'\$[A-Za-z_]\w*'                       # $lookup, $match
    r'|[A-Za-z]+_[A-Za-z_]+|_[A-Za-z]\w*'   # snake_case, _id
    r'|[A-Za-z_][\w.]*\([^()\s]*\)'          # ObjectId(), db.find()
    r'|[a-z]+[A-Z]\w*'                       # camelCase
    r'|[A-Z][a-z]+[A-Z]\w*'                  # PascalCase with inner capital (ObjectId)
    r'|[A-Z][a-z]+\d+'                       # Decimal128
    r')(?![`\w])')


def arabic(s):
    return bool(ARABIC_RE.search(s))


def looks_like_code(line):
    s = line.strip()
    if not s or arabic(s):
        return False
    if CODE_START_RE.match(s):
        return True
    if s.endswith((';', '{', '}', '});', ');')):
        return True
    # JSON-ish line: braces/quotes/colons dominate
    return s.count('"') >= 2 and (':' in s) and ('{' in s or s.endswith(','))


# Product names look like PascalCase tokens but read better as plain words.
PLAIN_NAMES = {'MongoDB', 'JavaScript', 'TypeScript', 'PostgreSQL', 'MySQL', 'GitHub', 'GitLab', 'IntelliJ',
               'DynamoDB', 'CouchDB', 'RabbitMQ', 'GraphQL', 'NoSQL', 'OAuth', 'WebSocket', 'YouTube', 'LinkedIn',
               'PowerShell', 'DevOps', 'OpenAPI', 'MariaDB', 'iPhone', 'macOS', 'iOS', 'JUnit', 'IntelliJIDEA'}


def inline(text):
    """Add inline code to technical tokens, leave existing markdown alone."""
    parts = re.split(r'(`[^`]*`)', text)
    for i, p in enumerate(parts):
        if not p.startswith('`'):
            parts[i] = INLINE_CODE_RE.sub(
                lambda m: m.group(1) if m.group(1) in PLAIN_NAMES else f'`{m.group(1)}`', p)
    return ''.join(parts)


def term_line(line):
    """'Schema flexible: ممكن ...' -> ('Schema flexible', 'ممكن ...') when the left side is a short term."""
    m = re.match(r'^\s*([^:：]{1,40}?)\s*[:：]\s+(.+)$', line)
    if not m:
        return None
    term, rest = m.group(1).strip(), m.group(2).strip()
    if len(term.split()) > 5 or term.endswith(('،', ',')):
        return None
    return term, rest


def is_intro(line):
    """A short line ending in ':' that introduces what follows (المقارنة: / أهم 3 حاجات ...:)."""
    s = line.strip()
    return s.endswith((':', '：')) and len(s) <= 70 and not s.startswith(('-', '*'))


def table(rows):
    cells = [[c.strip() for c in re.split(r'\t+| {3,}', r.strip())] for r in rows]
    width = max(len(c) for c in cells)
    cells = [c + [''] * (width - len(c)) for c in cells]
    out = ['| ' + ' | '.join(inline(x) for x in cells[0]) + ' |',
           '|' + '---|' * width]
    out += ['| ' + ' | '.join(inline(x) for x in c) + ' |' for c in cells[1:]]
    return out


def is_table_row(line):
    return '\t' in line.strip() or bool(re.search(r'\S {3,}\S', line.strip()))


def quick_format(text):
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    out = []
    i, n = 0, len(lines)
    in_list = False          # after an intro line, "Term: ..." lines become bullets
    has_h1 = False

    def blank():
        if out and out[-1] != '':
            out.append('')

    while i < n:
        raw = lines[i]
        s = raw.strip()

        # already-fenced code: copy as is
        if s.startswith('```'):
            blank()
            out.append(s)
            i += 1
            while i < n and not lines[i].strip().startswith('```'):
                out.append(lines[i].rstrip())
                i += 1
            out.append('```')
            i += 1
            blank()
            continue

        if not s:
            i += 1
            continue

        # tables: 2+ consecutive tab/wide-space separated rows
        if is_table_row(raw) and i + 1 < n and is_table_row(lines[i + 1]):
            rows = []
            while i < n and lines[i].strip() and is_table_row(lines[i]):
                rows.append(lines[i])
                i += 1
            blank()
            out += table(rows)
            blank()
            in_list = False
            continue

        # code: consecutive code-looking lines
        if looks_like_code(raw):
            block = []
            while i < n and lines[i].strip() and (looks_like_code(lines[i]) or
                                                   (block and not arabic(lines[i]) and lines[i].startswith((' ', '\t')))):
                block.append(lines[i].rstrip())
                i += 1
            lang = 'json' if block[0].strip().startswith(('{', '[')) else ''
            if block[0].strip().lower().startswith(('select', 'insert', 'update', 'delete', 'create')):
                lang = 'sql'
            if block[0].strip().startswith('db.'):
                lang = 'js'
            blank()
            out += ['```' + lang] + block + ['```']
            blank()
            continue

        # headings
        if LESSON_RE.match(s) and len(s) <= 120:
            blank()
            out.append(('# ' if not has_h1 else '## ') + s.rstrip(':：'))
            has_h1 = True
            blank()
            in_list = False
            i += 1
            continue
        if PART_RE.match(s) and len(s) <= 120:
            blank()
            out.append('## ' + s.rstrip(':：'))
            blank()
            in_list = False
            i += 1
            continue
        if s.startswith('#'):
            blank()
            out.append(s)
            blank()
            i += 1
            continue

        nxt = next((l for l in lines[i + 1:] if l.strip()), '')
        if is_intro(s) and not looks_like_code(nxt):
            blank()
            out.append('### ' + s.rstrip(':：').strip())
            blank()
            in_list = True
            i += 1
            continue

        m = NUM_LIST_RE.match(s)
        if m:
            out.append(f'{len([x for x in out[-20:] if NUM_LIST_RE.match(x)]) + 1}. ' + inline(m.group(2)))
            i += 1
            continue
        m = BULLET_RE.match(s)
        if m:
            out.append('- ' + inline(m.group(1)))
            i += 1
            continue

        t = term_line(s)
        if t and (in_list or (i + 1 < n and term_line(lines[i + 1].strip()))):
            out.append(f'- **{inline(t[0])}:** {inline(t[1])}')
            in_list = True
            i += 1
            continue

        # plain paragraph
        if in_list:
            blank()
            in_list = False
        out.append(inline(s))
        blank()
        i += 1

    while out and out[-1] == '':
        out.pop()
    # collapse double blanks, make sure list blocks have a blank line before them
    clean = []
    for line in out:
        if line == '' and clean and clean[-1] == '':
            continue
        if line.startswith(('- ', '1. ')) and clean and clean[-1] and not clean[-1].startswith(('- ', '#')) \
                and not NUM_LIST_RE.match(clean[-1]):
            clean.append('')
        clean.append(line)
    return '\n'.join(clean) + '\n'


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    print(quick_format(open(sys.argv[1], encoding='utf-8').read()))
