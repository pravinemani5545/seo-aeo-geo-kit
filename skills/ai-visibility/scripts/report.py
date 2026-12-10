# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Score a panel run and write audits/<day>/panel-summary.md.

  uv run --quiet report.py <folder> [YYYY-MM-DD] [--compare YYYY-MM-DD] [--json] [--review] [--print-json]

--compare  like for like against an earlier run: only the question and engine pairs asked both times
--json     also write panel-summary.json (what the client reports and monitoring read)
--review   write or update panel-review.csv: one row per answer that names the brand, for a verdict
--print-json  print the summary as JSON and write no files (how the client reports read a run without changing it)

Scores come from the stored answers, so a fix to the rules re-scores old runs the same way.
Every rate carries a 95% interval. Answers to one question are related, so intervals and change
tests resample whole questions (a cluster bootstrap), not single answers.
"""
import argparse, collections, csv, json, math, os, random, re, statistics, sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from panel import cost_rates, host, is_own, latest, name_pattern, names_in, prose  # noqa: E402

VERDICTS = ('recommended', 'mentioned', 'negative', 'not-us')
REVIEW_FIELDS = ['question', 'engine', 'run', 'verdict', 'facts', 'note', 'excerpt']
SOURCE_TYPES = [
    ('Reddit', r'(^|\.)reddit\.com$'),
    ('YouTube', r'(^|\.)(youtube\.com|youtu\.be)$'),
    ('Wikipedia', r'(^|\.)wikipedia\.org$'),
    ('Q&A and forums', r'(^|\.)(quora\.com|stackexchange\.com|stackoverflow\.com)$|^(forum|forums|community|discuss)\.'),
    ('Social and professional networks', r'(^|\.)(linkedin\.com|facebook\.com|instagram\.com|x\.com|twitter\.com|tiktok\.com|medium\.com|substack\.com)$'),
    ('Review sites', r'(^|\.)(g2\.com|capterra\.[a-z.]+|trustpilot\.com|yelp\.[a-z.]+|bbb\.org|glassdoor\.[a-z.]+|tripadvisor\.[a-z.]+|clutch\.co|trustradius\.com|getapp\.com|softwareadvice\.com|sitejabber\.com|producthunt\.com)$'),
    ('Government and education', r'\.(gov|edu|mil)$|\.(gov|edu|ac|gc)\.[a-z]{2}$'),
]
COMMUNITY = ('Reddit', 'YouTube', 'Q&A and forums')
ENGINE_NAMES = {'chatgpt': 'ChatGPT', 'aimode': 'Google AI Mode', 'perplexity': 'Perplexity', 'gemini': 'Gemini', 'claude': 'Claude'}


# ---------------------------------------------------------------- loading and scoring

def panel_days(folder):
    audits = os.path.join(folder, 'audits')
    if not os.path.isdir(audits):
        return []
    return sorted(d for d in os.listdir(audits) if os.path.exists(os.path.join(audits, d, 'panel-raw.jsonl')))


def load(folder, day):
    rows = latest(json.loads(line) for line in open(os.path.join(folder, 'audits', day, 'panel-raw.jsonl'), encoding='utf-8'))
    for r in rows:              # prompts.csv may leave these columns out
        r['group'] = r.get('group') or 'core'
        r['intent'] = r.get('intent') or ''
    return rows


def listing_is_ours(entry, names, own):
    """Is this map-pack listing our business? Its site decides when Google gives one. Without a site,
    the listing's name must be one of ours exactly, or one of ours followed by a separator
    ("Acme Dental - Springfield"), so "Acme Roofing Supplies" is not taken for "Acme"."""
    if entry.get('domain'):
        return is_own(entry['domain'], own)
    title = (entry.get('title') or '').strip().casefold()
    for name in names:
        n = name.strip().casefold()
        if n and (title == n or (title.startswith(n) and re.match(r'\s*[-|,:(/\u2013\u2014\u00b7]', title[len(n):]))):
            return True
    return False


def first_offset(body, name):
    m = name_pattern(name).search(body)
    return m.start() if m else None


def score(rows, cfg):
    """Re-score every stored answer with today's rules and brand.json."""
    names, comps, own = cfg.get('any_names') or [], list(cfg.get('competitors') or {}), cfg.get('own_domains') or []
    protect, own_names = names + comps, {n.lower() for n in names}
    for r in rows:
        text = r.get('text') or ''
        r['mentioned'] = names_in(text, names, protect)
        r['competitors'] = names_in(text, comps, protect)
        r['cited'] = [u for u in r.get('sources') or [] if is_own(host(u), own)]
        r['cited'] += ['name:' + s for s in r.get('source_names') or [] if s.lower() in own_names]
        r['hosts'] = list(dict.fromkeys(host(u) for u in r.get('sources') or []))
        r['position'] = None
        if r['mentioned']:  # where we first appear among the tracked brands in this answer
            body = prose(text, protect)
            ours = min(o for o in (first_offset(body, n) for n in r['mentioned']) if o is not None)
            r['position'] = 1 + sum(1 for c in r['competitors'] if (first_offset(body, c) or 0) < ours)
    return rows


def split(rows):
    """(scored assistant answers, branded ones, Google results rows, failed rows)."""
    assistants = [r for r in rows if r['engine'] != 'aio']
    ok = [r for r in assistants if not r.get('error') and (r.get('text') or '').strip()]
    failed = [r for r in assistants if r not in ok] + [r for r in rows if r['engine'] == 'aio' and r.get('error')]
    vis = [r for r in ok if r.get('intent') != 'branded']
    branded = [r for r in ok if r.get('intent') == 'branded']
    google = [r for r in rows if r['engine'] == 'aio' and not r.get('error') and r.get('intent') != 'branded']
    return vis, branded, google, failed


# ---------------------------------------------------------------- statistics

def bootstrap(vectors, stat, draws=2000, seed=20260101):
    """95% percentile interval of `stat` over resampled questions. `vectors` holds one summed vector per question."""
    if len(vectors) < 2:
        return None
    rnd, m, width, out = random.Random(seed), len(vectors), len(vectors[0]), []
    for _ in range(draws):
        total = [0.0] * width
        for _ in range(m):
            v = vectors[rnd.randrange(m)]
            for i in range(width):
                total[i] += v[i]
        s = stat(total)
        if s is not None:
            out.append(s)
    if not out:
        return None
    out.sort()
    return out[int(0.025 * (len(out) - 1))], out[math.ceil(0.975 * (len(out) - 1))]


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    centre, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def by_question(rows, vector):
    out = {}
    for r in rows:
        v, cur = vector(r), out.get(r['question'])
        out[r['question']] = v if cur is None else [a + b for a, b in zip(cur, v)]
    return list(out.values())


def rate(rows, test):
    """{k, n, low, high} for the share of answers passing `test`, with a 95% interval."""
    k, n = sum(1 for r in rows if test(r)), len(rows)
    out = {'k': k, 'n': n, 'low': None, 'high': None}
    if not n:
        return out
    vectors = by_question(rows, lambda r: [1 if test(r) else 0, 1])
    ci = bootstrap(vectors, lambda t: t[0] / t[1] if t[1] else None)
    if ci is None or k in (0, n) or ci[0] == ci[1]:
        # all-or-nothing samples leave the bootstrap nothing to resample: use Wilson, with questions as the sample size
        m = len(vectors)
        ci = wilson(round(k / n * m), m)
    out['low'], out['high'] = round(ci[0], 4), round(ci[1], 4)
    return out


def share_of_voice(rows):
    """Answers naming us / (those + answers naming each tracked competitor), with a 95% interval."""
    comp = collections.Counter(c for r in rows for c in set(r['competitors']))
    ours, theirs = sum(1 for r in rows if r['mentioned']), sum(comp.values())
    out = {'definition': 'non-branded answers naming us / (those + answers naming each tracked competitor)',
           'ours': ours, 'competitors': dict(top(comp)), 'value': None, 'low': None, 'high': None}
    if ours + theirs:
        out['value'] = round(ours / (ours + theirs), 4)
        ci = bootstrap(by_question(rows, lambda r: [1 if r['mentioned'] else 0, len(set(r['competitors']))]),
                       lambda t: t[0] / (t[0] + t[1]) if t[0] + t[1] else None)
        if ci:
            out['low'], out['high'] = round(ci[0], 4), round(ci[1], 4)
    return out


def change(now, then, test):
    """Paired change in a rate between two runs, over the question and engine pairs asked both times."""
    pairs = {(r['question'], r['engine']) for r in now} & {(r['question'], r['engine']) for r in then}
    a = [r for r in now if (r['question'], r['engine']) in pairs]
    b = [r for r in then if (r['question'], r['engine']) in pairs]
    out = {'pairs': len(pairs), 'now': {'k': sum(1 for r in a if test(r)), 'n': len(a)},
           'then': {'k': sum(1 for r in b if test(r)), 'n': len(b)}, 'diff': None, 'low': None, 'high': None, 'verdict': 'no data'}
    if not a or not b:
        return out
    vec = {}
    for r in a:
        v = vec.setdefault(r['question'], [0, 0, 0, 0]); v[0] += 1 if test(r) else 0; v[1] += 1
    for r in b:
        v = vec.setdefault(r['question'], [0, 0, 0, 0]); v[2] += 1 if test(r) else 0; v[3] += 1
    stat = lambda t: t[0] / t[1] - t[2] / t[3] if t[1] and t[3] else None  # noqa: E731
    out['diff'] = round(out['now']['k'] / len(a) - out['then']['k'] / len(b), 4)
    ci = bootstrap(list(vec.values()), stat)
    if ci is None or len(vec) < 5:
        out['verdict'] = 'too few questions to tell'
        return out
    out['low'], out['high'] = round(ci[0], 4), round(ci[1], 4)
    if out['diff'] == 0 and ci[0] == ci[1] == 0:
        out['verdict'] = 'no change'
    else:
        out['verdict'] = 'likely real' if ci[0] > 0 or ci[1] < 0 else 'within noise'
    return out


def variance_parts(rows, test):
    """Between-question and within-question variance of a yes/no outcome (one-way random effects, method of moments)."""
    by = collections.defaultdict(list)
    for r in rows:
        by[r['question']].append(1 if test(r) else 0)
    groups = [g for g in by.values() if g]
    m, total = len(groups), sum(len(g) for g in groups)
    if m < 5 or total <= m:
        return None
    grand = sum(map(sum, groups)) / total
    ssb = sum(len(g) * (sum(g) / len(g) - grand) ** 2 for g in groups)
    ssw = sum(sum((x - sum(g) / len(g)) ** 2 for x in g) for g in groups)
    msb, msw = ssb / (m - 1), ssw / (total - m)
    n0 = (total - sum(len(g) ** 2 for g in groups) / total) / (m - 1)
    return {'between': max(0.0, (msb - msw) / n0), 'within': msw, 'questions': m, 'per_question': total / m}


def precision(rows, named, folder):
    """How exact the named rate is, and what sample would make it tighter."""
    parts = variance_parts(rows, lambda r: r['mentioned'])
    if not parts or named['low'] is None:
        return None
    half = (named['high'] - named['low']) / 2
    engines = sorted({r['engine'] for r in rows})
    rates, _ = cost_rates(folder)
    per_question_cost = sum(rates.get(e, 0) for e in engines)
    need = lambda h, runs: math.ceil(1.96 ** 2 * (parts['between'] + parts['within'] / (len(engines) * runs)) / h ** 2)  # noqa: E731
    # two separate runs differ significantly only beyond 1.96 * sqrt(2) standard errors, about 1.4 half-widths
    return {'half_width': round(half, 4), 'noise_between_runs': round(1.41 * half, 4), 'questions': parts['questions'],
            'engines': engines, 'cost_per_question': round(per_question_cost, 4),
            'plans': [{'within': h, 'questions_1_run': need(h, 1), 'questions_3_runs': need(h, 3),
                       'cost_1_run': round(need(h, 1) * per_question_cost, 2),
                       'cost_3_runs': round(need(h, 3) * per_question_cost * 3, 2)} for h in (0.10, 0.05)]}


# ---------------------------------------------------------------- sources

def source_type(h, own, competitor_hosts):
    if is_own(h, own):
        return 'Our site'
    if is_own(h, competitor_hosts):
        return 'Competitors'
    for label, pattern in SOURCE_TYPES:
        if re.search(pattern, h):
            return label
    return 'Other sites'


def clean_url(u):
    p = urlparse(u)
    query = '?' + p.query if 'youtube.' in p.netloc and p.query.startswith('v=') else ''
    return re.sub(r'^www\.', '', p.netloc.lower()) + p.path.rstrip('/') + query.split('&')[0]


def sources_summary(vis, google, cfg):
    own = cfg.get('own_domains') or []
    comp_hosts = [d.split('/')[0] for ds in (cfg.get('competitors') or {}).values() for d in ds]
    types, threads = collections.Counter(), {}
    with_sources = [r for r in vis if r.get('sources')]
    for r in with_sources:
        for kind in {source_type(host(u), own, comp_hosts) for u in r['sources']}:
            types[kind] += 1
        # a bare domain (Gemini's links resolve no further) names no thread, so it is left out
        for u in {clean_url(u) for u in r['sources']
                  if source_type(host(u), own, comp_hosts) in COMMUNITY and urlparse(u).path.strip('/')}:
            t = threads.setdefault(u, {'url': u, 'answers': 0, 'engines': set(), 'question': r['question']})
            t['answers'] += 1
            t['engines'].add(r['engine'])
    for r in google:  # the forum threads Google itself shows for the question
        for f in (r.get('serp') or {}).get('forums') or []:
            u = clean_url(f['url'])
            t = threads.setdefault(u, {'url': u, 'answers': 0, 'engines': set(), 'question': r['question']})
            t['engines'].add('google results')
    top = sorted(threads.values(), key=lambda t: (-t['answers'], -len(t['engines']), t['url']))[:20]
    order = ['Our site', 'Competitors'] + [label for label, _ in SOURCE_TYPES] + ['Other sites']
    return {'answers_with_sources': len(with_sources), 'by_type': {k: types[k] for k in order if types[k]},
            'threads': [dict(t, engines=sorted(t['engines'])) for t in top]}


def google_summary(google, cfg):
    """Google's results for the tracked questions: AI Overviews, our rank, snippets, People Also Ask."""
    if not google:
        return None
    own = cfg.get('own_domains') or []
    own_names = {n.lower() for n in cfg.get('any_names') or []}
    shown = [r for r in google if (r.get('serp') or {}).get('aio')]
    ranks = [(r.get('serp') or {}).get('own_rank') for r in google]
    snippets = [(r.get('serp') or {}).get('featured_snippet') for r in google]
    instead = collections.Counter()
    for r in shown:
        for h in {host(u) for u in r.get('sources') or []}:
            if not is_own(h, own):
                instead[h] += 1
        for s in set(r.get('source_names') or []):
            if s.lower() not in own_names:
                instead[s] += 1
    paa = collections.Counter(q for r in google for q in set((r.get('serp') or {}).get('paa') or []))
    # The map pack (Google's box of local businesses). A business is ours when its site is ours or its
    # name is one of our names. Runs stored before 1.1 kept only the business names.
    names = cfg.get('any_names') or []
    in_pack, pack_others = {}, collections.Counter()           # id(row) -> are we in its map pack
    for r in google:
        entries = [e if isinstance(e, dict) else {'title': e, 'domain': None} for e in (r.get('serp') or {}).get('local_pack') or []]
        if not entries:
            continue
        ours = [e for e in entries if listing_is_ours(e, names, own)]
        in_pack[id(r)] = bool(ours)
        pack_others.update(e['title'] for e in entries if e not in ours and e.get('title'))
    with_pack = [r for r in google if id(r) in in_pack]
    local = {'shown': rate(google, lambda r: id(r) in in_pack), 'ours': rate(with_pack, lambda r: in_pack[id(r)]),
             'listed_instead': dict(top(pack_others, 8))} if with_pack else None
    return {'questions': len({r['question'] for r in google}), 'rows': len(google), 'local_pack': local,
            'shown': rate(google, lambda r: (r.get('serp') or {}).get('aio')),
            'named': rate(shown, lambda r: r['mentioned']), 'cited': rate(shown, lambda r: r['cited']),
            'own_top3': sum(1 for x in ranks if x and x <= 3), 'own_top10': sum(1 for x in ranks if x and x <= 10),
            'featured_snippets': sum(1 for s in snippets if s),
            'own_featured_snippets': sum(1 for s in snippets if s and is_own(s, own)),
            'cited_instead': dict(top(instead, 12)), 'people_also_ask': [q for q, _ in top(paa, 12)],
            'not_shown_for': sorted({r['question'] for r in google} - {r['question'] for r in shown})}


# ---------------------------------------------------------------- review

def top(counter, n=None):
    """Most frequent first; ties in alphabetical order, so two runs on the same data read the same."""
    return sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0])))[:n]


def review_key(r):
    return (r['question'], r['engine'], str(r.get('run', 0)))


def read_review(path):
    if not os.path.exists(path):
        return {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        return {(row['question'], row['engine'], row.get('run') or '0'): row for row in csv.DictReader(f)}


def write_review(path, named_rows, cfg):
    """One row per answer naming us, keeping any verdict already entered."""
    names, protect = cfg.get('any_names') or [], (cfg.get('any_names') or []) + list(cfg.get('competitors') or {})
    old, rows = read_review(path), []
    for r in named_rows:
        body = re.sub(r'\s+', ' ', prose(r.get('text') or '', protect))
        at = min(o for o in (first_offset(body, n) for n in names) if o is not None)
        prev = old.get(review_key(r), {})
        rows.append({'question': r['question'], 'engine': r['engine'], 'run': r.get('run', 0),
                     'verdict': prev.get('verdict', ''), 'facts': prev.get('facts', ''), 'note': prev.get('note', ''),
                     'excerpt': body[max(0, at - 300):at + 900].strip()})
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=REVIEW_FIELDS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return len(rows), sum(1 for r in rows if r['verdict'])


def apply_review(rows, review):
    for r in rows:
        row = review.get(review_key(r), {})
        verdict = (row.get('verdict') or '').strip().lower()
        r['verdict'] = verdict if verdict in VERDICTS else ''
        r['facts'] = (row.get('facts') or '').strip().lower()
        r['review_note'] = (row.get('note') or '').strip()


def review_summary(vis, google, branded=()):
    named = [r for r in vis + list(branded) + google if r['mentioned']]
    if not any(r.get('verdict') for r in named):
        return None
    assistants = [r for r in vis if r['mentioned']]
    done = [r for r in assistants if r['verdict']]
    out = {'named': len(assistants), 'reviewed': len(done),
           'verdicts': dict(collections.Counter(r['verdict'] for r in done)),
           'wrong_facts': [{'question': r['question'], 'engine': r['engine'], 'note': r['review_note']}
                           for r in named if r.get('facts') == 'wrong'],
           'recommended': None}
    if len(done) == len(assistants):  # only a complete review gives a rate
        out['recommended'] = rate(vis, lambda r: r.get('verdict') == 'recommended')
    return out


# ---------------------------------------------------------------- formatting

def pct(k, n):
    return f'{k}/{n} ({100 * k / n:.0f}%)' if n else '-'


def span(low, high, points=False):
    if low is None:
        return '-'
    return f'{100 * low:+.0f} to {100 * high:+.0f} pts' if points else f'{100 * low:.0f}% to {100 * high:.0f}%'


def with_interval(r):
    if not r['n']:
        return '-'
    return f"{r['k']} of {r['n']} ({100 * r['k'] / r['n']:.0f}%; 95% interval {span(r['low'], r['high'])})"


def table(out, title, vis, key, intervals=False):
    head = ['', 'Answers', 'Named', 'Cited as a source'] if not intervals else \
        ['', 'Answers', 'Named', '95% interval', 'Cited as a source', '95% interval']
    out += [f'## {title}', '', '| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    groups = collections.defaultdict(list)
    for r in vis:
        groups[key(r)].append(r)
    for k in sorted(groups):
        g = groups[k]
        n, c = rate(g, lambda r: r['mentioned']), rate(g, lambda r: r['cited'])
        cells = [k, len(g), pct(n['k'], n['n']), pct(c['k'], c['n'])] if not intervals else \
            [k, len(g), pct(n['k'], n['n']), span(n['low'], n['high']), pct(c['k'], c['n']), span(c['low'], c['high'])]
        out.append('| ' + ' | '.join(str(x) for x in cells) + ' |')
    out.append('')


def grouped(vis, key):
    out = {}
    for k in sorted({key(r) for r in vis}):
        g = [r for r in vis if key(r) == k]
        n, c = rate(g, lambda r: r['mentioned']), rate(g, lambda r: r['cited'])
        out[k] = {'answers': len(g), 'named': n['k'], 'cited': c['k'],
                  'named_interval': [n['low'], n['high']], 'cited_interval': [c['low'], c['high']]}
    return out


# ---------------------------------------------------------------- the report

def build(folder, day, cmp_day, cfg, do_review):
    rows = score(load(folder, day), cfg)
    vis, branded, google, failed = split(rows)
    review_file = os.path.join(folder, 'audits', day, 'panel-review.csv')
    # Branded answers ("is <brand> legit") are where wrong facts about the business turn up, so they are
    # reviewed too. They still never count toward the visibility rates.
    review_written = write_review(review_file, [r for r in vis + branded + google if r['mentioned']], cfg) if do_review else None
    apply_review(rows, read_review(review_file))

    named, cited = rate(vis, lambda r: r['mentioned']), rate(vis, lambda r: r['cited'])
    sov = share_of_voice(vis)
    positions = [r['position'] for r in vis if r['position']]
    assistants = [r for r in rows if r['engine'] != 'aio']
    out = [f'# AI visibility, {day}', '',
           f'{len(assistants)} assistant answers, {len([r for r in failed if r["engine"] != "aio"])} empty or failed, '
           f'{len(vis)} non-branded answers scored.'
           + (f' Google results checked for {len({r["question"] for r in google})} questions.' if google else ''), '']

    out += [f"Market: {cfg.get('country') or 'not set'}, language {cfg.get('language_code') or 'en'}. Each question was asked with no "
            "account and no history, from that one country. Real users' answers differ, so read every rate with its interval.", '']

    # Headline
    out += ['## Headline', '']
    if vis:
        out += [f'- Named in {with_interval(named)}.', f'- A brand page cited in {with_interval(cited)}.']
        if sov['value'] is not None:
            out.append(f"- Share of voice {100 * sov['value']:.0f}% (95% interval {span(sov['low'], sov['high'])}): "
                       'answers naming us against answers naming each tracked competitor.')
        if positions:
            out.append(f'- When named, first among the tracked brands in {sum(1 for p in positions if p == 1)} of '
                       f'{len(positions)} answers; median position {statistics.median(positions):g}.')
    else:
        out.append('- No scored answers yet.')
    reviewed = review_summary(vis, google, branded)
    if reviewed:
        verdicts = ', '.join(f'{v} {n}' for v, n in sorted(reviewed['verdicts'].items()))
        line = f"- Reviewed {reviewed['reviewed']} of the {reviewed['named']} scored assistant answers that name us: {verdicts}."
        if reviewed['recommended']:
            line += f" Recommended in {with_interval(reviewed['recommended'])}."
        out.append(line)
    out += ['', 'Intervals resample whole questions, because answers to one question are related. '
                'One run is noisy: see "How precise is this".', '']

    # Change since the earlier run
    compare = None
    if cmp_day:
        old_vis = split(score(load(folder, cmp_day), cfg))[0]
        compare = {'day': cmp_day}
        out += [f'## Change since {cmp_day}', '']
        for label, test in (('named', lambda r: r['mentioned']), ('cited', lambda r: r['cited'])):
            overall = change(vis, old_vis, test)
            compare[label] = overall
            compare['pairs'] = overall['pairs']
            out += [f'**{label.capitalize()}** ({overall["pairs"]} question and engine pairs asked both times)', '',
                    '| | Then | Now | Change | 95% interval | Verdict |', '|---|---|---|---|---|---|']
            scopes = [('All', vis, old_vis)]
            scopes += [(g, [r for r in vis if r['group'] == g], [r for r in old_vis if r['group'] == g])
                       for g in sorted({r['group'] for r in vis}) if len({r['group'] for r in vis}) > 1]
            scopes += [(ENGINE_NAMES.get(e, e), [r for r in vis if r['engine'] == e], [r for r in old_vis if r['engine'] == e])
                       for e in sorted({r['engine'] for r in vis})]
            for name, a, b in scopes:
                c = overall if name == 'All' else change(a, b, test)
                if not c['pairs']:
                    continue
                diff = '-' if c['diff'] is None else f"{100 * c['diff']:+.0f} pts"
                out.append(f"| {name} | {pct(c['then']['k'], c['then']['n'])} | {pct(c['now']['k'], c['now']['n'])} | {diff} | "
                           f"{span(c['low'], c['high'], points=True)} | {c['verdict']} |")
            out.append('')
        compare['then'] = {'answers': compare['named']['then']['n'], 'named': compare['named']['then']['k'],
                           'cited': compare['cited']['then']['k']}
        compare['now'] = {'answers': compare['named']['now']['n'], 'named': compare['named']['now']['k'],
                          'cited': compare['cited']['now']['k']}
        out += ['"Likely real" means the 95% interval of the change excludes zero. Confirm it on the next run '
                'before calling it a trend.', '']

    table(out, 'By section', vis, lambda r: r['group'], intervals=True)
    table(out, 'By engine', vis, lambda r: r['engine'], intervals=True)
    table(out, 'By section and engine', vis, lambda r: f"{r['group']} / {r['engine']}")
    table(out, 'By section and intent', vis, lambda r: f"{r['group']} / {r['intent']}")

    # Google's results for the same questions (AEO)
    aeo = google_summary(google, cfg)
    if aeo:
        out += ['## Google AI Overviews and results', '',
                f"- An AI Overview shows for {with_interval(aeo['shown'])} of the tracked questions.",
                f"- When one shows, it names us in {with_interval(aeo['named'])} and cites our pages in {with_interval(aeo['cited'])}.",
                f"- Our organic rank: top 3 for {aeo['own_top3']} of {aeo['rows']}, top 10 for {aeo['own_top10']}.",
                f"- Featured snippets: {aeo['featured_snippets']} shown, {aeo['own_featured_snippets']} ours."]
        if aeo['cited_instead']:
            out.append('- Cited in AI Overviews most often: ' + ', '.join(f'{k} {v}' for k, v in aeo['cited_instead'].items()) + '.')
        if aeo.get('local_pack'):
            pack = aeo['local_pack']
            out.append(f"- A map pack of local businesses shows for {with_interval(pack['shown'])} of the tracked questions, "
                       f"and lists us in {with_interval(pack['ours'])} of those.")
            if pack['listed_instead']:
                out.append('- Listed in those map packs most often: ' + ', '.join(f'{k} {v}' for k, v in pack['listed_instead'].items()) + '.')
        if aeo['not_shown_for']:
            out.append(f"- No AI Overview for: {'; '.join(aeo['not_shown_for'][:8])}.")
        if aeo['people_also_ask']:
            out += ['', 'People Also Ask on these results (content ideas):', ''] + [f'- {q}' for q in aeo['people_also_ask']]
        out.append('')

    out += ['## Questions where we are cited or named', '']
    by = collections.defaultdict(list)
    for r in vis:
        if r['cited'] or r['mentioned']:
            by[(r['group'], r['question'])].append(r)
    for (g, q), rs in sorted(by.items()):
        pages = sorted({clean_url(u) for r in rs for u in r['cited'] if not u.startswith('name:')})
        out.append(f'- [{g}] {q}: ' + ', '.join(sorted({r['engine'] + (' NAMED' if r['mentioned'] else ' cited') for r in rs}))
                   + (' | ' + ', '.join(pages[:3]) if pages else ''))

    out += ['', '## Who gets named instead (best-of questions)', '']
    for g in sorted({r['group'] for r in vis}):
        best = [r for r in vis if r['group'] == g and r['intent'] == 'best-of']
        c = collections.Counter(x for r in best for x in r['competitors'])
        out.append(f'- {g} ({len(best)} answers): ' + ', '.join(f'{k} {v}' for k, v in top(c, 8)))

    out += ['', '## Sources engines use (answers that cite the site)', '']
    for g in sorted({r['group'] for r in vis}):
        c = collections.Counter(h for r in vis if r['group'] == g for h in set(r['hosts']))
        out.append(f'- {g}: ' + ', '.join(f'{k} {v}' for k, v in top(c, 22)))

    sources = sources_summary(vis, google, cfg)
    if sources['by_type']:
        out += ['', '## Sources by type', '', f"Of {sources['answers_with_sources']} answers that list sources:", '',
                '| Type | Answers citing it | Share |', '|---|---|---|']
        out += [f"| {k} | {v} | {100 * v / sources['answers_with_sources']:.0f}% |" for k, v in sources['by_type'].items()]
    if sources['threads']:
        out += ['', '## Threads and videos the engines cite', '',
                'Community pages behind the answers. Join them with a named, disclosed account, or not at all.', '']
        out += [f"- {t['url']}: " + (f"{t['answers']} answer(s), " if t['answers'] else "shown ") + f"{'in ' if not t['answers'] else ''}"
                f"{', '.join(t['engines'])}. Question: {t['question']}"
                for t in sources['threads']]

    fanout = collections.Counter(q for r in vis for q in r.get('fanout') or [])
    if fanout:
        out += ['', '## What ChatGPT searched for', '',
                'The searches ChatGPT ran before answering. Pages that match them are the ones it reads.', '']
        out += [f'- {q}' + (f' ({n} times)' if n > 1 else '') for q, n in top(fanout, 20)]

    out += ['', '## Branded questions (never counted above)', '']
    for r in branded:
        out.append(f"- {r['engine']} | {r['question']} | named {r['mentioned'][:2]} | own pages cited {len(r['cited'])} | "
                   f"{', '.join(r['hosts'][:6])}")

    # Consistency when the panel was asked more than once
    consistency = None
    if any(r.get('run', 0) > 0 for r in vis):
        per = collections.defaultdict(list)
        for r in vis:
            per[(r['question'], r['engine'])].append(bool(r['mentioned']))
        multi = [v for v in per.values() if len(v) > 1]
        consistency = {'pairs': len(multi), 'always': sum(all(v) for v in multi),
                       'sometimes': sum(any(v) and not all(v) for v in multi), 'never': sum(not any(v) for v in multi)}
        out += ['', '## Consistency across runs', '',
                f"Of {consistency['pairs']} question and engine pairs asked more than once: named every time "
                f"{consistency['always']}, some of the time {consistency['sometimes']}, never {consistency['never']}."]

    exact = precision(vis, named, folder)
    if exact:
        out += ['', '## How precise is this', '',
                f"- This run puts the named rate within about ±{100 * exact['half_width']:.0f} points "
                f"({exact['questions']} questions, {len(exact['engines'])} engines).",
                f"- Between two separate runs, a move of less than about {100 * exact['noise_between_runs']:.0f} points is noise. "
                'Comparing the same questions run to run (--compare) can confirm smaller moves.', '',
                '| To know the named rate within | Questions, asked once | Cost per run | Questions, asked 3 times | Cost per run |',
                '|---|---|---|---|---|']
        out += [f"| ±{100 * p['within']:.0f} points | {p['questions_1_run']} | ${p['cost_1_run']:.2f} | "
                f"{p['questions_3_runs']} | ${p['cost_3_runs']:.2f} |" for p in exact['plans']]
        out += ['', 'Estimates from how much answers varied between and within questions in this run; they are rough with few questions.']

    if reviewed and reviewed['wrong_facts']:
        out += ['', '## Answers with wrong facts about us', '']
        out += [f"- {w['engine']} | {w['question']} | {w['note']}" for w in reviewed['wrong_facts']]
    if review_written:
        out += ['', f'Review file: panel-review.csv has {review_written[0]} answers that name us (scored assistant answers, answers '
                    f'to the branded questions and Google\'s AI Overviews); {review_written[1]} have a verdict.']

    if failed:
        reasons = collections.Counter((r['engine'], (r.get('error') or 'empty answer')[:80]) for r in failed)
        out += ['', '## Failed answers', ''] + [f'- {e}: {reason} ({n})' for (e, reason), n in top(reasons)]

    summary = {
        'day': day, 'total_rows': len(rows), 'failed': len(failed), 'answers': len(vis),
        'named': named['k'], 'cited': cited['k'],
        'named_interval': [named['low'], named['high']], 'cited_interval': [cited['low'], cited['high']],
        'by_engine': grouped(vis, lambda r: r['engine']), 'by_group': grouped(vis, lambda r: r['group']),
        'by_intent': grouped(vis, lambda r: r['intent']), 'share_of_voice': sov,
        'position': {'answers': len(positions), 'first': sum(1 for p in positions if p == 1),
                     'median': statistics.median(positions) if positions else None},
        'top_sources': dict(collections.Counter(h for r in vis for h in set(r['hosts'])).most_common(20)),
        'sources': sources, 'fanout': [q for q, _ in top(fanout, 20)], 'google': aeo,
        'review': reviewed, 'consistency': consistency, 'precision': exact,
        'cost': round(sum(r.get('cost') or 0 for r in rows), 4),
    }
    if compare:
        summary['compare'] = compare
    return '\n'.join(out) + '\n', summary


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('folder')
    ap.add_argument('day', nargs='?', help='the run to score (default: the latest)')
    ap.add_argument('--compare', metavar='YYYY-MM-DD', help='an earlier run to compare with')
    ap.add_argument('--json', action='store_true', help='also write panel-summary.json')
    ap.add_argument('--print-json', action='store_true',
                    help='print the summary as JSON and write no files (how reports read a run without changing it)')
    ap.add_argument('--review', action='store_true', help='write or update panel-review.csv')
    ap.add_argument('--answers', metavar='TEXT', help='print every stored answer whose question contains TEXT, in full, and write nothing')
    a = ap.parse_args()
    days = panel_days(a.folder)
    if not days:
        sys.exit(f'No panel runs in {os.path.join(a.folder, "audits")}: run panel.py first')
    day = a.day or days[-1]
    for d in (day, a.compare):
        if d and d not in days:
            sys.exit(f'No panel run for {d}. Runs: {", ".join(days)}')
    cfg = json.load(open(os.path.join(a.folder, 'brand.json'), encoding='utf-8'))
    if a.answers:
        for r in load(a.folder, day):
            if a.answers.lower() in r['question'].lower() and (r.get('text') or '').strip():
                print(f"## {r['engine']} | {r['question']}\n\n{r['text'].strip()}\n\nSources: {', '.join(r.get('sources') or []) or 'none'}\n")
        return
    text, summary = build(a.folder, day, a.compare, cfg, a.review and not a.print_json)
    if a.print_json:
        print(json.dumps(summary))
        return
    out = os.path.join(a.folder, 'audits', day)
    open(os.path.join(out, 'panel-summary.md'), 'w', encoding='utf-8').write(text)
    if a.json:
        json.dump(summary, open(os.path.join(out, 'panel-summary.json'), 'w', encoding='utf-8'), indent=1)
    print(text)


if __name__ == '__main__':
    main()
