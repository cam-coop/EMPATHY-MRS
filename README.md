# EMPATHY-MRS: Music choice study

A small web app for a study that asks one question: **does a music list that adapts to your feedback make choosing a song feel easier than a list that never changes?**

We measure how hard the choice felt (difficulty, effort, confidence) and how people used the page (plays, skips, time to choose).

## How it works (in plain words)

1. A participant says how they feel (**mood**) and what they want from the music (**goal**).
2. The app shows **5 songs**. They listen to each one, rate it, and pick the one they would play.
3. They answer a short questionnaire before and after.

Each participant is automatically given **one of two versions**:

| | Static version | Adaptive version |
|---|---|---|
| Starting list | Same 5 songs | Same 5 songs |
| "I like this" | Highlights the song | Highlights the song and helps pick replacements |
| "Not for me" | Greys the song out. The list stays the same | Swaps the song for a better match and shows a short "changed" banner |

Both versions start with the same list for the same mood and goal, so the only difference is whether the list adapts. Each person goes through the app **once**, with one version. The app keeps the two groups the same size.

**How the adaptive version picks a replacement:** every song has tags (mood, genre, instrument). The app scores each song in the pool by how similar its tags are to the songs the participant liked, and how different they are from the ones they skipped (cosine similarity). Genre and instrument tags count fully and mood tags count half. It avoids artists already on the list.

## Quick start

```
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000.

### Testing

Always test **static first, then adaptive**, and click through the whole flow each time.

Command Prompt:
```
set FORCE_COND=static
python app.py
```
Stop the app with Ctrl+C, then repeat with `set FORCE_COND=adaptive`. (PowerShell: `$env:FORCE_COND="static"; python app.py`.)

What to check:
- **Static:** "Not for me" only greys the song out.
- **Adaptive:** "Not for me" swaps the song and shows an amber banner on the new one.
- Songs play, and your questionnaire and consent wording show up.
- It also works in a phone-sized window.

When you are done:
- Clear the setting with `set FORCE_COND=` (or open a new terminal).
- **Delete `study.db`** so your test runs don't count as participants.

`FORCE_COND` is for testing only. If it is set during real sessions, everyone gets the same version.

## What each file does

```
app.py               the logic: pages, song rules, database, data export
questionnaire.py     the questionnaire wording
song_pool_final.csv  the songs the app can choose from
requirements.txt     what to install
templates/           the pages (consent, pre, songs, post, done)
static/              style.css (look), songs.js (player, timer, buttons), pre.js (mood and goal)
```

Where to change things:

| I want to change... | Edit |
|---|---|
| Questionnaire items, the 1-5 song rating question, scale labels, goal names | `questionnaire.py` |
| Consent text and researcher contact | `templates/consent.html` |
| Colors and layout | `static/style.css` |
| Listening time (default 20 seconds), list size | top of `app.py` (`MIN_LISTEN_SEC`, `LIST_SIZE`) |
| How much genre, instrument and mood tags count | top of `app.py` (`TAG_WEIGHT`) |

## The participant flow

1. Consent
2. Pre-questionnaire: mood, then goal (only goals that have songs for that mood), plus a few baseline questions
3. Song list: each song must be heard for 20 seconds and rated (1-5) before "Pick this song" unlocks
4. Post-questionnaire (1-7 scale)
5. Thank-you page

Songs are labeled "Song 1" to "Song 5" so titles and artists don't influence the choice. An "Open it here" link under each song goes to its Jamendo page in case the audio doesn't load. That page shows the title, so clicks are logged as `jamendo_click`.

## Data

The app creates a file called `study.db` the first time it runs. It holds participant responses, so **never commit it** (it is listed in `.gitignore`).

It has three tables:

- `participants`: anonymous id, version (static or adaptive), mood, goal, chosen song
- `answers`: every questionnaire answer (`phase` is `pre` or `post`)
- `events`: everything participants did, with timestamps

To download the data as CSV files, open these links while the app is running (use your own `ADMIN_TOKEN` as the token):

```
/export/participants.csv?token=...
/export/answers.csv?token=...
/export/events.csv?token=...
```

Event types: `consent`, `list_shown`, `play`, `pause`, `ended`, `like`, `unlike`, `skip`, `unskip`, `rate_fit`, `list_updated`, `choose`, `audio_error`, `jamendo_click`, `finished`.

Notes for analysis:

- **Decision time** = from the participant's first `list_shown` to `choose`. A page refresh logs another `list_shown`, so use the first one.
- **Listening time** can be worked out from `play`, `pause` and `ended` (the `detail` column holds the position in seconds).
- Skips are logged in both versions.
- Adaptive participants may hear and rate more songs, because replacements must be heard too. Look at listening time separately from decision time.
- Download the three CSVs after every session as a backup.

## The song pool

`song_pool_final.csv` has a few hundred songs from the [MTG-Jamendo Dataset](https://github.com/MTG/mtg-jamendo-dataset), covering 13 mood and goal combinations.

Columns the app needs: `track_id`, `artist_id`, `mood`, `goal_cats`, `audio_url`, `url`. The `tags` column holds each song's mood, genre and instrument tags, like `genre---pop|instrument---piano|mood/theme---calm`.

It was built with the Colab notebook `song_pool_preprocessing.ipynb`. You only need to run that if you want to change the pool. In short, it:

1. Groups the dataset's mood tags into 5 moods (happy, calm, sad, energetic, dark) and 4 goals (relax, focus, pumped, feel)
2. Keeps songs of 2-6 minutes that fit exactly one mood, with at most 3 songs per artist
3. Keeps only mood and goal combinations that have at least 30 songs
4. Adds titles and links, then gets playable audio URLs from the Jamendo API (songs without one are dropped)
5. Adds all tags and saves the CSV

Things to know:

- Mood labels come from **uploaders' tags**, so they are noisy. Listen to a few songs per mood before running participants.
- Audio links come from the Jamendo API and can expire or fail on some devices. Test them again on the day of each session.
- Check that `audio_url` values don't contain a Jamendo `client_id`. If they do, keep the repo private. Never commit API keys.

## Before running real participants

- [ ] Final questionnaire items in `questionnaire.py`
- [ ] Researcher contact in `templates/consent.html`, and ethics approval
- [ ] Set your own `ADMIN_TOKEN` and `SECRET_KEY`, and make sure `FORCE_COND` is not set
- [ ] Pilot with 2-3 people on their own phones, then delete `study.db`
- [ ] Choose where to host the app (check that the host keeps the `study.db` file)
- [ ] Confirm the number of participants and the analysis plan

## Credits and license

- MTG-Jamendo Dataset: Bogdanov, D., Won M., Tovstogan P., Porter A., & Serra X. (2019). *The MTG-Jamendo Dataset for Automatic Music Tagging.* Machine Learning for Music Discovery Workshop, ICML 2019.
- The dataset is for **non-commercial research and academic use**. The audio is under per-track Creative Commons licenses (see the dataset's `audio_licenses.txt`). Credit the artists where required.