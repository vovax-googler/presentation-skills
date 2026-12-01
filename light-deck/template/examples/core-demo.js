  // base vs. assistant demo — completions are illustrative, written for this deck
  const demos = {
    fragment: {
      label: 'PROMPT: "I can\'t believe he"',
      base: "I can't believe he actually showed up after everything that happened last summer. Sarah just stood there, coffee cup frozen halfway to her mouth, watching him cross the parking lot like nothing was wrong.",
      asst: "Looks like that message got cut off — who's \"he,\" and what happened? Fill me in and I'll help however I can."
    },
    haiku: {
      label: 'PROMPT: "Write a haiku about the ocean."',
      base: 'Write a haiku about the ocean. Write a haiku about the mountains. Write a limerick about a cat. Write a short story about the rain.',
      asst: 'Waves crash on the shore—\nendless blue horizon calls—\nsalt air, sky, and foam.'
    }
  };
  const chips = document.querySelectorAll('.chip');
  function renderDemo(key) {
    const d = demos[key];
    $('#promptLabel').textContent = d.label;
    $('#baseOut').textContent = d.base;
    $('#asstOut').textContent = d.asst;
    chips.forEach(c => c.setAttribute('aria-pressed', c.dataset.demo === key));
  }
  chips.forEach(c => c.addEventListener('click', () => renderDemo(c.dataset.demo)));
  renderDemo('fragment');
