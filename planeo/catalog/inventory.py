"""Build or query an offline inventory. Treat all remote strings as data."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROLES = {
    'kanban': (40, r'kanban|\b(?:boards?|tickets?|backlog|jira|linear)\b|task graph'),
    'handoff': (40, r'hand[ -]?offs?|delegat|resume session|session transfer|agent.to.agent|'
                    r'send (?:to |a message to )(?:the |an )?agent|voice|dictation|speech.to.text'),
    'dev': (25, r'\b(?:terminals?|panes?|worktrees?|workspace|editor|browser|IDE|debugger|'
                r'mcp|skills?|harness|plugin managers?)\b'),
    'platform': (35, r'kubernetes|kubectl|\bk[89]s\b|docker|microvm|tailscale|devcontainer|'
                     r'\bssh\b|remote (?:machine|host)|sandbox|kagent|gvisor|podman|cloud deploy'),
    'security': (35, r'\bCVE|vulnerab|permissions?|approvals?|privacy|audit|securit|policies|'
                     r'policy|guardrails?|redact|provenance|attestation|compliance'),
    'code': (35, r'\bPRs?\b|pull request|merge request|code review|github|gitlab|gitea|'
                 r'\b(?:git|diffs?|CI|rebase|merge|commits?)\b'),
    'visual': (20, r'\b(?:graph|chart|diagram|image|theme|pixel|canvas|screenshot|mockup|'
                   r'figma|animation|map|sprite|gallery|color scheme|avatar)s?\b|visuali[sz]'),
    'domain': (20, r'\b(?:finance|financial|stock|trading|healthcare|legal|medical|designers?|'
                   r'figma|crm|sales|marketing|customer|invoices?|trades?|portfolio|business|'
                   r'calendar|meetings?|mailbox|payments?|accounting|ecommerce|product manager)s?\b'),
    'generated-ui': (35, r'\b(?:AG[- ]UI|A2UI|OpenUI|openGPUI|MCP apps?)\b|generative UI|'
                         r'agent[- ](?:designed|generated|written) (?:UI|interfaces?|panels?|dashboards?)|native UI an agent writes|'
                         r'generated (?:interfaces?|dashboards?|forms?|panels?|widgets?)'),
    'leadership': (35, r'\b(?:leadership|lead|crews?|orchestrat\w*|swarm|team|coordinator|executive|'
                       r'mission control|office|triage|needs you|agent tree|software factory|'
                       r'multi.agent|capacity|budget|delegat\w*|runbooks?|costs?)\b'),
}
FLAGS = {
    'exec': r'\b(?:execute|run|runs|launch|command|shell|script|CLI|subprocess|spawn)\w*\b',
    'sends-input': r'\b(?:reply|replies|approve|approval|send|sends|prompt|keystrokes?)\b',
    'session-data': r'session|terminal|transcript|history|conversation|\blogs?\b|screenshot|microphone|voice',
    'network': r'\b(?:http|https|remote|cloud|GitHub|GitLab|API|network|WebSocket|SSH|Tailscale)\b',
    'write': r'\b(?:push|write|install|merge|edit|sync|update|delete|persist|deploy)\w*\b',
    'supply-chain': r'plugin|install|npm|download|package manager|skills?',
}
PREVIEW = re.compile(r'https://assets\.herdr\.dev/previews/[a-f0-9]{64}\.png')
PIN = re.compile('[a-f0-9]{40}')
REPO = re.compile('[-a-zA-Z0-9_.]+/[-a-zA-Z0-9_.]+')


def valid_path(s):
    return all(re.fullmatch('[-a-zA-Z0-9_.]+', p) and p not in ('.','..') for p in s.split('/'))


def score(roles, review, days, pinned, preview):
    fit = max((ROLES[r][0] for r in roles if r != 'other'), default=0)
    breadth = min(10, 5 * (len(roles)-1))
    recency = 10 if 0 <= days <= 14 else 5 if 15 <= days <= 90 else 0
    depth = {'index': 0, 'recipe': 15, 'source': 25}[review]
    return fit + breadth + depth + recency + 10 * pinned + 5 * preview


def timestamp(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def item(kind, row, date, reviews):
    repo, path, rev = row['fullName'], row['path'], row['headCommit']
    if not REPO.fullmatch(repo) or not valid_path(repo) or (path and not valid_path(path)):
        raise ValueError('Unsafe repository or path')
    key = f'{kind}:{repo}:{path}'
    review = reviews.get(key, {})
    pinned = bool(PIN.fullmatch(rev))
    if not pinned or review.get('headCommit') != rev:
        review = {}
    level = 'source' if review.get('source') else 'recipe' if review else 'index'
    url = 'https://github.com/' + repo
    if pinned:
        recipe = (path + '/' if path else '') + 'RECIPE.md'
        url += '/blob/' + rev + '/' + quote(recipe)
    preview = row.get('previewUrl') or ''
    if not PREVIEW.fullmatch(preview):
        preview = ''
    text = row['name'] + ' ' + row['blurb']
    roles = review.get('roles') or [k for k, (_, p) in ROLES.items() if re.search(p,text,re.I)] or ['other']
    flags = [name for name, p in FLAGS.items() if re.search(p,text,re.I)]
    flags += review.get('flags', [])
    if not pinned:
        flags.append('pin-unverified')
    age = (timestamp(date).date() - timestamp(row['pushedAt']).date()).days
    priority = score(roles, level, age, pinned, bool(preview))
    return dict(id=key, type=kind, title=row['name'], repo=repo, description=row['blurb'],
                preview=preview, url=url, score=priority, roles=roles, flags=sorted(set(flags)),
                review=level, note=review.get('note',''))


def cell(value):
    # Prefix potential spreadsheet formulas, including whitespace-obscured ones.
    st = str(value)
    if re.match(r'^[\s\ufeff]*[=+\-@＝＋－＠]', st) or st.startswith(('\t','\r','\n')):
        return "'" + st
    return st


def load_inputs(path):
    for plural in ('mods','layouts'):
        src = path / (plural + '.json')
        raw = src.read_bytes() if src.exists() else gzip.decompress(src.with_suffix('.json.gz').read_bytes())
        data = json.loads(raw)
        if data['schemaVersion'] != 1 or len(data[plural]) != data[plural[:-1] + 'Count']:
            raise ValueError('Index schema or count mismatch')
        yield plural, data, hashlib.sha256(raw).hexdigest()


def build(inputs, reviews):
    meta = dict(snapshots={})
    details, items = {}, []
    for plural, data, digest in inputs:
        rows, date = data[plural], data['generatedAt']
        meta[plural] = len(rows)
        meta['snapshots'][plural] = dict(generatedAt=date, sha256=digest,
                                        url=f'https://assets.herdr.dev/{plural}/index.json',
                                        repositories=data['repositoryCount'],
                                        skipped=data['source']['skippedCount'],
                                        warnings=len(data['source']['warnings']))
        for row in rows:
            entry = item(plural[:-1], row, date, reviews)
            key = entry['id']
            if key in details:
                raise ValueError('Duplicate identity ' + key)
            items.append(entry)
            rev = row['headCommit']
            evidence = reviews[key] if entry['review'] != 'index' else {}
            source_url = ''
            if evidence.get('source'):
                if not valid_path(evidence['source']):
                    raise ValueError('Invalid source path')
                source_url = f"https://github.com/{entry['repo']}/blob/{rev}/{evidence['source']}"
            details[key] = dict(path=row['path'], headCommit=rev, pushedAt=row['pushedAt'],
                                stars=row['stars'], recipeBytes=row['recipeBytes'],
                                recipeSha256=evidence.get('recipeSha256',''), sourceUrl=source_url,
                                sourceSha256=evidence.get('sourceSha256',''))
    meta['reviews'] = dict(Counter(i['review'] for i in items))
    meta['roles'] = dict(Counter(role for i in items for role in i['roles']))
    items.sort(key=lambda i:(-i['score'], i['id']))
    return dict(meta=meta, items=items), details


def export(gallery, details, output):
    output.mkdir(parents=True, exist_ok=True)
    (output/'gallery.json').write_text(json.dumps(gallery,ensure_ascii=False,separators=(',',':'))+'\n',
                                       encoding='utf-8')
    with (output/'inventory.csv').open('w',encoding='utf-8',newline='') as stream:
        columns = [*gallery['items'][0], *next(iter(details.values()))]
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        for entry in gallery['items']:
            row = {**entry, **details[entry['id']]}
            writer.writerow({k: cell(' '.join(v) if isinstance(v, list) else v) for k,v in row.items()})


def query(items, role=None, kind=None, review=None, text=''):
    for entry in items:
        if role and role not in entry['roles'] or kind and kind != entry['type']:
            continue
        if review and review != entry['review']:
            continue
        if text.casefold() not in ' '.join(entry[k] for k in ('title','id','description','note')).casefold():
            continue
        yield entry


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build', type=Path, help='directory of raw .json or .json.gz indexes')
    ap.add_argument('--output', type=Path, default=HERE)
    ap.add_argument('--role', choices=[*ROLES,'other'])
    ap.add_argument('--type', choices=['mod','layout'])
    ap.add_argument('--review', choices=['index','recipe','source'])
    ap.add_argument('--text', default='')
    ap.add_argument('--limit', type=int, default=10)
    args = ap.parse_args()
    if args.build:
        reviews = json.loads((HERE/'reviews.json').read_text(encoding='utf-8'))
        gallery, details = build(load_inputs(args.build), reviews)
        export(gallery, details, args.output)
        print(json.dumps(gallery['meta'],indent=2))
    else:
        gallery = json.loads((args.output/'gallery.json').read_text(encoding='utf-8'))
        rows = list(query(gallery['items'],args.role,args.type,args.review,args.text))
        for entry in rows[:max(0,args.limit)]:
            title = ''.join(c if c.isprintable() else ' ' for c in entry['title'])
            print(entry['score'],entry['review'],title,entry['id'],entry['url'])
            if entry['note']:
                print(' ',entry['note'])
        print(len(rows), 'matches')


if __name__ == '__main__':
    main()
