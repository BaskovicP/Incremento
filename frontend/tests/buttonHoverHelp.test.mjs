import assert from 'node:assert/strict';
import {test} from 'node:test';
import {installButtonHoverHelp} from '../src/buttonHoverHelp.mjs';

function control(initialAttributes, textContent) {
  const attributes = new Map(Object.entries(initialAttributes));
  return {
    textContent,
    getAttribute: name => attributes.get(name) ?? null,
    setAttribute: (name, value) => attributes.set(name, value),
  };
}

test('hover help uses translated action text and current keys for dynamically added controls', () => {
  const listeners = new Map();
  let enabled = true;
  const button = control({'aria-label': 'Pronađi tekst', 'data-hover-shortcut': 'Alt+N'}, '⌕');
  const root = {
    contains: node => node === button,
    addEventListener: (event, listener) => listeners.set(event, listener),
    removeEventListener: event => listeners.delete(event),
  };
  const cleanup = installButtonHoverHelp(root, {enabled: () => enabled});
  const hover = () => listeners.get('pointerover')({target: {closest: () => button}});

  hover();
  assert.equal(button.getAttribute('title'), 'Pronađi tekst (Alt+N)');
  button.setAttribute('data-hover-shortcut', 'Alt+F');
  button.setAttribute('aria-label', '查找文字');
  hover();
  assert.equal(button.getAttribute('title'), '查找文字 (Alt+F)');
  enabled = false;
  hover();
  assert.equal(button.getAttribute('title'), '');
  assert.equal(button.getAttribute('aria-label'), '查找文字');
  enabled = true;
  hover();
  assert.equal(button.getAttribute('title'), '查找文字 (Alt+F)');
  cleanup();
  assert.equal(listeners.size, 0);
});

test('native titles come back when hover help is restored', () => {
  const button = control({title: 'Open the saved bookmarks'}, 'Bookmarks');
  const root = {contains: () => true, addEventListener: (_event, run) => { root.update = run; }};
  let enabled = false;
  installButtonHoverHelp(root, {enabled: () => enabled});

  const event = {target: {closest: () => button}};
  root.update(event);
  assert.equal(button.getAttribute('title'), '');
  enabled = true;
  root.update(event);
  assert.equal(button.getAttribute('title'), 'Open the saved bookmarks');
});
