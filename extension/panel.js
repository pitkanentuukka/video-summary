"use strict";

// Injected on demand; the guard keeps repeat injections from adding listeners.
if (!window.videoSummaryPanel) {
  window.videoSummaryPanel = true;

  const CSS = `
    :host { all: initial; }
    section { position: fixed; top: 68px; right: 16px; z-index: 2147483647;
      box-sizing: border-box; width: min(440px, calc(100vw - 32px));
      max-height: calc(100vh - 90px); overflow-y: auto; padding: 16px 20px 20px;
      font: 15px/1.5 system-ui, sans-serif; color: #1c1b1a; background: #fff;
      border: 1px solid #d5d2cd; border-radius: 10px; box-shadow: 0 8px 30px #0004; }
    header { display: flex; gap: 12px; align-items: flex-start; }
    h1 { flex: 1; margin: 0; font-size: 16px; line-height: 1.35; }
    h2 { margin: 16px 0 4px; font-size: 14px; }
    p { margin: 8px 0; } ul { margin: 4px 0; padding-left: 20px; } li { margin: 5px 0; }
    .meta { margin: 2px 0 10px; font-size: 13px; color: #6b6762; }
    .error { color: #b3261e; }
    a { color: #a8361f; font-variant-numeric: tabular-nums; }
    button { font: 20px/1 system-ui; padding: 2px 8px; border: 0; border-radius: 6px;
      background: none; color: inherit; cursor: pointer; }
    button:hover { background: #8883; }
    @media (prefers-color-scheme: dark) {
      section { color: #ecebe9; background: #21201f; border-color: #45423f; }
      .meta { color: #a8a39d; } a { color: #ff9b85; } .error { color: #ff9b91; } }`;

  let host = null;
  let current = 0;

  // YouTube forbids innerHTML (Trusted Types), and the text is untrusted anyway.
  const el = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };

  const close = () => { if (host) host.remove(); host = null; };

  function show(title, ...content) {
    if (!host) {
      host = el("div");
      host.attachShadow({ mode: "open" });
      document.documentElement.append(host);
    }
    host.shadowRoot.replaceChildren(
      el("style", { textContent: CSS }),
      el("section", {},
        el("header", {}, el("h1", { textContent: title }),
          el("button", { textContent: "×", title: "Close (Esc)", onclick: close })),
        ...content));
  }

  function timestamp(text, id) {
    const seconds = text.split(":").reduce((sum, n) => sum * 60 + Number(n), 0);
    const link = el("a", { textContent: text, href: `https://www.youtube.com/watch?v=${id}&t=${seconds}s` });
    link.onclick = (e) => {
      const video = document.querySelector("video.html5-main-video");
      const here = new URLSearchParams(location.search).get("v") === id;
      if (!here || !video || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      video.currentTime = seconds;
      video.play();
    };
    return link;
  }

  // Handles the only inline markup the prompt asks for: **bold** and [12:34].
  const inline = (text, id) =>
    text.split(/(\*\*.+?\*\*|\[\d+(?::\d\d){1,2}\])/).map((part) => {
      if (/^\*\*.+\*\*$/.test(part)) return el("strong", { textContent: part.slice(2, -2) });
      if (/^\[\d+(:\d\d)+\]$/.test(part)) return timestamp(part.slice(1, -1), id);
      return part;
    });

  function render(summary, id) {
    const out = [];
    for (const line of summary.split("\n").map((l) => l.trim()).filter(Boolean)) {
      const heading = line.match(/^#+\s+(.*)/);
      const bullet = line.match(/^[-*]\s+(.*)/);
      if (heading) out.push(el("h2", { textContent: heading[1] }));
      else if (bullet) {
        if (!out.length || out[out.length - 1].tagName !== "UL") out.push(el("ul"));
        out[out.length - 1].append(el("li", {}, ...inline(bullet[1], id)));
      } else out.push(el("p", {}, ...inline(line, id)));
    }
    return out;
  }

  browser.runtime.onMessage.addListener((msg) => {
    if (msg.start) current = msg.request;
    else if (msg.request !== current || !host) return;
    if (msg.result) {
      const r = msg.result;
      show(r.title, el("p", { className: "meta", textContent: `${r.channel} · ${r.duration}` }),
        ...render(r.summary, r.id));
    } else if (msg.error) {
      show("Video Summary", el("p", { className: "error", textContent: msg.error }));
    } else {
      show("Video Summary", el("p", { textContent: msg.status }));
    }
  });

  document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
}
