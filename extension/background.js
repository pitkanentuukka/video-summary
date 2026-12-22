"use strict";

let lastRequest = 0;

async function summarise(tab, url) {
  const request = ++lastRequest;
  await browser.tabs.executeScript(tab.id, { file: "panel.js" });
  // The panel may be closed or navigated away before the answer arrives.
  const tell = (msg) =>
    browser.tabs.sendMessage(tab.id, { ...msg, request }, { frameId: 0 }).catch(() => {});
  await tell({ status: "Starting…", start: true });

  let finished = false;
  const port = browser.runtime.connectNative("video_summary");
  port.onMessage.addListener((msg) => {
    tell(msg);
    if (msg.result || msg.error) {
      finished = true;
      port.disconnect();
    }
  });
  port.onDisconnect.addListener((p) => {
    if (!finished) tell({ error: `Helper script stopped: ${p.error ? p.error.message : "no answer"}` });
  });
  port.postMessage({ url });
}

browser.browserAction.onClicked.addListener((tab) => summarise(tab, tab.url));

// Don't add targetUrlPatterns: YouTube plays a preview with an empty srcUrl on
// top of a hovered thumbnail, and Firefox (153 ESR) then throws while matching
// and drops all of the extension's items. The helper checks the URL instead.
browser.contextMenus.create({
  id: "summarise",
  title: "Summarise this video",
  contexts: ["link", "video"],
  documentUrlPatterns: ["*://*.youtube.com/*"],
});
// The player on a watch page is a video without a link.
browser.contextMenus.onClicked.addListener((info, tab) =>
  summarise(tab, info.linkUrl || tab.url));
