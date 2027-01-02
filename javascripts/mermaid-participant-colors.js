/* Colour Mermaid sequence diagrams by role (LLM = amber, tools = teal) under
 * mkdocs-material.
 *   participant boxes by id prefix:  participant LLM ...  /  participant ToolXxx ...
 *   notes (real LLM input/output): LLM colour
 *   highlight bands by colour:       rect rgba(249, 168, 37, 0.12)  -> LLM band
 *                                    rect rgba(38, 166, 154, 0.14)  -> tool band
 * The rgba values are real colours, so the diagram also looks right in renderers
 * without this script (Obsidian, GitHub, mermaid.live).
 * Material renders diagrams in a closed shadow DOM and passes its own CSS to
 * mermaid.initialize({themeCSS}); this script appends our rules to that CSS.
 * Colours can be tuned with the --mm-* variables in extra.css; every variable has
 * a built-in fallback, so the script works even without that file. */
(function () {
  var LLM = 'rect.rect[fill*="249, 168, 37"],rect.rect[fill*="249,168,37"]';
  var TOOL = 'rect.rect[fill*="38, 166, 154"],rect.rect[fill*="38,166,154"]';
  var extraCSS =
    'rect.actor[name^="LLM"]{fill:var(--mm-llm-bg,#fff8e1)!important;stroke:var(--mm-llm-border,#f9a825)!important}' +
    'rect.actor[name^="Tool"]{fill:var(--mm-tool-bg,#e0f2f1)!important;stroke:var(--mm-tool-border,#26a69a)!important}' +
    LLM + '{fill:var(--mm-llm-band,rgba(249,168,37,0.12))!important}' +
    TOOL + '{fill:var(--mm-tool-band,rgba(38,166,154,0.14))!important}' +
    'rect.note{fill:var(--mm-llm-bg,#fff8e1)!important;stroke:var(--mm-llm-border,#f9a825)!important}' +
    '.noteText>tspan,text.noteText{fill:var(--mm-note-fg,#8d4f00)!important}';

  function patch(m) {
    if (!m || m.__participantColors) return m;
    var init = m.initialize.bind(m);
    m.initialize = function (cfg) {
      cfg = Object.assign({}, cfg);
      cfg.themeCSS = (cfg.themeCSS || "") + extraCSS;
      return init(cfg);
    };
    m.__participantColors = true;
    return m;
  }

  if (window.mermaid) { patch(window.mermaid); return; }
  var current;
  Object.defineProperty(window, "mermaid", {
    configurable: true,
    get: function () { return current; },
    set: function (v) { current = patch(v); }
  });
})();