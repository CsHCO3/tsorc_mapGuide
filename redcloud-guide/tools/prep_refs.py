import json, os, re
OUT = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(OUT))
REF = os.path.join(OUT, 'ref'); os.makedirs(REF, exist_ok=True)
TM = os.environ.get('REDCLOUD_TERRAMAP') or os.path.join(WS, 'external', 'TerraMap')
src = os.path.join(TM, 'src')
txt = open(os.path.join(src, 'items.ts'), encoding='utf-8').read()
en = {int(m.group(2)): m.group(1) for m in re.finditer(r'\{\s*name:\s*"((?:[^"\\]|\\.)*)",\s*id:\s*(\d+)', txt)}
zh_block = json.load(open(os.path.join(src, 'i18n', 'blockNames', 'zh-CN.json'), encoding='utf-8'))
pfx_txt = open(os.path.join(src, 'itemPrefixes.ts'), encoding='utf-8').read()
pfx_en = [m.group(1) for m in re.finditer(r'name:\s*"([^"]*)"', pfx_txt)]
json.dump(en, open(os.path.join(REF, 'items_en.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(zh_block['items'], open(os.path.join(REF, 'items_zh.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(pfx_en, open(os.path.join(REF, 'prefixes_en.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(zh_block['prefixes'], open(os.path.join(REF, 'prefixes_zh.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('en', len(en), 'zh', len(zh_block['items']), 'pfx_en', len(pfx_en), 'pfx_zh', len(zh_block['prefixes']))
