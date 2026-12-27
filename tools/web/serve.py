"""python3 serve.py OUT [PORT]: OUT as Vercel serves it, with the rewrites and headers of its vercel.json, on this machine only."""
import http.server, json, os, re, sys

root, port = os.path.abspath(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 8791
rules = json.load(open(os.path.join(root, 'vercel.json')))
packed = re.compile(r'/(game\.wasm|freedoom1\.wad)$')


class Page(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a):
        super().__init__(*a, directory=root)

    def fits(self, rule):
        path = self.path.split('?')[0]
        return (rule['source'] == '/(.*)' or packed.match(path)) and all(re.fullmatch(h['value'], self.headers.get(h['key'], '')) for h in rule.get('has', []))

    def translate_path(self, path):
        for rule in rules['rewrites']:
            if self.fits(rule):
                return root + rule['destination'].replace(':name', path.split('?')[0][1:])
        return super().translate_path(path)

    def guess_type(self, path):
        return None if '/packed/' in path else super().guess_type(path)

    def send_header(self, name, value):
        if value is not None:
            super().send_header(name, value)

    def end_headers(self):
        all_of = {h['key']: h['value'] for rule in rules['headers'] if self.fits(rule) for h in rule['headers']}
        for name, value in all_of.items():
            self.send_header(name, value)
        super().end_headers()

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(('127.0.0.1', port), Page).serve_forever()
