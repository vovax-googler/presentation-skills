// Paste into Playwright browser_evaluate (viewport 1600x900, page served over http, cache-bust with ?v=N).
// Walks every slide and reveal stage; reports overflow, footer collisions, header width drift, notes parity,
// stage behaviour and duplicate ids. Then take screenshots of every slide and READ the text (the render
// check catches overflow, only a careful read catches a wrong word).
async () => {
  const dots = [...document.querySelectorAll('.dot')], bad = [];
  for (let i = 0; i < dots.length; i++) {
    dots[i].click();
    const s = document.querySelector('.step.active'), max = +(s.dataset.revealStages || 0);
    for (let k = 0; k <= max; k++) {
      s.dataset.stage = k; await new Promise(r => setTimeout(r, 60));
      s.querySelectorAll('.card').forEach(c => { if (c.scrollHeight > c.clientHeight + 1) bad.push(s.id + ' card overflow'); });
      const foot = document.querySelector('footer.nav').getBoundingClientRect().top;
      if ([...s.querySelectorAll('.card')].some(c => c.getBoundingClientRect().bottom >= foot)) bad.push(s.id + ' hits footer');
    }
    const sc = parseFloat(document.getElementById('deck').style.transform.match(/scale\(([^)]+)\)/)[1]);
    if (Math.round(document.querySelector('header.top').getBoundingClientRect().width / sc) !== 1600) bad.push(s.id + ' header wider than canvas');
  }
  const ids = [...document.querySelectorAll('.step')].map(s => s.id);
  return { bad, slides: ids.length, notes: NOTES.length, dupIds: ids.length - new Set(ids).size, emptyNotes: NOTES.map((n, i) => n ? null : i).filter(x => x !== null) };
}
