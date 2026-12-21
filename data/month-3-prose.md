The operator stopped treating the subscription as a chatbot and started treating it as a small engineering organization with exactly one human in it. Thirty days of local telemetry and GitHub receipts: November 19 through December 18, 2026 UTC.

This page is the third month. The <a href="epilogue.html">epilogue</a> closed the archive on November 5. The operator kept going anyway.

## THE WORK, AND WHY IT WAS CONCENTRATED THIS MONTH

Two projects took just over sixty percent of the burn this month. Last month's figure was spread across more of the shop floor.

### CAPTURE VECTOR — 226 MERGED PULL REQUESTS

The biggest build of the month was a pre-release native Rust desktop app for authoring, auditing, and publishing Boris content. It began the month as a wave-0 chassis — <code>workspace skeleton, contracts, fixture-verified stubs</code> — and an L2 shell with headless goldens, and ended it as an <span class="amber">Outlook-class</span> application with Pages, Outputs, Audit, Research, and Activity lanes.

The month's merges covered an import wizard for Substack, ENEX, Obsidian, Jekyll, Ghost, MkDocs, and Mastodon; twenty migration-related changes; companion editors; content-audit workspaces; publishing evidence lanes including a native Nostr publishing artifact chain; and element-tree goldens as the cross-OS UI gate. The repository's own orientation document still describes the product as <em>Outlook-style mailboxes over a graph compiler</em>, which is the operator's phrasing, not a reviewer's.

### VIRELAIOS — 170 MERGED PULL REQUESTS

The from-scratch AArch64 operating system kept moving: it boots on Apple silicon with no Linux, no POSIX, no QEMU, and no libc.

The month hit terminal-first boot, windowing and input work — pointer caret placement, an authenticated input channel, and a single wheel helper adopted by the scrolling apps — plus verification gates, fleet run reports, the M225 service arc from measured admission costs through socket-table sizing and a concurrent service matrix, GOEDIT draft checkpointing and recovery, GOTERM hyperlink resolution against the visible terminal grid, and the M244 Welcome and Help onboarding pass with keyboard and pointer access and workspace restore.

### THE BORIS ECOSYSTEM — 129 MERGED PULL REQUESTS

Boris itself merged 63: its first calendar-versioned release, incremental-publication benchmarks, incremental link-invalidation fixes, editor validation kept in sync with Preview and Watch, and starter profiles. Boris migration lab merged 32, contract-driven the whole way: machine-readable CLI contracts, schema validation in CI, and per-source fixtures for atproto, substack, enex, mkdocs, and mastodon. Boris content audit merged 34, with findings and baseline schemas, deterministic provenance, and a memory reduction that changed no findings.

### FILED.FYI — 30 MERGED PULL REQUESTS

The production archive gained companion verse, virelai and epitaph collections, working-draft recovery, and a roadside fuel custody record.

### GOSTALGIA, AND THE LONG TAIL

Gostalgia was the surprise of the opening week: <strong>39 merged pull requests and 49 issues in four days</strong>, November 19 through 22, covering the shell, notes, and compendium under a scoped session-bound save-grant flow.

The rest of the long tail: brownnote native-plugin and recovery repairs; splorp's release folders and graphic standards manual, all landing on December 15; wyla and la-famille at ten merged pull requests each; oliver; and two upstream Bubble Tea fixes, one for a signal subscription that died during shutdown and one for a panic on uncomparable color values.

## HOW IT WAS ACTUALLY RUN

The wins did not come from asking one bot to build the app. They came from treating issues as claims, lanes as separate worktrees, pull requests as evidence, review as adversarial, and merges as decisions that need proof. GitHub became the control plane. The models wrote the code; the system around them made the code useful.

## WHAT THE TOKEN NUMBER DOES NOT SAY

The headline token figure is real provider traffic and almost none of it is new reasoning. <strong>93.8 percent of it was cache reads.</strong> The non-cache-read total was 1.34 billion tokens, and actual model output was 121.7 million. Additions and deletions include lockfile and dependency churn, so diff size is a scale marker, not a productivity score. Some of the burn was exploratory or local-only rather than shipped work.

## WHAT GITHUB'S LABELS MISS

Of the 671 merged pull requests in the month, <strong>357 carry an explicit Devin marker</strong>, one carries a Factory marker, and <strong>313 carry no recognized agent marker at all</strong>. That does not mean 313 pull requests were written by hand. It means provenance labels count a workflow, not the work, and they undercount it badly now that most of this runs through local orchestration instead of the old labeled-bot pull-request path. Direct pushes to default branches are not pull requests and never appear in the total at all.

## WAS THE $200 WORTH IT

Yes, but not because billions of tokens are a good party trick, and not because every experiment survived. It was worth it because the bottleneck moved. Less time went into typing implementation; more went into deciding what should exist, what evidence should count, and what deserved to merge. Month three was less about volume for its own sake, and more about the swarm starting to behave like an engineering system.
