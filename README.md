# AI Memory Search and Recall API

AI Memory Search and Recall API ranks your saved notes, preferences and project decisions against a question and returns the best matches (BM25 relevance, matched words, tags). One call costs US$0.002.

It is a stateless "recall" step for AI assistants such as Claude, ChatGPT, Cursor and any MCP client: your agent keeps its memories (in its own store, a file or a database) and passes them in together with the question. Nothing is stored between calls, so there is no account, no login and no data kept on our side.

## What you get (persistent memory search, AI assistant memory lookup)

- Ranked relevant memories for a natural-language question
- Optional tag filter (for example only `project` memories)
- Matched words per result so an agent can explain why a memory was returned
- An explicit `status` on every row: `ok` or `not_found` (invalid input raises a clear error)

## Input example

```json
{
  "memories": [
    {"id": "1", "text": "User prefers dark mode and uses VS Code", "tags": ["preferences"]},
    {"id": "2", "text": "Project Apollo uses PostgreSQL 15 for the database", "tags": ["project"]},
    {"id": "3", "text": "Decision: deploy on Fly.io instead of AWS", "tags": ["decisions", "project"]}
  ],
  "query": "which database do we use",
  "topK": 5,
  "tags": ["project"]
}
```

Memories can also be plain strings: `["alpha beta", "gamma delta"]`.

## Output example

```json
[
  {
    "status": "ok",
    "rank": 1,
    "id": "2",
    "text": "Project Apollo uses PostgreSQL 15 for the database",
    "tags": ["project"],
    "score": 0.5,
    "matchedTerms": ["database"],
    "message": ""
  }
]
```

If nothing matches, you get one row with `status: "not_found"` and a `message`.

## Pricing

US$0.002 per search (one call = one ranked answer over up to 5000 memories).

## Limits

- Max 5000 memories per call, 20000 characters each, query up to 2000 characters, topK 1 to 50.
- Matching is lexical (whole words, case-insensitive), not semantic: "DB" will not match "database". Put synonyms in the memory text or tags.
- Only memories that share at least one word with the query are returned.
- Scores are relative to the memories you send; in very small sets BM25 scores can be 0 or low even for a real match, so rely on `rank` and `matchedTerms`.
- Text without spaces (such as Chinese) is treated as one word per unbroken run of characters.
- Stateless: this Actor does not store memories between calls.

## For AI agents (MCP)

Call this Actor through Apify's MCP server as a recall step before answering. Copy-paste input:

```json
{"memories": ["Project Apollo uses PostgreSQL 15", "Deploy on Fly.io instead of AWS"], "query": "which database", "topK": 3}
```

Check `status` on each row: `ok` means a match was found, `not_found` means the search ran but nothing matched. One call costs US$0.002.

## Credits

Built on [rank_bm25](https://github.com/dorianbrown/rank_bm25) by Dorian Brown, licensed under the Apache License 2.0.


---
**Hosted version:** [Apify Store](https://apify.com/chun_yung_lo/ai-memory-search) · **Docs:** [https://chunyunglo.github.io/afw-tools/ai-memory-search/](https://chunyunglo.github.io/afw-tools/ai-memory-search/)
