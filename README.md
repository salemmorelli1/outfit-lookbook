# Outfit Lookbook

A GitHub Pages gallery of 93 original flat lays. **Suggested** adds ten new complete combinations on the 14th of February, April, June, August, October and December. The December 2026 edition is included. Open `site/index.html` to preview the site locally.

## Publish from Windows

1. Sign in to GitHub and create an empty public repository named `outfit-lookbook` under `salemmorelli1`. Leave the README, license and .gitignore options empty. [Create repository](https://github.com/new)
2. Download the project ZIP to Downloads. In Git Bash, run the commands below. If you already extracted it, open Git Bash in the directory containing this README and start at `git init`.

```bash
mkdir -p ~/GitHub
unzip ~/Downloads/Outfit_Lookbook_Automated.zip -d ~/GitHub
cd ~/GitHub/outfit-lookbook
git init -b main
git add .
git commit -m "Add outfit lookbook and scheduled suggestions"
git remote add origin https://github.com/salemmorelli1/outfit-lookbook.git
git push -u origin main
```

3. In the repository, open **Settings → Pages → Build and deployment → Source** and select **GitHub Actions**. The first push can start a run before Pages is enabled.
4. Under **Actions → Publish outfit lookbook**, choose **Run workflow**, select **main** and run it. Open the successful **deploy** job and follow its website link. The expected address is [salemmorelli1.github.io/outfit-lookbook](https://salemmorelli1.github.io/outfit-lookbook/).
5. Open **Suggested** to see the ten combinations. Select an edition, inspect the reference photos, expand **Complete outfit**, or save a look with the heart. **Match pieces** searches the originals and published recommendations together. Saved looks stay in this browser.

## What gets published

The Python generator uses the inventory in the HTML catalog. Each outfit takes its top, optional layers and hat from one look. Its bottom, socks, shoes and applicable belt come from a second look with a compatible style. Every edition uses all three signature pairs, favors shorts more often in warmer editions, and blocks previously used top-and-bottom combinations by normalized catalog name. Changing only the shoes or accessories cannot qualify a pairing as new. The two photos on each card identify the source looks. No image service, paid model or API key is needed.

- `.github/workflows/publish-lookbook.yml` runs the generator, commits the resulting archive and publishes only the `site/` directory.
- `scripts/refresh.py` validates the catalog and selects ten pairings for each due edition. Re-running it for an existing edition preserves all ten choices. A missed edition is filled in on the next successful run. The generator stops with a clear error if the inventory runs out of unused pairings.
- `data/editions/YYYY-MM-DD.json` stores the exact recipes and source IDs. Keep this history in Git. `site/editions.js` contains the archive for browsers and is rebuilt by the workflow.
- `data/catalog-check.json` records the monthly inventory and image check. The schedule runs at 09:17 UTC on the 14th and 15th of each month. The second date provides a retry. Odd months verify the catalog, and new editions are due only in even months. GitHub may delay scheduled runs.

## If a run fails

- **Pages deployment**. Confirm the Pages source is **GitHub Actions**, then run the workflow again.
- **403 or protected branch during the archive commit**. The build job requests `contents: write` for GitHub’s built-in token. Confirm repository or organization policies permit the workflow to commit the archive to `main`. The deploy job requests `pages: write` and `id-token: write`.
- **No scheduled runs**. Check that Actions and the workflow are enabled, and that `main` is the default branch. GitHub can disable public-repository schedules after 60 days of inactivity. The monthly catalog check is recorded in Git between issues. Use **Enable workflow** if necessary, then **Run workflow**.
- **Concurrent changes**. A failed push never force-overwrites your branch. Re-run the workflow on the latest `main`.

To verify locally, use `python scripts/refresh.py` from the repository root with Python 3.9 or newer. To preview a future issue, use a disposable copy and run `python scripts/refresh.py --as-of 2027-02-14`. Open `site/index.html#suggested` from that copy.

[GitHub Pages setup](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [GitHub Actions schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
