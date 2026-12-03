'use strict';
(() => {
  const data = window.GAMESTATION;
  const $ = id => document.getElementById(id);
  const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const state = { mode: 'GSH', metric: 'tp', sort: 'overall', descending: true, dimension: 'all', taskPage: 0, caseIndex: 0, frameIndex: 0 };
  const pageSize = 6;
  const fmt = n => Number(n).toFixed(1);
  const dimension = key => data.dimensions.find(d => d.id === key);
  const metricName = () => state.metric === 'tp' ? 'task progress' : 'task completion';
  const scoreText = n => fmt(n) + (state.metric === 'tc' ? '%' : '');
  const config = window.SITE_CONFIG || {};
  if (config.authors) { $('authors').textContent = config.authors; }
  if (/^https:\/\/github\.com\//.test(config.repositoryUrl || '')) {
    const link = $('repository-link'); link.href = config.repositoryUrl; link.removeAttribute('aria-disabled'); link.removeAttribute('title');
  }

  const gameArt = {'Baba Is You':'baba.jpg','Portal':'portal.jpg','Slay the Spire':'spire.jpg','Into the Breach':'itb.jpg','Kingdom Rush Frontiers':'krf.jpg','Terraria':'ter.jpg','Overcooked! 2':'oc.jpg','osu!mania':'osu.png','art of rally':'rally.jpg'};
  // Baba's compact identity uses its existing episode poster; other games use their existing cover art.
  const gameImage = name => name === 'Baba Is You' ? 'assets/episodes/baba_ok/seq/00005-0.webp' : `assets/game-marks/${gameArt[name]}`;
  const capabilityIcons = {all:'gamepad',puzzle:'map',strategy:'chess',composition:'box',sensorimotor:'zap'};
  const capabilityLabels = {all:'All tasks',puzzle:'Puzzle & spatial',strategy:'Strategy',composition:'Composition',sensorimotor:'Sensorimotor'};
  const icon = name => `<span class="pixel-icon icon-${name}" aria-hidden="true"></span>`;
  const number = value => value.toLocaleString('en-US');
  function renderGames() {
    $('dimension-filters').innerHTML = [{id:'all',count:data.tasks.length}, ...data.dimensions].map(d => `<button type="button" class="capability-tab capability-${d.id}" data-dimension="${d.id}" aria-pressed="${state.dimension === d.id}"><span class="capability-icon">${icon(capabilityIcons[d.id])}</span><span class="capability-label">${esc(capabilityLabels[d.id])}<small>${d.count} tasks</small></span></button>`).join('');
    const games = data.games.filter(g => state.dimension === 'all' || g.dimension === state.dimension);
    const selected = $('task-game').value;
    $('game-count').textContent = games.length;
    $('task-game').options[0].text = state.dimension === 'all' ? 'All nine games' : 'All games in this category';
    $('games-grid').innerHTML = `<button type="button" class="game-item all-games" data-game="all" aria-pressed="${selected === 'all'}"><span class="game-tile-icon">${icon('gamepad')}</span><span class="game-item-copy"><strong>All games</strong><small>${games.reduce((sum,g)=>sum+g.count,0)} tasks</small></span>${icon('chevron-right')}</button>` + games.map(g => `<button type="button" class="game-item" data-game="${esc(g.name)}" aria-pressed="${selected === g.name}"><img src="${gameImage(g.name)}" alt="" width="64" height="48" loading="lazy"${g.name==='osu!mania'?' class="osu-tile"':''}><span class="game-item-copy"><strong>${esc(g.name)}</strong><small>${g.count} tasks</small></span>${icon('chevron-right')}</button>`).join('');
  }
  $('dimension-filters').addEventListener('click', event => {
    const button = event.target.closest('[data-dimension]'); if (!button) return;
    state.dimension = button.dataset.dimension; $('task-game').value = 'all'; state.taskPage = 0; renderGames(); renderTasks();
  });
  $('games-grid').addEventListener('click', event => {
    const button = event.target.closest('[data-game]'); if (!button) return;
    $('task-game').value = button.dataset.game; state.taskPage = 0; renderGames(); renderTasks();
  });
  for (const g of data.games) { const option = new Option(g.name, g.name); $('task-game').add(option); }
  function filteredTasks() {
    const game = $('task-game').value;
    const query = $('task-search').value.trim().toLowerCase();
    return data.tasks.filter(t => (state.dimension === 'all' || t.dimension === state.dimension) && (game === 'all' || t.game === game) && `${t.game} ${t.id} ${t.title} ${t.setting}`.toLowerCase().includes(query));
  }
  function renderTasks() {
    const rows = filteredTasks(); const pages = Math.ceil(rows.length / pageSize);
    state.taskPage = Math.min(state.taskPage, Math.max(0,pages-1));
    $('task-list-title').textContent = $('task-game').value === 'all' ? capabilityLabels[state.dimension] : $('task-game').value;
    $('task-count').textContent = `${rows.length} ${rows.length===1?'task':'tasks'} found`;
    $('tasks-reset').hidden = state.dimension === 'all' && $('task-game').value === 'all' && !$('task-search').value;
    $('task-cards').innerHTML = rows.slice(state.taskPage*pageSize,(state.taskPage+1)*pageSize).map(t => `<article class="quest-card quest-${t.dimension}"><div class="quest-card-top"><span>${icon(capabilityIcons[t.dimension])}${esc(t.game)}</span><span class="quest-number">#${String(t.number).padStart(2,'0')}</span></div><h5>${esc(t.title)}</h5><div class="quest-setting">${icon('flag')}<span>${esc(t.setting)}</span></div><dl class="quest-budget"><div><dt>${icon('zap')}Action budget</dt><dd>${number(t.actions)}</dd></div><div><dt>${icon('clock')}Game time</dt><dd>${t.gameSeconds === null ? 'No cap' : `${number(t.gameSeconds)} <small>s</small>`}</dd></div></dl><details class="quest-details"><summary>Task details ${icon('chevron-right')}</summary><dl><div><dt>Task ID</dt><dd>${esc(t.id)}</dd></div><div><dt>Wall-clock limit</dt><dd>${number(t.wallHours)} hours</dd></div></dl></details></article>`).join('') || `<div class="task-empty">${icon('search')}<h5>No matching tasks</h5><p>Try another objective, setting, or game.</p><button type="button" data-clear-tasks>Clear filters</button></div>`;
    $('task-page').textContent = pages ? `${state.taskPage+1} / ${pages}` : '0 / 0';
    $('tasks-previous').disabled = state.taskPage === 0; $('tasks-next').disabled = state.taskPage >= pages-1;
  }
  function resetTasks() {
    state.dimension='all';state.taskPage=0;$('task-game').value='all';$('task-search').value='';renderGames();renderTasks();
  }
  $('tasks-reset').addEventListener('click',resetTasks);
  $('task-cards').addEventListener('click',event=>{if(event.target.closest('[data-clear-tasks]')){resetTasks();$('task-search').focus();}});
  $('task-game').addEventListener('change', () => {
    if ($('task-game').value !== 'all') state.dimension = data.games.find(g => g.name === $('task-game').value).dimension;
    state.taskPage = 0; renderGames();renderTasks();
  });
  $('task-search').addEventListener('input', () => {state.taskPage=0;renderTasks();});
  function turnTaskPage(delta) {
    state.taskPage+=delta;renderTasks();
    $('task-list-title').scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
  }
  $('tasks-previous').addEventListener('click',()=>turnTaskPage(-1));
  $('tasks-next').addEventListener('click',()=>turnTaskPage(1));

  function renderLeaderboard() {
    const rows = data.results.filter(r=>r.mode===state.mode).sort((a,b)=>(state.descending?-1:1)*(a.scores[state.sort][state.metric]-b.scores[state.sort][state.metric]) || a.model.localeCompare(b.model));
    $('leader-rows').innerHTML = rows.map(r => {
      const value=r.scores[state.sort][state.metric];
      const rank=1+rows.filter(other=>other.scores[state.sort][state.metric]>value).length;
      return `<tr><td>${rank}</td><td><span class="model-name"><img src="assets/logos/${esc(r.logo)}" alt="" width="19" height="19">${esc(r.model)}</span></td>${['overall','puzzle','strategy','composition','sensorimotor'].map(d=>`<td${d==='overall'?' class="score-value"':''}>${scoreText(r.scores[d][state.metric])}</td>`).join('')}</tr>`;
    }).join('');
    document.querySelectorAll('[data-sort]').forEach(button=>{const th=button.closest('th');th.removeAttribute('aria-sort');if(button.dataset.sort===state.sort)th.setAttribute('aria-sort',state.descending?'descending':'ascending');});
    document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===state.mode)));
    document.querySelectorAll('[data-metric]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.metric===state.metric)));
    renderComparison();
  }
  $('mode-controls').addEventListener('click', event=>{const b=event.target.closest('[data-mode]');if(b){state.mode=b.dataset.mode;renderLeaderboard();}});
  $('metric-controls').addEventListener('click', event=>{const b=event.target.closest('[data-metric]');if(b){state.metric=b.dataset.metric;renderLeaderboard();}});
  document.querySelectorAll('[data-sort]').forEach(button=>button.addEventListener('click',()=>{
    state.descending = state.sort===button.dataset.sort ? !state.descending : true;
    state.sort=button.dataset.sort;renderLeaderboard();
  }));
  function renderComparison() {
    const dim=$('comparison-dimension').value;
    const rows=data.results.filter(r=>r.mode==='GSH').sort((a,b)=>b.scores[dim][state.metric]-a.scores[dim][state.metric]);
    $('comparison-unit').textContent=state.metric==='tp'?'Task progress · 0–100':'Task completion · %';
    $('comparison-bars').innerHTML=rows.map(r=>{
      const gsh=r.scores[dim][state.metric];const nal=data.results.find(b=>b.model===r.model&&b.mode==='NAL').scores[dim][state.metric];const delta=gsh-nal;
      return `<div class="bar-row"><span>${esc(r.model)}</span><div class="bar-track" role="img" aria-label="${esc(r.model)}: NAL ${fmt(nal)}, GSH ${fmt(gsh)}" title="NAL: ${fmt(nal)} · GSH: ${fmt(gsh)}"><span class="bar-nal" style="width:${nal}%"></span><span class="bar-gsh" style="width:${gsh}%"></span></div><span class="bar-delta ${delta<0?'negative':''}">${delta>0?'+':''}${fmt(delta)}</span></div>`;
    }).join('');
  }
  $('comparison-dimension').addEventListener('change',renderComparison);
  $('efficiency-rows').innerHTML=data.efficiency.map(r=>`<tr><td>${esc(r.dimension)}</td><td>${fmt(r.vistaProgress)} / <strong>${fmt(r.gshProgress)}</strong></td><td>${r.vistaTokens.toLocaleString('en-US')} / <strong>${r.gshTokens.toLocaleString('en-US')}</strong></td><td>${fmt(r.ratio)}×</td></tr>`).join('');

  $('expand-frame').addEventListener('click',()=>{
    $('dialog-image').src=$('case-image').src;$('dialog-image').alt=$('case-image').alt;$('image-dialog').showModal();
  });
  $('close-dialog').addEventListener('click',()=>$('image-dialog').close());
  $('image-dialog').addEventListener('click',event=>{if(event.target===$('image-dialog'))$('image-dialog').close();});
  renderGames();renderTasks();renderLeaderboard();
})();
