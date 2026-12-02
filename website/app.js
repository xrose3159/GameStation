'use strict';
(() => {
  const data = window.GAMESTATION;
  const $ = id => document.getElementById(id);
  const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const state = { mode: 'GSH', metric: 'tp', sort: 'overall', descending: true, dimension: 'all', taskPage: 0, caseIndex: 0, frameIndex: 0 };
  const pageSize = 8;
  const fmt = n => Number(n).toFixed(1);
  const dimension = key => data.dimensions.find(d => d.id === key);
  const metricName = () => state.metric === 'tp' ? 'task progress' : 'task completion';
  const scoreText = n => fmt(n) + (state.metric === 'tc' ? '%' : '');
  const config = window.SITE_CONFIG || {};
  if (config.authors) { $('authors').textContent = config.authors; }
  if (/^https:\/\/github\.com\//.test(config.repositoryUrl || '')) {
    const link = $('repository-link'); link.href = config.repositoryUrl; link.removeAttribute('aria-disabled'); link.removeAttribute('title');
  }

  function renderGames() {
    $('dimension-filters').innerHTML = [{id:'all',short:'All dimensions',count:130}, ...data.dimensions].map(d => `<button type="button" data-dimension="${d.id}" aria-pressed="${state.dimension === d.id}">${esc(d.short)} <span>${d.count}</span></button>`).join('');
    const games = data.games.filter(g => state.dimension === 'all' || g.dimension === state.dimension);
    $('games-grid').innerHTML = games.map(g => `<button type="button" class="game-item" data-game="${esc(g.name)}" style="--game-color:${dimension(g.dimension).color}"><strong>${esc(g.name)}</strong><span>${g.count} tasks</span></button>`).join('');
  }
  $('dimension-filters').addEventListener('click', event => {
    const button = event.target.closest('[data-dimension]'); if (!button) return;
    state.dimension = button.dataset.dimension; $('task-game').value = 'all'; state.taskPage = 0; renderGames(); renderTasks();
  });
  $('games-grid').addEventListener('click', event => {
    const button = event.target.closest('[data-game]'); if (!button) return;
    document.querySelector('.task-browser').open = true; $('task-game').value = button.dataset.game; $('task-search').value = ''; state.taskPage = 0; renderTasks();
    $('task-game').scrollIntoView({behavior:'smooth',block:'center'});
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
    $('task-count').textContent = `${rows.length} of 130 tasks`;
    $('task-rows').innerHTML = rows.slice(state.taskPage*pageSize,(state.taskPage+1)*pageSize).map(t => `<tr><td>${esc(t.game)}</td><td>${esc(t.title)}<small>${esc(t.id)}</small></td><td>${esc(t.setting)}</td><td>${t.actions.toLocaleString('en-US')}</td><td>${t.gameSeconds === null ? 'No cap' : `${t.gameSeconds.toLocaleString('en-US')} s`}</td></tr>`).join('') || '<tr><td colspan="5">No matching tasks. Try another game or search term.</td></tr>';
    $('task-page').textContent = pages ? `Page ${state.taskPage+1} of ${pages}` : 'No results';
    $('tasks-previous').disabled = state.taskPage === 0; $('tasks-next').disabled = state.taskPage >= pages-1;
  }
  $('task-game').addEventListener('change', () => {
    // Selecting a specific game also selects its capability, avoiding incompatible filters.
    if ($('task-game').value !== 'all') { state.dimension = data.games.find(g => g.name === $('task-game').value).dimension; renderGames(); }
    state.taskPage = 0; renderTasks();
  });
  $('task-search').addEventListener('input', () => {state.taskPage=0;renderTasks();});
  $('tasks-previous').addEventListener('click',()=>{state.taskPage--;renderTasks();});
  $('tasks-next').addEventListener('click',()=>{state.taskPage++;renderTasks();});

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
