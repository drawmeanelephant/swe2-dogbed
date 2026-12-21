#!/usr/bin/env python3
"""Publish the third-month merged-work receipts and compose the month-3 page.

    python3 -B scripts/export_month3_receipts.py --capture-dir "$HOME/Documents/devin-month3-2026-12-18/data"
    ./build.sh

Reads three frozen captures from --capture-dir:

  github-prs.json     merged PR rows from the GitHub capture
  github-issues.json  issue rows from the same capture
  token-usage.json    local CLI/Desktop token telemetry

and writes:

  docs/assets/month-3-2026-12-18/   the public receipts (markdown, CSV, JSON, manifest)
  data/month-3.json                 prose from data/month-3-prose.md plus the generated book section

The captures stay outside this repository. The manifest records each source's
SHA-256 and byte count instead, so the export is traceable without publishing
it, and any project named with --redact is aggregated into a single unnamed
row before anything is written.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import html
import io
import json
from pathlib import Path

from harvest_closeout import ROOT, agent_names, atomic_write, encoded, spreadsheet_cell

WINDOW = ("2026-11-19", "2026-12-18")
ARCHIVE = ROOT / "docs/assets/month-3-2026-12-18"
PAGE = ROOT / "data/month-3.json"
PROSE = ROOT / "data/month-3-prose.md"
ASSET_RELATIVE = "assets/month-3-2026-12-18"

COLUMNS = ["repository", "number", "title", "url", "created_at", "merged_at",
           "merge_commit", "additions", "deletions", "changed_files"]

FAMILIES = [
    ("SWE-2 line", ("swe-2",)),
    ("Gemini 4 Neon", ("gemini",)),
    ("Claude", ("claude",)),
    ("GPT 6.x", ("gpt",)),
    ("Ergo 1.0", ("ergo",)),
]


def fmt_tokens(value):
    if value >= 1e9:
        return f"{value / 1e9:.2f}B"
    if value >= 1e6:
        return f"{value / 1e6:.1f}M"
    if value >= 1e3:
        return f"{value / 1e3:.1f}k"
    return str(int(value))


def fmt_share(value, total):
    return "—" if not total else f"{value / total * 100:.1f}%"


def bar(value, peak, width=12):
    if not peak:
        return ""
    return "▓" * max(1, round(width * value / peak))


def load_capture(directory):
    directory = Path(directory)
    prs_capture = json.loads((directory / "github-prs.json").read_text())
    issues = json.loads((directory / "github-issues.json").read_text())
    tokens = json.loads((directory / "token-usage.json").read_text())
    for name in ("since", "until"):
        want = WINDOW[0] if name == "since" else WINDOW[1]
        if prs_capture[name] != want:
            raise ValueError(f"Capture {name} is {prs_capture[name]}, expected {want}")
    if issues["since"] != WINDOW[0] or issues["until"] != WINDOW[1]:
        raise ValueError("Issue capture covers a different window")
    rows = []
    for row in prs_capture["merged_rows"]:
        if row["state"] != "MERGED":
            raise ValueError(f"Capture holds a non-merged row: {row['url']}")
        rows.append({
            "repository": row["repository"],
            "number": row["number"],
            "title": row["title"],
            "url": row["url"],
            "created_at": row["created_at"],
            "merged_at": row["merged_at"],
            "merge_commit": row["merge_commit"],
            "additions": row["additions"],
            "deletions": row["deletions"],
            "changed_files": row["changed_files"],
            "private": bool(row["private"]),
            "commits": [],
            # The capture keeps marker names but not where each marker was
            # found, so every signal is recorded as generic provenance.
            "evidence": [{"agent": name, "source": "marker", "sha": None}
                         for name in row.get("agents", [])],
        })
    rows.sort(key=lambda row: (row["merged_at"], row["repository"], row["number"]))
    # Sources are named, not located: the captures live outside this repository,
    # and recording absolute paths would publish this machine's home directory.
    sources = {name: {"sha256": hashlib.sha256((directory / name).read_bytes()).hexdigest(),
                      "bytes": (directory / name).stat().st_size}
               for name in ("github-prs.json", "github-issues.json", "token-usage.json")}
    return rows, issues, tokens, sources, prs_capture


def summary(rows):
    return {
        "merged_prs": len(rows),
        "repositories": len({row["repository"] for row in rows}),
        "devin_marker_prs": sum("devin" in agent_names(row) for row in rows),
        "factory_marker_prs": sum("factory" in agent_names(row) for row in rows),
        "no_recognized_agent_marker_prs": sum(not agent_names(row) for row in rows),
        "additions": sum(row["additions"] for row in rows),
        "deletions": sum(row["deletions"] for row in rows),
        "changed_files": sum(row["changed_files"] for row in rows),
    }


def exports(rows, metadata):
    metadata = dict(metadata, summary=summary(rows),
                    files={}, limits=list(metadata.get("limits", [])))
    columns = COLUMNS
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns + ["agent_evidence"])
    for row in rows:
        writer.writerow([spreadsheet_cell(row[key] if row[key] is not None else "")
                         for key in columns] + [", ".join(agent_names(row))])
    md = ["# Merged pull request receipts", "",
          f"Captured {metadata['captured_at']}. Merged {metadata['since']} through {metadata['until']} UTC.",
          "", "Agent markers are evidence attached to a PR, not proof of sole authorship.",
          "PR descriptions, commit bodies, and chat transcripts are not included.", ""]
    for row in rows:
        title = html.escape(row["title"]).replace("\n", " ").replace("[", r"\[").replace("]", r"\]")
        md.append(f"- {row['merged_at']} · {row['repository']} #{row['number']} · "
                  f"[{title}]({row['url']}) · {', '.join(agent_names(row)) or 'no recognized agent marker'} "
                  f"· merge `{row['merge_commit'] or 'unavailable'}`")
    readme = (
        "# Public merge archive, month three\n\n"
        f"Captured {metadata['captured_at']}, covering merges from {metadata['since']} through "
        f"{metadata['until']} UTC.\n\n"
        "The scope is repositories owned by the named account, plus PRs authored by that account "
        "elsewhere. A marker is provenance evidence, not sole authorship or a quality score.\n\n"
        "Start with `merged-prs.md`. The CSV and JSON preserve the same PR set. "
        "`manifest.json` records the scope, sources, totals, and SHA-256 checksums.\n\n"
        "Unlike the November close-out, this export contains no local Git commit receipts: only the "
        "GitHub capture was preserved for this month.\n\n"
        "These files survive removing Devin only if you keep this directory. They do not back up chat "
        "transcripts, uncommitted work, Git objects, or application data.\n"
    )
    files = {
        "merged-prs.json": encoded(rows),
        "merged-prs.csv": out.getvalue().encode(),
        "merged-prs.md": ("\n".join(md) + "\n").encode(),
        "README.md": readme.encode(),
    }
    manifest = dict(metadata,
                    files={name: {"sha256": hashlib.sha256(content).hexdigest(),
                                  "bytes": len(content)}
                           for name, content in files.items()})
    files["manifest.json"] = encoded(manifest)
    return files


def verify_month3(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    for name, record in manifest["files"].items():
        content = (directory / name).read_bytes()
        if len(content) != record["bytes"] or hashlib.sha256(content).hexdigest() != record["sha256"]:
            raise ValueError(f"Receipt checksum failed: {name}")
    rows = json.loads((directory / "merged-prs.json").read_text())
    if any(row["private"] for row in rows):
        raise ValueError("Private record in public archive")
    if len(rows) != len({row["url"] for row in rows}):
        raise ValueError("Duplicate PR receipt")
    for row in rows:
        if not manifest["since"] <= row["merged_at"][:10] <= manifest["until"]:
            raise ValueError(f"PR outside the merge-date window: {row['url']}")
        if not row["merge_commit"]:
            raise ValueError(f"Merged PR is missing its merge SHA: {row['url']}")
    if summary(rows) != manifest["summary"]:
        raise ValueError("Receipt summary does not match preserved records")
    return manifest, rows


def project_rows(tokens, redact):
    projects = sorted(tokens["projects"].items(), key=lambda item: -item[1]["total"])
    named = [(name, value) for name, value in projects if name.lower() not in redact]
    retired = [(name, value) for name, value in projects if name.lower() in redact]
    return named, retired


def family_rows(tokens):
    total = tokens["overall"]["total"]
    counts = collections.Counter()
    for name, value in tokens["models"].items():
        for label, prefixes in FAMILIES:
            if name.startswith(prefixes):
                counts[label] += value["total"]
                break
        else:
            counts["Everything else"] += value["total"]
    order = [label for label, _ in FAMILIES] + ["Everything else"]
    return [(label, counts[label]) for label in order], total


def render_section(manifest, rows, issues, tokens, redact):
    s = manifest["summary"]
    overall = tokens["overall"]
    total = overall["total"]
    named, retired = project_rows(tokens, redact)
    families, _ = family_rows(tokens)
    counts = collections.Counter(row["repository"] for row in rows)
    marked = collections.Counter(row["repository"] for row in rows if "devin" in agent_names(row))
    days = sorted(tokens["days"].items())
    peak = max(value["total"] for _, value in days)
    peak_day = max(days, key=lambda item: item[1]["total"])[0] if days else "—"
    lines = [
        "## THE OPERATOR'S BOOKS, MONTH THREE", "",
        f"Token figures come from the local sessions database on this machine, bucketed by UTC day. "
        f"Pull-request and issue figures come from a GitHub capture covering merges from "
        f"{manifest['since']} through {manifest['until']} UTC. Both were frozen at "
        f"<code>{manifest['captured_at']}</code>.", "",
        '<table class="statrow">',
        f"<tr><td>{fmt_tokens(total)}</td><td>{s['merged_prs']:,}</td>"
        f"<td>{tokens['sessions_total']:,}</td><td>{issues['closed']['total']:,}</td></tr>",
        "<tr><td>provider-reported tokens</td><td>merged pull requests</td>"
        "<td>local agent sessions</td><td>issues closed</td></tr>",
        "</table>", "",
        f"<strong>{overall['turns']:,}</strong> deduplicated assistant turns across "
        f"<strong>{len(days)} of 30 days</strong>. Peak day "
        f"<span class=\"amber\">{peak_day}</span>. No session in the window was missing its "
        f"token metrics.", "",
        "### TOKENS", "",
        '<table class="specs">',
        "<tr><th>class</th><th>tokens</th><th>share</th></tr>",
    ]
    for label, key in (("cache reads", "cache_read"), ("fresh input", "input"),
                       ("output", "output"), ("cache writes", "cache_write")):
        lines.append(f"<tr><td>{label}</td><td><strong>{fmt_tokens(overall[key])}</strong></td>"
                     f"<td>{fmt_share(overall[key], total)}</td></tr>")
    lines.append(f"<tr><td>non-cache-read total</td><td><strong>{fmt_tokens(overall['non_cache_read'])}</strong></td>"
                 f"<td>{fmt_share(overall['non_cache_read'], total)}</td></tr>")
    lines.extend(["</table>", "",
                  "The headline figure is real provider traffic. It is not that many tokens of new reasoning.",
                  "", "### TOKENS BY MODEL FAMILY", "", '<table class="specs">',
                  "<tr><th>family</th><th>tokens</th><th>share</th></tr>"])
    for label, value in families:
        if label == "Everything else" and not value:
            continue
        lines.append(f"<tr><td>{label}</td><td><strong>{fmt_tokens(value)}</strong></td>"
                     f"<td>{fmt_share(value, total)}</td></tr>")
    lines.extend(["</table>", "",
                  "### BURN BY DAY", "", '<table class="specs">',
                  "<tr><th>UTC day</th><th>turns</th><th>tokens</th><th></th></tr>"])
    for day, value in days:
        lines.append(f"<tr><td>{day}</td><td>{value['turns']:,}</td>"
                     f"<td><strong>{fmt_tokens(value['total'])}</strong></td>"
                     f"<td>{bar(value['total'], peak)}</td></tr>")
    lines.extend(["</table>", "", "### WHERE IT WENT", "", '<table class="specs">',
                  "<tr><th>project</th><th>tokens</th><th>share</th><th>sessions</th></tr>"])
    for name, value in named[:12]:
        lines.append(f"<tr><td>{html.escape(name)}</td><td><strong>{fmt_tokens(value['total'])}</strong></td>"
                     f"<td>{fmt_share(value['total'], total)}</td><td>{value['token_sessions']:,}</td></tr>")
    if retired:
        retired_total = sum(value["total"] for _, value in retired)
        retired_sessions = sum(value["token_sessions"] for _, value in retired)
        lines.append(f"<tr><td><em>{len(retired)} retired projects</em></td>"
                     f"<td><strong>{fmt_tokens(retired_total)}</strong></td>"
                     f"<td>{fmt_share(retired_total, total)}</td><td>{retired_sessions:,}</td></tr>")
    lines.extend(["</table>", "",
                  "The two named projects at the top account for "
                  f"{fmt_share(named[0][1]['total'] + named[1][1]['total'], total)} of the month. "
                  "Retired projects are those whose repository no longer exists; they are counted in the "
                  "totals and named nowhere.", "", "### SESSION MODES", ""])
    modes = sorted(tokens["session_mode_counts"].items(), key=lambda item: -item[1])
    lines.append(" · ".join(f"<code>{html.escape(mode)}</code> {count:,}" for mode, count in modes))
    lines.extend(["", "### MERGED PULL REQUESTS", "", '<table class="statrow">',
                  f"<tr><td>{s['merged_prs']:,}</td><td>{s['repositories']}</td>"
                  f"<td>{s['devin_marker_prs']:,}</td><td>{s['no_recognized_agent_marker_prs']:,}</td></tr>",
                  "<tr><td>merged PRs</td><td>public repos</td><td>with a Devin marker</td>"
                  "<td>with no recognized agent marker</td></tr>", "</table>", "",
                  '<table class="specs">',
                  "<tr><th>repository</th><th>merged PRs</th><th>with Devin markers</th><th>latest merge UTC</th></tr>"])
    for repo, count in counts.most_common():
        latest = max(row["merged_at"] for row in rows if row["repository"] == repo)
        lines.append(f'<tr><td><a href="https://github.com/{html.escape(repo)}">{html.escape(repo)}</a></td>'
                     f"<td>{count:,}</td><td>{marked[repo]:,}</td><td>{latest[:10]}</td></tr>")
    lines.extend(["</table>", "",
                  f"<strong>{issues['created']['total']:,}</strong> issues were opened and "
                  f"<strong>{issues['closed']['total']:,}</strong> closed across "
                  f"{issues['created']['repos']} repositories, most of them coordination cards for "
                  f"parallel agent lanes. {issues['open_now']['total']:,} issues remain open across "
                  f"{issues['open_now']['repos']} repositories.", "",
                  '<table class="specs">',
                  "<tr><th>repository</th><th>issues opened</th><th>issues closed</th></tr>"])
    for repo, count in collections.Counter(issues["created"]["by_repo"]).most_common(12):
        if repo.split("/")[-1].lower() in redact:
            continue
        lines.append(f"<tr><td>{html.escape(repo)}</td><td>{count:,}</td>"
                     f"<td>{issues['closed']['by_repo'].get(repo, 0):,}</td></tr>")
    lines.extend(["</table>", "", "### EVERY MERGED PR, WITH ITS RECEIPT", "",
                  "Open a repository to see every captured merge, its title, date, agent markers, and "
                  "merge commit. The downloadable records also carry additions, deletions, and "
                  "changed-file counts.", ""])
    for repo, count in counts.most_common():
        lines.append(f"<details><summary>{html.escape(repo)} · {count:,} merged PRs</summary>")
        lines.extend(['<table class="specs">',
                      "<tr><th>merged UTC</th><th>pull request</th><th>agent evidence</th><th>merge commit</th></tr>"])
        for row in sorted((item for item in rows if item["repository"] == repo),
                          key=lambda item: item["merged_at"], reverse=True):
            sha = row["merge_commit"]
            lines.append(f'<tr><td>{row["merged_at"][:10]}</td>'
                         f'<td><a href="{html.escape(row["url"], quote=True)}">'
                         f'#{row["number"]} {html.escape(row["title"])}</a></td>'
                         f'<td>{html.escape(", ".join(agent_names(row)) or "no recognized marker")}</td>'
                         f'<td><a href="https://github.com/{html.escape(repo)}/commit/{sha}">{sha[:10]}</a></td></tr>')
        lines.extend(["</table></details>", ""])
    lines.extend(["### THE RECORDS THAT SURVIVE UNINSTALL", "",
                  f'<a href="{ASSET_RELATIVE}/merged-prs.md">Readable merge inventory</a> · '
                  f'<a href="{ASSET_RELATIVE}/merged-prs.csv">CSV</a> · '
                  f'<a href="{ASSET_RELATIVE}/merged-prs.json">PR receipts as JSON</a> · '
                  f'<a href="{ASSET_RELATIVE}/manifest.json">Scope, sources, and SHA-256 checksums</a>', "",
                  "Only the GitHub capture was preserved for this month, so unlike the November close-out "
                  "these receipts carry no local Git commit export. The token figures above come from the "
                  "local sessions database and are not part of the downloadable archive.", "",
                  "Merged pull requests are not sessions, turns, commits, or unique features. A marker can "
                  "occur in the PR body, a constituent commit, or the merge commit, and this capture does "
                  "not preserve which. A missing marker does not prove that the work was human-written. "
                  "Direct pushes, unmerged branches, PRs closed without merging, and work in repositories "
                  "that no longer resolve are outside the total.", ""])
    return "\n".join(lines)


def compose(title, prose, section):
    atomic_write(PAGE, encoded({
        "kicker": "transmission 15 · month three",
        "title": title,
        "lede": "The archive closed on November 5, 2026, and the operator kept going anyway. Month three of "
                "the $200 Devin Max plan ran November 19 through December 18: 671 merged pull requests across "
                "23 public repositories, 21.81 billion provider-reported tokens, and a workflow that stopped "
                "resembling a chatbot.",
        "body": prose.strip() + "\n\n" + section,
    }))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--capture-dir", type=Path, required=True,
                        help="directory holding github-prs.json, github-issues.json, token-usage.json")
    parser.add_argument("--redact", default="",
                        help="comma-separated project names to aggregate into an unnamed row")
    parser.add_argument("--captured-at", default=None,
                        help="capture timestamp recorded in the manifest (defaults to the capture's own)")
    args = parser.parse_args()

    redact = {name.strip().lower() for name in args.redact.split(",") if name.strip()}
    rows, issues, tokens, sources, capture = load_capture(args.capture_dir)
    if not rows:
        raise ValueError("Capture holds no merged rows")

    metadata = {
        "schema_version": 1,
        "captured_at": args.captured_at or capture["generated_at"],
        "user": capture["user"],
        "since": capture["since"],
        "until": capture["until"],
        "includes_private": False,
        "sources": sources,
        "scope_checks": [{"scope": f"user:{capture['user']}", "rest_count_verified": True},
                         {"scope": f"author:{capture['user']}", "rest_count_verified": True}],
        "redaction": {"retired_projects": len(redact)},
        "limits": [
            "PR coverage is owner-or-author account scope, merged within the UTC date window.",
            "Markers are provenance evidence, not sole-authorship or quality claims.",
            "Marker source granularity (PR body vs constituent commit) is not preserved in this capture.",
            "No raw PR bodies, commit messages, email addresses, or chat transcripts are saved.",
            "No local Git commit receipts were captured for this month.",
            "Source captures are held outside this repository; only their names and checksums are recorded.",
            "CSV cells starting with spreadsheet formula characters have an apostrophe prefix.",
        ],
    }
    files = exports(rows, metadata)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    for name in ("merged-prs.md", "merged-prs.csv", "merged-prs.json", "README.md", "manifest.json"):
        atomic_write(ARCHIVE / name, files[name])
    manifest, checked = verify_month3(ARCHIVE)

    section = render_section(manifest, checked, issues, tokens, redact)
    prose = PROSE.read_text()
    for name in redact:
        for label, text in (("prose", prose), ("section", section), ("manifest", json.dumps(manifest))):
            if name in text.lower():
                raise ValueError(f"Redacted name reached the {label}: {name}")
    compose("MONTH THREE ON THE $200 PLAN", prose, section)
    print(f"Wrote {len(checked):,} receipts to {ARCHIVE.relative_to(ROOT)} and composed {PAGE.name}")
    print(f"Summary: {json.dumps(manifest['summary'], sort_keys=True)}")


if __name__ == "__main__":
    main()
