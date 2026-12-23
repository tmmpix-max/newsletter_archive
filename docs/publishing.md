# Weekly publishing

Send the replicated Mailchimp newsletter as usual. No merge or manual deployment is required.

* Sunday 4:30 a.m. Eastern (15 minutes after the send) — the connected Codex task runs scripts/publish.sh in a clean checkout of main. It uses MAILCHIMP_API_KEY and optionally MAILCHIMP_SERVER_PREFIX from the cloud environment. It fetches sent originals, builds the site for validation and pushes only changed issues.json directly to main. It then immediately triggers the Pages deployment.
* Sunday 16:15 UTC backup deployment — publish-newsletter.yml builds the archive and deploys to https://tmmpix-max.github.io/newsletter_archive/. The import step is skipped when GitHub lacks the key. If the repository Actions secret MAILCHIMP_API_KEY is configured, the workflow runs the importer itself. After confirming that step succeeds, disable the Codex schedule.

For a late send or recovery, run scripts/publish.sh without arguments from a clean checkout with Mailchimp credentials, git push access and authenticated GitHub CLI. This also dispatches the Pages workflow. Existing campaign IDs are skipped, so retries are safe. Check the deployment in Actions.

The importer recognizes sent New Sunday email and General Newsletter campaigns. It excludes tests and resends. Review scripts/sync.py if campaign naming or templates change. The ZIP is historical. The build reads issues.json.

Both publishing paths rebuild all pages with scripts/build_site.py from main.
Edit the shared template and site/archive.css for future design changes.
The build versions the stylesheet and logo by file content and checks navigation,
issue introductions, recent links and the back-to-top link before publishing.
Update the layout checks alongside intentional changes to these features.

The importer accepts sent regular campaigns titled New Sunday email or General Newsletter with optional numbered Mailchimp copy suffixes. Other names are skipped. Changes to the account, image hosts or template may require an update to scripts/validation.py and scripts/sync.py. Invalid imports stop before a push. Run python3 -m unittest discover -s scripts with Beautiful Soup installed to test.

Pages uses a Content Security Policy and no-referrer policy in HTML. Custom HTTP response headers require a hosting layer that supports them. Review the pinned GitHub Actions release commits when updating dependencies.
