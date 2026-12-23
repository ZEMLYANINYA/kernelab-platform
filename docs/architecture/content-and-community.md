# Content and community
Status: PROPOSED
CMS editorial states: draft -> review -> published -> withdrawn; rejected review returns to draft. Published revision remains visible while edits are pending. Record author, reviewer, timestamps and reason. Sanitize rich text, prohibit arbitrary HTML/scripts, validate uploads and serve untrusted files from isolated origin.
Public routes: /articles/, /research/, /projects/, /docs/, /intelligence/, /datasets/, /community/. Locale strategy pending owner approval. Canonical URLs, redirects for changed slugs, per-type sitemaps, noindex for thin/unreviewed pages, private drafts require authorization (robots is not security).
Community MVP after registration: threads, replies, reports, moderation queue, rate limits, spam controls and notifications. No direct messages or arbitrary attachments initially. Link discussions to published content using stable IDs. Moderation actions audited; appeals workflow before broad launch. Evaluate mature forum integration before building complex forum features.
Admin separates editorial CMS, research review, moderation and restricted operations; no universal staff access to all data.
