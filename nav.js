// Site JS (progressive enhancement): mobile nav toggle + tabs (multiple & nested).
document.addEventListener('DOMContentLoaded', function () {
  // --- Mobile navigation toggle ---
  var toggle = document.querySelector('.nav-toggle');
  var links = document.querySelector('.nav-links');
  if (toggle && links) {
    toggle.addEventListener('click', function () {
      var open = links.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // --- Tabs: supports several independent tablists, including nested ones ---
  var tablists = Array.prototype.slice.call(document.querySelectorAll('.tablist'));
  if (!tablists.length) return;

  function panelOf(tab) { return document.getElementById(tab.getAttribute('aria-controls')); }

  // Select a tab within its own tablist (siblings = tabs sharing the same parent).
  function selectTab(tab, opts) {
    opts = opts || {};
    var siblings = Array.prototype.slice.call(tab.parentNode.querySelectorAll('[role="tab"]'));
    siblings.forEach(function (t) {
      var selected = t === tab;
      t.setAttribute('aria-selected', selected ? 'true' : 'false');
      t.tabIndex = selected ? 0 : -1;
      var panel = panelOf(t);
      if (panel) panel.hidden = !selected;
    });
    if (opts.focus) tab.focus();
    if (opts.updateHash && window.history && history.replaceState) {
      history.replaceState(null, '', '#' + tab.id.replace(/^tab-/, ''));
    }
  }

  tablists.forEach(function (tablist) {
    var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
    tabs.forEach(function (tab) {
      tab.addEventListener('click', function () { selectTab(tab, { updateHash: true }); });
      tab.addEventListener('keydown', function (e) {
        var i = tabs.indexOf(tab), next;
        if (e.key === 'ArrowRight' || e.key === 'ArrowDown') next = tabs[(i + 1) % tabs.length];
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') next = tabs[(i - 1 + tabs.length) % tabs.length];
        else if (e.key === 'Home') next = tabs[0];
        else if (e.key === 'End') next = tabs[tabs.length - 1];
        if (next) { e.preventDefault(); selectTab(next, { focus: true, updateHash: true }); }
      });
    });
  });

  // Deep-link: open the tab named in the URL hash, plus any tabs that contain it.
  function openFromHash() {
    var cur = location.hash && document.getElementById('tab-' + location.hash.slice(1));
    while (cur) {
      selectTab(cur, {});
      var panel = cur.closest('.tabpanel');           // the panel this tab lives in (if nested)
      cur = panel ? document.querySelector('[aria-controls="' + panel.id + '"]') : null;
    }
  }
  openFromHash();
  window.addEventListener('hashchange', openFromHash);
});
