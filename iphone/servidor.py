import http.server
novo = False
class S(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory='/tmp/site')
    def do_GET(s):
        global novo
        if not s.path.startswith('/troca'): return super().do_GET()
        novo = True; s.send_response(200); s.send_header('content-type', 'text/html'); s.end_headers(); s.wfile.write(b'<title>trocado</title><h1>trocado</h1>')
    def translate_path(s, p):
        partes = p.split('?')[0].split('/')
        if len(partes) > 2 and partes[1] in ('va', 'vc', 'vg'): partes[1] += '_novo' if novo else '_velho'
        return super().translate_path('/'.join(partes))
    def end_headers(s): s.send_header('Cache-Control', 'no-store'); super().end_headers()
    def log_message(s, f, *a): print(f % a, '|', s.headers.get('user-agent', '')[:150], flush=True)
http.server.ThreadingHTTPServer(('', 8000), S).serve_forever()
