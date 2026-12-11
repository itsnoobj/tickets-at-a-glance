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
