#!/usr/bin/env python3
"""Turn a "New researcher" or "Correction" issue into a change to data/researchers.json.

Run by .github/workflows/suggestion-to-pr.yml. It reads the issue from the GitHub
event file, edits the data file and writes the commit message and pull-request
text to $RUNNER_TEMP. The issue text is only parsed as JSON, never executed.
"""
import json, os, re, sys, unicodedata
from pathlib import Path

DATA = Path('data/researchers.json')
PAGE = Path('index.html')
TMP = Path(os.environ.get('RUNNER_TEMP', '.'))


def output(key, value):
    with open(os.environ.get('GITHUB_OUTPUT', os.devnull), 'a', encoding='utf-8') as f:
        f.write(f'{key}={value}\n')


def fail(msg):
    (TMP / 'problem.md').write_text(
        "I couldn't turn this issue into a change automatically:\n\n" + msg +
        "\n\nThe maintainer will look at it by hand. You can also edit the issue to fix it; "
        "the check runs again on every edit.", encoding='utf-8')
    output('ok', 'false')
    sys.exit(0)


def key(name):
    return unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower().strip()


event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf-8'))
issue = event['issue']
num, author = issue['number'], issue['user']['login']
m = re.search(r'```json\s*(\{.*?\})\s*```', issue.get('body') or '', re.S)
if not m:
    fail('- There is no suggestion block (a ```json … ``` section) in the issue.')
try:
    s = json.loads(m.group(1))
except ValueError as e:
    fail(f'- The suggestion block is not valid JSON ({e}).')
if not isinstance(s, dict):
    fail('- The suggestion block is not a single entry.')

# Allowed topics and approaches come from the page itself, so they never drift apart.
page = PAGE.read_text(encoding='utf-8')
start = page.index('const FAMILIES')
fam = page[start:page.index('];', start)]
TOPICS = set(re.findall(r"'([^']+)'", ' '.join(re.findall(r"topics:\[([^\]]*)\]", fam))))
METHODS = set(re.findall(r"'([^']+)'", re.search(r"const METHODS = \[([^\]]*)\]", page).group(1)))

notes = []


def text(k, n=200):
    v = s.get(k)
    if v is None:
        return None
    if not isinstance(v, str):
        notes.append(f'`{k}` was not text and was ignored.')
        return None
    return ' '.join(v.split())[:n] or None


def url(k, scholar=False):
    v = text(k, 300)
    if not v:
        return None
    if not re.fullmatch(r'https?://[^\s<>"]+', v):
        notes.append(f'`{k}` is not a web address and was ignored.')
        return None
    if scholar and not re.match(r'https://scholar\.google\.[a-z.]+/citations\?(?:.*&)?user=[\w-]+', v):
        notes.append('`scholar` is not a Google Scholar profile link (…/citations?user=…) and was ignored.')
        return None
    return v


def items(k, allowed=None, n=12):
    v = s.get(k) or []
    if not isinstance(v, list):
        return []
    v = [' '.join(str(x).split())[:80] for x in v if str(x).strip()][:n]
    if allowed is not None:
        bad = [x for x in v if x not in allowed]
        if bad:
            notes.append(f'Unknown {k} ignored: ' + ', '.join(bad))
        v = [x for x in v if x in allowed]
    return v


def coords(city, country, people):
    for r in people:
        if city and (r.get('city') or '').lower() == city.lower() and r.get('country') == country and r.get('lat') is not None:
            return r['lat'], r['lng']
    return None, None


def cell(v):
    return json.dumps(v, ensure_ascii=False).replace('|', '\\|')


def proposals(k, known):
    """Split proposed new topics/approaches into ones that already exist and truly new ones."""
    lower = {x.lower(): x for x in known}
    got, new = [], []
    for x in items(k, None, 5):
        if x.lower() in lower:
            got.append(lower[x.lower()])
        elif x.lower() not in [y.lower() for y in new]:
            new.append(x)
    return got, new


def absorb(r):
    """Tag existing matches directly; keep new proposals as keywords so they stay searchable."""
    before = {k: list(r.get(k) or []) for k in ('topics', 'methods', 'keywords')}
    for k, xs in (('topics', extra_t), ('methods', extra_m)):
        r[k] = list(r.get(k) or [])
        for x in xs:
            if x not in r[k]:
                r[k].append(x)
    r['keywords'] = list(r.get('keywords') or [])
    for x in new_t + new_m:
        if x.lower() not in [y.lower() for y in r['keywords']]:
            r['keywords'].append(x)
    return [(k, before[k], r[k]) for k in before if r[k] != before[k]]


raw = DATA.read_text(encoding='utf-8')
D = json.loads(raw)
name = text('name', 120)
if not name:
    fail('- The suggestion has no name.')
of = text('correction_of', 120)

extra_t, new_t = proposals('new_topics', TOPICS)
extra_m, new_m = proposals('new_methods', METHODS)
if extra_t or extra_m:
    notes.append('Proposed “new” items that already exist were tagged directly: ' + ', '.join(extra_t + extra_m))

if of:
    hits = [r for r in D if key(r['name']) == key(of)]
    if not hits:
        fail(f'- Nobody called “{of}” is in the atlas.')
    r = hits[0]
    changes = []
    fields = {'name': name, 'affiliation': text('affiliation'), 'city': text('city', 80), 'country': text('country', 80),
              'website': url('website'), 'scholar': url('scholar', True)}
    for k, v in fields.items():
        if v and v != r.get(k):
            changes.append((k, r.get(k), v)); r[k] = v
    for k, allowed in (('topics', TOPICS), ('methods', METHODS), ('keywords', None)):
        v = items(k, allowed)
        if v and v != (r.get(k) or []):
            changes.append((k, r.get(k) or [], v)); r[k] = v
    if name != of and any(key(x['name']) == key(name) for x in D if x is not r):
        fail(f'- The new name “{name}” is already used by another entry.')
    if any(c[0] in ('city', 'country') for c in changes):
        r['lat'], r['lng'] = coords(r.get('city'), r.get('country'), [x for x in D if x is not r])
        if r['lat'] is None:
            notes.append('No coordinates are known for the new city: set `lat` and `lng` by hand before merging.')
    if name != of:
        for x in D:  # keep co-author links pointing at the renamed person
            x['coauthors'] = [name if c == of else c for c in x.get('coauthors', [])]
    for k, a, b in absorb(r):
        row = next((c for c in changes if c[0] == k), None)
        if row:
            changes[changes.index(row)] = (k, row[1], b)
        else:
            changes.append((k, a, b))
    if not changes:
        fail('- The correction does not change anything in the current entry.')
    title = f'Correction: {r["name"]}'
    detail = '### Changes\n\n| Field | Before | After |\n|---|---|---|\n' + ''.join(
        f'| `{k}` | {cell(a)} | {cell(b)} |\n' for k, a, b in changes)
    checks = ['The changes are right (check the new links open the right person).']
else:
    if any(key(r['name']) == key(name) for r in D):
        fail(f'- “{name}” is already in the atlas. To change their entry, use “Suggest a correction” on their profile.')
    city, country = text('city', 80) or '', text('country', 80) or ''
    lat, lng = coords(city, country, D)
    if lat is None:
        notes.append('No coordinates are known for this city: set `lat` and `lng` by hand before merging, '
                     'otherwise the person won’t appear on the world map.')
    r = {'name': name, 'affiliation': text('affiliation') or '', 'institute': '', 'country': country, 'city': city,
         'lat': lat, 'lng': lng, 'topics': items('topics', TOPICS), 'methods': items('methods', METHODS),
         'keywords': items('keywords'), 'bio': '', 'known_for': '', 'website': url('website'),
         'scholar': url('scholar', True), 'deceased': False, 'source': 'pending', 'via': 'suggestion', 'coauthors': []}
    absorb(r)
    if not r['topics']:
        notes.append('No topic was chosen: add at least one, otherwise the person only shows up in search.')
    D.append(r)
    title = f'Add {name}'
    detail = '### New entry\n\n```json\n' + json.dumps(r, ensure_ascii=False, indent=1) + '\n```\n'
    checks = ['The person is a living researcher with their own position (not a PhD student or postdoc).',
              'The website and Scholar links open this person’s pages.',
              'Fill in `institute` (it feeds the Institute filter) and, if you like, a one-sentence `bio`.',
              'Once the links are checked, change `source` from "pending" to "verified".']

note = text('note', 1000)
DATA.write_text(json.dumps(D, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''), encoding='utf-8')
(TMP / 'title.txt').write_text(title, encoding='utf-8')
(TMP / 'commit.txt').write_text(f'{title} (#{num})', encoding='utf-8')
(TMP / 'pr.md').write_text(
    f'Prepared automatically from #{num}, suggested by @{author}. Merging it publishes the change on the site '
    f'and closes the issue.\n\nCloses #{num}\n\n' + detail +
    ('\n### Note from the person who suggested it\n\n> ' + note + '\n' if note else '') +
    ('\n### Needs attention\n\n' + ''.join(f'- {n}\n' for n in notes) if notes else '') +
    (('\n### Proposed new ' + ('topics' if new_t else '') + (' and ' if new_t and new_m else '') + ('approaches' if new_m else '') + '\n\n' +
      ''.join(f'- topic: **{x}**\n' for x in new_t) + ''.join(f'- approach: **{x}**\n' for x in new_m) +
      '\nThey were added to this person’s `keywords` for now, so they are searchable. To make one a real topic, '
      'add it to one of the fields in the `FAMILIES` list near the top of the script in `index.html` '
      '(for an approach, to the `METHODS` list), then move it from `keywords` to `topics` (or `methods`) in this entry. '
      'If you would rather not add it, leave it as a keyword.\n') if new_t or new_m else '') +
    '\n### Check before merging\n\n' + ''.join(f'- [ ] {c}\n' for c in checks) +
    '\nTo fix something, edit `data/researchers.json` on this branch (open the file from the “Files changed” tab), '
    'then merge.\n', encoding='utf-8')
output('ok', 'true')
