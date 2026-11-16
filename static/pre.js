const GOALS = window.PRE.goals, LABEL = window.PRE.labels;
document.querySelectorAll('input[name=mood]').forEach(function (r) {
  r.addEventListener('change', function () {
    const box = document.getElementById('goals');
    box.innerHTML = '';
    GOALS[r.value].forEach(function (g) {
      const l = document.createElement('label'), i = document.createElement('input');
      l.className = 'opt';
      i.type = 'radio'; i.name = 'goal'; i.value = g; i.required = true;
      l.appendChild(i);
      l.appendChild(document.createTextNode(' ' + LABEL[g]));
      box.appendChild(l);
    });
    document.getElementById('goalbox').hidden = false;
  });
});