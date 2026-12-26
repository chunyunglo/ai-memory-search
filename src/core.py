import re

from rank_bm25 import BM25Okapi

MAX_MEMORIES = 5000
MAX_TEXT_CHARS = 20_000
MAX_QUERY_CHARS = 2000
MAX_TAGS = 50

_TOKEN_RE = re.compile(r'\w+', re.UNICODE)


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _clean_tags(raw, label: str) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError(f'{label} must be a list of strings')
    if len(raw) > MAX_TAGS:
        raise ValueError(f'{label} has more than {MAX_TAGS} entries')
    out = []
    for t in raw:
        if not isinstance(t, str):
            raise ValueError(f'{label} must contain only strings')
        t = t.strip().lower()
        if t and t not in out:
            out.append(t)
    return out


def _not_found(message: str) -> list[dict]:
    return [{
        'status': 'not_found', 'rank': None, 'id': None, 'text': None,
        'tags': [], 'score': None, 'matchedTerms': [], 'message': message,
    }]


def run(data: dict) -> list[dict]:
    memories = data.get('memories')
    if not isinstance(memories, list) or not memories:
        raise ValueError('"memories" must be a non-empty list')
    if len(memories) > MAX_MEMORIES:
        raise ValueError(f'"memories" has more than {MAX_MEMORIES} items')

    query = data.get('query')
    if not isinstance(query, str) or not query.strip():
        raise ValueError('"query" must be a non-empty string')
    if len(query) > MAX_QUERY_CHARS:
        raise ValueError(f'"query" is longer than {MAX_QUERY_CHARS} characters')
    qtokens = list(dict.fromkeys(_tokens(query)))
    if not qtokens:
        raise ValueError('"query" contains no searchable words')

    top_k = data.get('topK', 5)
    if top_k is None:
        top_k = 5
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 50:
        raise ValueError('"topK" must be an integer between 1 and 50')

    required_tags = _clean_tags(data.get('tags'), '"tags"')

    items = []
    for i, m in enumerate(memories):
        label = f'memories[{i}]'
        if isinstance(m, str):
            text, tags, mid = m, [], str(i + 1)
        elif isinstance(m, dict):
            text = m.get('text')
            tags = _clean_tags(m.get('tags'), f'{label}.tags')
            raw_id = m.get('id')
            if raw_id is None:
                mid = str(i + 1)
            elif isinstance(raw_id, (str, int)) and not isinstance(raw_id, bool):
                mid = str(raw_id)
            else:
                raise ValueError(f'{label}.id must be a string or integer')
        else:
            raise ValueError(f'{label} must be a string or an object with "text"')
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f'{label}.text must be a non-empty string')
        if len(text) > MAX_TEXT_CHARS:
            raise ValueError(f'{label}.text is longer than {MAX_TEXT_CHARS} characters')
        items.append({'index': i, 'id': mid, 'text': text, 'tags': tags})

    if required_tags:
        items = [it for it in items if all(t in it['tags'] for t in required_tags)]
    if not items:
        return _not_found('No memory carries all the required tags')

    tokenized = [_tokens(it['text']) for it in items]
    if not any(tokenized):
        return _not_found('No memory contains searchable words')

    bm25 = BM25Okapi([t if t else [''] for t in tokenized])
    scores = bm25.get_scores(qtokens)

    hits = []
    for it, toks, score in zip(items, tokenized, scores):
        present = set(toks)
        matched = [q for q in qtokens if q in present]
        if matched:
            hits.append((float(score), matched, it))
    if not hits:
        return _not_found('No memory contains any word of the query')

    hits.sort(key=lambda h: (-h[0], -len(h[1]), h[2]['index']))
    rows = []
    for rank, (score, matched, it) in enumerate(hits[:top_k], start=1):
        rows.append({
            'status': 'ok', 'rank': rank, 'id': it['id'], 'text': it['text'],
            'tags': it['tags'], 'score': round(score, 4),
            'matchedTerms': matched, 'message': '',
        })
    return rows
