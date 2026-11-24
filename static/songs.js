const cfg = window.STUDY;

const MIN = cfg.min;
const ITEM = cfg.item;

let list = cfg.list;
let currentIndex = 0;

const st = {};

const box = document.getElementById('songs');
const hint = document.getElementById('hint');
const progressLabel = document.getElementById('progress-label');
const progressFill = document.getElementById('overall-progress-fill');
const slotProgress = document.getElementById('slot-progress');

function S(id) {
    return st[id] || (st[id] = {
        heard: 0,
        rating: null,
        liked: false,
        out: false
    });
}

function post(url, data) {
    return fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
        keepalive: true
    }).then(function (r) {
        if (!r.ok) throw new Error('Request failed: ' + r.status);
        return r.json();
    });
}

function ev(type, id, detail) {
    post('/api/event', {
        type: type,
        track_id: id,
        detail: String(detail === undefined ? '' : detail)
    }).catch(function (err) {
        console.error('Could not log event:', err);
    });
}

function isComplete(track) {
    const s = S(track.id);
    return s.heard >= MIN && s.rating !== null && (s.liked || s.out);
}

function completedCount() {
    return list.filter(isComplete).length;
}


// ========================================
// SONG ARTWORK
// ========================================

function artworkMarkup(i) {
    const number = String(i + 1).padStart(2, '0');

    return `
        <div class="song-artwork" aria-hidden="true">
            <span class="art-orbit"></span>
            <span class="art-disc"></span>

            <span class="art-bars">
                <i></i><i></i><i></i><i></i><i></i>
                <i></i><i></i><i></i><i></i>
            </span>

            <span class="art-number">${number}</span>
        </div>
    `;
}


// ========================================
// PROGRESS INDICATORS
// ========================================

function renderProgress() {
    const completed = completedCount();

    progressLabel.textContent =
        `${completed} of ${list.length} songs completed`;

    progressFill.style.width =
        `${(completed / list.length) * 100}%`;

    slotProgress.innerHTML = list.map(function (track, i) {
        const done = isComplete(track);
        const current = i === currentIndex;

        return `
            <div class="slot-step
                ${done ? 'completed' : ''}
                ${current ? 'current' : ''}"
                aria-label="Song ${i + 1}: ${
                    done ? 'completed' : current ? 'current' : 'upcoming'
                }">

                <span>${i + 1}</span>
            </div>
        `;
    }).join('');
}


// ========================================
// BUILD CURRENT SONG
// ========================================

function renderSong() {
    const i = currentIndex;
    const t = list[i];
    const s = S(t.id);

    const d = document.createElement('div');

    d.className = `card song-card song-slot-${i + 1}`;

    let scale = '';

    for (let v = 1; v <= 5; v++) {
        scale += `
            <label>
                <input
                    type="radio"
                    name="rate-${t.id}"
                    value="${v}"
                    ${s.rating === v ? 'checked' : ''}
                    aria-label="Rate Song ${i + 1}: ${v} out of 5"
                >
                ${v}
            </label>
        `;
    }

    d.innerHTML = `
        ${artworkMarkup(i)}

        <div class="song-content">

            ${t.changed ? `
                <div class="chg" role="status">
                    This song changed based on your feedback.
                    Listen to the new song to continue.
                </div>
            ` : ''}

            <div class="song-card-heading">
                <div>
                    <span class="track-label">YOUR TRACK</span>
                    <h2>Song ${i + 1}</h2>
                </div>

                <span class="song-status"></span>
            </div>

            <audio
                controls
                preload="none"
                aria-label="Play Song ${i + 1}"
            ></audio>

            <p class="mut prog" aria-live="polite"></p>

            <div class="rate" ${s.heard < MIN ? 'hidden' : ''}>
                <p class="rating-question">${ITEM}</p>

                <div class="likert">${scale}</div>

                <div class="ends">
                    <span>Not at all</span>
                    <span>Very well</span>
                </div>
            </div>

            <div class="row song-actions">
                <button data-a="like">
                    I like this song
                </button>

                <button data-a="skip">
                    Not my preference
                </button>
            </div>

            <div class="song-navigation">
                <button class="primary" data-a="next" hidden disabled>
                    ${i === list.length - 1 ? 'Review Songs' : 'Next Song'}
                </button>
            </div>

            <p class="mut audio-fallback">
                Audio not loading?
                <a
                    class="jamendo-link"
                    href="${t.url}"
                    target="_blank"
                    rel="noopener"
                >Open it here</a>
            </p>

        </div>
    `;

    const au = d.querySelector('audio');
    au.src = t.audio_url;

    let last = 0;

    // AUDIO EVENTS

    au.addEventListener('play', function () {
        last = au.currentTime;

        document.querySelectorAll('#songs audio').forEach(function (other) {
            if (other !== au) other.pause();
        });

        ev('play', t.id, au.currentTime.toFixed(1));
    });

    au.addEventListener('pause', function () {
        ev('pause', t.id, au.currentTime.toFixed(1));
    });

    au.addEventListener('ended', function () {
        ev('ended', t.id, au.currentTime.toFixed(1));
    });

    au.addEventListener('seeked', function () {
        last = au.currentTime;
    });

    au.addEventListener('timeupdate', function () {
        const dt = au.currentTime - last;

        // Count normal playback, not seeking.
        if (dt > 0 && dt < 1.5 && !au.paused) {
            s.heard += dt;
        }

        last = au.currentTime;
        refreshCurrentSong(d);
    });

    au.addEventListener('error', function () {
        ev('audio_error', t.id);
    });


    // RATINGS

    d.querySelectorAll('input[type="radio"]').forEach(function (r) {
        r.addEventListener('change', function () {
            s.rating = Number(r.value);

            ev('rate_fit', t.id, r.value);
            refreshCurrentSong(d);
        });
    });


    // LIKE

    d.querySelector('[data-a="like"]').addEventListener('click', function () {
        s.liked = !s.liked;

        if (s.liked && s.out) {
            s.out = false;
            ev('unskip', t.id);
        }

        ev(s.liked ? 'like' : 'unlike', t.id);
        refreshCurrentSong(d);
    });


    // NOT FOR ME

    d.querySelector('[data-a="skip"]').addEventListener('click', function () {
        if (s.out) {
            // Allow the participant to undo this feedback.
            s.out = false;
            ev('unskip', t.id);
            refreshCurrentSong(d);
            return;
        }

        s.liked = false;

        const skipButton = d.querySelector('[data-a="skip"]');
        skipButton.disabled = true;

        post('/api/skip', { track_id: t.id })
            .then(function (r) {
                if (r.new) {
                    // Adaptive condition: replace this slot's song.
                    r.new.changed = true;
                    list[i] = r.new;
                } else {
                    // Static condition: keep the song but mark it.
                    s.out = true;
                }

                renderCurrentView();
            })
            .catch(function (err) {
                skipButton.disabled = false;
                console.error('Could not skip song:', err);
                alert('Unable to submit your feedback. Please try again.');
            });
    });


    // NEXT SONG

    d.querySelector('[data-a="next"]').addEventListener('click', function () {
        if (!isComplete(t)) return;

        au.pause();

        if (currentIndex < list.length - 1) {
            currentIndex++;
            renderCurrentView();
        } else {
            renderFinalSelection();
        }
    });


    // JAMENDO FALLBACK

    d.querySelector('.jamendo-link').addEventListener('click', function () {
        ev('jamendo_click', t.id);
    });

    refreshCurrentSong(d);

    return d;
}


// ========================================
// UPDATE CURRENT SONG
// ========================================

function refreshCurrentSong(d) {
    const t = list[currentIndex];
    const s = S(t.id);

    const heard = s.heard >= MIN;
    const complete = isComplete(t);

    const status = d.querySelector('.song-status');

    if (s.out) {
        status.textContent = 'Not for me';
    } else if (complete) {
        status.textContent = 'Completed';
    } else if (heard && s.rating !== null) {
        status.textContent = 'Choose feedback';
    } else if (heard) {
        status.textContent = 'Ready to rate';
    } else if (s.heard > 0) {
        status.textContent = 'Listening';
    } else {
        status.textContent = 'Not started';
    }

    d.querySelector('.prog').textContent = !heard
        ? `Listen for at least ${MIN} seconds (${Math.floor(s.heard)} so far).`
        : (s.rating === null
            ? 'Now rate how well this song fits.'
            : 'Your rating has been recorded.');

    d.querySelector('.rate').hidden = !heard;

    const likeButton = d.querySelector('[data-a="like"]');
    const skipButton = d.querySelector('[data-a="skip"]');
    const nextButton = d.querySelector('[data-a="next"]');

    likeButton.disabled = !heard;
    skipButton.disabled = !heard;
    likeButton.hidden = !heard;
    skipButton.hidden = !heard;

    likeButton.classList.toggle('on-like', s.liked);
    likeButton.textContent = s.liked ? 'I like this song ✓' : 'I like this song';

    skipButton.classList.toggle('on-skip', s.out);
    skipButton.textContent = s.out ? 'Not my preference ✓' : 'Not my preference';

    nextButton.disabled = !complete;
    nextButton.hidden = !complete;

    hint.textContent = complete
        ? 'Your rating and feedback are recorded. You can continue.'
        : `Listen for at least ${MIN} seconds, rate the song, and choose a feedback button to continue.`;

    renderProgress();
}


// ========================================
// RENDER CURRENT VIEW
// ========================================

function renderCurrentView() {
    box.innerHTML = '';
    box.appendChild(renderSong());
    renderProgress();
}


// ========================================
// FINAL SONG SELECTION
// ========================================

function renderFinalSelection() {
    if (!list.every(isComplete)) {
        currentIndex = list.findIndex(function (t) {
            return !isComplete(t);
        });

        renderCurrentView();
        return;
    }

    box.innerHTML = `
        <section class="final-selection">
            <span class="eyebrow">YOUR FINAL STEP</span>
            <h2>Which song was your favorite?</h2>
            <p>Choose the one song you would most like to play.</p>

            <div class="final-song-grid">
                ${list.map(function (track, i) {
                    const s = S(track.id);

                    return `
                        <div class="final-song-option song-slot-${i + 1}">
                            <div class="final-artwork-wrap">
                                ${artworkMarkup(i)}
                                <button
                                    class="preview-control"
                                    data-preview="${i}"
                                    aria-label="Play preview of Song ${i + 1}"
                                    type="button"
                                >▶ Preview</button>
                            </div>
                            <button
                                class="final-song-choice"
                                data-track="${track.id}"
                                aria-pressed="false"
                                type="button"
                            >Song ${i + 1}</button>
                            <small>${s.liked ? 'You liked this song' : s.out ? 'Not my preference' : 'Choose this song'}</small>
                        </div>
                    `;
                }).join('')}
            </div>

            <button class="primary final-submit" data-a="choose" disabled>
                Choose My Favorite
            </button>

        </section>
    `;

    hint.textContent = 'All five songs have been explored. Make your final selection.';
    ev('final_shown');

    let selectedTrackId = null;
    const chooseButton = box.querySelector('[data-a="choose"]');
    let activePreview = null;

    box.querySelectorAll('[data-track]').forEach(function (button) {
        button.addEventListener('click', function () {
            selectedTrackId = button.dataset.track;
            box.querySelectorAll('[data-track]').forEach(function (option) {
                const selected = option === button;
                option.closest('.final-song-option').classList.toggle('selected', selected);
                option.setAttribute('aria-pressed', String(selected));
            });
            chooseButton.disabled = false;
        });
    });

    box.querySelectorAll('[data-preview]').forEach(function (button) {
        button.addEventListener('click', function () {
            const i = Number(button.dataset.preview);
            const track = list[i];

            if (activePreview && activePreview.button === button) {
                if (activePreview.audio.paused) {
                    activePreview.audio.play().then(function () {
                        button.textContent = 'Ⅱ Pause preview';
                        button.setAttribute('aria-label', `Pause preview of Song ${i + 1}`);
                        ev('play', track.id, activePreview.audio.currentTime.toFixed(1));
                    }).catch(function () {
                        button.textContent = 'Preview unavailable';
                    });
                } else {
                    activePreview.audio.pause();
                    button.textContent = '▶ Preview';
                    button.setAttribute('aria-label', `Play preview of Song ${i + 1}`);
                    ev('pause', track.id, activePreview.audio.currentTime.toFixed(1));
                }
                return;
            }

            if (activePreview) {
                activePreview.audio.pause();
                activePreview.button.textContent = '▶ Preview';
                activePreview.button.setAttribute('aria-label',
                    `Play preview of Song ${activePreview.index + 1}`);
                ev('pause', activePreview.track.id,
                    activePreview.audio.currentTime.toFixed(1));
            }

            const audio = new Audio(track.audio_url);
            audio.preload = 'none';
            activePreview = { audio: audio, button: button, track: track, index: i };
            audio.addEventListener('ended', function () {
                button.textContent = '▶ Preview';
                button.setAttribute('aria-label', `Play preview of Song ${i + 1}`);
            });
            audio.play().then(function () {
                button.textContent = 'Ⅱ Pause preview';
                button.setAttribute('aria-label', `Pause preview of Song ${i + 1}`);
                ev('play', track.id, audio.currentTime.toFixed(1));
            }).catch(function () {
                button.textContent = 'Preview unavailable';
            });
        });
    });

    chooseButton.addEventListener('click', function () {
        if (!selectedTrackId) return;
        chooseButton.disabled = true;

        if (activePreview && !activePreview.audio.paused) {
            activePreview.audio.pause();
            ev('pause', activePreview.track.id,
                activePreview.audio.currentTime.toFixed(1));
        }

        post('/api/choose', { track_id: selectedTrackId })
            .then(function () {
                location.href = '/post';
            })
            .catch(function (err) {
                chooseButton.disabled = false;
                alert('Unable to save your choice. Please try again.');
                console.error(err);
            });
    });

    renderProgress();
}


// ========================================
// INITIALIZE
// ========================================

renderCurrentView();
