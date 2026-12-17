# Where does your Apify actor rank in Apify Store search?

Give it keywords and an Apify Store username, and see the top listings for each keyword, with your actors'
positions called out. If you have no public listings at all, it says so ("not indexed"), so you can tell
that apart from not ranking.

This repo is one Python file with no dependencies, wrapping the
[Apify Store Keyword Rank](https://dasteh.app/go/github-apify-store-rank) actor. Step-by-step guide:
https://dasteh.app/guides/apify-store-search-rank/

## Run it

You need Python 3.9+ and an Apify account. Runs are billed to your account; see the
[Store page](https://dasteh.app/go/github-apify-store-rank) for current pricing.

```bash
export APIFY_TOKEN=...   # console.apify.com > Settings > API & Integrations
python3 store_rank.py "tiktok transcript" "video to text" --user <your-store-username> --depth 25
```

The script prints each keyword's top 10 and marks your actors with `*`. Each keyword also gets a status for
your username:
- `ranked at [...]`: your actors' positions;
- `not in the top N`;
- `no public Store listings (not indexed)`.

`--out` saves every row as JSON.

## What "rank" means

- **Store API order, not the website or Google.** Rank is the position in the Apify Store search API's
  default order. That is the order Apify's MCP `search-actors` tool returns to AI agents. The search box on
  apify.com/store uses a separate index and can disagree. It is also not a Google rank.
- **At most 100 deep.** The Store API returns no more than 100 listings per query.
- **A snapshot.** Ranks are as of each row's `fetched_at`, and the Store re-ranks continuously.

## License

MIT. See `LICENSE`.
