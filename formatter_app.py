"""Lesson Formatter: paste messy lesson text (Arabic + English), get clean organised Markdown.

    python formatter_app.py              start on http://127.0.0.1:8770 and open the browser
    python formatter_app.py --no-browser

Two modes:
  quick  offline rules (quick_format.py): headings, tables, code, lists. Free, instant, never rewords.
  ai     Claude rewrites it clearly. Uses the `claude` CLI if it is on PATH (your Claude subscription),
         otherwise the Anthropic API (pip install anthropic + ANTHROPIC_API_KEY).
"""
import json, os, shutil, subprocess, sys, tempfile, threading, urllib.request, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

from quick_format import quick_format

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, 'formatter.html')
PORT = int(os.environ.get('FORMATTER_PORT', 8770))
HOSTS = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}
MODEL = os.environ.get('FORMATTER_MODEL', 'claude-opus-5-5')
MAX_INPUT = 200_000  # characters

SYSTEM = """You turn messy study notes into a clean, well-organised Markdown lesson.

The notes are written in Egyptian Arabic mixed with English technical terms, and were usually
copy-pasted, so headings, tables, lists and code lost their formatting and run together.

Do this:
- Rebuild the structure: one `#` title, `##` for parts, `###` for sub-topics, bullet or numbered lists
  where the text lists things, Markdown tables where the text compares things (tab-separated rows are
  tables), fenced code blocks with a language tag for code, JSON, commands and queries.
- Put technical identifiers in inline code (`_id`, `ObjectId`, `$lookup`, method and class names).
- Fix typos and broken sentences, and reword only where a sentence is confusing, so it reads clearly.
  Keep the author's Egyptian Arabic voice; keep English technical terms in English.
- Keep every idea, example and number from the notes. Do not add new facts, sections or examples.
  If something is clearly wrong or unclear, keep it and add a short "> ملحوظة:" line after it.
- Bold the one key phrase in a definition when it helps scanning; do not bold whole sentences.

Reply with the Markdown only: no preface, no closing remarks, no wrapping code fence."""


def claude_cli():
    return shutil.which('claude')


def api_ready():
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return bool(os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN')
                or os.path.isdir(os.path.expanduser('~/.config/anthropic')))


def ai_backend():
    if claude_cli():
        return 'claude-cli'
    if api_ready():
        return 'api'
    return None


def strip_fence(md):
    s = md.strip()
    if s.startswith('```') and s.endswith('```'):
        first = s.split('\n', 1)
        if len(first) == 2 and first[0].strip('`').strip().lower() in ('', 'markdown', 'md'):
            s = first[1].rsplit('```', 1)[0].strip()
    return s + '\n'


def ai_format_cli(text):
    prompt = SYSTEM + '\n\nHere are the notes:\n\n<notes>\n' + text + '\n</notes>'
    # Run from an empty temp folder so no project CLAUDE.md gets mixed into the prompt.
    r = subprocess.run([claude_cli(), '-p', '--output-format', 'text', '--model', MODEL],
                       input=prompt, capture_output=True, text=True, encoding='utf-8', timeout=600,
                       cwd=tempfile.gettempdir(),
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    msg = (r.stderr or '') + (r.stdout or '')
    if r.returncode != 0 or 'Not logged in' in msg[:200]:
        if 'login' in msg.lower():
            raise RuntimeError('Claude Code مش عامل login: افتح terminal واكتب claude وبعدين /login')
        raise RuntimeError(msg.strip()[:500] or 'claude CLI failed')
    return strip_fence(r.stdout)


def ai_format_api(text):
    import anthropic
    client = anthropic.Anthropic()
    try:
        with client.beta.messages.stream(
            model=MODEL,
            max_tokens=64000,
            system=SYSTEM,
            betas=['server-side-fallback-2026-07-01'],
            fallbacks='default',           # if the model declines, the API retries on a fallback model
            messages=[{'role': 'user', 'content': '<notes>\n' + text + '\n</notes>'}],
        ) as stream:
            msg = stream.get_final_message()
    except anthropic.AuthenticationError:
        raise RuntimeError('ANTHROPIC_API_KEY مش صح')
    except anthropic.RateLimitError:
        raise RuntimeError('Rate limit: استنى دقيقة وجرب تاني')
    except anthropic.APIConnectionError:
        raise RuntimeError('مفيش اتصال بالإنترنت')
    except anthropic.APIStatusError as e:
        raise RuntimeError(f'API error {e.status_code}: {e.message}')
    if msg.stop_reason == 'refusal':
        raise RuntimeError('الموديل رفض يكمل الطلب ده')
    out = ''.join(b.text for b in msg.content if b.type == 'text')
    if msg.stop_reason == 'max_tokens':
        out += '\n\n> ملحوظة: النص طويل جدًا واتقطع هنا. قسمه على جزئين.\n'
    return strip_fence(out)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype='application/json; charset=utf-8'):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def guard(self):
        # Only answer this machine's own page (blocks DNS-rebinding / other sites posting here).
        if self.headers.get('Host') not in HOSTS:
            self.send(403, {'error': 'forbidden'})
            return False
        origin = self.headers.get('Origin')
        if origin and urlparse(origin).netloc not in HOSTS:
            self.send(403, {'error': 'forbidden'})
            return False
        return True

    def do_GET(self):
        if not self.guard():
            return
        path = urlparse(self.path).path
        if path == '/':
            with open(PAGE, 'rb') as f:
                self.send(200, f.read(), 'text/html; charset=utf-8')
        elif path == '/api/status':
            self.send(200, {'ai': ai_backend(), 'model': MODEL})
        else:
            self.send(404, {'error': 'not found'})

    def do_POST(self):
        if not self.guard():
            return
        if urlparse(self.path).path != '/api/format':
            return self.send(404, {'error': 'not found'})
        try:
            n = int(self.headers.get('Content-Length', 0))
            req = json.loads(self.rfile.read(n).decode('utf-8'))
            text = str(req.get('text', ''))
            mode = req.get('mode', 'quick')
        except Exception:
            return self.send(400, {'error': 'bad request'})
        if not text.strip():
            return self.send(400, {'error': 'الصق الكلام الأول'})
        if len(text) > MAX_INPUT:
            return self.send(400, {'error': 'النص طويل جدًا، قسمه'})
        try:
            if mode == 'ai':
                backend = ai_backend()
                if backend == 'claude-cli':
                    md = ai_format_cli(text)
                elif backend == 'api':
                    md = ai_format_api(text)
                else:
                    return self.send(400, {'error': 'الـ AI مش متظبط على الجهاز (شوف الإعداد)'})
            else:
                md = quick_format(text)
        except subprocess.TimeoutExpired:
            return self.send(504, {'error': 'الطلب أخد وقت طويل، جرب نص أقصر'})
        except Exception as e:
            return self.send(500, {'error': str(e)})
        self.send(200, {'markdown': md})


def already_running(url):
    try:
        with urllib.request.urlopen(url + 'api/status', timeout=2) as r:
            return 'model' in json.loads(r.read().decode('utf-8'))
    except Exception:
        return False


def main():
    url = f'http://127.0.0.1:{PORT}/'
    # Opened twice (e.g. desktop icon clicked again): just show the running one.
    # Checked before binding because on Windows a second server could bind the same port.
    if already_running(url):
        webbrowser.open(url)
        return
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    print(f'Lesson Formatter on {url}  (AI: {ai_backend() or "off"})  - close this window to stop')
    if '--no-browser' not in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
