# Market Review

Standalone public Python workflow for a single reader. No brokerage access, website deployment, paid AI, GitHub Secrets or Mac runner. Public source code includes a recipient public key. Never put the matching private reader in this repository.

## Operation

Use only a public standalone repository on its default branch. Workflow runs use standard Ubuntu. Manual preview exercises all three formats on a temporary runner. Scheduled mode checks hourly around minute 04, with daily targets 08:04 and 20:04 Malaysia time and a Sunday review at 18:04. These are start times, not guaranteed deadlines. There is a three-hour catch-up window. The ENABLE_REVIEW repository variable must equal yes for scheduled execution. Disable the workflow in Actions to stop all runs.

Only files in sealed/ are updated. Publication dates, sizes, timing and truncated hashes of normalised public headlines are public. Headline hashes allow equality checks and can be matched against known headlines. They are not private tracking data. The public collector checks generic news topics and does not process private records. Reports and pending news batches use AES-256-GCM with fresh random keys wrapped by RSA-OAEP SHA-256. No private key is needed by Actions. Only the latest edition of each kind is stored at its named path. Older versions remain in public Git history in encrypted form. Retrieving the public key does not permit reading the reports. Anyone with it can generate new ciphertext, so only use files from the trusted repository. Never publish the reader. Plaintext exists transiently inside the runner while collecting. This is unsuitable for personal or confidential inputs. Verify provider rights before redistribution.

Daily reports use the previous 24 hours of available stories plus newly found items since the previous daily issue. Weekly editions use a seven-day feed window and five-observation comparisons, which can differ from a calendar week. Provider windows, outages, revisions, delays and holiday data can affect results. No completeness guarantee. Market readings are indicative unadjusted price observations. FRED, Yahoo Finance, Fed, ECB, BLS and Google News are used. Headline ranks use keywords. They are leads for manual research.

## Validation

Python 3.11+ with cryptography. Run python3 -m unittest -q, then python3 cloud.py --preview. The preview folder stays local. Never push files other than the allowlisted source files and sealed outputs. setup.py, a local scheduler and a local database are unnecessary. No Actions artifact uploads or caches are configured. Inspect scheduled runs periodically. GitHub may disable public schedules after 60 days without repository activity.
