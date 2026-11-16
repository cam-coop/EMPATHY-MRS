# EMPATHY-MRS: Music choice study

Web app for a study on whether a **rule-based, feedback-driven music recommender** makes choosing a song feel easier than a **static list** (perceived decision difficulty, effort, confidence, and interaction behavior).

Participants pick a mood and a listening goal, listen to a list of 5 songs, and choose one. Before and after, they answer short questionnaires. The app randomly assigns each participant to one of two conditions and logs everything needed for analysis.

## The two conditions

Both conditions start with the **same fixed list of 5 songs** for a given mood and goal, so the only difference is adaptation.

| | Static | Adaptive |
|---|---|---|
| "I like this" | Highlights the song | Highlights the song and is used to rank replacements |
| "Not for me" | Greys the song out (list unchanged) | Replaces the song with the best-scoring track from the pool |
| Replacement rule | None | Favors tag overlap with liked songs; penalizes tag overlap and artists of skipped songs and artists already on the list |

Participants are assigned to whichever condition currently has fewer people (random on ties). This is a between-subjects design.

## Participant flow

1. Consent
2. Pre-questionnaire: mood, then goal (only goals valid for that mood), plus baseline items
3. Song list: each song must be heard for `MIN_LISTEN_SEC` seconds (default 20) and rated (1-5) before "Pick this song" unlocks
4. Post-questionnaire (1-7 scale items)
5. Thank-you page

Songs are labeled "Song 1" to "Song 5" so titles and artists don't influence choices. A fallback "Open it here" link goes to the track's Jamendo page, which does show the title, so those clicks are logged as `jamendo_click`.

## Project structure

```
app.py               logic only: routes, song rules, database, export
questionnaire.py     questionnaire wording (edit this to change items)
requirements.txt
song_pool_final.csv  the song pool (see "Song pool" below)
templates/           pages (consent, pre, songs, post, done)
static/              style.css, songs.js (player, timer, ratings), pre.js
```

Where to change things:

- **Questionnaire items, scale labels, goal names, per-song rating question:** `questionnaire.py`
- **Consent text and researcher contact:** `templates/consent.html`
- **Colors and layout:** `static/style.css`
- **Listening time, list size, extra moods:** top of `app.py` (`MIN_LISTEN_SEC`, `LIST_SIZE`, `EXTRA_MOODS`)

## Run it locally

```
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000.

Environment variables:

| Variable | Purpose |
|---|---|
| `ADMIN_TOKEN` | Token needed for the export URLs. Default is `change-me`, so set your own before real use. |
| `SECRET_KEY` | Flask session key. Set your own before real use. |
| `FORCE_COND` | `static` or `adaptive`. Forces one condition, for testing only. **Do not set during real sessions.** |

PowerShell example: `$env:FORCE_COND="adaptive"; python app.py`
Command Prompt: `set FORCE_COND=adaptive` then `python app.py`

## Data and export

The app creates `study.db` (SQLite) on first run. **It holds participant responses: never commit it** (it is listed in `.gitignore`).

Tables:

- `participants`: anonymous id, condition, mood, goal, current list, chosen track
- `answers`: every questionnaire response (`phase` is `pre` or `post`)
- `events`: timestamped interaction log

Export (replace the token with your `ADMIN_TOKEN`):

```
/export/participants.csv?token=...
/export/answers.csv?token=...
/export/events.csv?token=...
```

Event types: `consent`, `list_shown`, `play`, `pause`, `ended`, `like`, `unlike`, `skip`, `unskip`, `rate_fit`, `list_updated`, `choose`, `audio_error`, `jamendo_click`, `finished`.

Analysis notes:

- **Decision time:** from the participant's first `list_shown` to `choose`. A page refresh logs another `list_shown`, so use the first one.
- **Listening time** can be reconstructed from `play`, `pause` and `ended` events (the `detail` field holds the playback position in seconds).
- **Skips** are logged in both conditions.
- Adaptive participants may listen to and rate more songs (replacements must also be heard), so consider listening time separately from decision time.
- Delete `study.db` before real data collection so test runs don't count as participants, and download the three CSVs after every session as a backup.

## Song pool

`song_pool_final.csv` is built from the [MTG-Jamendo Dataset](https://github.com/MTG/mtg-jamendo-dataset) mood/theme subset (`autotagging_moodtheme.tsv`). Required columns: `track_id`, `artist_id`, `mood`, `goal_cats`, `audio_url`, `url`. Optional: `tags` (mood tags separated by `|`), used by the adaptive rules.

How it was prepared (in Google Colab):

1. Loaded the mood/theme file and grouped uploader tags into 5 moods (happy, calm, sad, energetic, dark) and 4 goals (relax, focus, pumped, feel). Tags used for goals are not used for moods, so the two inputs stay separate.
2. Kept tracks with exactly one mood category and a duration of 120-360 s, capped tracks per artist, and kept mood x goal combinations with at least 30 tracks (13 combinations).
3. Merged titles, artists and Jamendo links from `raw.meta.tsv`.
4. Fetched streamable audio URLs from the Jamendo API and dropped tracks without one (376 tracks remained).
5. Re-attached each track's mood tags as the `tags` column.

## Credits and license notes

- MTG-Jamendo Dataset: Bogdanov, D., Won M., Tovstogan P., Porter A., & Serra X. (2019). *The MTG-Jamendo Dataset for Automatic Music Tagging.* Machine Learning for Music Discovery Workshop, ICML 2019.
- The dataset is for **non-commercial research and academic use**. Audio is distributed under per-track Creative Commons licenses (see the dataset's `audio_licenses.txt`). Credit the artists where required.

### Testing both conditions

Test **static first, then adaptive**, going through the full flow each time:

1. Run with `FORCE_COND=static`. "Not for me" should only grey the song out.
2. Stop the app (Ctrl+C), then run with `FORCE_COND=adaptive`. "Not for me" should replace the song and show a "changed" banner.
3. Delete `study.db` afterward so test runs don't count as participants.