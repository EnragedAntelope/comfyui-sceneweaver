/**
 * Minimal jsdom bootstrap shared by every frontend test.
 *
 * Honest limits: jsdom has no layout engine, so `clientWidth`/`clientHeight`
 * read 0 and anything depending on real layout (CSS, pixel positions, actual
 * canvas painting) cannot be exercised here. What this catches is wiring,
 * value and label logic, filtering and event handling -- the class of bug that
 * ships. It does not replace opening the page in a real browser before a
 * release, which is what Todo 25's live QA is for.
 */

import { JSDOM } from "jsdom";

let dom = null;

export function installDom() {
  dom = new JSDOM("<!doctype html><html><body></body></html>", {
    url: "http://localhost/",
  });
  const { window } = dom;
  globalThis.window = window;
  globalThis.document = window.document;
  globalThis.HTMLElement = window.HTMLElement;
  globalThis.Node = window.Node;
  globalThis.CustomEvent = window.CustomEvent;
  globalThis.KeyboardEvent = window.KeyboardEvent;
  // Node defines a read-only `navigator` getter (since Node 21), so a plain
  // assignment throws. Redefine the property instead.
  Object.defineProperty(globalThis, "navigator", {
    value: window.navigator,
    configurable: true,
    writable: true,
  });
  globalThis.requestAnimationFrame = (callback) => setTimeout(callback, 0);
  return dom;
}

export function resetDom() {
  if (document?.body) document.body.replaceChildren();
}
