const cfg = window.STUDY;
const cond = cfg.cond, MIN = cfg.min, ITEM = cfg.item;
let list = cfg.list;
const st = {}, nodes = [];
const box = document.getElementById('songs');
function S(id) { return st[id] || (st[id] = {heard: 0, rating: null, liked: false, out: false}); }
function post(url, data) {
  return fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'},
                     body: JSON.stringify(data), keepalive: true}).then(function (r) { return r.json(); });
}
function ev(type, id, detail) { post('/api/event', {type: type, track_id: id, detail: String(detail === undefined ? '' : detail)}); }

function buildCard(i, changed) {
  const t = list[i], s = S(t.id), d = document.createElement('div');
  d.className = 'card';
  if (changed) d.classList.add('changed');
  let scale = '';
  for (let v = 1; v <= 5; v++) {
    scale += '<label><input type="radio" name="rate-' + t.id + '" value="' + v + '">' + v + '</label>';
  }
  d.innerHTML = (changed ? '<div class="chg" role="status">This song changed based on your feedback. Play it to hear the new song.</div>' : '') +
    '<b>Song ' + (i + 1) + '</b><audio controls preload="none"></audio><p class="mut prog"></p>' +
    '<div class="rate" hidden><div>' + ITEM + '</div><div class="likert">' + scale + '</div>' +
    '<div class="ends"><span>Not at all</span><span>Very well</span></div></div>' +
    '<div class="row"><button data-a="like"></button><button data-a="skip"></button>' +
    '<button class="primary" data-a="pick">Pick this song</button></div>' +
    '<p class="mut">Audio not loading? <a href="' + t.url + '" target="_blank" rel="noopener">Open it here</a></p>';
  const au = d.querySelector('audio'); au.src = t.audio_url;
  let last = 0;
  au.addEventListener('play', function () {
    last = au.currentTime;
    const b = d.querySelector('.chg');
    if (b) b.textContent = 'This song changed based on your feedback.';
    nodes.forEach(function (o) { const a = o.querySelector('audio'); if (a !== au) a.pause(); });
    ev('play', t.id, au.currentTime.toFixed(1));
  });
  au.addEventListener('pause', function () { ev('pause', t.id, au.currentTime.toFixed(1)); });
  au.addEventListener('ended', function () { ev('ended', t.id, au.currentTime.toFixed(1)); });
  au.addEventListener('seeked', function () { last = au.currentTime; });
  au.addEventListener('timeupdate', function () {
    const dt = au.currentTime - last;
    if (dt > 0 && dt < 1.5 && !au.paused) s.heard += dt;
    last = au.currentTime;
    refresh();
  });
  au.addEventListener('error', function () { ev('audio_error', t.id); });
  d.querySelectorAll('input[type=radio]').forEach(function (r) {
    r.addEventListener('change', function () { s.rating = Number(r.value); ev('rate_fit', t.id, r.value); refresh(); });
  });
  d.querySelector('[data-a=like]').addEventListener('click', function () {
    s.liked = !s.liked;
    if (s.liked && s.out) { s.out = false; ev('unskip', t.id); }
    ev(s.liked ? 'like' : 'unlike', t.id);
    refresh();
  });
  d.querySelector('[data-a=skip]').addEventListener('click', function () {
    if (s.out) { s.out = false; ev('unskip', t.id); refresh(); return; }
    s.liked = false;
    post('/api/skip', {track_id: t.id}).then(function (r) {
      if (r.new) { replaceCard(i, r.new); } else { s.out = true; refresh(); }
    });
  });
  d.querySelector('[data-a=pick]').addEventListener('click', function () {
    if (!confirm('Pick Song ' + (i + 1) + '? You cannot change this later.')) return;
    post('/api/choose', {track_id: t.id}).then(function () { location.href = '/post'; });
  });
  return d;
}

function replaceCard(i, newTrack) {
  nodes[i].querySelector('audio').pause();
  list[i] = newTrack;
  const d = buildCard(i, true);
  box.replaceChild(d, nodes[i]);
  nodes[i] = d;
  d.scrollIntoView({block: 'nearest'});
  refresh();
}

function refresh() {
  const ready = list.every(function (t) { const s = S(t.id); return s.heard >= MIN && s.rating !== null; });
  nodes.forEach(function (d, i) {
    const t = list[i], s = S(t.id), heard = s.heard >= MIN;
    d.classList.toggle('out', s.out);
    d.classList.toggle('liked', s.liked);
    d.querySelector('.prog').textContent = !heard
      ? 'Listen for at least ' + MIN + ' seconds (' + Math.floor(s.heard) + ' so far).'
      : (s.rating === null ? 'Now rate how well it fits.' : '');
    d.querySelector('.rate').hidden = !heard;
    const lb = d.querySelector('[data-a=like]'), sb = d.querySelector('[data-a=skip]'), pb = d.querySelector('[data-a=pick]');
    lb.disabled = !heard; sb.disabled = !heard;
    lb.classList.toggle('on-like', s.liked); lb.textContent = s.liked ? 'Liked \u2713' : 'I like this';
    sb.classList.toggle('on-skip', s.out); sb.textContent = s.out ? 'Not for me \u2713' : 'Not for me';
    pb.disabled = !ready || s.out;
  });
  document.getElementById('hint').textContent = ready ? '' : 'Listen to and rate every song to unlock \u201cPick this song\u201d.';
}

list.forEach(function (t, i) { const d = buildCard(i); nodes.push(d); box.appendChild(d); });
refresh();