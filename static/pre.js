const GOALS = window.PRE.goals, LABEL = window.PRE.labels;
const goalSection = document.getElementById('goalbox');
const baselineSection = document.getElementById('baseline-card');

baselineSection.querySelectorAll('input, select, textarea').forEach(function (field) {
  field.disabled = true;
});

document.querySelectorAll('input[name=mood]').forEach(function (r) {
  r.addEventListener('change', function () {
    const box = document.getElementById('goals');
    baselineSection.hidden = true;
    baselineSection.classList.remove('revealing');
    baselineSection.querySelectorAll('input, select, textarea').forEach(function (field) {
      field.disabled = true;
    });
    box.innerHTML = '';
    GOALS[r.value].forEach(function (g) {
      const l = document.createElement('label'), i = document.createElement('input');
      l.className = 'opt';
      i.type = 'radio'; i.name = 'goal'; i.value = g; i.required = true;
      l.appendChild(i);
      l.appendChild(document.createTextNode(' ' + LABEL[g]));
      box.appendChild(l);
    });

    goalSection.hidden = false;
    goalSection.classList.remove('revealing');
    void goalSection.offsetWidth;
    goalSection.classList.add('revealing');
  });
});

document.getElementById('goals').addEventListener('change', function (event) {
  if (!event.target.matches('input[name="goal"]')) return;

  baselineSection.hidden = false;
  baselineSection.querySelectorAll('input, select, textarea').forEach(function (field) {
    field.disabled = false;
  });
  baselineSection.classList.remove('revealing');
  void baselineSection.offsetWidth;
  baselineSection.classList.add('revealing');
});
