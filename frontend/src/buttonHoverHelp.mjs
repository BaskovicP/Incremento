const CONTROL = 'button, [role="button"], [role="menuitem"], [role="tab"], input[type="button"], input[type="submit"]';

/** Use native browser tooltips in an Incremento-owned interface. */
export function installButtonHoverHelp(root, {enabled, formatShortcut = (description, shortcut) => `${description} (${shortcut})`}) {
  const titles = new WeakMap();
  const updateTitle = event => {
    const control = event.target.closest?.(CONTROL);
    if (!control || !root.contains(control)) return;

    const currentTitle = control.getAttribute('title');
    const previous = titles.get(control);
    const authoredTitle = previous?.generated === currentTitle ? previous.authored : currentTitle;
    const description = (control.getAttribute('data-hover-description') || authoredTitle
      || control.getAttribute('aria-description') || control.getAttribute('aria-label')
      || (control.tagName === 'INPUT' && control.value) || control.textContent || '').trim();
    const shortcut = control.getAttribute('data-hover-shortcut') || control.getAttribute('aria-keyshortcuts');
    const generated = !enabled() ? '' : shortcut && description
      ? formatShortcut(description, shortcut) : description;
    if (generated !== currentTitle) {
      control.setAttribute('title', generated);
      titles.set(control, {authored: authoredTitle, generated});
    }
  };
  root.addEventListener('pointerover', updateTitle, true);
  root.addEventListener('focusin', updateTitle, true);
  return () => {
    root.removeEventListener('pointerover', updateTitle, true);
    root.removeEventListener('focusin', updateTitle, true);
  };
}
