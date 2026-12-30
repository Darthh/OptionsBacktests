/* QQQ naked 0DTE option dashboard. Reads /dashboard.json (from report.py); /api/day comes from app.py. */
import type { ChartConfiguration, ChartType, Plugin } from 'chart.js';
import type { BoardRow, Results, SearchRow, Session, Strategy, Trade, Year } from './dashboard';

// index.html loads Chart.js before this module.
declare const Chart: typeof import('chart.js').Chart;
type Plot = 'bar' | 'line' | 'scatter';
type Bands = { items: Array<{
  from: number; to: number; color: string; label?: string; labelColor?: string;
}> };
type Lines = { items: Array<{
  x?: number; y?: number; color: string; width?: number; dash?: number[]; label?: string; ly?: number;
}> };

declare module 'chart.js' {
  interface PluginOptionsByType<TType extends ChartType> {
    bands?: Bands;
    lines?: Lines;
  }
}

// ui/app.js is generated. Edit ui/app.ts and run npm run build.
function $<T extends HTMLElement = HTMLElement>(selector: string): T {
  const el = document.querySelector<T>(selector);
  if (!el) throw new Error(`Missing dashboard element: ${selector}`);
  return el;
}

type Metric = number | null | undefined;
const cssVar = (n: string) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const C = Object.fromEntries(Object.entries({ accent: '--accent', blue: '--fg-line', orange: '--price-line', up: '--up',
  down: '--down', warn: '--warn', soft: '--text-soft', text: '--text', grid: '--grid', border: '--border', panel: '--panel',
  bg: '--bg' }).map(([k, v]) => [k, cssVar(v)]));
const alpha = (hex: string, a: number) => hex + Math.round(a * 255).toString(16).padStart(2, '0');
const MINUS = '−';
const sign = (v: number, d: number) => (Math.abs(v) < 0.5 * 10 ** -d ? '' : v < 0 ? MINUS : '+') + Math.abs(v).toFixed(d);
const fmtR = (v: Metric, d = 1) => (v == null ? '—' : sign(v, d) + 'R');
const fmt = (v: Metric, d = 2) => (v == null ? '—' : Number(v).toFixed(d).replace('-', MINUS));
const pct = (v: Metric) => (v == null ? '—' : (v * 100).toFixed(1) + '%');
const usd = (v: Metric) => (v == null ? '—' : '$' + Number(v).toFixed(2));
const esc = (s: string) => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] ?? c));
const cls = (v: Metric) => (v == null ? '' : v > 0 ? 'bt-positive' : v < 0 ? 'bt-negative' : '');
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const niceDate = (s: string) => { const [y, m, d] = s.slice(0, 10).split('-').map(Number); return `${d} ${MONTHS[m - 1]} ${y}`; };
const toMs = (s: string) => Date.parse(s.replace(' ', 'T') + 'Z'); // naive New York times kept as-is (UTC used as a label only)
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

Chart.defaults.color = C.soft;
Chart.defaults.borderColor = C.grid;
Chart.defaults.font.family = 'Inter, -apple-system, "Segoe UI", sans-serif';
Chart.defaults.font.size = 11;
Chart.defaults.animation = reduceMotion ? false : { duration: 350 };
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.legend.display = false;
Object.assign(Chart.defaults.plugins.tooltip, { backgroundColor: C.panel, borderColor: C.border, borderWidth: 1,
  titleColor: C.text, bodyColor: C.text, padding: 10, cornerRadius: 6, displayColors: true, boxPadding: 4 });

const PALETTE = [C.accent, C.blue, C.orange, '#b48ead', '#e0af68'];
const YEARS: Year[] = ['2020', '2021', '2022', '2023', '2024', '2025', '2026'];
let D: Results, S: Strategy;
const charts: Record<string, import('chart.js').Chart<Plot>> = {};
const byKey = (k: string | null | undefined) => D.strategies.find(s => s.key === k);
const colorOf = (k: string) => PALETTE[D.strategies.findIndex(s => s.key === k) % PALETTE.length];
const posTag = (s: Strategy) => (s.positions === 1 ? '<span class="tag one">one position</span>' : `<span class="tag two">up to ${s.positions} open</span>`);
const stressRow = (s: Strategy, re: RegExp) => s.verify?.stress.find(r => re.test(r.label));
const periodName = (k: string) => ({ '2020-2023': '2020–2023 (never run before round 9)', '2024-2025': '2024–2025 (2024 the kill test)', 2026: `2026 to ${niceDate(D.meta.data_to)}`, full: 'Jan 2020 – Nov 2026' } as Record<string, string>)[k] || k;

/* ---------- small chart plugins ---------- */
const bandsPlugin: Plugin<Plot, Bands> = {
  id: 'bands',
  beforeDatasetsDraw(chart, _a, opts) {
    const { ctx, chartArea: a, scales: { x } } = chart;
    for (const b of opts.items || []) {
      const x0 = Math.max(a.left, x.getPixelForValue(b.from)), x1 = Math.min(a.right, x.getPixelForValue(b.to));
      if (x1 <= x0) continue;
      ctx.save();
      ctx.fillStyle = b.color;
      ctx.fillRect(x0, a.top, x1 - x0, a.bottom - a.top);
      if (b.label) { ctx.fillStyle = b.labelColor || C.soft; ctx.font = '600 10px Inter, sans-serif'; ctx.fillText(b.label, x0 + 6, a.top + 14); }
      ctx.restore();
    }
  },
};
const linesPlugin: Plugin<Plot, Lines> = {
  id: 'lines',
  afterDatasetsDraw(chart, _a, opts) {
    const { ctx, chartArea: a, scales: { x, y } } = chart;
    for (const l of opts.items || []) {
      const horiz = l.y != null, p = l.y != null ? y.getPixelForValue(l.y) : x.getPixelForValue(l.x ?? 0);
      if (horiz ? p < a.top || p > a.bottom : p < a.left - 1 || p > a.right + 1) continue;
      ctx.save();
      ctx.strokeStyle = l.color; ctx.lineWidth = l.width || 2; ctx.setLineDash(l.dash || []);
      ctx.beginPath();
      if (horiz) { ctx.moveTo(a.left, p); ctx.lineTo(a.right, p); } else { ctx.moveTo(p, a.top); ctx.lineTo(p, a.bottom); }
      ctx.stroke();
      if (l.label) {
        ctx.setLineDash([]); ctx.fillStyle = l.color; ctx.font = '600 11px Inter, sans-serif';
        const w = ctx.measureText(l.label).width;
        if (horiz) ctx.fillText(l.label, a.left + 8, p - 6);
        else ctx.fillText(l.label, p + 6 + w > a.right ? p - 6 - w : p + 6, a.top + (l.ly || 14));
      }
      ctx.restore();
    }
  },
};
function makeChart(id: string, config: ChartConfiguration<Plot>) {
  charts[id]?.destroy();
  charts[id] = new Chart($<HTMLCanvasElement>('#' + id), config);
  return charts[id];
}
const legendHtml = (items: string[][]) => items.map(([color, label, kind]) =>
  `<span><i class="${kind || ''}" style="${kind === 'dash' ? 'color' : 'background'}:${color}"></i>${esc(label)}</span>`).join('');
const metricTile = (label: string, value: string, valueCls: string, note: string) =>
  `<div class="bt-metric"><span>${esc(label)}</span><strong class="${valueCls || ''}">${value}</strong><small>${note}</small></div>`;
const dead = (r: BoardRow) => r.status.startsWith('killed');
const killRounds = () => D.board.filter(r => r.round < 10);
const statusTag = (r: BoardRow) => r.round >= 10
  ? (r.score ? `Model ${r.score[0]}/4 · OPRA fit ${r.score[1]}/4` : 'Scorecard pending')
  : (dead(r) ? `<span class="tag killed">${esc(r.status)}</span>`
  : r.status === 'goal met' ? '<span class="tag one">goal met</span>' : r.status.startsWith('over') ? `<span class="tag one">${esc(r.status)}</span>`
  : '<span class="tag two">survived</span>');
const roundTag = (r: BoardRow) => (r.round > 1 ? `<span class="tag r2">round ${r.round}</span>` : '');
const roundOf = (k: string) => { const n = Number(k.slice(1)); return 1 + D.meta.rounds.filter(r => n > r).length; };
const slotR = (st: { net_r: number; max_open?: number | null }) => st.net_r / Math.max(1, st.max_open || 1);
const kindTag = (r: BoardRow) => `<span class="tag ${r.kind.startsWith('sold') ? 'sold' : 'bought'}">${esc(r.kind)}</span>`;

/* ---------- header, notice, data, picker ---------- */
function renderHeader() {
  const m = D.meta, b = killRounds(), alive = b.filter(r => r.full);
  document.querySelectorAll<HTMLElement>('.goal-r').forEach(e => { e.textContent = `+${m.goal_r}R`; });
  document.querySelectorAll<HTMLElement>('.kill-r').forEach(e => { e.textContent = `+${m.kill_r}R`; });
  $('#verdict-pill').innerHTML = `<b>${b.filter(r => r.full && !dead(r)).length}</b><span>of the first ${b.length} passed +${m.kill_r}R a slot in 2024 and 2024–2026, then made money in every year from 2020 to 2026</span>`;
  $('#engine-status').textContent = `round 1: ${m.round1} · round 2: ${m.round2 - m.round1} from 77 searched · round 3: ${m.round3} · round 4: ${m.round4} · round 5: ${m.round5} · round 6: ${m.round6} · round 7: ${m.round7} · round 8: ${m.round8} · round 9: the survivors from 2020 · rounds 10 onward: ${m.tried - b.length} scored on four tests · ${m.trials} tries in all · generated ${m.generated}`;
  $('#eyebrow-span').textContent = `Jan 2020 to ${niceDate(m.data_to).replace(/^\d+ /, '')}`;
  $('#notice').innerHTML = `Option prices are <strong>modelled</strong> with OptionsBacktests’ calibration (9,544 real OPRA 0DTE quotes, Nov 2025 to Jun 2026); calls bought at real OPRA asks check it here. Minute bars are NAS100 CFD bid bars scaled to QQQ, real QQQ bars from 13 Nov 2026. Results run from <strong>${niceDate(m.data_from)}</strong> to <strong>${niceDate(m.data_to)}</strong>; ${m.sessions_not_traded.length} sessions in that span are short in both feeds and not traded. All ${m.tried} strategies are in <code>strategies.py</code> and on the All ${m.tried} tab; every searched variant is in <code>results/search.jsonl</code>. Research only, not financial advice.`;
  $('#data-span').textContent = `${m.data_from.slice(0, 4)}–${m.data_to.slice(0, 4)}`;
  $('#dataset').innerHTML = `<strong>QQQ · M1 <span>NAS100 scaled + Yahoo</span></strong>
    <small>${niceDate(m.data_from)} → ${niceDate(m.data_to)}, New York time</small>
    <small>Options: Black–Scholes on VXN × calibrated level, same-day factor and smile</small>
    <small>Calibration: OPRA 0DTE asks (96 sessions), end-of-day chains 2024–2026</small>
    <small>Costs: ${usd(m.defaults.half_spread)} half bid/ask and ${usd(m.defaults.fee)} fee per contract, per side</small>`;
  $('#pick-sub').textContent = `of ${b.length} through round 9`;
  $('#score-sub').textContent = `${alive.length} passed 2024 · ${alive.filter(r => !dead(r)).length} kept every year positive`;
  document.querySelectorAll<HTMLElement>('.n-tried').forEach(e => { e.textContent = String(m.tried); });
  document.querySelectorAll<HTMLElement>('.n-r1').forEach(e => { e.textContent = String(m.round1); });
  document.querySelectorAll<HTMLElement>('.n-r2').forEach(e => { e.textContent = String(m.round2 - m.round1); });
  document.querySelectorAll<HTMLElement>('.n-r3').forEach(e => { e.textContent = String(m.round3); });
  document.querySelectorAll<HTMLElement>('.n-r4').forEach(e => { e.textContent = String(m.round4); });
  document.querySelectorAll<HTMLElement>('.n-r5').forEach(e => { e.textContent = String(m.round5); });
  document.querySelectorAll<HTMLElement>('.n-trials').forEach(e => { e.textContent = String(m.trials); });
  document.querySelectorAll<HTMLElement>('.n-searched').forEach(e => { e.textContent = String(m.searched); });
  if (D.top5?.length) {
    $('#buy-leaders tbody').innerHTML = D.top5.map((r, i) => `<tr>
      <td>${i + 1}</td><td class="wrap"><b>${esc(r.key)}</b> ${esc(r.name)}</td>
      <td class="r">${r.checks}/${r.total_checks ?? 20}</td><td class="r">${r.slots}</td><td class="r ${cls(r.r)}"><b>${fmtR(r.r, 2)}</b></td></tr>`).join('');
    $('#buy-leaders').hidden = false;
  }
  const n = (f: (r: BoardRow) => boolean) => b.filter(f).length;
  $('#score-mini').innerHTML = `<strong>Bought <span>${n(r => r.kind.startsWith('bought'))} strategies</span></strong>
    <small>${n(r => r.kind.startsWith('bought') && !!r.full)} passed +${m.kill_r}R a slot in 2024, ${n(r => r.kind.startsWith('bought') && !!r.full && !dead(r))} with every year positive; the best of those made ${fmtR(Math.max(...b.filter(r => r.full && !dead(r)).map(r => slotR(r.full!))))} a slot from Jan 2020 to Nov 2026</small>
    <strong>Sold naked <span>${n(r => r.kind.startsWith('sold'))} strategies</span></strong>
    <small>${n(r => r.kind.startsWith('sold') && !!r.full)} passed the 2024 test</small>
    <strong>Rounds 10 onward <span>${m.tried - b.length} strategies</span></strong>
    <small>See All ${m.tried} for the buy-only ranking and scorecards.</small>`;
}
function renderPicker() {
  $('#pick-list').innerHTML = D.strategies.map(s => `<button type="button" class="pick${s === S ? ' active' : ''}" role="option" aria-selected="${s === S}" data-key="${s.key}">
    <b>${s.key} ${posTag(s)}</b><span class="v">${fmtR(s.periods.full.net_r)}</span><small>${esc(s.short)}</small></button>`).join('');
}

/* ---------- verdict ---------- */
function renderMetrics() {
  const P = S.periods, goal = D.meta.goal_r;
  $('#metrics').innerHTML = [
    metricTile('Jan 2020 – Nov 2026', fmtR(P.full.net_r), cls(P.full.net_r), `${fmtR(slotR(P.full))} a slot · ${P.full.trades} options`),
    metricTile('2020–2023', fmtR(P['2020-2023'].net_r), cls(P['2020-2023'].net_r), `Never run before round 9 · PF ${fmt(P['2020-2023'].pf)}`),
    metricTile('2024 kill test', fmtR(P['2024'].net_r), cls(P['2024'].net_r), `Needed +${D.meta.kill_r}R · ${P['2024'].trades} options`),
    metricTile('2026 to date', fmtR(P['2026'].net_r), cls(P['2026'].net_r), `PF ${fmt(P['2026'].pf)} · to ${niceDate(D.meta.data_to)}`),
    metricTile('Profit factor', fmt(P.full.pf), '', `Win rate ${pct(P.full.win_rate)} · avg win ${fmt(P.full.avg_win)}R / loss ${fmt(P.full.avg_loss)}R`),
    metricTile('Max drawdown', fmt(P.full.max_dd, 1) + 'R', '', S.positions === 1 ? 'one option at a time, marked each minute' : `up to ${S.positions} open, merged equity`),
  ].join('');
}
function renderBottomLine() {
  const P = S.periods, v = S.verify, goal = D.meta.goal_r;
  const dear = stressRow(S, /^x 1\.1/), cheap = stressRow(S, /^x 0\.9/), cost = stressRow(S, /\$0\.02 half spread/);
  const allYears = YEARS.every(y => P[y].net_r > 0);
  const lost = YEARS.filter(y => P[y].net_r <= 0).join(' and ');
  const ps = slotR(P.full);
  const head = allYears ? `${S.key} made ${fmtR(ps)} a slot from January 2020 to November 2026, every year positive.`
    : `${S.key} made ${fmtR(ps)} a slot but lost money in ${lost}.`;
  const items = [
    ...(roundOf(S.key) === 2 ? [`<strong>Picked by a search, not written first:</strong> ${S.key} came out of 77 variants tried on January 2024 – November 2026, so 2025 and 2026 are not out of sample for it; 2020–2023 had never been run.`] : []),
    ...(roundOf(S.key) >= 3 ? [`<strong>Written in round ${roundOf(S.key)}, after the rounds before it:</strong> ${S.key} was written before it ran, but builds on earlier winners, which were picked on January 2024 – November 2026. 2025 and 2026 are not a clean out-of-sample test for it; 2020–2023, first run in round 9, are.`] : []),
    `<strong>By year:</strong> ${YEARS.slice(0, 4).map(y => `${fmtR(P[y].net_r)} in ${y}`).join(', ')}; ${fmtR(P['2024'].net_r)} in 2024 (the kill test, +${D.meta.kill_r}R needed), ${fmtR(P['2025'].net_r)} in 2025 and ${fmtR(P['2026'].net_r)} in 2026 to ${niceDate(D.meta.data_to)}.`,
    ...(v ? [`<strong>${v.random.at_or_above === 0 ? 'The direction call beats every coin flip' : 'The direction call adds less than the total suggests'}:</strong> ${v.random.at_or_above} of ${v.random.n} random-direction runs on the same entries match or beat it; their median is ${fmtR(v.random.median)}, so ${v.random.median > 0 ? 'much of the profit comes from buying 0DTE options at those times, whichever way' : 'the direction is what pays'}.`] : []),
    ...(dear ? [`<strong>It lives on the option price:</strong> with every option 10% dearer (2024’s one-day options sat 6–8% above the calibration) it makes ${fmtR(dear.net_r)}; 10% cheaper, ${fmtR(cheap?.net_r)}. With $0.02 half spreads and $0.65 fees it makes ${fmtR(cost?.net_r)}.`] : []),
    ...(v ? [`<strong>The best 5% of trades carry it:</strong> without its ${v.fragility.best_5pct} best trades it makes ${fmtR(v.fragility.without_best_5pct)}; without the best 20, ${fmtR(v.fragility.without_top20)}.`] : []),
    S.positions === 1
      ? '<strong>One position at a time,</strong> as NasdaqBacktests: never more than 1R at risk.'
      : `<strong>${S.positions} playbooks side by side:</strong> up to ${S.positions} options (${S.positions}R) can be open at once, often bought on the same candle, so part of the total comes from carrying more risk on those days.`,
  ];
  $('#bottom-line').innerHTML = `<div class="bt-kicker">Bottom line</div><h2>${esc(head)}</h2><ul>${items.map(i => `<li>${i}</li>`).join('')}</ul>`;
}
function renderBoard() {
  const head = `<thead><tr><th>Strategy</th>${YEARS.map(y => `<th class="r">${y}</th>`).join('')}<th class="r">Total</th><th class="r" title="Net R divided by the most options open at once">Per slot</th><th class="r">PF</th><th class="r">Max DD</th><th class="r">Options</th></tr></thead>`;
  $('#board').innerHTML = head + '<tbody>' + D.strategies.map(s => { const P = s.periods; return `<tr class="clickable${s === S ? ' selected' : ''}" data-key="${s.key}" tabindex="0">
    <td class="wrap"><b style="color:${colorOf(s.key)}">${s.key}</b> ${esc(s.short)} ${posTag(s)}</td>
    ${YEARS.map(y => `<td class="r ${cls(P[y].net_r)}">${fmtR(P[y].net_r)}</td>`).join('')}
    <td class="r"><b class="${cls(P.full.net_r)}">${fmtR(P.full.net_r)}</b></td><td class="r">${fmtR(P.full.net_r / P.full.max_open)}</td>
    <td class="r">${fmt(P.full.pf)}</td><td class="r">${fmt(P.full.max_dd, 1)}R</td><td class="r">${P.full.trades}</td></tr>`; }).join('') + '</tbody>';
  const early = killRounds(), passed = early.filter(r => r.full).length, alive = early.filter(r => r.full && !dead(r)).length;
  $('#board-help').textContent = `Of the first ${early.length} strategies, ${early.length - passed} were killed in 2024 (under +${D.meta.kill_r}R a slot), ${passed - alive} more for a losing year, and ${alive - D.strategies.length} other survivor${alive - D.strategies.length === 1 ? '' : 's'} ranked lower (All ${D.meta.tried} tab). Survivors rank by R per slot from January 2020 to November 2026. Round 1 was never tuned after its first run; round 2’s ${D.meta.round2 - D.meta.round1} came out of a logged search of 77 variants.`;
}
function renderPeriods() {
  const P = S.periods;
  const head = '<thead><tr><th>Period</th><th class="r">Options</th><th class="r">Net R</th><th class="r">PF</th><th class="r">Win</th><th class="r">Max DD</th></tr></thead>';
  const rows = ['2020-2023', '2024-2025', '2026', 'full'].map(k => `<tr${k === 'full' ? ' class="base"' : ''}><td>${periodName(k)}</td>
    <td class="r">${P[k as keyof typeof P].trades}</td><td class="r ${cls(P[k as keyof typeof P].net_r)}">${fmtR(P[k as keyof typeof P].net_r)}</td><td class="r">${fmt(P[k as keyof typeof P].pf)}</td>
    <td class="r">${pct(P[k as keyof typeof P].win_rate)}</td><td class="r">${fmt(P[k as keyof typeof P].max_dd, 1)}R</td></tr>`).join('');
  $('#periods').innerHTML = head + `<tbody>${rows}</tbody>`;
  $('#periods-sub').textContent = S.key;
}
function curve(trades: Trade[]) {
  let c = 0;
  return [{ x: toMs('2020-01-01 09:30'), y: 0 }, ...trades.slice().sort((a, b) => (a.exit < b.exit ? -1 : 1)).map(t => ({ x: toMs(t.exit), y: (c += t.r) }))];
}
function renderVerdictCharts() {
  const ds = D.strategies.map(s => ({ label: s.key, data: curve(s.trades), borderColor: s === S ? colorOf(s.key) : alpha(colorOf(s.key), 0.5),
    borderWidth: s === S ? 2.4 : 1.1, pointRadius: 0, tension: 0, stepped: true, order: s === S ? 0 : 1 }));
  $('#eq-legend').innerHTML = legendHtml([...D.strategies.map(s => [colorOf(s.key), `${s.key}${s.positions > 1 ? ` (up to ${s.positions} open)` : ''}`])]);
  $('#eq-sub').textContent = `${S.key} highlighted · Jan 2020 to ${niceDate(D.meta.data_to)}`;
  const end = toMs(D.meta.data_to + ' 16:00');
  makeChart('eq-chart', {
    type: 'line', data: { datasets: ds }, plugins: [bandsPlugin, linesPlugin],
    options: {
      parsing: false, normalized: true, interaction: { mode: 'nearest', intersect: false, axis: 'x' },
      scales: {
        x: { type: 'linear', min: toMs('2020-01-01 00:00'), max: toMs('2026-12-01 00:00'), grid: { color: C.grid },
          afterBuildTicks: ax => { ax.ticks = YEARS.map(Number).flatMap(y => [0, 6].map(m => ({ value: Date.UTC(y, m, 1) }))); },
          ticks: { callback: v => { const d = new Date(v); return d.getUTCMonth() ? MONTHS[d.getUTCMonth()] : d.getUTCFullYear(); } } },
        y: { grid: { color: C.grid }, ticks: { callback: v => sign(Number(v), 0) + 'R' } },
      },
      plugins: {
        bands: { items: [
          { from: toMs('2020-01-01 00:00'), to: toMs('2024-01-01 00:00'), color: alpha('#ffffff', 0.025), label: '2020–2023: NEVER RUN BEFORE ROUND 9' },
          { from: toMs('2024-01-01 00:00'), to: toMs('2025-01-01 00:00'), color: alpha(C.accent, 0.06), label: 'KILL TEST 2024', labelColor: C.accent },
        ] },
        tooltip: { callbacks: { title: items => { const x = items[0].parsed.x; return x == null ? '' : niceDate(new Date(x).toISOString()); }, label: it => `${it.dataset.label}: ${fmtR(it.parsed.y)}` } },
      },
    },
  });
  $('#yr-legend').innerHTML = legendHtml(D.strategies.map(s => [colorOf(s.key), s.key, 'box']));
  makeChart('yr-chart', {
    type: 'bar', data: { labels: YEARS.map(y => (y === '2026' ? '2026*' : y)),
      datasets: D.strategies.map(s => ({ label: s.key, data: YEARS.map(y => s.yearly[y] ?? 0), backgroundColor: s === S ? colorOf(s.key) : alpha(colorOf(s.key), 0.45), borderRadius: 3 })) },
    options: { scales: { x: { grid: { display: false } }, y: { grid: { color: C.grid }, ticks: { callback: v => sign(Number(v), 0) + 'R' } } },
      plugins: { tooltip: { callbacks: { label: it => `${it.dataset.label}: ${fmtR(it.parsed.y)}`, footer: it => (it[0].label === '2026*' ? `to ${niceDate(D.meta.data_to)}` : '') } } } },
  });
}

/* ---------- search history ---------- */
function renderSearch() {
  const rows = (D.search || []).slice().sort((a, b) => b.net_r - a.net_r);
  const picks: Record<string, string> = { KC1w: 'N21', OR15w: 'N22', Z12: 'N23', FP2: 'N24', FP3: 'N25', Z21: 'N26', ZP4: 'N27' };
  $('#search-sub').textContent = `${rows.length} variants across all rounds`;
  $('#search-table').innerHTML = `<thead><tr><th>Variant</th><th>Batch</th>${YEARS.map(y => `<th class="r">${y}</th>`).join('')}<th class="r">Total</th><th class="r">PF</th><th class="r">Options</th></tr></thead><tbody>`
    + rows.map(r => `<tr${picks[r.tag] ? ' class="base"' : ''}><td><b>${esc(r.tag)}</b>${picks[r.tag] ? ` <span class="tag one">→ ${picks[r.tag]}</span>` : ''}</td><td class="wrap bt-soft">${esc(r.note)}</td>
      ${YEARS.map(y => `<td class="r ${cls(r[y])}">${fmtR(r[y])}</td>`).join('')}<td class="r"><b class="${cls(r.net_r)}">${fmtR(r.net_r)}</b></td><td class="r">${fmt(r.pf)}</td><td class="r">${r.trades}</td></tr>`).join('') + '</tbody>';
  $('#search-help').textContent = 'Search windows, prices and slot counts vary by round. Round 21 shows R per slot using the call and put fit from January 2020 through November 2026. Only the top-five table ranks strategies by checks passed.';
}

/* ---------- all strategies ---------- */
function renderAll() {
  const b = D.board, m = D.meta, early = killRounds(), passed = early.filter(r => r.full), alive = passed.filter(r => !dead(r));
  const sold = early.filter(r => r.kind.startsWith('sold'));
  const lotto = b.find(r => r.key === 'N12' && r.yearly), r1 = alive.filter(r => r.round === 1);
  $('#all-callout').innerHTML = `<div class="bt-kicker">The scoreboard, per option slot</div><h2>${passed.length} of the first ${early.length} passed +${m.kill_r}R a slot in 2024; ${passed.length - alive.length} of those lost money in a year and were killed. ${alive.length} survive and made money in every year from 2020 to 2026: ${alive.map(r => r.key).join(', ')}.</h2>
    <ul><li><strong>Rounds 10 onward use four tests.</strong> The full table shows scores for the base model and the fit to call quotes. The buy-only ranking adds whole-day shuffles and a second deflated Sharpe threshold, then applies all six checks at three price levels.</li>
    <li><strong>Round 9 went back to 2020.</strong> Only strategies over +${m.kill_r}R a slot in 2024 that passed the 2024–2026 test were run on January 2020 to November 2026, through NasdaqBacktests’ verification suite. Killed strategies were not re-run.</li>
    <li><strong>Round 8 raised both lines by 30%</strong> to +119.6R a slot in 2024 and +208R a slot over 2024–2026, every year still positive. N${m.rounds[6] + 1}–N${m.rounds[6] + m.round8} give calls and puts their own rules (puts on every break, calls only on up days, or past a wider band) and try popular options-quant filters: the variance risk premium, IV rank, the turn of the month, the gap, the opening drive and expiration pinning. The side rules cleared the goal; every quant filter failed 2024.</li>
    <li><strong>Round 7 lowered both lines by 20% and made every year count.</strong> Kill +92R a slot in 2024, goal +160R a slot, and a strategy that loses money in 2024, 2025 or 2026 is killed however much it made in total. N${m.rounds[5] + 1}–N${m.rounds[6]} are N115 with one change each aimed at 2026, the year most Keltner strategies lost.</li>
    <li><strong>Round 6 changed the yardstick to R per option slot.</strong> N${m.rounds[4] + 1}–N${m.rounds[5]}: a shared cap on options open, which lowered R per slot, and slower Keltner channels, which raised it. Every stack from rounds 3–5 fails the kill line per slot.</li></ul>
    <ul><li><strong>Round 2 was a search.</strong> N${m.round1 + 1}–N${m.round2} came out of 77 logged variants, picked on the same window they are scored on.</li>
    <li><strong>Round 3 was written in two batches.</strong> N${m.round2 + 1}–N${m.rounds[2]}: popular quant rules, none of which cleared +${m.kill_r}R in 2024 on its own, and round 2’s winners with a second playbook or a pyramid add.</li>
    <li><strong>Round 5 stacked further.</strong> N${m.rounds[3] + 1}–N${m.rounds[4]}: up to eight playbooks side by side, cheaper adds, and a direction filter that did not raise R per option.</li>
    <li><strong>Round 4 stacked more options.</strong> N${m.rounds[2] + 1}–N${m.rounds[3]}: the Turtles’ pyramid and up to five playbooks side by side. Totals rose with the number of options held, not per option: the R per option slot column on the Verdict tab shows it.</li>
    <li><strong>Every Round 9 survivor bought options.</strong> All ${sold.length} strategies that sold naked premium were killed in 2024 (best ${fmtR(Math.max(...sold.map(r => r.year1.net_r)))}): on the calibrated model, 0DTE options were not dear enough to sell.</li>
    <li><strong>The kill line is +${m.kill_r}R a slot.</strong> Round 1 ran with +25R, where 8 of its 20 survived; at +${m.kill_r}R a slot ${r1.length ? `only ${r1.map(r => r.key).join(', ')} survives` : 'none does'}. Their earlier 2025–2026 results are in the first README.</li>
    ${lotto?.yearly ? `<li><strong>The lottery ticket shows it plainest:</strong> N12, one move out of the money and held to expiry, made ${fmtR(lotto.yearly['2024'])} in 2024 and ${fmtR(lotto.yearly['2025']! + lotto.yearly['2026']!)} over the next two years.</li>` : ''}</ul>`;
  const labels = b.map(r => `${r.key} ${r.name.replace(/\s*\(.*?\)/g, '').slice(0, 42)}`);
  $('#all-chart').parentElement!.style.height = `${Math.max(420, b.length * 15 + 60)}px`;  // one readable row per strategy
  const fullPoints = b.flatMap((r, i) => (r.full ? [{ x: slotR(r.full), y: labels[i] }] : []));  // category y labels; Chart.js accepts them at runtime
  makeChart('all-chart', {
    type: 'bar', data: { labels, datasets: [
      { label: '2024 per slot', data: b.map(r => slotR(r.year1)), backgroundColor: b.map(r => (r.full ? C.accent : '#5a2a2a')), borderRadius: 2, barPercentage: 0.7 },
      { type: 'scatter', label: 'Jan 2020 – Nov 2026 per slot', data: fullPoints as unknown as { x: number; y: number }[], backgroundColor: C.orange, pointStyle: 'rectRot', pointRadius: 6 },
    ] },
    plugins: [linesPlugin],
    options: { indexAxis: 'y',
      scales: { x: { grid: { color: C.grid }, ticks: { callback: v => sign(Number(v), 0) + 'R' } },
        y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } } },
      plugins: { lines: { items: [{ x: m.kill_r, color: C.down, width: 1.2, dash: [4, 3], label: `Round 9 +${m.kill_r}R a slot` }] },
        tooltip: { callbacks: { label: it => `${it.dataset.label}: ${fmtR(it.parsed.x)}` } } } },
  });
  $('#all-table').innerHTML = '<thead><tr><th>Strategy</th><th>Trades</th><th class="r">2024</th><th class="r">2025</th><th class="r">2026</th><th class="r">Total</th><th class="r">Per slot</th><th>Result</th></tr></thead><tbody>'
    + b.map(r => `<tr${D.strategies.some(s => s.key === r.key) ? ` class="clickable${S.key === r.key ? ' selected' : ''}" data-key="${r.key}" tabindex="0"` : ''}>
      <td class="wrap"><b>${r.key}</b> ${esc(r.name)} ${roundTag(r)}<br><small class="bt-soft">${esc(r.source)}</small></td><td>${kindTag(r)}</td>
      <td class="r ${cls(r.year1.net_r)}">${fmtR(r.year1.net_r)} <span class="bt-soft">· ${r.year1.trades}</span></td>
      <td class="r ${cls(r.yearly?.['2025'])}">${r.yearly ? fmtR(r.yearly['2025']) : '—'}</td><td class="r ${cls(r.yearly?.['2026'])}">${r.yearly ? fmtR(r.yearly['2026']) : '—'}</td>
      <td class="r"><b class="${cls(r.full?.net_r)}">${r.full ? fmtR(r.full.net_r) : '—'}</b></td><td class="r">${r.full ? fmtR(slotR(r.full)) : fmtR(slotR(r.year1)) + ' <span class="bt-soft">2024</span>'}</td><td>${statusTag(r)}</td></tr>`).join('') + '</tbody>';
}

/* ---------- robustness ---------- */
const FAMILY_META: Record<string, [string, string]> = {
  costs: ['Costs', 'Base: $0.01 half bid/ask and $0.40 commission and fees per contract, on each side. The real-quote check measured $0.005 to $0.015 half spreads near the money; $0.05 stands for a fast market.'],
  volatility: ['Volatility level', 'Every option priced at this multiple of the calibrated volatility. End-of-day one-day options sat at 0.82 × VXN in 2024, 0.80 in 2025 and 0.76 in 2026; the intraday calibration comes from Nov 2025 to Jun 2026, so × 1.1 is the fair test for 2024.'],
  opening: ['Opening volatility', 'Real quotes start at 10:00. The top 3 all enter at 10:00 or later, so this row matches the base.'],
  smile: ['The smile', 'Scales both calibrated wings: 0 prices every strike at the at-the-money volatility.'],
  'put wing': ['Put wing', 'The 0DTE put wing comes from in-the-money call quotes by put-call parity; one-day options at the close show a flatter wing (c = 0.06).'],
  'call wing': ['Call wing', 'The far call wing, flat in the first expected move.'],
  strike: ['Strike', 'How far out of the money the option sits, in expected moves to the close.'],
  exit: ['Exit time', 'When open options are sold.'],
  window: ['Entry window', 'The first entry and the last signal of the session, moved as NasdaqBacktests’ window table does.'],
};
function hbar(v: number, lo: number, hi: number, goal: number) {
  const pos = (x: number) => ((x - lo) / (hi - lo)) * 100;
  const z = pos(0), p = pos(v);
  return `<div class="hbar"><div class="zero" style="left:${z}%"></div><div class="fill" style="left:${Math.min(z, p)}%;width:${Math.abs(p - z)}%;background:${v >= 0 ? C.accent : C.down}"></div><div class="claim" style="left:calc(${pos(goal)}% - 1px)" title="base ${fmtR(goal)}"></div></div>`;
}
function renderFamilies() {
  const v = S.verify;
  if (!v) { $('#families').innerHTML = '<div class="empty">Run  python verify.py  for the stress tests.</div>'; $('#robust-callout').innerHTML = ''; return; }
  const goal = v.base.net_r, rows = v.stress, vals = rows.map(r => r.net_r);
  const lo = Math.min(0, ...vals), hi = Math.max(goal, ...vals) * 1.05;
  const neg = rows.filter(r => r.net_r < 0).length, allPos = rows.filter(r => YEARS.every(y => r[y] > 0)).length;
  const dear = stressRow(S, /^x 1\.1/), dear2 = stressRow(S, /^x 1\.2/), fast = stressRow(S, /\$0\.05 half/);
  $('#robust-callout').innerHTML = `<div class="bt-kicker">${S.key} under stress</div><h2>${rows.length - neg} of ${rows.length} stressed runs stay positive; ${allYears(allPos)}.</h2>
    <ul><li><strong>The volatility level decides it:</strong> options 10% dearer give ${fmtR(dear?.net_r)}, 20% dearer ${fmtR(dear2?.net_r)}, against ${fmtR(v.base.net_r)} on the calibrated model.</li>
    <li><strong>Costs and the smile matter less:</strong> a $0.05 half spread (a fast market) leaves ${fmtR(fast?.net_r)}; the smile rows move it by tens of R.</li>
    <li><strong>The grey tick on each bar marks the base run</strong> (${fmtR(goal)}). Drawdowns here count closed trades only.</li></ul>`;
  const fams = [...new Set(rows.map(r => r.family))];
  $('#families').innerHTML = fams.map(fam => {
    const [title, desc] = FAMILY_META[fam] || [fam, ''];
    const body = rows.filter(r => r.family === fam).map(r => `<tr${r.label.includes('(base)') ? ' class="base"' : ''}><td class="wrap">${esc(r.label)}</td>
      <td class="bar-cell">${hbar(r.net_r, lo, hi, goal)}</td><td class="r ${cls(r.net_r)}"><b>${fmtR(r.net_r)}</b></td>
      ${YEARS.map(y => `<td class="r ${cls(r[y])}">${fmtR(r[y])}</td>`).join('')}
      <td class="r">${fmt(r.pf)}</td><td class="r">${fmt(r.max_dd, 1)}R</td></tr>`).join('');
    return `<section class="bt-panel" style="margin-top:16px"><div class="bt-panel-title"><h2>${esc(title)}</h2><span>${S.key}</span></div>
      <p class="bt-help" style="margin:0 0 10px">${esc(desc)}</p>
      <div class="bt-table-wrap"><table><thead><tr><th>Setting</th><th>Jan 2020 – Nov 2026</th><th class="r">Net R</th>${YEARS.map(y => `<th class="r">${y}</th>`).join('')}<th class="r">PF</th><th class="r">Max DD</th></tr></thead><tbody>${body}</tbody></table></div></section>`;
  }).join('');
}
const allYears = (n: number) => (n ? `${n} of them positive in every year` : 'none is positive in every year');
function renderReal() {
  const rc = D.realcheck;
  if (!rc) { $('#real-table').innerHTML = '<tbody><tr><td class="empty">Run  python realcheck.py  (needs the OPRA grid).</td></tr></tbody>'; return; }
  $('#real-sub').textContent = `${rc.sessions} sessions, ${niceDate(rc.first)} – ${niceDate(rc.last)}`;
  const offs = Object.keys(rc.by_offset);
  $('#real-table').innerHTML = '<thead><tr><th>Strike</th><th class="r">Calls</th><th class="r">Real R / model R, all hours</th><th class="r">At 10:00 only</th><th class="r">Model price ÷ real ask</th></tr></thead><tbody>'
    + offs.map(o => { const a = rc.by_offset[o], t = rc.at_10[o]; return `<tr${o === '+0.25' ? ' class="base"' : ''}><td>${o} expected moves out</td><td class="r">${a.n}</td>
      <td class="r"><span class="${cls(a.real_r)}">${fmtR(a.real_r, 3)}</span> <span class="bt-soft">/ ${fmtR(a.model_r, 3)}</span></td>
      <td class="r"><span class="${cls(t.real_r)}">${fmtR(t.real_r, 3)}</span> <span class="bt-soft">/ ${fmtR(t.model_r, 3)}</span></td><td class="r">${fmt(a.model_over_real, 3)}</td></tr>`; }).join('') + '</tbody>';
  $('#real-help').textContent = `Single 0DTE calls bought at real OPRA asks (plus the $0.40 fee) at each grid hour from 10:00 to 14:45 and held to the 16:00 expiry, against the engine’s R for the same strike and minute. Up to half a move out, the model’s R sits within 0.015R a trade of the real R; one move out it is kinder by 0.055R. The model prices options at or above the real ask (median ratio ${fmt(rc.by_offset['+0'].model_over_real, 3)}–${fmt(rc.by_offset['+1'].model_over_real, 3)}). Puts cannot be checked: the grid has calls only.`;
}

/* ---------- luck tests ---------- */
function renderLuck() {
  const v = S.verify;
  if (!v) return;
  const rd = v.random, me = v.base.net_r;
  const w = 10, lo = Math.floor(Math.min(...rd.values, 0) / w) * w, hi = Math.ceil(Math.max(me, ...rd.values) / w) * w + w;
  const bins = [];
  for (let x = lo; x < hi; x += w) bins.push({ x: x + w / 2, y: rd.values.filter(r => r >= x && r < x + w).length });
  $('#rnd-sub').textContent = `${rd.n} seeded runs, Jan 2020 – Nov 2026`;
  makeChart('rnd-chart', {
    type: 'bar', data: { datasets: [{ label: 'Coin-flip runs', data: bins, backgroundColor: '#4a4a4a', borderRadius: 2, barPercentage: 1, categoryPercentage: 0.92 }] },
    plugins: [linesPlugin],
    options: { parsing: false,
      scales: { x: { type: 'linear', min: lo, max: hi, offset: false, grid: { color: C.grid }, ticks: { stepSize: 20, callback: x => sign(Number(x), 0) + 'R' } },
        y: { grid: { color: C.grid }, title: { display: true, text: 'runs', color: C.soft } } },
      plugins: { lines: { items: [
        { x: me, color: C.accent, width: 3, label: `${S.key} ${fmtR(me)}` },
        { x: rd.median, color: C.soft, width: 1.5, dash: [5, 4], label: `median ${fmtR(rd.median)}`, ly: 34 },
      ] },
      tooltip: { callbacks: { title: it => `${fmtR((it[0].parsed.x ?? 0) - w / 2, 0)} to ${fmtR((it[0].parsed.x ?? 0) + w / 2, 0)}`, label: it => `${it.parsed.y} runs` } } } },
  });
  $('#rnd-chips').innerHTML = [
    `Runs at or above ${S.key} <b>${rd.at_or_above} of ${rd.n}</b>`,
    `Coin-flip median <b>${fmtR(rd.median)}</b>`,
    `5th to 95th percentile <b>${fmtR(rd.p5)} to ${fmtR(rd.p95)}</b>`,
    `Direction adds about <b>${fmtR(me - rd.median)}</b> <span>over the median</span>`,
  ].map(x => `<div class="chip">${x}</div>`).join('');

  const b = v.bootstrap, f = b.full, o = b.early;
  const dlo = Math.min(-0.15, f.lo, o.lo) - 0.02, dhi = Math.max(0.4, f.hi, o.hi) + 0.02;
  const pos = (x: number) => ((x - dlo) / (dhi - dlo)) * 100;
  const ticks = [-0.1, 0, 0.1, 0.2, 0.3, 0.4, 0.5].filter(t => t >= dlo && t <= dhi);
  $('#bs-sub').textContent = `${f.weeks} weeks · 10,000 resamples`;
  $('#bs-interval').innerHTML = `<div class="zero" style="left:${pos(0)}%"></div>
    <div class="band" style="top:18px;left:${pos(f.lo)}%;width:${pos(f.hi) - pos(f.lo)}%;background:${C.accent}"><span>2020–2026: ${fmtR(f.lo, 3)} to ${fmtR(f.hi, 3)} per trade</span></div>
    <div class="band" style="top:50px;left:${pos(o.lo)}%;width:${pos(o.hi) - pos(o.lo)}%;background:#5a5a5a"><span>2020–2023 only: ${fmtR(o.lo, 3)} to ${fmtR(o.hi, 3)}</span></div>
    <div class="axis"></div>${ticks.map(t => `<div class="tick" style="left:${pos(t)}%">${fmtR(t, 1)}</div>`).join('')}`;
  const n1 = D.meta.trials, dsr = v.deflated_sharpe[n1];
  $('#dsr').innerHTML = '<thead><tr><th>Effective trials N</th><th class="r">Deflated Sharpe</th></tr></thead><tbody>'
    + Object.entries(v.deflated_sharpe).map(([n, p]) => `<tr${Number(n) === n1 ? ' class="base"' : ''}><td>${n}${Number(n) === n1 ? ' (every variant tried)' : ''}</td><td class="r ${p >= 0.95 ? 'bt-positive' : p < 0.5 ? 'bt-negative' : ''}">${pct(p)}</td></tr>`).join('') + '</tbody>';
  $('#dsr-help').textContent = dsr == null ? 'Current scorecard pending.' : `After ${n1} trials, ${S.key} ${dsr >= 0.95 ? 'clears' : 'falls below'} the 95% threshold.`;

  const T = S.trades, wins = T.filter(t => t.r > 0), calls = T.filter(t => t.side === 1);
  const sum = (a: Trade[]) => a.reduce((s, t) => s + t.r, 0);
  const zero = T.filter(t => t.r <= -0.99).length;
  $('#fragile').innerHTML = [
    metricTile(`Without the best 5% (${v.fragility.best_5pct} trades)`, fmtR(v.fragility.without_best_5pct), cls(v.fragility.without_best_5pct), `Without the best 20: ${fmtR(v.fragility.without_top20)}`),
    metricTile('Calls / puts', `${fmtR(sum(calls), 0)} / ${fmtR(sum(T) - sum(calls), 0)}`, '', `${calls.length} calls, ${T.length - calls.length} puts`),
    metricTile('Lost the whole premium', pct(zero / T.length), '', `${zero} options sold for nothing or near it`),
    metricTile('Average premium (1R)', usd(T.reduce((s, t) => s + t.risk, 0) / T.length), '', 'per share, costs included; × 100 per contract'),
    metricTile('Win rate', pct(wins.length / T.length), '', `avg win ${fmt(sum(wins) / wins.length)}R`),
    metricTile('Most options open at once', String(S.periods.full.max_open), '', S.positions === 1 ? 'one position at a time' : `${S.positions} playbooks side by side`),
  ].join('');

  const edges = Array.from({ length: 29 }, (_, i) => -1 + i * 0.25);
  const counts = edges.map((e, i) => T.filter(t => t.r >= e && (i === edges.length - 1 ? true : t.r < e + 0.25)).length);
  makeChart('rhist-chart', {
    type: 'bar', data: { labels: edges.map(e => e.toFixed(2)), datasets: [{ data: counts, backgroundColor: edges.map(e => (e < 0 ? alpha(C.down, 0.85) : alpha(C.up, 0.85))), borderRadius: 2, barPercentage: 1, categoryPercentage: 0.9 }] },
    options: { scales: { x: { grid: { display: false }, ticks: { autoSkip: false, maxRotation: 0, callback: (_x, i) => (edges[i] % 1 === 0 ? sign(edges[i], 0) + 'R' : '') } }, y: { grid: { color: C.grid } } },
      plugins: { tooltip: { callbacks: { title: it => `${fmtR(edges[it[0].dataIndex], 2)} to ${fmtR(edges[it[0].dataIndex] + 0.25, 2)}${it[0].dataIndex === edges.length - 1 ? ' and above' : ''}`, label: it => `${it.parsed.y} options` } } } },
  });
  $('#rhist-help').textContent = `A bought option can lose at most 1R and has no cap above. ${pct(wins.length / T.length)} of trades win; the profit is in the right tail, up to ${fmtR(Math.max(...T.map(t => t.r)), 1)} on one option (the last bar holds everything from +6R).`;
}

/* ---------- trades ---------- */
const PAGE = 20;
let tradePage = 0, tradeRows: Trade[] = [], selectedDay: string | null = null;
const REASONS: Record<string, string> = { time: 'Exit time', signal: 'Reversed', stop: 'QQQ stop', trail: 'Trail', target: 'Target', 'option stop': 'Option stop', expiry: 'Expiry', 'time stop': 'Time stop' };
const kind = (side: number) => (side === 1 ? 'Call' : 'Put');
function initTrades() {
  ['#f-year', '#f-side', '#f-res', '#f-book'].forEach(s => $(s).addEventListener('change', () => { tradePage = 0; renderTrades(); }));
  $('#pg-prev').addEventListener('click', () => { tradePage--; renderTrades(); });
  $('#pg-next').addEventListener('click', () => { tradePage++; renderTrades(); });
  $('#trades tbody').addEventListener('click', e => {
    const tr = e.target instanceof Element ? e.target.closest<HTMLElement>('tr[data-day]') : null;
    if (tr?.dataset.day) loadDay(tr.dataset.day);
  });
  $('#trades tbody').addEventListener('keydown', e => {
    const tr = e.target instanceof Element ? e.target.closest<HTMLElement>('tr[data-day]') : null;
    if (tr?.dataset.day && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); loadDay(tr.dataset.day); }
  });
}
function resetTradeFilters() {
  const years = [...new Set(S.trades.map(t => t.entry.slice(0, 4)))];
  $('#f-year').innerHTML = '<option value="">All years</option>' + years.map(y => `<option${y === '2026' ? ' selected' : ''}>${y}</option>`).join('');
  const books = [...new Set(S.trades.map(t => t.book).filter(Boolean))];
  $('#f-book').hidden = !books.length;
  $('#book-th').hidden = !books.length;
  $('#f-book').innerHTML = '<option value="">All playbooks</option>' + books.map(b => `<option>${esc(b)}</option>`).join('');
  tradePage = 0; selectedDay = null;
}
function renderTrades() {
  const y = $<HTMLSelectElement>('#f-year').value, sd = $<HTMLSelectElement>('#f-side').value, res = $<HTMLSelectElement>('#f-res').value, bk = $<HTMLSelectElement>('#f-book').value, books = !$('#f-book').hidden;
  tradeRows = S.trades.filter(t => (!y || t.entry.startsWith(y)) && (!sd || t.side === Number(sd))
    && (!res || (res === 'w' ? t.r > 0 : t.r <= 0)) && (!bk || t.book === bk)).slice().reverse();
  const pages = Math.max(1, Math.ceil(tradeRows.length / PAGE));
  tradePage = Math.min(Math.max(0, tradePage), pages - 1);
  const rows = tradeRows.slice(tradePage * PAGE, tradePage * PAGE + PAGE);
  $('#trade-count').textContent = `${tradeRows.length} options · net ${fmtR(tradeRows.reduce((s, t) => s + t.r, 0))}`;
  $('#trades tbody').innerHTML = rows.map(t => `<tr class="clickable${t.entry.slice(0, 10) === selectedDay ? ' selected' : ''}" data-day="${t.entry.slice(0, 10)}" tabindex="0">
    <td>${esc(t.entry)}</td><td>${esc(t.exit.slice(11))}</td><td style="color:${t.side === 1 ? C.up : C.down}">${esc(t.option)}</td>
    <td class="r">${fmt(t.spot)} → ${fmt(t.spot_exit)}</td><td class="r">${usd(t.value)}</td><td class="r">${usd(t.exit_value)}</td>
    <td class="r ${cls(t.r)}">${fmtR(t.r, 2)}</td><td class="bt-soft">${REASONS[t.reason] || esc(t.reason)}</td>${books ? `<td class="bt-soft">${esc(t.book)}</td>` : ''}</tr>`).join('')
    || '<tr><td colspan="9" class="empty">No trades match these filters.</td></tr>';
  $('#pg-info').textContent = `Page ${tradePage + 1} of ${pages}`;
  $<HTMLButtonElement>('#pg-prev').disabled = tradePage === 0;
  $<HTMLButtonElement>('#pg-next').disabled = tradePage >= pages - 1;
}
const slotOf = (hhmm: string) => { const [h, m] = hhmm.split(':').map(Number); return Math.floor((h * 60 + m - 575) / 5); };
async function loadDay(day: string) {
  selectedDay = day;
  renderTrades();
  $('#day-title').textContent = `Session chart · ${S.key} · ${niceDate(day)}`;
  $('#day-sub').textContent = 'loading…';
  let d: Session;
  try {
    const res = await fetch(`/api/day?key=${encodeURIComponent(S.key)}&date=${encodeURIComponent(day)}`);
    const data: Session | { error: string } = await res.json();
    if (!res.ok) throw new Error(('error' in data ? data.error : '') || res.statusText);
    d = data as Session;
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    $('#day-sub').textContent = message.includes('fetch') ? 'session charts need the Python app (python app.py)' : message;
    return;
  }
  const n = d.labels.length, nulls = () => Array<number | null>(n).fill(null);
  const up = d.close.map((c, i) => { const o = d.open[i]; return c != null && o != null && c >= o; });
  const entry = nulls(), exit = nulls(), strike = nulls();
  for (const t of d.trades) {
    const a = Math.max(0, slotOf(t.entry_t)), b = Math.min(n - 1, slotOf(t.exit_t));
    entry[a] = t.spot; exit[b] = t.spot_exit;
    for (let i = a; i <= b; i++) strike[i] = t.strikes[0];
  }
  $('#day-sub').textContent = `VXN at the prior close ${fmt(d.vxn, 1)} · ${d.trades.length} option${d.trades.length === 1 ? '' : 's'}`;
  $('#day-trades').innerHTML = d.trades.length ? '<thead><tr><th>Option</th><th>Entry → exit</th><th class="r">QQQ in → out</th><th class="r">Premium (1R)</th><th class="r">Out</th><th class="r">Result</th><th>Exit</th></tr></thead><tbody>'
    + d.trades.map(t => `<tr><td style="color:${t.side === 'Long' ? C.up : C.down}">${esc(t.option)}${t.book ? ` <span class="bt-soft">· ${esc(t.book)}</span>` : ''}</td>
      <td>${t.entry_t} → ${t.exit_t}</td><td class="r">${fmt(t.spot)} → ${fmt(t.spot_exit)}</td>
      <td class="r">${usd(t.value)}</td><td class="r">${usd(t.exit_value)}</td><td class="r ${cls(t.r)}"><b>${fmtR(t.r, 2)}</b></td><td class="bt-soft">${REASONS[t.reason] || esc(t.reason)}</td></tr>`).join('') + '</tbody>' : '';
  const O = d.open, H = d.high, L = d.low, Cl = d.close;
  makeChart('day-chart', {
    type: 'bar',
    data: { labels: d.labels, datasets: [
      { type: 'line', label: 'Upper band', data: d.upper, borderColor: alpha(C.accent, 0.7), borderWidth: 1.2, borderDash: [4, 3], pointRadius: 0, fill: '+1', backgroundColor: alpha(C.accent, 0.07), order: 5 },
      { type: 'line', label: 'Lower band', data: d.lower, borderColor: alpha(C.accent, 0.7), borderWidth: 1.2, borderDash: [4, 3], pointRadius: 0, order: 5 },
      { type: 'line', label: 'EMA 16', data: d.ema, borderColor: C.orange, borderWidth: 1.5, pointRadius: 0, order: 4 },
      { label: 'wick', data: H.map((h, i) => (h == null || L[i] == null ? null : [L[i], h])), backgroundColor: up.map(u => (u ? C.up : C.down)), barPercentage: 0.12, categoryPercentage: 1, grouped: false, order: 3 },
      { label: 'Candle', data: O.map((o, i) => (o == null || Cl[i] == null ? null : [Math.min(o, Cl[i]!), Math.max(o, Cl[i]!) + (o === Cl[i] ? 0.01 : 0)])), backgroundColor: up.map(u => (u ? C.up : C.down)), barPercentage: 0.72, categoryPercentage: 1, grouped: false, order: 2 },
      { type: 'line', label: 'Strike', data: strike, borderColor: C.blue, borderWidth: 1.5, borderDash: [6, 4], pointRadius: 0, stepped: true, spanGaps: false, order: 1 },
      { type: 'line', label: 'Entry', data: entry, showLine: false, pointRadius: 7, pointHoverRadius: 8, pointBackgroundColor: C.blue, pointBorderColor: C.bg, pointBorderWidth: 2, order: 0 },
      { type: 'line', label: 'Exit', data: exit, showLine: false, pointRadius: 7, pointHoverRadius: 8, pointBackgroundColor: C.text, pointBorderColor: C.bg, pointBorderWidth: 2, order: 0 },
    ] },
    options: {
      interaction: { mode: 'index', intersect: false },
      scales: { x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 14 } },
        y: { beginAtZero: false, grid: { color: C.grid }, grace: '3%', ticks: { callback: x => '$' + Number(x).toFixed(0) } } },
      plugins: { tooltip: {
        filter: it => it.dataset.label !== 'wick' && it.raw != null,
        callbacks: {
          title: it => `Candle closing ${it[0].label} New York`,
          label: it => { const i = it.dataIndex; return it.dataset.label === 'Candle' ? `O ${O[i]}  H ${H[i]}  L ${L[i]}  C ${Cl[i]}` : `${it.dataset.label}: ${Number(it.raw).toFixed(2)}`; },
        } } },
    },
  });
}

/* ---------- rules & data ---------- */
function renderRules() {
  const m = D.meta;
  $('#rules-title').textContent = `The exact rules · ${S.key}`;
  $('#rules-sub').textContent = S.name;
  $('#rules-dl').innerHTML = `<dt>Why</dt><dd>${esc(S.idea)}</dd><dt>Rules</dt><dd>${esc(S.rules)}</dd><dt>From</dt><dd>${esc(S.source)}</dd>
    <dt>Option</dt><dd>Buy the 0DTE call on a long signal, the put on a short one, ${S.offset} expected moves out of the money. Expected move = spot × at-the-money volatility × √(variance left to 16:00). Strikes rounded to $1.</dd>
    <dt>Exit</dt><dd>${S.exit_time} New York at model value less costs, unless the rules close it earlier. An option not worth its closing costs is left to expire.</dd>
    <dt>1R</dt><dd>The premium paid, costs included: the most one option can lose.</dd>
    <dt>Costs</dt><dd>${usd(m.defaults.half_spread)} half bid/ask per side, plus ${usd(m.defaults.fee)} commission and fees per contract per side.</dd>
    <dt>Positions</dt><dd>${S.positions === 1 ? 'One at a time, as NasdaqBacktests.' : `${S.positions} playbooks side by side, each one position at a time: up to ${S.positions} options open.`}</dd>
    <dt>Calendar</dt><dd>Full NYSE sessions only; a session missing more than 5 of its 390 cash minutes is not traded.</dd>`;
  $('#protocol-dl').innerHTML = `<dt>Round 1</dt><dd>N01–N${m.round1}, with their rules, strikes and exits, were written into strategies.py before the first one ran. None was changed after.</dd>
    <dt>Round 2</dt><dd>To find strategies over +140R, 77 variants of new and old signal families were run on January 2024 – November 2026 (search.py; every one is in results/search.jsonl). N21–N24 are the best of four families over +140R; N25–N26 are near misses modified to stay positive in every year; N27 is the searched portfolio that clears +180R every year, kept when the bar rose. 2025–2026 are in sample for all seven.</dd>
    <dt>Round 3</dt><dd>N${m.round2 + 1}–N${m.round2 + 23} were written as one batch before any of them ran: popular quant rules and round 2’s winners with a filter, a time stop, a pyramid add or a second playbook. N${m.round2 + 24}–N${m.rounds[2]} followed as a second batch, the pyramid add tried on the other strong signals.</dd>
    <dt>Round 4</dt><dd>N${m.rounds[2] + 1}–N${m.rounds[3]} were written as one batch before any of them ran: the Turtles’ unit-every-half-ATR pyramid, cheaper adds, and up to five playbooks side by side.</dd>
    <dt>Round 5</dt><dd>N${m.rounds[3] + 1}–N${m.rounds[4]} were written as one batch before any of them ran: stacks of up to eight playbooks, cheaper adds on round 4’s winners, and a day-direction filter.</dd>
    <dt>Round 6</dt><dd>N${m.rounds[4] + 1}–N${m.rounds[5]}, in three batches, were judged by R per option slot: net R divided by the most options open at once. Shared slots and slower Keltner channels.</dd>
    <dt>Round 7</dt><dd>N${m.rounds[5] + 1}–N${m.rounds[6]} were written as one batch before any of them ran: N115 (Keltner on EMA30) with one change each, aimed at keeping 2026 positive. Round 6’s results on 2024–2026 were known.</dd>
    <dt>Round 8</dt><dd>N${m.rounds[6] + 1}–N${m.rounds[6] + m.round8} were written as one batch before any of them ran, after round 7’s results and its top 5’s results by side and year were known: calls on Keltner EMA30 paid in 2024 and lost after, puts paid every year. Most give each side its own rule; others test popular options-quant filters.</dd>
    <dt>Kill rule</dt><dd>In rounds 1–9 each strategy gets one run on 2024. Under +${m.kill_r}R a slot it is killed on the spot and never run on other years. A survivor that then loses money in any year is killed too, whatever its total. The 2024 line was +25R for round 1, +100R late in round 2, +115R in rounds 3 and 4, +260R in round 5, +115R a slot in round 6 and +92R in round 7; +119.6R in round 8; round 9 drew it at +${m.kill_r}R.</dd>
    <dt>Round 9</dt><dd>No new strategies. The survivors of the +${m.kill_r}R line and the 2024–2026 test ran from ${niceDate(m.data_from)} to ${niceDate(m.data_to)}, every year 2020–2026 positive or killed, and through NasdaqBacktests’ verification suite (verify.py). No goal line; round 8’s was +208R a slot over 2024–2026.</dd>
    <dt>Rounds 10 onward</dt><dd>Each strategy runs through November 2026. The four tests measure parameter sensitivity, walk-forward efficiency, shuffled drawdowns and deflated Sharpe.</dd>
    <dt>Top 3</dt><dd>The survivors by R per slot from January 2020 to November 2026. 2020–2023 were never run before round 9; 2025 and 2026 are out of sample for round 1 only.</dd>
    <dt>Sold options</dt><dd>1R is the loss at the option stop, (stop − 1) × credit plus both sides’ costs. The stop is checked on each minute’s worst price and fills there, or at the minute’s open after a gap.</dd>`;
  $('#rules-data-sub').textContent = `${niceDate(m.data_from)} → ${niceDate(m.data_to)}`;
  $('#data-notes').innerHTML = [
    '<strong>Minute bars:</strong> NAS100 CFD bid bars from NasdaqBacktests (HistData, gaps filled from Dukascopy), scaled to QQQ by the previous session’s NAS100/QQQ close ratio, to 13 Nov 2026; real QQQ one-minute bars from Yahoo Finance after that. Built by OptionsBacktests’ fetch_data.py; also in Nasdaq-QQQ-Options-Data.',
    '<strong>Daily:</strong> VXN (the Nasdaq-100 30-day implied volatility index) and QQQ closes from Yahoo Finance.',
    '<strong>Option quotes:</strong> the model is OptionsBacktests’, calibrated on OPRA 0DTE call asks at 10:00–14:45 on 96 sessions, Nov 2025 to Jun 2026 (aymanokoji/0DTE_QQQ_OPTIONS, from Databento), and end-of-day chains for 2024–2026. The same OPRA calls are the real-money check on the Robustness tab.',
    `<strong>Sessions not traded:</strong> ${m.sessions_not_traded.length} full sessions in the test span are short in both minute feeds: ${m.sessions_not_traded.map(niceDate).join(', ')}.`,
    '<strong>Fill model:</strong> entries at the open of the minute after the signal candle at model mid plus half the bid/ask and fees; exits at model value less the same costs.',
  ].map(x => `<li>${x}</li>`).join('');
}

/* ---------- selection and tabs ---------- */
function select(key: string) {
  const found = byKey(key);
  if (!found) throw new Error(`Unknown strategy: ${key}`);
  S = found;
  renderPicker(); renderMetrics(); renderBottomLine(); renderBoard(); renderPeriods(); renderVerdictCharts(); renderAll(); renderSearch();
  renderFamilies(); renderLuck(); resetTradeFilters(); renderTrades(); renderRules();
  if (!$('#tab-trades').hidden && tradeRows.length) loadDay(tradeRows[0].entry.slice(0, 10));
}
function initTabs() {
  const tabs = [...document.querySelectorAll<HTMLElement>('[role=tab]')];
  const show = (name: string) => {
    tabs.forEach(t => { const on = t.dataset.tab === name; t.classList.toggle('active', on); t.setAttribute('aria-selected', String(on)); });
    document.querySelectorAll<HTMLElement>('[role=tabpanel]').forEach(p => { p.hidden = p.id !== 'tab-' + name; });
    requestAnimationFrame(() => Object.values(charts).forEach(c => c.resize()));
    if (name === 'trades' && !selectedDay && tradeRows.length) loadDay(tradeRows[0].entry.slice(0, 10));
    history.replaceState(null, '', location.search + '#' + name + (name === 'trades' && selectedDay ? '=' + selectedDay : ''));
  };
  const [hashTab, hashDay] = location.hash.slice(1).split('=');
  if (hashTab === 'trades' && /^\d{4}-\d{2}-\d{2}$/.test(hashDay || '')) selectedDay = hashDay;
  tabs.forEach(t => t.addEventListener('click', () => { if (t.dataset.tab) show(t.dataset.tab); }));
  $('#pick-list').addEventListener('click', e => {
    const b = e.target instanceof Element ? e.target.closest<HTMLElement>('[data-key]') : null;
    if (b?.dataset.key) select(b.dataset.key);
  });
  for (const id of ['#board', '#all-table']) {
    $(id).addEventListener('click', e => {
      const r = e.target instanceof Element ? e.target.closest<HTMLElement>('tr[data-key]') : null;
      if (r?.dataset.key) select(r.dataset.key);
    });
    $(id).addEventListener('keydown', e => {
      const r = e.target instanceof Element ? e.target.closest<HTMLElement>('tr[data-key]') : null;
      if (r?.dataset.key && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); select(r.dataset.key); }
    });
  }
  if (tabs.some(t => t.dataset.tab === hashTab)) show(hashTab);
  if (hashTab === 'trades' && selectedDay) loadDay(selectedDay);
}

(async function init() {
  try {
    const res = await fetch('/dashboard.json');
    if (!res.ok) throw new Error(res.statusText);
    D = await res.json();
  } catch (err) {
    $('#verdict-pill').textContent = 'No results';
    $('#notice').innerHTML = '<strong>Could not load dashboard.json.</strong> Start the dashboard with <code>python app.py</code> in the NakedOptionsBacktests folder.';
    return;
  }
  const want = new URLSearchParams(location.search).get('s');
  S = byKey(want) || D.strategies[0];
  renderHeader(); initTrades(); renderReal();
  select(S.key);
  initTabs();
})();
