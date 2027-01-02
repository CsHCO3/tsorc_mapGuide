# -*- coding: utf-8 -*-
"""Build one self-contained offline HTML (no folder, no server, no network).

Inlines css/style.css, every data/*.js, js/*.js, and embeds every basemap
(lossless WebP transcoded from assets/*.png) as a data URI.
Output: export/redcloud-guide-single.html
"""
import os, io, re, base64

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
OUT_DIR = os.path.join(ROOT, 'export')
OUT = os.path.join(OUT_DIR, 'redcloud-guide-single.html')

from PIL import Image

def rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read()

def safe_script(s):
    return s.replace('</script', '<\\/script')

def safe_style(s):
    return s.replace('</style', '<\\/style')

_uri_cache = {}
def webp_data_uri(name):
    if name in _uri_cache:
        return _uri_cache[name]
    im = Image.open(os.path.join(ROOT, 'assets', name))
    buf = io.BytesIO()
    im.save(buf, format='WEBP', lossless=True, method=6)
    uri = 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
    _uri_cache[name] = (uri, len(buf.getvalue()))
    return _uri_cache[name]

html = rd(os.path.join(ROOT, 'index.html'))
css = rd(os.path.join(ROOT, 'css', 'style.css'))

# Embed the brand logo used in the header as a data URI.
with open(os.path.join(ROOT, 'assets', 'tsorc_simple_logo.png'), 'rb') as f:
    logo_b64 = base64.b64encode(f.read()).decode('ascii')
html = html.replace('src="assets/tsorc_simple_logo.png"',
                    'src="data:image/png;base64,' + logo_b64 + '"')
html = html.replace('<link rel="stylesheet" href="css/style.css">',
                    '<style>\n' + safe_style(css) + '\n</style>')

# Embed the default basemap as lossless WebP (pixel-identical to the PNG).
data_uri, webp_bytes = webp_data_uri('basemap.png')

world = rd(os.path.join(ROOT, 'data', 'world.js'))
def repl_world(m):
    return ('<script>\n' + safe_script(world) + '\nwindow.GUIDE_WORLD.basemap="' + data_uri + '";\n</script>')
html, n = re.subn(r'<script src="data/world\.js"></script>', lambda m: repl_world(m), html)
assert n == 1, n

for name in ['items', 'chests', 'stands', 'secrets', 'bosses', 'regions', 'routes', 'places', 'i18n', 'atlas']:
    src = '<script src="data/%s.js"></script>' % name
    js = rd(os.path.join(ROOT, 'data', name + '.js'))
    html = html.replace(src, '<script>\n' + safe_script(js) + '\n</script>')

# Variant world bundles (data/version-*.js): inline them and embed any basemap they reference.
def repl_variant(m):
    js = rd(os.path.join(ROOT, 'data', m.group(1)))
    def embed_bm(mm):
        uri, _ = webp_data_uri(mm.group(1))
        return '"' + uri + '"'
    js = re.sub(r'"assets/(basemap[^"]*\.png)"', embed_bm, js)
    return '<script>\n' + safe_script(js) + '\n</script>'
html, n_var = re.subn(r'<script src="data/(version-[^"]+\.js)"></script>', repl_variant, html)

for name in ['exploration', 'app']:
    app = rd(os.path.join(ROOT, 'js', name + '.js'))
    html = html.replace('<script src="js/%s.js"></script>' % name, '<script>\n' + safe_script(app) + '\n</script>')
assert not re.search(r'src="(?!data:)', html) and "href=\"css" not in html, 'left an external reference'

os.makedirs(OUT_DIR, exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(html)
print('single file: %s  (%.2f MB)' % (OUT, os.path.getsize(OUT) / 1048576.0))
print('basemaps embedded: %d, default webp %.2f MB, variants: %d' % (len(_uri_cache), webp_bytes / 1048576.0, n_var))
for k, (u, b) in _uri_cache.items():
    print('  %s: webp %.2f MB, base64 %.2f MB' % (k, b / 1048576.0, len(u) / 1048576.0))
