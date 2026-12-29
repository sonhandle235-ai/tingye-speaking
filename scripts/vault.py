"""Locate the learner's own vault and add only missing index files."""
import json
import os
import sys
from pathlib import Path

home = Path.home()
config = {
    'darwin': home / 'Library/Application Support',
    'win32': Path(os.getenv('APPDATA', home / 'AppData/Roaming')),
}.get(sys.platform, Path(os.getenv('XDG_CONFIG_HOME', home / '.config')))
registry = config / 'obsidian/obsidian.json'
if len(sys.argv) > 1:
    vault = Path(sys.argv[1]).expanduser().resolve()
    if not vault.is_dir():
        sys.exit('指定的仓库目录不存在')
else:
    entries = json.loads(registry.read_text(encoding='utf-8')).get('vaults', {}) if registry.exists() else {}
    paths = [Path(v['path']) for v in entries.values() if Path(v['path']).is_dir()]
    preferred = [p for p in paths if (p/'英语口语练习').is_dir() or p.name == '英语学习库']
    candidates = preferred or paths
    if len(candidates) > 1:
        sys.exit('请选择仓库并传入路径：\n' + '\n'.join(map(str, candidates)))
    vault = candidates[0] if candidates else home/'Documents/英语学习库'
folder = vault/'英语口语练习'
for name in ['对话记录','单词本','周复盘']:
    (folder/name).mkdir(parents=True,exist_ok=True)
for name,title in [('INDEX','英语口语练习'),('单词本/INDEX','单词本'),('周复盘/INDEX','周复盘'),('待办清单','待办清单')]:
    path = folder/(name+'.md')
    content = '# '+title+'\n'
    if name == 'INDEX':
        for target in ['单词本/INDEX','周复盘/INDEX','待办清单']:
            content += '\n- [[英语口语练习/'+target+'|'+target.split('/')[0]+']]'
    try:
        with path.open('x',encoding='utf-8') as f:
            f.write(content+'\n')
    except FileExistsError:
        pass
print(folder)
