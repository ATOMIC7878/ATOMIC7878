# Pixel District: maintenance guide

Everything you are likely to change lives in `config/`. Edit a file on GitHub, commit to `main`,
and the **Update profile** workflow redraws what changed. Allow a few minutes, plus about five more
for GitHub's image cache.

## Where things are

| Path | What it holds |
| --- | --- |
| `config/profile.yml` | Name, titles, introduction, contact links, avatar switch, weather location, language exclusions |
| `config/projects.yml` | Curated project text, tags, artwork, colours, LinkedIn post links |
| `config/skills.yml` | Self-reported skills and their category order |
| `config/journey.yml` | Journey milestones |
| `config/testing.yml` | Software testing portfolio (hidden until you add real items) |
| `config/theme.yml` | Colours and animation timing |
| `scripts/` | Data fetcher and artwork generators |
| `templates/README.template.md` | Skeleton used only if README.md loses its markers |
| `assets/` | Static artwork, fonts and icons on `main` |
| `profile-assets` branch | Data-driven artwork, the data snapshot and `SUMMARY.md` |
| `legacy/` | Your previous design and workflows, kept for reference |

## Editing the README by hand

Text between `PD:...:start` and `PD:...:end` comments is rewritten from `config/`. Anything outside
those comments, including the section headings, is left alone. Keep the headings as they are, because
the navigation buttons link to them.

## Add or change a project

New public repositories appear on their own, with a default blueprint scene and the GitHub
description. Forks and archived repositories are skipped. To curate one, add an entry to
`config/projects.yml`:

```yaml
  - repository: ATOMIC7878/MyNewApp
    title: My New App
    category: Android Development
    description: One or two honest sentences about what it does.
    technologies: [Kotlin, SQLite]
    illustration: blueprint   # waveform mri orbit forest traffic library server highway blueprint
    accent: "#65F5B4"
    map_label: App workshop
    linkedin_post: null
    visible: true
```

Optional: `achievement: "..."` adds a line with a trophy icon. Set `visible: false` to hide a
project, or list it under `settings.exclude`. Cards are always ordered by latest push date.

For a new scene, add a function to `scripts/illustrations.py` and register it in `SCENES` and
`BACKGROUNDS`.

## Add a LinkedIn demonstration

1. Put the full post address in the project's `linkedin_post` field and commit.
2. The workflow writes `docs/linkedin/<repository>.md`.
3. Paste that snippet into the README of the project repository yourself.

The profile card keeps opening the repository. No button appears anywhere until a real address
exists, and nothing here writes to your other repositories.

You can also print a snippet locally:

```
python scripts/linkedin_snippet.py LinguaShield https://www.linkedin.com/posts/your-post
```

## Show the software testing portfolio

In `config/testing.yml` set `enabled: true` and add items. Each needs at least `title` and `url`;
`type`, `description` and `linkedin_post` are optional. The section stays hidden unless both the
switch is on and a real item exists.

## Journey, skills and personal details

Add a milestone to `config/journey.yml` (`title`, `text`, `icon`, `accent`, optional `repository`
and `date`). Icons: `wheel`, `trophy`, `search`, `phone`, `bug`. Add a skill under its category in
`config/skills.yml` with `n` plus either `code` (up to three letters) or `icon`.

## What updates automatically

Roughly every six hours (cron in UTC; GitHub often starts scheduled runs late):

* repository list, descriptions of uncurated repositories, languages, stars, forks, push dates
* followers and public repository count
* contribution calendar, streaks, 30-day comparison, weekly chart, contribution city
* Mumbai weather and the time shown in the city, as a labelled snapshot
* project order, transit map and text summary

Only on a config or script change: hero, navigation, identity card, skills, journey, dividers,
contact artwork and the written introduction.

## How failures behave

* Each data section is fetched separately. A failed request keeps the previous value and logs a warning.
* Weather older than 24 hours is dropped in favour of a neutral sky marked "weather unavailable".
* If tests or validation fail, nothing is published, so the profile stays as it was.

## History and size

`profile-assets` is rewritten as a single commit on every refresh, so binary files do not pile up
there. Do not commit to that branch by hand. `main` gets a bot commit only when README text or
static artwork changes. Run `git pull` before editing locally.

## Run it locally

```
pip install -r requirements.txt
python -m unittest discover -s tests
GITHUB_TOKEN=your_token python scripts/fetch_github.py
python scripts/build.py          # add --force to redraw everything
python scripts/validate.py
pip install markdown playwright && playwright install chromium
python scripts/preview.py        # writes build/preview/
```

Never commit a token.

## Troubleshooting

* **Workflow cannot push:** Settings, Actions, General, Workflow permissions. Allow read and write.
* **Scheduled runs stopped:** GitHub disables schedules after about 60 days without repository
  activity. Open the Actions tab and enable the workflow again.
* **An image looks old:** wait a few minutes for the cache, then hard refresh.

## Known limits

* README images cannot hold several click targets or react to hover. Each button and card is its own image.
* Animation cannot be paused by the visitor. Systems set to reduce motion get still frames.
* The GitHub mobile app may show the wide layout instead of the phone layout.
* Contribution counts are what GitHub's calendar reports to the workflow token.
* Language percentages measure bytes of code, including any third-party source committed to a repository.

Fonts: Silkscreen, IBM Plex Mono and Inter under the SIL Open Font License (see `assets/fonts/`).
