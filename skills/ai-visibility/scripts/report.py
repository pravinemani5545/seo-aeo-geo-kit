"""Score a panel run:  python report.py <folder> [YYYY-MM-DD] [--compare YYYY-MM-DD] [--json]
(writes audits/<day>/panel-summary.md, and panel-summary.json with --json)"""
import collections, json, os, re, sys
from urllib.parse import urlparse
folder = sys.argv[1]; cmp_day = sys.argv[sys.argv.index('--compare') + 1] if '--compare' in sys.argv else None
args = [a for a in sys.argv[2:] if not a.startswith('--') and a != cmp_day]
days = sorted(d for d in os.listdir(os.path.join(folder, 'audits')) if os.path.exists(os.path.join(folder, 'audits', d, 'panel-raw.jsonl')))
day = args[0] if args else days[-1]
def load(d): return [json.loads(l) for l in open(os.path.join(folder, 'audits', d, 'panel-raw.jsonl'))]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from panel import prose
cfg = json.load(open(os.path.join(folder, 'brand.json')))
def score(rows):  # from the stored answer, so a fix to the rules re-scores old runs
    for r in rows:
        body = prose(r['text']); has = lambda nm: re.search(r'(?<![\w-])' + re.escape(nm) + r'(?![\w-])', body)
        r['mentioned'] = [nm for nm in cfg.get('any_names', []) if has(nm)]; r['competitors'] = [c for c in cfg.get('competitors', {}) if has(c)]
    return rows
rows = score(load(day))
ok = [r for r in rows if not r.get('error') and r['text'].strip()]; vis = [r for r in ok if r['intent'] != 'branded']
out = [f'# AI visibility, {day}', '', f'{len(rows)} answers, {len(rows) - len(ok)} empty or failed, {len(vis)} non-branded answers scored.', '']
def pct(n, d): return f'{n}/{d} ({100 * n / d:.0f}%)' if d else '-'
def table(title, key):
    out.extend([f'## {title}', '', '| | Answers | Named | Cited as a source |', '|---|---|---|---|'])
    g = collections.defaultdict(list)
    for r in vis: g[key(r)].append(r)
    for k in sorted(g): out.append(f"| {k} | {len(g[k])} | {pct(sum(bool(r['mentioned']) for r in g[k]), len(g[k]))} | {pct(sum(bool(r['cited']) for r in g[k]), len(g[k]))} |")
    out.append('')
table('By section', lambda r: r['group']); table('By engine', lambda r: r['engine']); table('By section and engine', lambda r: f"{r['group']} / {r['engine']}"); table('By section and intent', lambda r: f"{r['group']} / {r['intent']}")
if cmp_day:  # like for like: only questions and engines both runs asked
    old = [r for r in score(load(cmp_day)) if not r.get('error') and r['text'].strip() and r['intent'] != 'branded']
    keys = {(r['question'], r['engine']) for r in vis} & {(r['question'], r['engine']) for r in old}
    out.extend([f'## Change since {cmp_day} ({len(keys)} question and engine pairs asked both times)', '', '| | Named then | Named now | Cited then | Cited now |', '|---|---|---|---|---|'])
    sel = lambda rs, g, e: [r for r in rs if (r['question'], r['engine']) in keys and g in ('all', r['group']) and e in ('all', r['engine'])]
    for g, e in [('all', 'all')] + [(g, 'all') for g in sorted({r['group'] for r in vis})] + [('all', e) for e in sorted({r['engine'] for r in vis})]:
        o, n = sel(old, g, e), sel(vis, g, e)
        out.append(f"| {g if e == 'all' else e} | {pct(sum(bool(r['mentioned']) for r in o), len(o))} | {pct(sum(bool(r['mentioned']) for r in n), len(n))} | {pct(sum(bool(r['cited']) for r in o), len(o))} | {pct(sum(bool(r['cited']) for r in n), len(n))} |")
    out.extend(['', 'Answers vary run to run: read a change only when it holds over two runs or the counts are large.', ''])
out.extend(['## Questions where we are cited or named', ''])
by = collections.defaultdict(list)
for r in vis:
    if r['cited'] or r['mentioned']: by[(r['group'], r['question'])].append(r)
for (g, q), rs in sorted(by.items()):
    pages = sorted({re.sub(r'\?.*', '', urlparse(u).netloc.replace('www.', '') + urlparse(u).path) for r in rs for u in r['cited']})
    out.append(f"- [{g}] {q}: " + ', '.join(sorted({r['engine'] + (' NAMED' if r['mentioned'] else ' cited') for r in rs})) + (' | ' + ', '.join(pages[:3]) if pages else ''))
out.extend(['', '## Who gets named instead (best-of questions)', ''])
for g in sorted({r['group'] for r in vis}):
    c = collections.Counter(x for r in vis if r['group'] == g and r['intent'] == 'best-of' for x in r['competitors']); n = sum(r['group'] == g and r['intent'] == 'best-of' for r in vis)
    out.append(f'- {g} ({n} answers): ' + ', '.join(f'{k} {v}' for k, v in c.most_common(8)))
out.extend(['', '## Sources engines use (answers that cite the site)', ''])
for g in sorted({r['group'] for r in vis}):
    c = collections.Counter(h for r in vis if r['group'] == g for h in set(r['hosts'])); out.append(f'- {g}: ' + ', '.join(f'{k} {v}' for k, v in c.most_common(22)))
out.extend(['', '## Branded questions (never counted above)', ''])
for r in ok:
    if r['intent'] == 'branded': out.append(f"- {r['engine']} | {r['question']} | named {r['mentioned'][:2]} | own pages cited {len(r['cited'])} | {', '.join(r['hosts'][:6])}")
t = '\n'.join(out); open(os.path.join(folder, 'audits', day, 'panel-summary.md'), 'w').write(t); print(t)
if '--json' in sys.argv:  # structured numbers for reports and monitoring
    def counts(rs): return {'answers': len(rs), 'named': sum(bool(r['mentioned']) for r in rs), 'cited': sum(bool(r['cited']) for r in rs)}
    def grouped(key): return {k: counts([r for r in vis if key(r) == k]) for k in sorted({key(r) for r in vis})}
    comp = collections.Counter(c for r in vis for c in set(r['competitors'])); ours = sum(bool(r['mentioned']) for r in vis)
    summary = {'day': day, 'answers': len(rows), 'failed': len(rows) - len(ok), **counts(vis),
               'by_engine': grouped(lambda r: r['engine']), 'by_group': grouped(lambda r: r['group']), 'by_intent': grouped(lambda r: r['intent']),
               'share_of_voice': {'definition': 'non-branded answers naming us / (those + answers naming each tracked competitor)',
                                  'ours': ours, 'competitors': dict(comp.most_common()), 'value': round(ours / (ours + sum(comp.values())), 4) if ours + sum(comp.values()) else None},
               'top_sources': dict(collections.Counter(h for r in vis for h in set(r['hosts'])).most_common(20))}
    if cmp_day:
        o = [r for r in old if (r['question'], r['engine']) in keys]; n = [r for r in vis if (r['question'], r['engine']) in keys]
        summary['compare'] = {'day': cmp_day, 'pairs': len(keys), 'then': counts(o), 'now': counts(n)}
    json.dump(summary, open(os.path.join(folder, 'audits', day, 'panel-summary.json'), 'w'), indent=1)
