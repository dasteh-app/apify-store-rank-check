#!/usr/bin/env python3
"""Check where an Apify Store username's actors rank for your keywords.

Runs the Apify Store Keyword Rank actor (https://dasteh.app/go/github-apify-store-rank) and prints the
top listings per keyword, with your positions called out. Python 3.9+, standard library only.

    export APIFY_TOKEN=...   # console.apify.com > Settings > API & Integrations
    python3 store_rank.py "tiktok transcript" "video to text" --user <your-store-username>
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

ACTOR = "nimsical~apify-store-rank"


API = "https://api.apify.com/v2"
DONE = {"SUCCEEDED", "FAILED", "TIMED-OUT", "ABORTED"}


def _call(method, url, token, body=None, opener=urllib.request.urlopen):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with opener(req, timeout=90) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError("Apify API error %s: %s" % (e.code, e.read().decode(errors="replace")[:500]))
    except urllib.error.URLError as e:
        raise RuntimeError("Network error talking to Apify: %s" % e.reason)


def run_actor(actor, run_input, token, opener=urllib.request.urlopen, log=lambda msg: print(msg, file=sys.stderr)):
    """Start a run, wait for it to finish (any length), return its dataset items.

    Uses the async API: POST /acts/{actor}/runs, poll /actor-runs/{id} with waitForFinish, then read the
    run's default dataset. (The one-call run-sync endpoint gives up after 300 s while the run keeps going.)
    """
    run = _call("POST", "%s/acts/%s/runs?waitForFinish=60" % (API, actor), token, run_input, opener)["data"]
    while run["status"] not in DONE:
        log("run %s is %s..." % (run["id"], run["status"]))
        run = _call("GET", "%s/actor-runs/%s?waitForFinish=60" % (API, run["id"]), token, None, opener)["data"]
    if run["status"] != "SUCCEEDED":
        log("run %s ended %s; returning the rows it wrote (they say why)" % (run["id"], run["status"]))
    return _call("GET", "%s/datasets/%s/items?clean=true&format=json" % (API, run["defaultDatasetId"]),
                 token, None, opener)


def summarize(items, top=10):
    out = []
    by_query = {}
    for r in items:
        by_query.setdefault(r.get("query"), []).append(r)
    for q, rows in by_query.items():
        if q is None:
            continue
        summary = next((r for r in rows if r.get("type") == "query_summary"), {})
        status = summary.get("highlight_status")
        head = '"%s"' % q
        if status:
            head += "  %s: %s" % (summary.get("highlight_username"), {
                "ranked": "ranked at %s" % summary.get("highlight_positions"),
                "not_in_top_n": "not in the top %s" % summary.get("searched_depth"),
                "beyond_depth": "not in the top %s (may rank further down)" % summary.get("searched_depth"),
                "hidden_by_store_filter": "hidden by the Store's default safety filter (unfiltered rank %s)"
                                          % (summary.get("unfiltered_positions") or "-"),
                "not_indexed": "no public Store listings (not indexed)"}.get(status, status))
        out.append(head)
        for r in [r for r in rows if r.get("type") == "listing_rank"][:top]:
            out.append("  %s%3d. %-45s %6s users/30d" % ("*" if r.get("is_highlighted") else " ", r["rank"],
                                                          r.get("actor", "")[:45], r.get("users_30d", "?")))
        for r in rows:
            if r.get("type") in ("no_results", "error"):
                out.append("  [%s] %s" % (r["type"], r.get("note") or r.get("reason") or ""))
    for r in items:
        if r.get("type") in ("not_indexed", "hidden_by_store_filter") or (
                r.get("type") == "error" and r.get("query") is None):
            out.append("[%s] %s" % (r["type"], r.get("note") or r.get("reason") or ""))
    out.append("Rank = position in the Store search API's default order (not Google, not the apify.com search box).")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("queries", nargs="+", help="keywords, searched exactly as typed")
    ap.add_argument("--user", help="Store username to call out (adds one free catalog check)")
    ap.add_argument("--depth", type=int, default=25, help="how deep to rank each keyword, 1-100")
    ap.add_argument("--out", help="also save every row as JSON to this file")
    a = ap.parse_args(argv)
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        raise SystemExit("Set APIFY_TOKEN (console.apify.com > Settings > API & Integrations).")
    run_input = {"queries": a.queries, "maxResultsPerQuery": a.depth}
    if a.user:
        run_input["highlightUsername"] = a.user
    try:
        items = run_actor(ACTOR, run_input, token)
    except RuntimeError as e:
        raise SystemExit(str(e))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=1, ensure_ascii=False)
    print(summarize(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
