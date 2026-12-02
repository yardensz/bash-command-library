#!/usr/bin/env python3
"""Synchronize the C++ reference from C plus C++-only entries (stdlib only).

Static JSON transformation: this program does not compile or execute reference examples.
Run from any directory after changing libraries/c-cpp.json or libraries/cpp-extra.json.
"""
import copy
import datetime
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / 'libraries'

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def bump_patch(version):
    fields = version.split('.')
    if len(fields) != 3 or not all(v.isdecimal() for v in fields):
        raise ValueError('expected numeric semantic version: '+version)
    return f'{fields[0]}.{fields[1]}.{int(fields[2])+1}'

def sync():
    c = load(LIB / 'c-cpp.json')
    extra = load(LIB / 'cpp-extra.json')
    catalog = load(ROOT / 'libraries.json')
    categories = set(next(x['categories'] for x in catalog['libraries'] if x['id'] == 'cpp'))
    if not all(isinstance(x.get(k), list) for x in (c, extra) for k in ('commands','topics')):
        raise ValueError('invalid reference arrays')
    def inherited(item, area):
        item = copy.deepcopy(item)
        marker = 'C reference entry: examples retain their original C language semantics; check C++11 compatibility before copying.'
        field = 'note' if area == 'commands' else 'description'
        item[field] = (item.get(field,'').rstrip() + ' ' + marker).strip()
        return item
    commands = [inherited(x,'commands') for x in c['commands']] + copy.deepcopy(extra['commands'])
    topics = [inherited(x,'topics') for x in c['topics']] + copy.deepcopy(extra['topics'])
    ids = [x['id'] for x in commands+topics]
    if len(ids) != len(set(ids)) or any(x['category'] not in categories for x in commands+topics):
        raise ValueError('duplicate IDs or a missing catalog category')
    target = LIB / 'cpp.json'
    releases_path = LIB / 'cpp-versions.json'
    previous = load(target) if target.exists() else None
    old_releases = load(releases_path) if releases_path.exists() else dict(schemaVersion=1,releases=[])
    if previous and previous['commands'] == commands and previous['topics'] == topics:
        return False
    version = bump_patch(previous['version']) if previous else '1.0.0'
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    updated = dict(schemaVersion=1,version=version,updatedAt=today,
                   sourceVersion=c['version'],commands=commands,topics=topics)
    snapshot_path = 'libraries/history/cpp/'+version+'.json'
    if (ROOT/snapshot_path).exists():
        raise ValueError('immutable snapshot already exists: '+snapshot_path)
    v=dict(schemaVersion=1,latestVersion=version,
        releases=[dict(version=version,date=today,title=('Initial C and C++11 reference' if not previous else 'Synchronize C and C++ reference'),
          summary=('Mirror the C library as labeled C material and retain C++-only entries. '+
                   'C++ compatibility requires checking the item-specific rules.'),
          commandCount=len(commands),topicCount=len(topics),snapshot=snapshot_path)] + old_releases['releases'])
    save(target,updated);save(releases_path,v);save(ROOT/snapshot_path,updated)
    return True

if __name__ == '__main__':
    changed = sync()
    print('C++ reference updated' if changed else 'C++ reference already synchronized')
