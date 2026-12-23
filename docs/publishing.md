# Publishing the newsletter archive

The public archive is at https://tmmpix-max.github.io/newsletter_archive/.
The original ZIP is historical. The Pages build reads the restored issues.json alongside it.

The Sunday Codex task uses the connected cloud environment with MAILCHIMP_API_KEY
and MAILCHIMP_SERVER_PREFIX. Keep both outside the repository. To repeat the task
from a clean checkout of main, install beautifulsoup4==4.15.0 in a temporary Python
environment, then run these commands from the repository root.

    python scripts/sync.py
    python scripts/build_site.py issues.json /tmp/newsletter-site
    git diff -- issues.json

Check new introductions, photographs, and captions before committing only issues.json
directly to main. Run gh workflow run publish-newsletter.yml --ref main and check
the resulting deployment in Actions. No pull request is needed.

The importer recognizes sent New Sunday email and General Newsletter campaigns.
It skips resends, tests and previously stored IDs. If Mailchimp changes its
template or campaign naming, check scripts/sync.py before publishing.
