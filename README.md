# EMPATHY-MRS: Music choice study

**Project title:** Development of an Empathic, Feedback-Driven Music Recommendation System for Reducing Perceived Decision Difficulty

**Team members:** Anne Camille Samonte, Allysa Luise Nelfa Villamor, Christopher Vincent Camarao Soriano  *(EMPATHY course project, Group 2)*

**Live demo:** https://musicare.pythonanywhere.com *(hosted on PythonAnywhere's free tier. The deployment expires on December 21, 2026, after which the app can be run locally, see [Setup and execution](#setup-and-execution))*

## Contents

1. [Project overview](#project-overview)
2. [Submission contents](#submission-contents)
3. [Tools and dependencies](#tools-and-dependencies)
4. [Setup and execution](#setup-and-execution)
5. [Demos & Screenshots](#demos--screenshots)
6. [Deployment](#deployment)
7. [Data and analysis](#data)
8. [The song pool](#the-song-pool)
9. [Expected outputs](#expected-outputs)
10. [Known limitations](#known-limitations)
11. [Generative AI use](#generative-ai-use)
12. [Credits and license](#credits-and-license)

## Project overview

A small web application for a study that asks one question: **does a music list that adapts to your feedback make choosing a song feel easier than a list that never changes?**

We measure how hard the choice felt in terms of difficulty, effort, and confidence. As well as how well the songs matched what participants wanted considering the concepts of empathy, alignment, appropriateness, and satisfaction. Last, we measured how people used the page through the interaction logs of plays, skips, and time to choose.

### How it works (in plain words)

1. A participant says how they feel (**mood**) and what they want from the music (**goal**).
2. The app shows **5 songs**. They listen to each one, rate it, and pick the one they would play.
3. They answer a short questionnaire before and after.

Each participant is automatically given **one of two versions**:

| | Static version | Adaptive version |
|---|---|---|
| Starting list | Same 5 songs | Same 5 songs |
| "I like this" | Highlights the song | Highlights the song and is used to pick replacements |
| "Not for me" | Greys the song out. The list stays the same | Swaps the song for a better match and shows a short "changed" banner |

Both versions start with the same list for the same mood and goal, so the only difference is whether the list adapts. Each person goes through the app **once**, with one version. The app gives each new participant the version that has fewer participants so far and random if equal, which keeps the two groups the same size.

**How the adaptive version picks a replacement:** every song has tags (mood, genre, instrument). Each candidate song from the same mood and goal is scored by how similar its tags are to the songs the participant liked, minus how similar they are to the songs the participant skipped (weighted cosine similarity). Genre and instrument tags count fully and mood tags count half. Artists the participant already skipped are penalized, and artists already on the list are avoided where possible. Ratings are recorded but are not used by this rule, and the app does not try to detect emotions.

## Submission contents

```
app.py               the logic: pages, song rules, database, data export
questionnaire.py     the questionnaire wording
song_pool_final.csv  the songs the app can choose from
requirements.txt     what to install (app only)
README.md            this file
results/             exported study data (3 CSV files) and analysis.py
notebooks/           song_pool_preprocessing.ipynb: how the song pool was built
DEMO/                demos and screenshots of the app (both versions)
templates/           the pages (consent, pre, songs, post, done)
static/              style.css (look), songs.js (player, timer, buttons), pre.js (mood and goal)
```

## Tools and dependencies

- **Language:** Python 3 (backend and analysis), plus HTML, CSS and JavaScript (front end)
- **App:** [Flask](https://flask.palletsprojects.com/) (web framework), SQLite (database, via Python's `sqlite3`), pandas (loading the song pool and CSV export)
- **Analysis:** SciPy (Mann-Whitney U and Spearman tests) and NumPy
- **Dataset:** [MTG-Jamendo Dataset](https://github.com/MTG/mtg-jamendo-dataset), mood/theme subset (Bogdanov et al., 2019)
- **Audio:** streamed from the [Jamendo API](https://developer.jamendo.com/); no audio files are stored in this repository
- **Hosting:** PythonAnywhere
- **Song pool notebook:** Google Colab (Jupyter) with pandas and requests

`requirements.txt` lists `flask` and `pandas`, which is all the app needs. The analysis also needs `scipy` and `numpy`.

## Setup and execution

### Run the app

```
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000.

### Run the analysis

```
pip install scipy numpy
python results/analysis.py results
```

Run both from the repository root. See [Data and analysis](#data) for what the analysis prints.

### Testing the two versions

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

### The participant flow

1. Consent
2. Pre-questionnaire: mood, then goal (only goals that have songs for that mood), plus two baseline questions
3. Song list: each song must be heard for 20 seconds and rated (1-5) before "Pick this song" unlocks
4. Post-questionnaire (1-7 scale)
5. Thank-you page

Songs are labeled "Song 1" to "Song 5" so titles and artists don't influence the choice. An "Open it here" link under each song goes to its Jamendo page in case the audio doesn't load. That page shows the title, so clicks are logged as `jamendo_click`.

## Demos & Screenshots

Demos and screenshots are in the `DEMO/` folder.

| Step | Media |
| --- | --- |
| Consent | ![Consent](DEMO/01-consent.png) |
| Mood and goal selection | [Mood and goal demo](DEMO/02-mood-goal.mp4) |
| Song list | ![Song list](DEMO/03-song-list.png) |
| Static: "Not for me" greys the song out | [Static version demo](DEMO/04-static-not-for-me.mp4) |
| Adaptive: song replaced, with a "changed" banner | [Adaptive version demo](DEMO/05-adaptive-replacement.mp4) |
| Final choice | [Final choice demo](DEMO/06-final-choice.mp4) |
| Post-questionnaire (Part 1) | ![Post-questionnaire Part 1](DEMO/07.1-post-questionaire.png) |
| Post-questionnaire (Part 2) | ![Post-questionnaire Part 2](DEMO/07.2-post-questionaire.png) |
| Done | ![Done](DEMO/08-done.png) |

## Deployment

The study was hosted on PythonAnywhere by uploading this repository as a ZIP file and running it as a Flask web app. `SECRET_KEY` and `ADMIN_TOKEN` were set on the server instead of in the code. The free-tier deployment expires on **December 21, 2026**; after that, run the app locally (see [Setup and execution](#setup-and-execution)).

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

- **Time to selection** (used in the paper) = from `final_shown` (the final screen appears) to `choose`.
- **Listening time** is worked out from `play`, `pause` and `ended` events before the final screen.
- Skips are logged in both versions.
- Adaptive participants may hear and rate more songs, because replacements must be heard too. Look at listening time separately from time to selection.
- Download the three CSVs after every session as a backup.

### Data from our study

The three exported CSV files from the study are in `results/` (`participants.csv`, `answers.csv`, `events.csv`). They contain only random participant IDs; no names or contact details were collected. We exported them from the deployed app using the token-protected export links above.

Nine sessions were started and seven were completed. Six sessions (three static, three adaptive) were analyzed, so that the two groups are equal in size:

| Version | Analyzed participant IDs |
|---|---|
| Static | `a9e9cefac2a3`, `7f2889997631`, `3dd6e654ece3` |
| Adaptive | `56c96a15c731`, `9a5053c57c62`, `d703fe7d9af0` |

### Reproducing the analysis

`results/analysis.py` reads the three CSVs and prints the per-participant scores, the group comparison (medians and ranges, two-sided Mann-Whitney U tests, rank-biserial effect sizes, Holm-adjusted p-values) and the Spearman correlation between perceived difficulty and enjoyment of the chosen song. From the repo root:

```
python results/analysis.py results
```

Difficulty is the average of the "difficult" item and the "manageable" item after reversing it (8 minus the score), so a higher value always means harder.

## The song pool

`song_pool_final.csv` has 388 unique tracks (395 mood-goal entries, because a few tracks fit more than one goal) from the [MTG-Jamendo Dataset](https://github.com/MTG/mtg-jamendo-dataset), covering 13 mood and goal combinations.

Columns the app needs: `track_id`, `artist_id`, `mood`, `goal_cats`, `audio_url`, `url`. The `tags` column holds each song's mood, genre and instrument tags, like `genre---pop|instrument---piano|mood/theme---calm`.

It was built with the Colab notebook `notebooks/song_pool_preprocessing.ipynb`. Only run that if you want to change the pool. It needs the MTG-Jamendo metadata files from the dataset's own repository and a free Jamendo API key. The notebook does the following:

1. Maps 38 of the dataset's 59 mood/theme tags to 5 moods (happy, calm, sad, energetic, dark) and 4 goals (relax, focus, pumped, feel)
2. Keeps songs of 2-6 minutes that fit exactly one mood, with at most 3 songs per artist in each mood and goal combination
3. Keeps only combinations that have at least 30 songs, capped at 40 songs per combination
4. Adds titles and links, then gets playable audio URLs from the Jamendo API (songs without one are dropped)
5. Adds all tags and saves the CSV

Things to know:

- Mood labels come from **uploaders' tags**, so they are noisy. Listen to a few songs per mood before running participants.
- Audio links come from the Jamendo API and can expire or fail on some devices. Test them again on the day of each session.
- Rerunning the notebook may give slightly different counts, because the songs Jamendo's API returns change over time. `song_pool_final.csv` in this repository is the pool that was used in the study.
- Never commit API keys. The notebook has an empty `CLIENT_ID`.

## Expected outputs

**The app** writes `study.db` and, through the export links, three CSV files (participants, answers, events).

**The analysis** (`python results/analysis.py results`) prints three things:

1. **Per participant:** one row per analyzed session with every questionnaire construct and behavior measure.
2. **Group comparison:** for each of 14 measures, the static and adaptive medians with ranges, the Mann-Whitney U, the rank-biserial effect size, the p-value and the Holm-adjusted p-value. These are the values in Table I of the paper. For example, the median perceived difficulty is 3.00 in both versions, and the median number of songs replaced is 0 (static) and 2 (adaptive).
3. **Correlation:** Spearman correlation between perceived difficulty and enjoyment of the chosen song across all six participants (ρ = -0.32, p = 0.539).

With three participants per version, the smallest possible two-sided p-value is 0.10, so every Holm-adjusted p-value is 1.00. The results are descriptive, not evidence that the versions differ.

## Known limitations

- **Very small sample:** six analyzed sessions (three per version), out of nine started and seven completed. No result is statistically significant, and the analysis is exploratory.
- **One unusual session:** one adaptive participant marked 18 songs as not preferred (18 replacements, about 44 minutes of listening). Medians are not much affected, but ranges are.
- **Noisy labels:** moods, genres and instruments come from uploaders' tags in the MTG-Jamendo dataset.
- **Self-reported measures:** the questionnaire is short, and internal consistency of the two-item constructs was not estimated.
- **External services:** the audio depends on the Jamendo API, so links can expire or fail, and rerunning the notebook may give a slightly different pool. The free PythonAnywhere deployment expires on December 21, 2026.
- **Demos and Screenshots** show test sessions only, not real participants.
- No known incomplete features. Every part of the system described in the paper was implemented and used in the study.

## Generative AI use
The team used Claude (Anthropic) as a supporting assistant during this project in accordance with the course Generative AI Policy. Claude was not used to generate core research ideas or as an author of any work. Specifically, we used Claude for:
1. **Debugging and implementation support:** Troubleshooting the Flask/SQLite web application and refining the weighted cosine similarity logic on mood, genre, and instrument tags.
2. **Deployment guidance:** Receiving technical guidance for Git workflows and deploying the application on PythonAnywhere.
3. **Study planning support:** Brainstorming considerations around sample size and participant criteria, which the research team independently finalized and reviewed for ethical and methodological appropriateness.
4. **Data analysis assistance:** Exploring candidate non-parametric and correlation approaches (medians, Mann–Whitney U tests, effect sizes, Holm adjustment, Spearman correlation) and chart formatting; all statistical computations, charts, anonymized data exports, and interpretations were executed, checked, and verified by the team.
5. **Editing and consistency checks:** Improving grammar and clarity in the Introduction, clarifying statistical concepts, and cross-checking consistency across the paper, code, and data, with all edits and corrections reviewed and confirmed by the authors.


## Credits and license

- MTG-Jamendo Dataset: Bogdanov, D., Won M., Tovstogan P., Porter A., & Serra X. (2019). *The MTG-Jamendo Dataset for Automatic Music Tagging.* Machine Learning for Music Discovery Workshop, ICML 2019.
- The dataset is for **non-commercial research and academic use**. The audio is under per-track Creative Commons licenses (see the dataset's `audio_licenses.txt`). Credit the artists where required.
- Libraries: Flask, pandas, SciPy and NumPy.
