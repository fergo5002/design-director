// Behaviour for the parts. Plain, small, and safe to lift one function at a time.
const $ = (q, r = document) => r.querySelector(q), $$ = (q, r = document) => [...r.querySelectorAll(q)], usd = (n) => '$' + Math.round(n).toLocaleString('en-US');
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);      // anything a person or a brand typed goes through this

// ---- a toast: what happened, and the way back. Timers stop while it is pointed at.
export function toast(text, undo) {
  const box = $('.toasts'), t = document.createElement('div'); t.className = 'toast'; t.dataset.new = ''; t.append(Object.assign(document.createElement('span'), { textContent: text }));
  const away = () => { t.dataset.new = ''; setTimeout(() => { t.remove(); order(); }, 260); }, order = () => [...box.children].reverse().forEach((x, i) => { x.style.setProperty('--i', i); x.style.setProperty('--o', i > 2 ? 0 : 1); });
  if (undo) { const b = Object.assign(document.createElement('button'), { className: 'btn', textContent: 'Undo', onclick: () => { undo(); away(); } }); t.append(b); }
  box.append(t); order(); t.offsetHeight; delete t.dataset.new;
  let left = 5000; const tick = setInterval(() => { if (box.matches(':hover') || box.contains(document.activeElement)) return; if ((left -= 250) <= 0) { clearInterval(tick); away(); } }, 250);
}
// ---- a button that is working: it keeps its width and says what it is doing
export async function busy(btn, doing, done, work) {
  if (btn.dataset.busy || btn.classList.contains('done')) return; const was = btn.textContent, w = btn.offsetWidth; btn.dataset.busy = doing;
  try { await work; } finally { delete btn.dataset.busy; }       // a failure throws to the caller, who says what went wrong, and the button works again
  btn.style.width = w + 'px'; btn.textContent = done; btn.classList.add('done'); setTimeout(() => { btn.textContent = was; btn.classList.remove('done'); btn.style.width = ''; }, 1600);
}
// ---- a menu: grows from its button, arrows move, Escape gives the focus back
export function menu(btn, items) {
  if ($('.menu')) return $('.menu').remove();
  const m = document.createElement('div'), r = btn.getBoundingClientRect(); m.className = 'menu'; m.setAttribute('role', 'menu');
  for (const it of items) { if (!it) { m.append(document.createElement('hr')); continue; } const b = Object.assign(document.createElement('button'), { className: it.risk ? 'risk' : '', innerHTML: `${esc(it.name)}${it.key ? `<kbd>${esc(it.key)}</kbd>` : ''}`, onclick: () => { close(); it.run?.(); } }); b.setAttribute('role', 'menuitem'); m.append(b); }
  document.body.append(m); const up = r.bottom + m.offsetHeight + 12 > innerHeight; m.style.cssText = `left:${Math.min(r.left, innerWidth - m.offsetWidth - 12) + scrollX}px;top:${(up ? r.top - m.offsetHeight - 6 : r.bottom + 6) + scrollY}px;--from:0 ${up ? '100%' : '0'}`;
  const bs = $$('button', m), close = () => { m.remove(); btn.focus(); removeEventListener('pointerdown', out, true); }, out = (e) => { if (!m.contains(e.target) && e.target !== btn) close(); };
  addEventListener('pointerdown', out, true); bs[0].focus();
  m.addEventListener('keydown', (e) => { const i = bs.indexOf(document.activeElement), d = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); bs[(i + d + bs.length) % bs.length].focus(); } if (e.key === 'Escape' || e.key === 'Tab') { e.preventDefault(); e.stopPropagation(); close(); } });
}
// ---- a choice of a few
export function pick(el, onPick) { const bs = $$('button', el), i = $('i', el), go = (b) => { bs.forEach((x) => x.setAttribute('aria-pressed', x === b)); i.style.width = b.offsetWidth + 'px'; i.style.transform = `translateX(${b.offsetLeft}px)`; }; bs.forEach((b, n) => b.addEventListener('click', () => { go(b); onPick?.(n); })); (document.fonts?.ready || Promise.resolve()).then(() => go(bs[0])); }

// ---- the table. Sample brands, not customers.
const rnd = ((s) => () => (s = (s * 16807) % 2147483647) / 2147483647)(11), HUE = ['#ffd45e', '#ff9d7a', '#a9d3f7', '#bfe3c0', '#f7b8c4', '#d9c8f3'];
const ROWS = ['Ona Velt', 'Hobbenly', 'Marrok & Finnow Provisions', 'Brinmoor', 'Pocket Dovra', 'Quillfin', 'Wimbrey Street Coffee', 'Pell', 'Loopwick Kelp', 'Sunday Skarrow', 'Skarrow & Rye', 'Orvo', 'Little Marrok', 'Pellock Leaf Tea'].map((name, i) => { const limit = [300, 150, 1250, 80, 420, 95, 640, 60, 210, 330, 180, 75, 500, 260][i] * 1000, used = [.3, .92, .41, 0, .66, .97, .18, .5, .74, .08, .55, .33, .87, .61][i], s = [...Array(13)].map((_, k) => 40 + k * (rnd() * 5 - 1.6) + rnd() * 14); return { name, limit, drawn: Math.round(limit * used / 500) * 500, due: 24 + (i * 5) % 14, s, sales: Math.round(limit * (.35 + rnd() * .5) / 100) * 100, fail: i === 5 }; });
const st = { sort: 'drawn', dir: -1, cols: 0, on: new Set(), cur: -1, used: true, q: '' };
const COLS = [[['drawn', 'Drawn', 'n'], ['limit', 'Limit', 'n'], ['left', 'Available', 'n'], ['due', 'Next payment', 'go']], [['sales', 'Sales a month', 'n'], ['trend', '13 weeks', ''], ['left', 'Available', 'n'], ['due', 'Next payment', 'go']]];
const fig = (n) => usd(n).replaceAll(',', '<u>,</u>');      // many faces give the comma a full digit's width in tabular figures
const val = (r, k) => (k === 'left' ? r.limit - r.drawn : k === 'trend' ? r.s.at(-1) - r.s[0] : r[k]), day = (d) => (d > 31 ? `${d - 31} Jan` : `${d} Dec`);
const spark = (s) => { const a = Math.min(...s), b = Math.max(...s); return `<svg class="spark" viewBox="0 0 84 22" aria-hidden="true"><path d="M${s.map((v, i) => `${(i * 7).toFixed(1)} ${(20 - ((v - a) / (b - a)) * 18).toFixed(1)}`).join('L')}"/></svg>`; };
const shown = () => ROWS.filter((r) => (!st.used || r.drawn > 0) && r.name.toLowerCase().includes(st.q)).sort((a, b) => (val(a, st.sort) > val(b, st.sort) ? 1 : -1) * st.dir);
function draw() {
  const at = document.activeElement, row = at?.closest('tbody tr[data-n]')?.dataset.n, was = at?.matches('.tick') ? (row ? 'row' : 'all') : at?.dataset.c ? 'chip' : at?.dataset.k;      // drawing again must not lose the keyboard's place
  const rows = shown(), cols = COLS[st.cols], sum = (k) => rows.reduce((a, r) => a + val(r, k), 0);
  $('thead').innerHTML = `<tr><th><input class="tick" type="checkbox" aria-label="Choose all" ${rows.length && rows.every((r) => st.on.has(r.name)) ? 'checked' : ''}></th>${[['name', 'Brand', ''], ...cols].map(([k, n, c]) => `<th class="${c === 'go' ? 'go' : c}" ${st.sort === k ? `aria-sort="${st.dir > 0 ? 'ascending' : 'descending'}"` : ''}><button data-k="${k}">${n}${st.sort === k ? (st.dir > 0 ? ' ↑' : ' ↓') : ''}</button></th>`).join('')}</tr>`;
  $('tbody').innerHTML = rows.map((r, i) => `<tr data-n="${esc(r.name)}" ${r.fail ? 'data-wrong' : ''} ${st.on.has(r.name) ? 'data-on' : ''} ${i === st.cur ? 'data-cur' : ''}><td><input class="tick" type="checkbox" aria-label="Choose ${esc(r.name)}" ${st.on.has(r.name) ? 'checked' : ''}></td><td><span><i class="logo" style="background:${HUE[ROWS.indexOf(r) % 6]}">${esc(r.name[0])}</i>${esc(r.name)}</span></td>${cols.map(([k]) => (k === 'drawn' ? `<td class="n use" ${r.drawn / r.limit > .9 ? 'data-full' : ''} style="--v:${r.drawn / r.limit}"><i></i><b>${fig(r.drawn)}</b></td>` : k === 'trend' ? `<td>${spark(r.s)}</td>` : k === 'due' ? `<td class="go"><span>${r.fail ? '<b style="color:var(--bad)">Failed 22 Dec</b>' : r.drawn ? day(r.due) : ''}</span><button class="btn line" tabindex="-1">${r.fail ? 'Call Ana' : 'Open'}</button></td>` : `<td class="n">${fig(val(r, k))}</td>`)).join('')}</tr>`).join('') || `<tr><td colspan="6" style="height:180px;text-align:center;color:var(--ink-2)">No brand is called “${esc(st.q)}”. <button class="btn line" id="reset">Clear search</button></td></tr>`;
  $('tfoot').innerHTML = rows.length ? `<tr><td></td><td>${rows.length} brands</td>${cols.map(([k]) => (k === 'trend' || k === 'due' ? '<td></td>' : `<td class="n">${fig(sum(k))}</td>`)).join('')}</tr>` : '';
  $('#count').textContent = rows.length === ROWS.length ? ROWS.length : `${rows.length} of ${ROWS.length}`;
  $('#chips').innerHTML = (st.used ? '<span class="chip"><span>Drawn</span><button data-c="op">is more than</button><button data-c="op">$0</button><button data-c="x" aria-label="Remove this filter">×</button></span>' : '<button class="btn line" data-c="add" style="--h:28px;font-size:13px">Add filter</button>') + (st.find ? `<input id="q" class="btn line" style="--h:28px;cursor:text;font-weight:500;width:200px" placeholder="Brand" value="${esc(st.q)}">` : '');
  const b = $('.bulk'); b.toggleAttribute('data-off', !st.on.size); if (st.on.size) $('b', b).textContent = `${st.on.size} chosen`;
  if (was && !at.isConnected) (was === 'row' ? $$('tbody tr[data-n]').find((r) => r.dataset.n === row)?.querySelector('.tick') : was === 'all' ? $('thead .tick') : was === 'chip' ? $('#chips [data-c]') : $(`[data-k="${was}"]`))?.focus({ preventScroll: true });
}
if ($('#brands')) {
  draw(); pick($('#cols'), (n) => { st.cols = n; st.sort = n ? 'sales' : 'drawn'; draw(); });
  const flip = (n) => { st.on.has(n) ? st.on.delete(n) : st.on.add(n); draw(); }, find = () => { st.find = true; draw(); $('#q').focus(); };
  $('#brands').addEventListener('click', (e) => { const k = e.target.closest('[data-k]'), tr = e.target.closest('tbody tr[data-n]'), c = e.target.closest('[data-c]')?.dataset.c;
    if (k) { st.dir = st.sort === k.dataset.k ? -st.dir : k.dataset.k === 'name' ? 1 : -1; st.sort = k.dataset.k; draw(); $(`[data-k="${st.sort}"]`).focus({ preventScroll: true }); }
    else if (e.target.closest('thead .tick')) { const all = shown(); all.every((r) => st.on.has(r.name)) ? st.on.clear() : all.forEach((r) => st.on.add(r.name)); draw(); }
    else if (e.target.closest('.tick')) flip(tr.dataset.n); else if (c === 'x' || c === 'add') { st.used = c === 'add'; draw(); } else if (e.target.id === 'reset') { st.q = ''; draw(); } });
  $('#brands').addEventListener('input', (e) => { if (e.target.id === 'q') { st.q = e.target.value.toLowerCase(); const p = e.target.selectionStart; draw(); $('#q').focus(); $('#q').setSelectionRange(p, p); } });
  $('#find').onclick = find; $('#clear').onclick = () => { st.on.clear(); draw(); };
  $('.sheet').addEventListener('keydown', (e) => { const rows = shown(), d = { ArrowDown: 1, j: 1, ArrowUp: -1, k: -1 }[e.key]; if (d) { e.preventDefault(); st.cur = Math.max(0, Math.min(rows.length - 1, st.cur + d)); draw(); $('[data-cur]')?.scrollIntoView({ block: 'nearest' }); } if ((e.key === 'x' || e.key === ' ') && rows[st.cur] && !e.target.matches('.tick, button')) { e.preventDefault(); flip(rows[st.cur].name); } });
  addEventListener('keydown', (e) => { if (e.key === '/' && !e.target.matches('input')) { e.preventDefault(); find(); } if (e.key === 'Escape' && !$('.menu') && !$('dialog[open]')) { st.on.clear(); st.q = ''; st.find = false; draw(); } });
  $('#ask').onclick = () => { const was = new Set(st.on); st.on.clear(); draw(); toast(`Asked ${was.size} brand${was.size > 1 ? 's' : ''} for a source`, () => { was.forEach((x) => st.on.add(x)); draw(); }); };
  $('#assign').onclick = (e) => menu(e.currentTarget, ['Priya Shah', 'Tom Okafor', 'Lena Brandt'].map((name) => ({ name, run: () => toast(`${st.on.size} assigned to ${name.split(' ')[0]}`) })));
  $('#new').onclick = () => toast('Ona Velt added', () => {});
  $('#more').onclick = (e) => menu(e.currentTarget, [{ name: 'Open in a new tab', key: '⌘↵' }, { name: 'Copy link', key: '⌘L', run: () => toast('Link copied') }, { name: 'Ask for a source…', key: 'A' }, null, { name: 'Close line…', risk: true, run: () => $('#dlg').showModal() }]);
  $('#stop').onclick = () => $('#dlg').showModal(); $('#dlg').addEventListener('close', () => { if ($('#dlg').returnValue === 'yes') toast('Ona Velt’s line is closed', () => {}); $('#dlg').returnValue = ''; });
  $('#save').onclick = (e) => busy(e.currentTarget, 'Saving', 'Saved', new Promise((r) => setTimeout(r, 900)));
  const loan = { apr: .12, payments: 12, least: 5000 }, week = loan.apr * 7 / 365;      // a worked example: equal weekly slices, with interest on what is still owed
  $('#over').textContent = `Interest over ${loan.payments} weeks`;
  const cost = () => { const p = +$('#amt').value.replace(/\D/g, '') || 0, int = p * week * (loan.payments + 1) / 2, ok = p >= loan.least; $('#amt').value = p ? p.toLocaleString('en-US') : ''; $('#int').textContent = usd(int); $('#first').textContent = usd(p / loan.payments + p * week); const b = $('#draw'); b.disabled = !ok; b.classList.toggle('floor', ok); b.textContent = ok ? `Draw ${usd(p)}` : `Draws start at ${usd(loan.least)}`; }; cost(); $('#amt').oninput = cost;
  $('#mail input').onblur = (e) => { const bad = e.target.value && !e.target.checkValidity(); $('#mail').toggleAttribute('data-bad', bad); $('#mail small').textContent = bad ? 'Add the part after the @, like brand.com' : 'We send the offer here'; };
}
