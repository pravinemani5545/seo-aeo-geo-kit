"""AI visibility panel: ask buyer questions to AI engines and record who is named and cited.

  uv run --no-project --python 3.12 python panel.py <folder> [--engines chatgpt,aimode,perplexity,gemini]
                                                     [--runs 1] [--group NAME] [--limit N] [--dry-run]

<folder> holds
  prompts.csv   question,intent,priority,group      (group is optional: a brand or section)
  brand.json    {"location_code":2840,"language_code":"en","country":"US",
                 "brands":{"health":{"names":["Acme Health"],"domains":["acme.example/health","acmehealth.example"]}, ...},
                 "any_names":["Acme"], "own_domains":["acme.example","acmehealth.example"],
                 "competitors":{"Rival Agency":["rival.example"], ...}}
Writes <folder>/audits/<YYYY-MM-DD>/panel-raw.jsonl (every answer, sources included) and panel.csv.
Questions with intent `branded` are reported apart and never counted in visibility.
Credentials: DATAFORSEO_USERNAME / DATAFORSEO_PASSWORD in ~/.env (never printed). Every engine is
asked from the same country, with no account and no history.
"""
import argparse, base64, csv, concurrent.futures as cf, datetime as dt, json, os, re, sys, time, urllib.request, urllib.error
from urllib.parse import urlparse

def auth():
    env = {}
    for l in open(os.path.expanduser('~/.env')):
        m = re.match(r'(?:export )?(DATAFORSEO_(?:USERNAME|PASSWORD))=(.*)', l.strip())
        if m: env[m[1]] = m[2].strip().strip('"').strip("'")
    if len(env) < 2: sys.exit('DATAFORSEO_USERNAME / DATAFORSEO_PASSWORD are not in ~/.env')
    return base64.b64encode(f"{env['DATAFORSEO_USERNAME']}:{env['DATAFORSEO_PASSWORD']}".encode()).decode()

A = None
def http(path, body=None, timeout=240):
    req = urllib.request.Request('https://api.dataforseo.com/v3/' + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Basic ' + A, 'Content-Type': 'application/json'}, method='GET' if body is None else 'POST')
    return json.load(urllib.request.urlopen(req, timeout=timeout))

def call(path, body):
    for attempt in range(3):
        try:
            t = (http(path, body).get('tasks') or [{}])[0]
            if t.get('status_code') == 20000 and t.get('result'): return t
            err = f"{t.get('status_code')} {t.get('status_message')}"
        except Exception as e: err = repr(e)[:160]
        time.sleep(3 * (attempt + 1))
    return {'error': err, 'cost': 0}

def prose(t):
    """The answer's own words: citation labels and URLs removed, so a source label is not counted as a recommendation."""
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', t)                     # images: alt text names other companies
    t = re.sub(r'\(\s*\[[^\]]*\]\([^)]*\)[^)]*\)', ' ', t)      # ([label](url)) citations
    t = re.sub(r'\[\[?\d+\]?\]\([^)]*\)', ' ', t)                # [1](url)
    t = re.sub(r'\]\([^)]*\)', ']', t)                             # keep link text, drop target
    return re.sub(r'https?://\S+|\b[\w.-]+\.(?:com|media|health|co|io|net|org)\b', ' ', t)

def host(u): return re.sub(r'^www\.', '', urlparse(u if '//' in u else '//' + u).netloc.lower())

def ask(engine, q, cfg):
    """Returns {text, sources:[url], brands:[name], cost, error}."""
    loc, lang, cc = cfg.get('location_code', 2840), cfg.get('language_code', 'en'), cfg.get('country', 'US')
    if engine == 'chatgpt':
        t = QUEUE[0](q)
        r = (t.get('result') or [{}])[0] or {}
        return dict(text=r.get('markdown') or '', sources=[s.get('url') for s in r.get('sources') or [] if s.get('url')],
                    brands=[b.get('title') for b in r.get('brand_entities') or [] if b.get('title')],
                    fanout=r.get('fan_out_queries') or [], cost=t.get('cost') or 0, error=t.get('error'))
    if engine == 'aimode':
        t = call('serp/google/ai_mode/live/advanced', [{'keyword': q, 'location_code': loc, 'language_code': lang}])
        text, src = [], []
        for it in ((t.get('result') or [{}])[0] or {}).get('items') or []:
            text.append(it.get('markdown') or '')
            src += [x.get('url') for x in it.get('references') or [] if x.get('url')]
        return dict(text='\n'.join(text), sources=src, brands=[], cost=t.get('cost') or 0, error=t.get('error'))
    se, model = {'perplexity': ('perplexity', 'sonar'), 'gemini': ('gemini', cfg.get('gemini_model', 'gemini-3.8-flash'))}[engine]
    body = {'user_prompt': q, 'model_name': model, 'max_output_tokens': 2048}
    if engine == 'gemini': body['web_search'] = True
    if engine == 'perplexity': body['web_search_country_iso_code'] = cc
    t = call(f'ai_optimization/{se}/llm_responses/live', [body])
    text, src = [], []
    for it in ((t.get('result') or [{}])[0] or {}).get('items') or []:
        for s in it.get('sections') or []:
            text.append(s.get('text') or '')
            for a in s.get('annotations') or []:
                u, ti = a.get('url') or '', (a.get('title') or '').strip()
                # Gemini links through a redirect; its title is the source's domain
                if 'vertexaisearch' in u and re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}', ti, re.I): u = 'https://' + ti + '/'
                if u: src.append(u)
    return dict(text='\n'.join(text), sources=src, brands=[], cost=t.get('cost') or 0, error=t.get('error'))

QUEUE = [None]
def chatgpt_queue(questions, cfg):
    """The ChatGPT reader takes about a minute a question live; the queue answers hundreds in parallel, cheaper."""
    ids, cost = {}, {}
    for i in range(0, len(questions), 90):
        part = questions[i:i + 90]
        d = http('ai_optimization/chat_gpt/llm_scraper/task_post', [{'keyword': q, 'location_code': cfg.get('location_code', 2840), 'language_code': cfg.get('language_code', 'en'), 'priority': 2} for q in part])
        for q, t in zip(part, d.get('tasks') or []):
            if t.get('id'): ids.setdefault(q, []).append(t['id']); cost[t['id']] = t.get('cost') or 0
    print(f'queued {sum(map(len, ids.values()))} ChatGPT questions', flush=True)
    def fetch(q):
        tid = ids[q].pop() if ids.get(q) else None
        if not tid: return {'error': 'not queued', 'cost': 0}
        for _ in range(120):
            try:
                t = (http('ai_optimization/chat_gpt/llm_scraper/task_get/advanced/' + tid).get('tasks') or [{}])[0]
                if t.get('status_code') == 20000 and t.get('result'): return dict(t, cost=cost[tid])
                if t.get('status_code') not in (40601, 40602, 20100): return {'error': f"{t.get('status_code')} {t.get('status_message')}", 'cost': cost[tid]}
            except Exception: pass
            time.sleep(15)
        return {'error': 'timed out in the queue', 'cost': cost[tid]}
    return fetch

def main():
    global A
    ap = argparse.ArgumentParser(); ap.add_argument('folder'); ap.add_argument('--engines', default='chatgpt,aimode,perplexity,gemini')
    ap.add_argument('--runs', type=int, default=1); ap.add_argument('--group'); ap.add_argument('--limit', type=int); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(); cfg = json.load(open(os.path.join(a.folder, 'brand.json')))
    rows = [r for r in csv.DictReader(open(os.path.join(a.folder, 'prompts.csv'))) if r.get('question')]
    if a.group: rows = [r for r in rows if r.get('group') == a.group]
    if a.limit: rows = rows[:a.limit]
    jobs = [(r, e, n) for r in rows for e in a.engines.split(',') for n in range(a.runs)]
    print(f'{len(rows)} questions, {len(jobs)} calls'); 
    if a.dry_run: return
    A = auth(); day = dt.date.today().isoformat(); out = os.path.join(a.folder, 'audits', day); os.makedirs(out, exist_ok=True)
    own = cfg['own_domains']; names = cfg.get('any_names', []) ; raw = open(os.path.join(out, 'panel-raw.jsonl'), 'a')
    done = set()
    if os.path.getsize(raw.name): done = {(d['question'], d['engine'], d['run']) for d in map(json.loads, open(raw.name)) if not d.get('error')}
    jobs = [j for j in jobs if (j[0]['question'], j[1], j[2]) not in done]; print(f'{len(jobs)} still to ask', flush=True)
    gpt = [r['question'] for r, e, n in jobs if e == 'chatgpt']
    if gpt: QUEUE[0] = chatgpt_queue(gpt, cfg)
    def run(job):
        r, e, n = job; x = ask(e, r['question'], cfg)
        hosts = list(dict.fromkeys(host(u) for u in x['sources']))
        return dict(r, engine=e, run=n, day=day, hosts=hosts,
                    cited=[u for u in x['sources'] if any(host(u) == d or host(u).endswith('.' + d) for d in own)],
                    mentioned=[nm for nm in names if re.search(r'(?<![\w-])' + re.escape(nm) + r'(?![\w-])', prose(x['text']))],
                    competitors=[c for c, ds in cfg.get('competitors', {}).items()
                                 if re.search(r'(?<![\w-])' + re.escape(c) + r'(?![\w-])', prose(x['text']))], **x)
    res = []
    with cf.ThreadPoolExecutor(10) as ex:
        for i, f in enumerate(cf.as_completed([ex.submit(run, j) for j in jobs]), 1):
            d = f.result(); res.append(d); raw.write(json.dumps(d) + '\n'); raw.flush()
            if i % 40 == 0: print(f'  {i}/{len(jobs)}', flush=True)
    res = [json.loads(l) for l in open(raw.name)]
    with open(os.path.join(out, 'panel.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['group', 'intent', 'priority', 'question', 'engine', 'run', 'mentioned', 'cited', 'competitors', 'sources', 'error'])
        for d in res: w.writerow([d.get('group'), d.get('intent'), d.get('priority'), d['question'], d['engine'], d['run'], '; '.join(d['mentioned']), '; '.join(d['cited']), '; '.join(d['competitors']), '; '.join(d['hosts']), d.get('error') or ''])
    print('cost $%.3f | errors %d | %s' % (sum(d['cost'] for d in res), sum(bool(d.get('error')) for d in res), out))
if __name__ == '__main__':
    main()
