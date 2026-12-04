# Publish your solar atlas

The generator runs on GitHub's standard Ubuntu runner using Python's standard library. Your laptop can be offline after setup. The bundled panels show a pending state until the first successful GitHub refresh. The first successful workflow run renders the live panels from GitHub data.

## Repository layout

```text
avinashsingh539/
├── .github/
│   └── workflows/
│       └── update-solar-system.yml
├── assets/
│   ├── avatar-fallback.png
│   ├── mission.svg
│   ├── languages.svg
│   ├── tech-stack.svg
│   ├── comms-{leetcode,email,linkedin,pagefault}.svg
│   ├── solar-system.svg
│   ├── profile-card.svg
│   ├── moons-grid.svg
│   └── stats-orbit.svg
├── github_data.py
├── generate_svgs.py
├── README.md
└── SETUP.md
```

## 1. Install the files on Windows

1. Sign in to GitHub as **avinashsingh539**. Open the public repository **avinashsingh539/avinashsingh539**, or create a public repository named exactly **avinashsingh539**. For a new repository, initialize it with a README so it has a default branch.
2. Extract the downloaded ZIP using **Extract All** in Windows Explorer.
3. Open PowerShell in a working directory and clone the profile repository. If you already have a local clone, open that folder and run `git pull --ff-only` instead.

   ```powershell
   git clone https://github.com/avinashsingh539/avinashsingh539.git
   cd avinashsingh539
   ```

4. Copy the contents of the extracted package into the clone alongside its existing README. Include the **.github** folder. Turn on **View → Show → Hidden items** if needed. The new README becomes your profile layout. If keeping existing sections, copy them into the new README outside the two HTML comment markers. Keep the assets and workflow at the paths shown above.
5. From PowerShell inside the clone, review and publish these specific files.

   ```powershell
   git add -- .github/workflows/update-solar-system.yml assets/ github_data.py generate_svgs.py README.md SETUP.md
   git diff --cached --stat
   git commit -m "Launch my solar atlas profile"
   git push
   ```

## 2. Run the first update

1. In the repository, open **Actions → Update Solar System → Run workflow**.
2. Choose the default branch and click **Run workflow**. If prompted to enable Actions, enable it first.
3. Open the run and expand **Fetch telemetry and render** and **Publish changed plates and repository links**. A successful first run creates a **Refresh solar atlas** commit.
4. Visit [your GitHub profile](https://github.com/avinashsingh539). The hero's upper-right corner now shows a UTC date. If an old image is cached, check the SVG in the latest commit.

Pushing to the default branch also refreshes the profile. The schedule is 00:17, 06:17, 12:17 and 18:17 UTC, corresponding to **05:47, 11:47, 17:47 and 23:47 IST**. GitHub may delay scheduled jobs. The workflow skips a commit when the rendered files and repository links match.

## 3. Optional GH_TOKEN secret

Start with the automatic workflow token. The job requests `contents: write` to publish. A separate read token is useful when the automatic token cannot access profile data or when you want the contribution totals visible to your own account.

1. In your personal GitHub settings, open **Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**. Choose your account as resource owner, give the token an expiration, and start with **Public repositories (read-only)** for public telemetry. If you deliberately include private contribution counts, grant read access only to the intended repositories as needed. Those aggregate counts will be public in the SVGs.
2. In **avinashsingh539/avinashsingh539**, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Enter **GH_TOKEN** for the name. Paste the token into **Secret**, select **Add secret**, then rerun the workflow. Keep the value out of your code.
4. The generator uses the secret for API reads. Checkout and the commit step still use the built-in workflow token.

## How the display is calculated

| Element | Definition |
| --- | --- |
| Planets and language bars | Top five languages ranked by classified bytes across all owned, public, non-fork repositories. Shares use all languages in the denominator and display two decimal places. Planet area follows usage with a minimum size for visibility. The same color identifies a language across all plates in a render. |
| Moons | Each refresh reads the public repository pins from your GitHub profile in display order. Pin, unpin, or reorder a repository on GitHub to change the cards and the links beneath them at the next refresh. A moon orbits the planet matching the repository's primary language. Repos outside the top five still have a card. Markdown links below the grid open each repository. |
| Comets | One comet per recent public PushEvent, capped at five. Samples the latest available public events, up to 300, within the last seven days. A push can contain multiple commits. |
| Followers, repositories and stars | GitHub follower count, count of owned public repositories including forks, and sum of stars received by those repositories. |
| Total contributions | Sum of daily contribution counts visible to the read token across the account history. GitHub determines which activity qualifies. |
| Heatmap | Current Sunday-based week in UTC plus the preceding 25 weeks. Future dates stay blank. The five colors represent 0, 1–2, 3–5, 6–9 and 10+ contributions. |
| Days in orbit and longest orbit | Main numbers count consecutive contribution dates as in the reference ZIP. The small Daily Commit Streak values count qualifying commit dates only. A streak through yesterday stays current while today is still open. Longest streak uses all available history, including runs across December and January. |
| Revolutions | GitHub's qualifying commit contributions since January 1 UTC. The heatmap also includes other contribution types. |

## Local preview in VS Code

Open the repository folder. With Python 3.10+ installed, use the integrated PowerShell terminal.

```powershell
py -3 generate_svgs.py --demo
Start-Process .\preview\assets\solar-system.svg
```

Demo mode writes sample files exclusively under preview/. An authenticated run uses the same entry point without `--demo`. To run locally without placing your token in command history, start a fresh PowerShell session in the repository and run:

```powershell
$credential = Get-Credential -UserName "avinashsingh539" -Message "Enter your GitHub read token as the password"
$env:GH_TOKEN = $credential.GetNetworkCredential().Password
try { py -3 generate_svgs.py } finally { Remove-Item Env:GH_TOKEN }
```

## Troubleshooting

- **Workflow missing.** Confirm that the YAML is under `.github/workflows/` on the default branch. A nested ZIP folder prevents detection.
- **API returns 401 or 403.** Check token expiration, access and rate limits in the failed step. An invalid optional secret takes precedence over the automatic token. Replace or remove it and rerun.
- **Publish step rejected.** Ensure repository and organization Actions policies permit contents writes. The default branch must allow the workflow's direct push. Concurrent edits can also reject a push. Rerun against the latest branch tip. The workflow never force-pushes.
- **Nothing changed.** This is expected when the public data and UTC date are the same. GitHub caches profile images and some API data updates asynchronously.
- **Customize.** Edit typography, colors, profile copy and rendering functions in `generate_svgs.py`. Data queries live in `github_data.py`. The region between `<!-- orbits:start -->` and `<!-- orbits:end -->` is generated. Keep your own Markdown outside it.

GitHub documentation · [Profile README](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme) · [Workflow schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) · [Repository secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)

## Profile upgrades

On your profile, click **Edit mission**, change the sentence beneath **Current mission** in README.md, and commit to the default branch. The mission is ordinary Markdown. Only repository links inside the orbit markers are generated. Commit ages reflect the last six-hour refresh. The public avatar download falls back to the bundled portrait. Open a downloaded Orbit Log SVG directly to use native day tooltips. Grid colors and main orbit streaks include all contributions.
