# Content and community
Status: PROPOSED future requirements; English URL baseline owner-approved.
CMS editorial states: draft -> review -> published -> withdrawn; rejected review returns to draft. Published revision remains visible while edits are pending. Record author, reviewer, timestamps and reason. Sanitize rich text, prohibit arbitrary HTML/scripts, validate uploads and serve untrusted files from isolated origin.
Public routes: /en/articles/, /en/research/, /en/projects/, /en/docs/, /en/intelligence/, /en/datasets/, /en/community/. Root redirects to /en/ (302 in spike); other locales later. Canonical URLs, redirects for changed slugs, per-type sitemaps, noindex for thin/unreviewed pages, private drafts require authorization (robots is not security).
Community MVP after registration: threads, replies, reports, moderation queue, rate limits, spam controls and notifications. No direct messages or arbitrary attachments initially. Link discussions to published content using stable IDs. Moderation actions audited; appeals workflow before broad launch. Evaluate mature forum integration before building complex forum features.
Admin separates editorial CMS, research review, moderation and restricted operations; no universal staff access to all data.

Wagtail owns content lifecycle; no duplicate CMS tables. Publication guard and withdraw/break-glass reasons mandatory per identity-and-access.md. Uploads disabled for all roles in spike. Stages: CMS, Intelligence, Accounts, Community; forum build-vs-buy ADR before community implementation.
