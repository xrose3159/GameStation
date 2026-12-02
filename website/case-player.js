'use strict';
(() => {
  const groups = window.GAMESTATION_RECORDINGS;
  const $ = id => document.getElementById(id);
  const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const format = value => Number.isFinite(value) ? value.toLocaleString('en-US', {maximumFractionDigits: 2}) : 'Not available';
  const state = {group: 0, episode: 0, data: null, frame: 0, step: 0, playing: false, timer: null, request: 0};
  const loads = new Map();
  const categories = {baba:'Puzzle & spatial',portal:'Puzzle & spatial',spire:'Strategic planning',itb:'Strategic planning',krf:'Strategic planning',ter:'Compositional execution',oc:'Compositional execution',osu:'Sensorimotor control',rally:'Sensorimotor control'};
  const gameMark = id => `assets/game-marks/${id}.${id==='osu'?'png':'jpg'}`;
  const currentGroup = () => groups[state.group];
  const currentEpisode = () => currentGroup().episodes[state.episode];
  const frameURL = frame => `assets/episodes/${currentEpisode().id}/${frame.file}`;
  function stop() { state.playing = false; clearTimeout(state.timer); $('recording-play').textContent = 'Play frames'; }
  function load(id) {
    if (window.GAMESTATION_EPISODES?.[id]) return Promise.resolve(window.GAMESTATION_EPISODES[id]);
    if (loads.has(id)) return loads.get(id);
    const promise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = `data/episodes/${id}.js`;
      script.onload = () => {
        const data = window.GAMESTATION_EPISODES?.[id];
        if (data?.frames?.length && data?.steps?.length) resolve(data);
        else { loads.delete(id); script.remove(); reject(new Error('Recording is empty.')); }
      };
      script.onerror = () => { loads.delete(id); script.remove(); reject(new Error('Recording could not load.')); };
      document.head.append(script);
    });
    loads.set(id, promise); return promise;
  }
  function renderSelection() {
    const group = currentGroup();
    $('episode-games').innerHTML = groups.map((g,i) => `<button type="button" class="game-choice" data-game-index="${i}" aria-pressed="${state.group===i}" aria-label="View ${esc(g.game)} recordings"><span class="game-choice-art ${g.id==='osu'?'osu-mark':''}"><img src="${gameMark(g.id)}" alt="" width="460" height="215" loading="lazy"></span><span class="game-choice-copy"><strong>${esc(g.game)}</strong><small>${esc(categories[g.id])}</small><span class="game-choice-meta">${g.episodes.length} recordings <span class="game-choice-selected">Selected</span></span></span></button>`).join('');
    $('episode-game-mark').src = gameMark(group.id);
    $('episode-game-mark').classList.toggle('osu-mark', group.id==='osu');
    $('episode-game-name').textContent = group.game;
    $('episode-task').textContent = group.title;
    $('episode-description').textContent = group.summary;
    $('episode-options').innerHTML = group.episodes.map((e,i) => `<button type="button" class="episode-option" data-episode-index="${i}" aria-pressed="${state.episode===i}"><span class="episode-model">${esc(e.model)}</span><span class="episode-outcome ${e.outcome==='Completed'?'completed':''}">${esc(e.outcome)}</span><span class="episode-final-score">${format(e.score)}${e.recomputed?'*':''}<small>${esc(e.scoreLabel)}${e.recomputed?' · recomputed':''}</small></span><span class="episode-counts">${e.stepCount.toLocaleString()} tool steps · ${e.frameCount.toLocaleString()} frames${e.accuracy!==undefined?` · ${(e.accuracy*100).toFixed(2)}% accuracy`:''}${e.nativeScore!==undefined?` · ${e.nativeScore} native points`:''}</span></button>`).join('');
    $('episode-note').textContent = currentEpisode().note;
    $('episode-note').hidden = !currentEpisode().note;
  }
  async function select(groupIndex, episodeIndex = 0, stepNumber = 1, updateURL = true) {
    stop(); const request = ++state.request;
    state.group = groupIndex; state.episode = episodeIndex; state.data = null;
    renderSelection();
    $('recording-player').setAttribute('aria-busy','true');
    $('episode-content').hidden = true; $('episode-loading').hidden = false;
    $('episode-loading').textContent = 'Loading recording…'; $('episode-retry').hidden = true;
    if (updateURL) history.replaceState(null,'',`#case=${currentEpisode().id}&step=${stepNumber}`);
    try {
      const data = await load(currentEpisode().id); if (request !== state.request) return;
      state.data = data; state.frame = 0; state.step = 0;
      $('recording-timeline').max = data.frames.length-1;
      $('recording-step').max = data.steps.length;
      $('recording-step-count').textContent = `of ${data.steps.length.toLocaleString()}`;
      $('recording-objective').textContent = data.objective;
      $('recording-scoring').textContent = currentGroup().scoringSummary;
      $('recording-id').textContent = data.task;
      $('recording-download').href = `data/episodes/${data.id}.json`;
      $('episode-loading').hidden = true; $('episode-content').hidden = false;
      $('recording-player').setAttribute('aria-busy','false');
      goStep(Math.max(0, Math.min(data.steps.length-1, stepNumber-1)));
    } catch(error) {
      if (request !== state.request) return;
      $('recording-player').setAttribute('aria-busy','false');
      $('episode-loading').textContent = 'This recording could not load. Please try again.';
      $('episode-retry').hidden = false;
    }
  }
  function schedule() {
    clearTimeout(state.timer);
    if (!state.playing || document.hidden || !state.data) return;
    const img = $('case-image');
    if (!img.complete || !img.naturalWidth) return;
    state.timer = setTimeout(() => {
      if (!state.playing) return;
      if (state.frame >= state.data.frames.length-1) {
        goStep(state.data.steps.length-1); stop(); return;
      }
      state.frame++;
      state.step = state.data.steps.findIndex(s => s.n === state.data.frames[state.frame].step);
      if (state.step < 0) state.step = 0;
      render();
    }, Number($('recording-speed').value));
  }
  function render() {
    const data = state.data; if (!data) return;
    const f = data.frames[state.frame], s = data.steps[state.step], episode = currentEpisode();
    const img = $('case-image'), url = frameURL(f);
    if (img.getAttribute('src') !== url) { $('frame-error').hidden = true; img.src = url; }
    img.alt = `${currentGroup().game}, ${currentGroup().title}: screenshot from tool step ${f.step}`;
    const phase = f.phase === 'decision' ? 'Before action' : `After action${f.at_ms ? ` · +${f.at_ms} ms` : ''}`;
    const ownFrame = f.step === s.n;
    $('recording-frame-caption').textContent = ownFrame ? `${phase} · step ${f.step} · frame ${state.frame+1} of ${data.frames.length.toLocaleString()}` : `No new screenshot exported for step ${s.n}. Showing the ${f.phase==='decision'?'decision':'action'} frame from step ${f.step}.`;
    $('recording-position').textContent = `${state.frame+1} / ${data.frames.length.toLocaleString()}`;
    $('recording-timeline').value = state.frame;
    $('recording-timeline').setAttribute('aria-valuetext', `Frame ${state.frame+1}, tool step ${f.step}`);
    $('recording-step').value = s.n;
    $('recording-step-label').textContent = `Step ${s.n}`;
    $('recording-tool').textContent = s.tool;
    $('recording-text').textContent = s.text || 'No model text exported for this tool call.';
    $('recording-action').textContent = `${s.tool} ${s.args || ''}`;
    $('recording-result').textContent = s.result || 'No tool response exported.';
    $('recording-score-label').textContent = 'Final task progress (TP) / 100';
    $('recording-score').textContent = format(episode.score);
    // Some source exports have a zero placeholder clock; never present it as elapsed time.
    const clock = s.game_s > 0 ? `Recorded game clock: ${format(s.game_s)} s. ` : '';
    $('recording-clock').textContent = clock + 'Final progress for this run, using the paper’s metric.';
    $('recording-prev').disabled = state.step === 0;
    $('recording-next').disabled = state.step === data.steps.length-1;
    $('recording-share').href = `#case=${episode.id}&step=${s.n}`;
    if ($('image-dialog').open) { $('dialog-image').src=img.src; $('dialog-image').alt=img.alt; }
    schedule();
  }
  function goStep(index) {
    if (!state.data) return;
    state.step = index; const s = state.data.steps[index];
    // Traverse all steps, including inspect/write/checkpoint calls with no frames.
    const first = state.data.frames.findIndex(f => f.step === s.n);
    if (first >= 0) state.frame = first;
    else {
      let before = 0;
      for (let i=0;i<state.data.frames.length;i++) { if (state.data.frames[i].step > s.n) break; before=i; }
      state.frame = before;
    }
    render();
  }
  $('episode-games').addEventListener('click',event=>{const b=event.target.closest('[data-game-index]');if(b)select(Number(b.dataset.gameIndex));});
  $('episode-options').addEventListener('click',event=>{const b=event.target.closest('[data-episode-index]');if(b)select(state.group,Number(b.dataset.episodeIndex));});
  $('episode-retry').addEventListener('click',()=>select(state.group,state.episode));
  $('recording-prev').addEventListener('click',()=>{stop();goStep(Math.max(0,state.step-1));});
  $('recording-next').addEventListener('click',()=>{stop();goStep(Math.min(state.data.steps.length-1,state.step+1));});
  function jump() {if(!state.data)return;stop();const n=Number($('recording-step').value);goStep(Math.max(0,Math.min(state.data.steps.length-1,Number.isFinite(n)?Math.trunc(n)-1:0)));}
  $('recording-go').addEventListener('click',jump);
  $('recording-step').addEventListener('keydown',event=>{if(event.key==='Enter')jump();});
  $('recording-timeline').addEventListener('input',event=>{if(!state.data)return;stop();state.frame=Number(event.target.value);state.step=state.data.steps.findIndex(s=>s.n===state.data.frames[state.frame].step);if(state.step<0)state.step=0;render();});
  $('recording-play').addEventListener('click',()=>{
    if(!state.data)return;
    if(state.playing){stop();return;}
    if(state.frame>=state.data.frames.length-1)goStep(0);
    state.playing=true;$('recording-play').textContent='Pause';schedule();
  });
  $('recording-speed').addEventListener('change',schedule);
  $('case-image').addEventListener('load',schedule);
  $('case-image').addEventListener('error',()=>{stop();$('frame-error').hidden=false;});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  const observer = new IntersectionObserver(entries=>{if(!entries[0].isIntersecting)stop();},{threshold:0});observer.observe($('recording-player'));
  const heroGroups=groups.map(g=>g.id);
  $('hero-mosaic').innerHTML=heroGroups.map(id=>{
    const g=groups.find(g=>g.id===id),e=g.episodes[0];
    const category={baba:"Puzzle & spatial",portal:"Puzzle & spatial",spire:"Strategic planning",itb:"Strategic planning",krf:"Strategic planning",ter:"Compositional execution",oc:"Compositional execution",osu:"Sensorimotor control",rally:"Sensorimotor control"}[id];
    return `<button class="hero-frame" data-recorded-game="${id}" aria-label="Explore ${esc(g.game)} recordings"><span class="preview-screen"><img src="${e.poster}" data-still="${e.poster}" data-animated="assets/previews/${g.id}.webp" alt="Recorded gameplay of ${esc(g.game)}" width="480" height="270" loading="lazy"></span><span class="frame-tag"><strong>${esc(g.game)}</strong><small>${category}</small></span></button>`;
  }).join('');
  const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
  let previewsPaused = motionPreference.matches;
  const visiblePreviews = new Set();
  const previewImages = [...$('hero-mosaic').querySelectorAll('img')];
  function updatePreviews() {
    previewImages.forEach(img => {
      const src = !previewsPaused && !document.hidden && visiblePreviews.has(img) ? img.dataset.animated : img.dataset.still;
      if (img.getAttribute('src') !== src) img.src = src;
    });
  }
  const previewObserver = new IntersectionObserver(entries => {
    entries.forEach(entry => entry.isIntersecting ? visiblePreviews.add(entry.target) : visiblePreviews.delete(entry.target));
    updatePreviews();
  }, {rootMargin:'80px'});
  previewImages.forEach(img => previewObserver.observe(img));
  motionPreference.addEventListener('change',()=>{previewsPaused=motionPreference.matches;updatePreviews();});
  document.addEventListener('visibilitychange',updatePreviews);
  updatePreviews();
  $('hero-mosaic').addEventListener('click',event=>{const b=event.target.closest('[data-recorded-game]');if(!b)return;select(groups.findIndex(g=>g.id===b.dataset.recordedGame));$('trajectories').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});});
  function fromHash() {
    const params=new URLSearchParams(location.hash.slice(1)),id=params.get('case');
    if(!id)return false;
    const gi=groups.findIndex(g=>g.episodes.some(e=>e.id===id));if(gi<0)return false;
    const ei=groups[gi].episodes.findIndex(e=>e.id===id);
    const step=parseInt(params.get('step'),10)||1;
    select(gi,ei,step,false);return true;
  }
  window.addEventListener('hashchange',()=>{if(fromHash())$('trajectories').scrollIntoView();});
  if(fromHash())requestAnimationFrame(()=>$('trajectories').scrollIntoView());else select(0,0,1,false);
})();
