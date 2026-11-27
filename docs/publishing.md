# Connect the archive to SmugMug

The gallery builds from the original-send snapshot in `photography-newsletter-archive.zip`. It uses public Mailchimp photo URLs and requires no API key to build or browse. Weekly synchronization is a separate step.

1. In GitHub, open **Settings → Pages** and select **GitHub Actions** as the source. Pages availability depends on the repository's visibility and plan.
2. In **Actions → Publish newsletter archive**, select **Run workflow** on `main`. Open the deployment URL listed by the successful run.
3. Check the latest issue, an older issue, original Mailchimp links, and the layout on desktop and phone. Compare the design with the live portfolio before linking it.
4. In the SmugMug site editor, edit the main navigation menu and add **Newsletter Archive** with the deployed gallery's HTTPS URL as the external destination. Preview the edit before publishing it. The exact editor controls need confirmation in the Portfolio account.

The expected Pages URL is `https://tmmpix-max.github.io/newsletter_archive/`. Use the actual deployment URL for the menu entry. The gallery header links back to Tom Mueller Photography.
