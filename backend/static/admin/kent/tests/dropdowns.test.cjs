const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const vm = require('node:vm');
const source = readFileSync(require('node:path').join(__dirname, '../kent-dropdowns.js'), 'utf8');

function setup(readyState = 'interactive') {
  const listeners = {};
  const selects = [];
  let observe;
  function select({ skip = false, dir = 'rtl' } = {}) {
    const item = {
      id: 'filter', size: 0, events: [], nodeType: 1,
      matches: query => query === 'select' || skip || !!item.options,
      querySelector: () => null,
      closest: query => query === '[dir]' ? { dir } : null,
      dispatchEvent: event => item.events.push(event.type),
    };
    selects.push(item);
    return item;
  }
  const plain = select();
  const ajax = select({ skip: true });
  const $ = item => ({
    select2(options) { item.options = options; },
    on(name, callback) { item.change = callback; },
  });
  $.fn = { select2() {} };
  const document = {
    currentScript: { dataset: {} }, readyState,
    documentElement: { dir: 'ltr' }, body: {},
    querySelectorAll: () => selects,
    addEventListener: (event, callback) => { listeners[event] = callback; },
  };
  vm.runInNewContext(source, {
    document, window: { django: { jQuery: $ } }, console, Event,
    setTimeout: callback => callback(),
    MutationObserver: class {
      constructor(callback) { observe = callback; }
      observe() {}
    },
  });
  return { plain, ajax, select, listeners, mutation: records => observe(records) };
}

test('enhances before window load and respects the local RTL direction', () => {
  const { plain, ajax } = setup();
  assert.equal(plain.options.dir, 'rtl');
  assert.equal(plain.options.width, '100%');
  assert.equal(ajax.options, undefined);
});

test('waits only for DOM readiness when the document is loading', () => {
  const { plain, listeners } = setup('loading');
  assert.equal(plain.options, undefined);
  listeners.DOMContentLoaded();
  assert.ok(plain.options);
});

test('enhances dynamically inserted selects without rebuilding existing widgets', () => {
  const context = setup();
  const previous = context.plain.options;
  const added = context.select();
  context.mutation([{ addedNodes: [added] }]);
  assert.ok(added.options);
  assert.equal(context.plain.options, previous);
});

test('Select2 changes notify native filters and Alpine action controls once', () => {
  const { plain } = setup();
  plain.change({});
  assert.deepEqual(plain.events, ['input', 'change']);
  plain.change({ originalEvent: {} });
  assert.deepEqual(plain.events, ['input', 'change']);
});

test('a dropdown inside a label does not activate its hidden native select', () => {
  const { listeners } = setup();
  let prevented = false;
  listeners.click({
    target: { closest: () => ({ closest: () => ({ tagName: 'LABEL' }) }) },
    preventDefault: () => { prevented = true; },
  });
  assert.equal(prevented, true);
  prevented = false;
  listeners.click({ target: { closest: () => null }, preventDefault: () => { prevented = true; } });
  assert.equal(prevented, false);
});
