// Tests for the pure logic in skill/scripts/view.html. Run: node --test tests/*.mjs
// No npm packages: the inline <script> runs in a node:vm context with small DOM stubs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const page = readFileSync(new URL('../skill/scripts/view.html', import.meta.url), 'utf8');
const inline = [...page.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
assert.equal(inline.length, 1, 'view.html has one inline script');

// Tree: E1 > S1 > T1, T2 ; E1 > S2 ; E2 > S3 > T3
const N = (id, kind, parent, extra = {}) => ({
  id, kind, parent, status: 'todo', title: 'title ' + id, one: '', blocked: '', d: {}, tc: '',
  short: 'short ' + id, long: 'long ' + id + '\nmore', ...extra,
});
const NODES = [
  N('E1', 'E', null), N('S1', 'S', 'E1', { tc: '1/2 tasks' }), N('T1', 'T', 'S1'), N('T2', 'T', 'S1'),
  N('S2', 'S', 'E1'), N('E2', 'E', null), N('S3', 'S', 'E2', { tc: '0/1 tasks' }), N('T3', 'T', 'S3'),
];
const DEPS = [['T3', 'T1'], ['T1', 'T2'], ['S3', 'S1'], ['S2', 'S3'], ['X9', 'S1']];

function load(nodes = NODES, deps = DEPS) {
  const el = () => {
    const cls = new Set();
    return { cls, dataset: {}, textContent: '', classList: {
      add: c => cls.add(c), contains: c => cls.has(c),
      toggle: (c, on) => ((on ?? !cls.has(c)) ? cls.add(c) : cls.delete(c)),
    } };
  };
  const body = el(), pnl = el();
  const ctx = vm.createContext({
    window: { innerWidth: 1200 }, console, setInterval: () => 0,
    cytoscape: { use() {} }, cytoscapeDagre: {},
    document: {
      body, getElementById: id => (id === 'pnl' ? pnl : el()), querySelectorAll: () => [],
      createElement: () => ({ remove() {} }), head: { appendChild() {} },
    },
  });
  vm.runInContext(inline[0], ctx);
  ctx.__in = { nodes: structuredClone(nodes), deps: structuredClone(deps) };
  vm.runInContext('T = __in; T.byid = Object.fromEntries(T.nodes.map(n => [n.id, n]));', ctx);
  const run = code => vm.runInContext(code, ctx);
  const plain = x => JSON.parse(JSON.stringify(x)); // values from the vm realm -> this realm
  return { ctx, run, st: run('st'), byid: run('T.byid'), plain, body, pnl };
}

const ids = (els, cls) => els.filter(e => e.classes === cls).map(e => `${e.data.source}>${e.data.target}`).sort();
const nodeIds = els => els.filter(e => !e.classes).map(e => e.data.id);

test('visible() hides tasks when tasks are off', () => {
  const { ctx, st, byid } = load();
  assert.equal(st.tasks, false);
  assert.equal(ctx.visible(byid.T1), false);
  assert.equal(ctx.visible(byid.S1), true);
  st.tasks = true;
  assert.equal(ctx.visible(byid.T1), true);
});

test('visible() hides all descendants of a collapsed node, not the node itself', () => {
  const { ctx, st, byid } = load();
  st.tasks = true;
  st.collapsed.add('E1');
  assert.equal(ctx.hiddenByCollapse(byid.T1), true);
  assert.equal(ctx.visible(byid.E1), true);
  for (const id of ['S1', 'T1', 'T2', 'S2']) assert.equal(ctx.visible(byid[id]), false, id);
  for (const id of ['E2', 'S3', 'T3']) assert.equal(ctx.visible(byid[id]), true, id);
});

test('label() uses short/long text and adds task counts and the collapsed marker', () => {
  const { ctx, st, byid } = load();
  assert.equal(ctx.label(byid.S1), 'short S1\n1/2 tasks');
  assert.equal(ctx.label(byid.S2), 'short S2'); // no tasks, no count
  st.details = true;
  assert.equal(ctx.label(byid.S1), 'long S1\nmore\n1/2 tasks');
  st.details = false;
  st.tasks = true;
  assert.equal(ctx.label(byid.S1), 'short S1'); // tasks are drawn: no count
  st.collapsed.add('S1');
  assert.equal(ctx.label(byid.S1), 'short S1\n1/2 tasks\n▸ collapsed (double-click)');
  st.collapsed.add('E1');
  assert.equal(ctx.label(byid.E1), 'short E1\n▸ collapsed (double-click)');
});

test('size() grows with text and has a minimum per kind', () => {
  const { ctx, plain } = load();
  assert.deepEqual(plain(ctx.size('a', 'E')), { w: 170, h: 39 });
  assert.deepEqual(plain(ctx.size('a', 'S')), { w: 120, h: 37 });
  assert.deepEqual(plain(ctx.size('a', 'T')), { w: 120, h: 37 });
  const short = ctx.size('x'.repeat(20), 'S'), long = ctx.size('x'.repeat(60), 'S');
  assert.ok(long.w > short.w);
  assert.equal(long.w, 60 * 7.2 + 30);
  assert.equal(ctx.size('a\nb\nc', 'S').h, 3 * 17 + 20);
  assert.equal(ctx.size('🟢'.repeat(30), 'T').w, 30 * 6.6 + 30); // counts code points, not UTF-16 units
});

test('elements() with tasks off: tree edges between visible nodes, deps moved up, no loops or duplicates', () => {
  const { ctx, plain } = load();
  const els = plain(ctx.elements());
  assert.deepEqual(nodeIds(els), ['E1', 'S1', 'S2', 'E2', 'S3']);
  assert.deepEqual(ids(els, 'tree'), ['E1>S1', 'E1>S2', 'E2>S3']);
  // T3>T1 and S3>S1 both become S3>S1 (one edge); T1>T2 becomes S1>S1 (dropped); X9 is unknown (dropped)
  assert.deepEqual(ids(els, 'dep'), ['S2>S3', 'S3>S1']);
  const s1 = els.find(e => e.data.id === 'S1').data;
  assert.equal(s1.label, 'short S1\n1/2 tasks');
  assert.deepEqual([s1.kind, s1.status], ['S', 'todo']);
  assert.deepEqual([s1.w, s1.h], [ctx.size(s1.label, 'S').w, ctx.size(s1.label, 'S').h]);
  assert.ok(els.filter(e => e.classes === 'dep').every(e => e.data.id === 'd_' + e.data.source + '>' + e.data.target));
});

test('elements() with tasks on draws task nodes and task-level deps', () => {
  const { ctx, st, plain } = load();
  st.tasks = true;
  const els = plain(ctx.elements());
  assert.deepEqual(nodeIds(els), ['E1', 'S1', 'T1', 'T2', 'S2', 'E2', 'S3', 'T3']);
  assert.deepEqual(ids(els, 'tree'), ['E1>S1', 'E1>S2', 'E2>S3', 'S1>T1', 'S1>T2', 'S3>T3']);
  assert.deepEqual(ids(els, 'dep'), ['S2>S3', 'S3>S1', 'T1>T2', 'T3>T1']);
});

test('elements() re-routes deps to the nearest visible ancestor of a collapsed node', () => {
  const { ctx, st, plain } = load();
  st.tasks = true;
  st.collapsed.add('E2');
  let els = plain(ctx.elements());
  assert.deepEqual(nodeIds(els), ['E1', 'S1', 'T1', 'T2', 'S2', 'E2']);
  assert.deepEqual(ids(els, 'tree'), ['E1>S1', 'E1>S2', 'S1>T1', 'S1>T2']);
  assert.deepEqual(ids(els, 'dep'), ['E2>S1', 'E2>T1', 'S2>E2', 'T1>T2']);
  st.collapsed.add('E1');
  els = plain(ctx.elements());
  assert.deepEqual(nodeIds(els), ['E1', 'E2']);
  assert.deepEqual(ids(els, 'tree'), []);
  assert.deepEqual(ids(els, 'dep'), ['E1>E2', 'E2>E1']);
});

test('text() covers id, title, one-liner, blocked and details, in lower case', () => {
  const { ctx, byid } = load([N('S9', 'S', null, {
    title: 'Zerodha Connector', one: 'OAuth Login', blocked: 'Legal SIGN-OFF',
    d: { scope: 'Kite API', dod: 'Tokens Rotated' },
  })], []);
  const t = ctx.text(byid.S9);
  for (const q of ['s9', 'zerodha connector', 'oauth login', 'legal sign-off', 'kite api', 'tokens rotated'])
    assert.ok(t.includes(q), q);
  assert.equal(t, t.toLowerCase());
});

test('esc() escapes HTML special characters', () => {
  const { run } = load();
  assert.equal(run(`esc('<a href="x">&</a>')`), '&lt;a href=&quot;x&quot;&gt;&amp;&lt;/a&gt;');
  assert.equal(run('esc(null)'), '');
});

test('setPanel() hides and shows the side panel', () => {
  const { run, body, pnl } = load();
  assert.equal(body.cls.has('nopanel'), false); // wide window: panel shown at load
  run('setPanel(false)');
  assert.equal(body.cls.has('nopanel'), true);
  assert.equal(pnl.cls.has('on'), false);
  run('setPanel(true)');
  assert.equal(body.cls.has('nopanel'), false);
  assert.equal(pnl.cls.has('on'), true);
});

// ---- dependency routing (arcPlan + bracket) ----
const box = (x1, y1, w, h, kind) => ({ x1, y1, x2: x1 + w, y2: y1 + h, kind });

test('bracket() corners rebuild from weights and distances (LR and TD)', () => {
  const { run, plain } = load();
  const rebuild = (ps, pt, b) => {
    const vx = pt.x - ps.x, vy = pt.y - ps.y, len = Math.hypot(vx, vy);
    return b.weights.map((w, i) => ({
      x: Math.round(ps.x + w * vx + b.distances[i] * -vy / len),
      y: Math.round(ps.y + w * vy + b.distances[i] * vx / len),
    }));
  };
  const ps = { x: 100, y: 10 }, pt = { x: 120, y: 200 };
  assert.deepEqual(rebuild(ps, pt, plain(run(`bracket(${JSON.stringify(ps)}, ${JSON.stringify(pt)}, 160, true)`))),
    [{ x: 160, y: 10 }, { x: 160, y: 200 }]);
  assert.deepEqual(rebuild(ps, pt, plain(run(`bracket(${JSON.stringify(ps)}, ${JSON.stringify(pt)}, 260, false)`))),
    [{ x: 100, y: 260 }, { x: 120, y: 260 }]);
});

test('arcPlan(): same-level edge goes on the outer side when nothing is further out', () => {
  const { run, plain } = load();
  const boxes = { A: box(100, 0, 80, 20, 'S'), B: box(100, 40, 120, 20, 'S'), C: box(100, 80, 80, 20, 'S') };
  const [p] = plain(run(`arcPlan([{id:'d', s:'A', t:'C'}], ${JSON.stringify(boxes)}, true)`));
  assert.equal(p.side, 'out');
  assert.equal(p.ks, 1); assert.equal(p.kt, 1);
  assert.ok(p.peak > 220, 'clears the widest node in the span');
});

test('arcPlan(): same-level edge goes on the inner side when children are further out', () => {
  const { run, plain } = load();
  const boxes = { A: box(100, 0, 80, 20, 'S'), C: box(100, 80, 80, 20, 'S'), T: box(260, 40, 60, 20, 'T') };
  const [p] = plain(run(`arcPlan([{id:'d', s:'A', t:'C'}], ${JSON.stringify(boxes)}, true)`));
  assert.equal(p.side, 'in');
  assert.equal(p.ks, -1); assert.equal(p.kt, -1);
  assert.ok(p.peak < 100, 'runs left of the column');
});

test('arcPlan(): cross-level edge runs down the gap between the two columns', () => {
  const { run, plain } = load();
  const boxes = { S: box(100, 0, 80, 20, 'S'), S2: box(100, 40, 100, 20, 'S'), T: box(280, 80, 60, 20, 'T') };
  const [p] = plain(run(`arcPlan([{id:'d', s:'S', t:'T'}], ${JSON.stringify(boxes)}, true)`));
  assert.equal(p.side, 'gap');
  assert.equal(p.ks, 1); assert.equal(p.kt, -1);   // leave the story on its outer side, enter the task on its inner side
  assert.ok(p.peak > 200 && p.peak < 280, 'inside the gap');
});

test('arcPlan(): overlapping spans get separate lanes', () => {
  const { run, plain } = load();
  const boxes = { A: box(0, 0, 50, 20, 'S'), B: box(0, 40, 50, 20, 'S'), C: box(0, 80, 50, 20, 'S') };
  const plans = plain(run(`arcPlan([{id:'ac', s:'A', t:'C'}, {id:'ab', s:'A', t:'B'}], ${JSON.stringify(boxes)}, true)`));
  const by = Object.fromEntries(plans.map(p => [p.id, p]));
  assert.equal(by.ab.lane, 0);                     // shorter span first
  assert.equal(by.ac.lane, 1);
  assert.ok(by.ac.peak > by.ab.peak);
});
