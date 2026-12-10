# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""AI visibility panel: ask buyer questions to AI engines and record who is named and cited.

  uv run --quiet panel.py <folder> [--engines chatgpt,aimode,perplexity,gemini,aio]
                                                     [--runs 1] [--group NAME] [--limit N] [--dry-run] [--max-usd 3]

Engines
  chatgpt     ChatGPT with search (DataForSEO's ChatGPT reader, through its queue)
  aimode      Google AI Mode
  perplexity  Perplexity (an API answer with web search)
  gemini      Gemini (an API answer with web search)
  aio         Google's results page for the question: the AI Overview if one shows, our organic rank,
              the featured snippet, People Also Ask and the forum threads Google shows
  claude      Claude with web search. Off by default: it bills Anthropic's rates on top.

<folder> holds
  prompts.csv   question,intent,priority,group      (group is optional: a brand or section)
  brand.json    {"location_code":2840,"language_code":"en","country":"US",
                 "brands":{"health":{"names":["Acme Health"],"domains":["acme.example/health","acmehealth.example"]}, ...},
                 "any_names":["Acme"], "own_domains":["acme.example","acmehealth.example"],
                 "competitors":{"Rival Agency":["rival.example"], ...}}
                Optional: "gemini_model", "perplexity_model", "claude_model".
Writes <folder>/audits/<YYYY-MM-DD>/panel-raw.jsonl (every answer, sources included) and panel.csv.
Questions with intent `branded` are reported apart and never counted in visibility.
Credentials: DATAFORSEO_USERNAME / DATAFORSEO_PASSWORD from the environment or ~/.env (never printed).
Every engine is asked from the same country, with no account and no history.
"""
import argparse, base64, collections, csv, concurrent.futures as cf, datetime as dt, glob, json, os, re, subprocess, sys, time
import urllib.request
from urllib.parse import urlparse

API = 'https://api.dataforseo.com/v3/'
ENGINES = ('chatgpt', 'aimode', 'perplexity', 'gemini', 'aio', 'claude')
DEFAULT_ENGINES = 'chatgpt,aimode,perplexity,gemini,aio'
# USD per answer, measured on real runs in December 2026. A folder's own last run replaces these.
COST = {'chatgpt': 0.0024, 'aimode': 0.004, 'perplexity': 0.006, 'gemini': 0.031, 'aio': 0.004, 'claude': 0.0125}
LLM = {'perplexity': ('perplexity', 'sonar'), 'gemini': ('gemini', 'gemini-3.8-flash'), 'claude': ('claude', 'claude-haiku-5-5')}
# A bare domain in running text. Its last label must be lowercase: scraped answers often lose the space after a
# full stop ("We recommend Acme.They offer..."), and a capital after the dot is a new sentence, not a domain.
DOMAIN = re.compile(r'(?<![\w@-])(?:[A-Za-z0-9-]+\.)+[a-z]{2,}(?![\w-])')
DOMAIN_ONLY = re.compile(r'(?:[a-z0-9-]+\.)+[a-z]{2,}', re.I)


# ---------------------------------------------------------------- DataForSEO

def creds():
    """Basic-auth token for DataForSEO: the environment first, then ~/.env."""
    found = {k: os.environ.get(k, '') for k in ('DATAFORSEO_USERNAME', 'DATAFORSEO_PASSWORD')}
    path = os.path.expanduser('~/.env')
    if not all(found.values()) and os.path.exists(path):
        for line in open(path, encoding='utf-8', errors='ignore'):
            m = re.match(r'(?:export )?(DATAFORSEO_(?:USERNAME|PASSWORD))=(.*)', line.strip())
            if m and not found[m[1]]:
                found[m[1]] = m[2].strip().strip('"').strip("'")
    if not all(found.values()):
        sys.exit('DATAFORSEO_USERNAME / DATAFORSEO_PASSWORD are not set (environment or ~/.env)')
    return base64.b64encode(f"{found['DATAFORSEO_USERNAME']}:{found['DATAFORSEO_PASSWORD']}".encode()).decode()


A = None


def http(path, body=None, timeout=240):
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Basic ' + A, 'Content-Type': 'application/json'},
                                 method='GET' if body is None else 'POST')
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def call(path, body, attempts=3):
    """One live task, retried: DataForSEO returns the odd transient error (40101 on Google results
    most of all) at no charge."""
    err = 'no response'
    for attempt in range(attempts):
        try:
            t = (http(path, body).get('tasks') or [{}])[0]
            if t.get('status_code') == 20000 and t.get('result'):
                return t
            err = f"{t.get('status_code')} {t.get('status_message')}"
        except Exception as e:
            err = repr(e)[:160]
        if attempt < attempts - 1:
            time.sleep(4 * 2 ** attempt)
    return {'error': err, 'cost': 0}


def latest(rows):
    """One row per question, engine and run: a later answer replaces an earlier failed try."""
    out = {}
    for r in rows:
        key = (r['question'], r['engine'], r.get('run', 0))
        if key not in out or not r.get('error') or out[key].get('error'):
            out[key] = r
    return list(out.values())


# ---------------------------------------------------------------- text and sources

def prose(text, protect=()):
    """The answer's own words: images, citation labels, URLs and bare domains removed, so a source
    label is not counted as a recommendation. A name in `protect` survives even when it looks like a domain."""
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', text)               # images: alt text names other companies
    t = re.sub(r'\(\s*\[[^\]]*\]\([^)]*\)[^)]*\)', ' ', t)      # ([label](url)) citations
    t = re.sub(r'\[\[?\d+\]?\]\([^)]*\)', ' ', t)                # [1](url)
    t = re.sub(r'\]\([^)]*\)', ']', t)                             # keep link text, drop target
    t = re.sub(r'https?://\S+', ' ', t)
    t = re.sub(r'\[Highlight (?:start|end)\]', ' ', t)             # Google's emphasis markers in AI Overviews
    keep = {p.lower() for p in protect}
    return DOMAIN.sub(lambda m: m.group(0) if m.group(0).lower() in keep else ' ', t)


# Letters and digits of the scripts that put spaces between words (Latin, Greek, Cyrillic), plus the hyphen.
WORD = 'A-Za-z0-9_\u00c0-\u024f\u0370-\u03ff\u0400-\u04ff-'
CJK = re.compile('[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]')


def name_pattern(name):
    """A case-sensitive whole-word match. Chinese, Japanese and Korean text has no spaces, so a name
    written in those scripts matches anywhere, and other names may sit right against CJK characters."""
    if CJK.search(name):
        return re.compile(re.escape(name))
    return re.compile(f'(?<![{WORD}])' + re.escape(name) + f'(?![{WORD}])')


def names_in(text, names, protect):
    """The names that appear in the answer's own words."""
    body = prose(text, protect)
    return [n for n in names if name_pattern(n).search(body)]


def host(u):
    return re.sub(r'^www\.', '', urlparse(u if '//' in u else '//' + u).netloc.lower())


def is_own(h, own):
    return any(h == d or h.endswith('.' + d) for d in (x.split('/')[0].lower() for x in own))


def real_domain(item):
    """Google wraps result links, so `domain` often reads google.com; the breadcrumb keeps the real site."""
    d = re.sub(r'^www\.', '', (item.get('domain') or '').lower())
    if d and 'google.' not in d:
        return d
    crumb = (item.get('breadcrumb') or '').split(' ')[0]
    h = host(crumb) if crumb.startswith('http') else ''
    return h if h and 'google.' not in h else None


def reference(ref):
    """(url, name) for an AI Overview reference. Google wraps most of these links, and then the
    site is only known from `source`: a domain when it reads like one, else the site's name."""
    u = ref.get('url') or ''
    h = host(u)
    if h and 'google.' not in h:
        return u, None
    source = (ref.get('source') or '').strip()
    bare = re.sub(r'^www\.', '', source.lower())
    if DOMAIN_ONLY.fullmatch(bare):
        return f'https://{bare}/', None
    return None, (source if source and source.lower() != 'google' else None)


# ---------------------------------------------------------------- engines

def ask_aimode(q, cfg):
    t = call('serp/google/ai_mode/live/advanced',
             [{'keyword': q, 'location_code': cfg.get('location_code', 2840), 'language_code': cfg.get('language_code', 'en')}])
    text, src = [], []
    for it in ((t.get('result') or [{}])[0] or {}).get('items') or []:
        text.append(it.get('markdown') or '')
        src += [x.get('url') for x in it.get('references') or [] if x.get('url')]
    return dict(text='\n'.join(text), sources=src, brands=[], cost=t.get('cost') or 0, error=t.get('error'))


def ask_llm(engine, q, cfg):
    se, default_model = LLM[engine]
    body = {'user_prompt': q, 'model_name': cfg.get(f'{engine}_model', default_model), 'max_output_tokens': 2048}
    if engine in ('gemini', 'claude'):
        body['web_search'] = True
    if engine in ('perplexity', 'claude'):
        body['web_search_country_iso_code'] = cfg.get('country', 'US')
    t = call(f'ai_optimization/{se}/llm_responses/live', [body])
    text, src = [], []
    for it in ((t.get('result') or [{}])[0] or {}).get('items') or []:
        for s in it.get('sections') or []:
            text.append(s.get('text') or '')
            for a in s.get('annotations') or []:
                u, title = a.get('url') or '', (a.get('title') or '').strip()
                # Gemini links through a redirect; its title is the source's domain
                if 'vertexaisearch' in u and DOMAIN_ONLY.fullmatch(title):
                    u = 'https://' + title + '/'
                if u:
                    src.append(u)
    return dict(text='\n'.join(text), sources=src, brands=[], cost=t.get('cost') or 0, error=t.get('error'))


def ask_aio(q, cfg):
    """Google's results page: the AI Overview, plus the search features around it."""
    t = call('serp/google/organic/live/advanced',
             [{'keyword': q, 'location_code': cfg.get('location_code', 2840), 'language_code': cfg.get('language_code', 'en'),
               'depth': 10, 'device': 'desktop', 'load_async_ai_overview': True}], attempts=5)
    serp = {'aio': False, 'own_rank': None, 'top': [], 'featured_snippet': None, 'paa': [], 'forums': [], 'local_pack': []}
    text, src, names = [], [], []
    own = cfg.get('own_domains') or []
    for it in ((t.get('result') or [{}])[0] or {}).get('items') or []:
        kind = it.get('type')
        if kind == 'ai_overview':
            serp['aio'] = True
            parts = it.get('items') or []
            text.append(it.get('markdown') or '\n'.join(p.get('markdown') or '' for p in parts))
            for ref in (it.get('references') or []) + [r for p in parts for r in p.get('references') or []]:
                u, name = reference(ref)
                if u and u not in src:
                    src.append(u)
                if name and name not in names:
                    names.append(name)
        elif kind == 'organic':
            d = real_domain(it)
            serp['top'].append(d or '?')
            if d and is_own(d, own) and serp['own_rank'] is None:
                serp['own_rank'] = it.get('rank_group')
            if it.get('is_featured_snippet') and not serp['featured_snippet']:
                serp['featured_snippet'] = d or '?'
        elif kind == 'featured_snippet':
            serp['featured_snippet'] = real_domain(it) or '?'
        elif kind == 'people_also_ask':
            serp['paa'] += [p.get('title') for p in it.get('items') or [] if p.get('title')]
        elif kind == 'discussions_and_forums':
            serp['forums'] += [{'title': p.get('title'), 'url': p.get('url'), 'source': p.get('source')}
                               for p in it.get('items') or [] if p.get('url')]
        elif kind == 'local_pack' and it.get('title'):       # one item per business in the map pack
            serp['local_pack'].append({'title': it['title'], 'domain': real_domain(it)})
    return dict(text='\n'.join(text), sources=src, source_names=names, serp=serp, brands=[],
                cost=t.get('cost') or 0, error=t.get('error'))


QUEUE = [None]


def chatgpt_queue(questions, cfg):
    """The ChatGPT reader takes about a minute a question live; the queue answers hundreds in parallel, cheaper."""
    ids, cost = {}, {}
    for i in range(0, len(questions), 90):
        part = questions[i:i + 90]
        d = http('ai_optimization/chat_gpt/llm_scraper/task_post',
                 [{'keyword': q, 'location_code': cfg.get('location_code', 2840),
                   'language_code': cfg.get('language_code', 'en'), 'priority': 2} for q in part])
        for q, t in zip(part, d.get('tasks') or []):
            if t.get('id'):
                ids.setdefault(q, []).append(t['id'])
                cost[t['id']] = t.get('cost') or 0
    print(f'queued {sum(map(len, ids.values()))} ChatGPT questions', flush=True)

    def fetch(q):
        tid = ids[q].pop() if ids.get(q) else None
        if not tid:
            return {'error': 'not queued', 'cost': 0}
        for _ in range(120):
            try:
                t = (http('ai_optimization/chat_gpt/llm_scraper/task_get/advanced/' + tid).get('tasks') or [{}])[0]
                if t.get('status_code') == 20000 and t.get('result'):
                    return dict(t, cost=cost[tid])
                if t.get('status_code') not in (40601, 40602, 20100):
                    return {'error': f"{t.get('status_code')} {t.get('status_message')}", 'cost': cost[tid]}
            except Exception:
                pass
            time.sleep(15)
        return {'error': 'timed out in the queue', 'cost': cost[tid]}
    return fetch


def ask_chatgpt(q, cfg):
    t = QUEUE[0](q)
    r = (t.get('result') or [{}])[0] or {}
    return dict(text=r.get('markdown') or '', sources=[s.get('url') for s in r.get('sources') or [] if s.get('url')],
                brands=[b.get('title') for b in r.get('brand_entities') or [] if b.get('title')],
                fanout=r.get('fan_out_queries') or [], cost=t.get('cost') or 0, error=t.get('error'))


def ask(engine, q, cfg):
    """Returns {text, sources:[url], brands:[name], cost, error} plus engine-specific extras."""
    if engine == 'chatgpt':
        return ask_chatgpt(q, cfg)
    if engine == 'aimode':
        return ask_aimode(q, cfg)
    if engine == 'aio':
        return ask_aio(q, cfg)
    return ask_llm(engine, q, cfg)


# ---------------------------------------------------------------- costs

def cost_rates(folder):
    """USD per answer by engine: from this folder's latest run where there is one, else the defaults."""
    rates, basis = dict(COST), 'default rates'
    runs = sorted(glob.glob(os.path.join(folder, 'audits', '*', 'panel-raw.jsonl')))
    if runs:
        seen = collections.defaultdict(list)
        for line in open(runs[-1], encoding='utf-8'):
            d = json.loads(line)
            if not d.get('error'):
                seen[d['engine']].append(d.get('cost') or 0)
        for engine, costs in seen.items():
            rates[engine] = sum(costs) / len(costs)
        basis = f"rates from the {os.path.basename(os.path.dirname(runs[-1]))} run"
    return rates, basis


def estimate(folder, jobs):
    rates, basis = cost_rates(folder)
    per_engine = collections.Counter(engine for _, engine, _ in jobs)
    total = sum(n * rates[e] for e, n in per_engine.items())
    detail = ', '.join(f'{e} {n} x ${rates[e]:.4f}' for e, n in per_engine.items())
    return total, f'estimate ${total:.2f} ({detail}; {basis})'


def spend_log():
    """claude-seo's DataForSEO spend tool, wherever claude-seo is installed: next to this skill,
    in ~/.claude/skills, or inside a plugin. None when claude-seo isn't installed."""
    claude = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')
    tail = os.path.join('skills', 'seo', 'scripts', 'dataforseo_costs.py')
    here = os.path.dirname(os.path.abspath(__file__))
    found = [os.path.normpath(os.path.join(here, '..', '..', '..', tail)), os.path.join(claude, tail)]
    found += sorted(glob.glob(os.path.join(claude, 'plugins', 'cache', '*', '*', '*', tail)), key=os.path.getmtime, reverse=True)
    return next((path for path in found if os.path.exists(path)), None)


def log_spend(cost, note):
    """Record the spend in claude-seo's shared DataForSEO log, when that tool is installed."""
    tool = spend_log() if cost > 0 else None
    if not tool:
        return
    try:
        subprocess.run([sys.executable, tool, 'log', 'ai_visibility_panel', f'{cost:.4f}', '--note', note],
                       capture_output=True, timeout=30)
    except Exception:
        pass


# ---------------------------------------------------------------- run

def main():
    global A
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('folder')
    ap.add_argument('--engines', default=DEFAULT_ENGINES, help=f"comma separated, from: {', '.join(ENGINES)}")
    ap.add_argument('--runs', type=int, default=1, help='ask every question this many times')
    ap.add_argument('--group', help='only this group of questions')
    ap.add_argument('--limit', type=int, help='only the first N questions')
    ap.add_argument('--dry-run', action='store_true', help='count the calls and estimate the cost; spends nothing')
    ap.add_argument('--max-usd', type=float, default=3.0,
                    help='stop before spending when the estimate is above this (default 3.00); raise it once the user has agreed')
    a = ap.parse_args()
    engines = [e.strip() for e in a.engines.split(',') if e.strip()]
    unknown = [e for e in engines if e not in ENGINES]
    if unknown:
        sys.exit(f"Unknown engine(s): {', '.join(unknown)}. Choose from: {', '.join(ENGINES)}")
    cfg = json.load(open(os.path.join(a.folder, 'brand.json'), encoding='utf-8'))
    rows = [r for r in csv.DictReader(open(os.path.join(a.folder, 'prompts.csv'), encoding='utf-8-sig')) if r.get('question')]
    if a.group:
        rows = [r for r in rows if r.get('group') == a.group]
    if a.limit:
        rows = rows[:a.limit]
    jobs = [(r, e, n) for r in rows for e in engines for n in range(a.runs)]
    print(f'{len(rows)} questions, {len(jobs)} calls')
    total, text = estimate(a.folder, jobs)
    print(text)
    if a.dry_run:
        return
    day = dt.date.today().isoformat()
    out = os.path.join(a.folder, 'audits', day)
    raw_path = os.path.join(out, 'panel-raw.jsonl')
    done = set()
    if os.path.exists(raw_path):
        done = {(d['question'], d['engine'], d['run']) for d in map(json.loads, open(raw_path, encoding='utf-8')) if not d.get('error')}
    jobs = [j for j in jobs if (j[0]['question'], j[1], j[2]) not in done]
    if done:                      # a rerun on the same day only pays for what is still missing
        total = estimate(a.folder, jobs)[0] if jobs else 0.0
    if total > a.max_usd:
        sys.exit(f'Stopped before spending: the estimate ${total:.2f} is above the cap of ${a.max_usd:.2f}. '
                 f'When the user has agreed to the cost, rerun with --max-usd {total + 0.5:.0f}.')

    A = creds()
    os.makedirs(out, exist_ok=True)
    own, names = cfg.get('own_domains') or [], cfg.get('any_names') or []
    competitors = list(cfg.get('competitors') or {})
    protect = names + competitors
    own_names = {nm.lower() for nm in names}
    print(f'{len(jobs)} still to ask', flush=True)
    gpt = [r['question'] for r, e, n in jobs if e == 'chatgpt']
    if gpt:
        QUEUE[0] = chatgpt_queue(gpt, cfg)

    def run(job):
        r, e, n = job
        try:
            return answer(r, e, n)
        except Exception as exc:        # one unreadable answer is stored as an error row; the rest of the run goes on
            return dict(r, engine=e, run=n, day=day, text='', sources=[], brands=[], hosts=[], cited=[], mentioned=[],
                        competitors=[], cost=0, error=f'{type(exc).__name__}: {str(exc)[:160]}')

    def answer(r, e, n):
        x = ask(e, r['question'], cfg)
        cited = [u for u in x['sources'] if is_own(host(u), own)]
        # A wrapped AI Overview link only carries the site's name: count it when the name is ours
        cited += ['name:' + s for s in x.get('source_names') or [] if s.lower() in own_names]
        return dict(r, engine=e, run=n, day=day, hosts=list(dict.fromkeys(host(u) for u in x['sources'])), cited=cited,
                    mentioned=names_in(x['text'], names, protect), competitors=names_in(x['text'], competitors, protect), **x)

    spent = 0.0
    with open(raw_path, 'a', encoding='utf-8') as raw, cf.ThreadPoolExecutor(10) as ex:
        for i, f in enumerate(cf.as_completed([ex.submit(run, j) for j in jobs]), 1):
            d = f.result()
            spent += d.get('cost') or 0
            raw.write(json.dumps(d) + '\n')
            raw.flush()
            if i % 40 == 0:
                print(f'  {i}/{len(jobs)}', flush=True)
    res = latest(json.loads(line) for line in open(raw_path, encoding='utf-8'))
    with open(os.path.join(out, 'panel.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['group', 'intent', 'priority', 'question', 'engine', 'run', 'mentioned', 'cited', 'competitors', 'sources', 'error'])
        for d in res:
            w.writerow([d.get('group'), d.get('intent'), d.get('priority'), d['question'], d['engine'], d['run'],
                        '; '.join(d['mentioned']), '; '.join(d['cited']), '; '.join(d['competitors']), '; '.join(d['hosts']),
                        d.get('error') or ''])
    log_spend(spent, f'ai-visibility panel, {os.path.basename(os.path.abspath(a.folder))} {day}: {len(jobs)} answers')
    print('cost $%.3f | errors %d | %s' % (sum(d['cost'] for d in res), sum(bool(d.get('error')) for d in res), out))


if __name__ == '__main__':
    main()
