import json, os, re, sys

CONTENT = r'D:/minimax code/xinpu-cn-site/src/content'
FIXED = []

def fix_string_values(node, path, out):
    if isinstance(node, dict):
        for k, v in node.items():
            fix_string_values(v, path + '.' + k if path else k, out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            fix_string_values(v, '%s.%d' % (path, i), out)
    elif isinstance(node, str):
        if '"' in node:
            out.append((path, node))

for name in sorted(os.listdir(CONTENT)):
    if not name.endswith('.json'):
        continue
    p = os.path.join(CONTENT, name)
    raw = open(p, encoding='utf-8').read()
    try:
        json.loads(raw)
        print('  %-18s JSON 正常' % name)
        continue
    except json.JSONDecodeError as e:
        print('  %-18s 错误行 %d' % (name, e.lineno))
        lines = raw.split('\n')
        for i in range(max(0, e.lineno-2), min(len(lines), e.lineno+1)):
            print('     %5d| %s' % (i+1, lines[i][:150]))
