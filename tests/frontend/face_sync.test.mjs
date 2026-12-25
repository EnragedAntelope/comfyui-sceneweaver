/**
 * The face re-derivation that follows a load or a reconnect, and the hidden
 * widgets' sockets.
 *
 * "Fix node (recreate)" is ComfyUI-Manager's own again: the duplicate-node bug
 * (Comfy-Org/ComfyUI-Manager#3126) is fixed upstream, and its reconnect fires
 * onConnectionsChange, which re-derives the face (tested below).
 */
import test from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./dom.mjs";
import {
  SCENE_NODE,
  driveBeforeRegisterNodeDef,
  makeFakeNode,
  widget,
} from "./fake_node.mjs";

installDom();

await import("../../js/sceneweaver.js");
const { __getExtension } = await import("./stubs/app.js");
const sw = await import("../../js/sceneweaver.js");

const EXTENSION = __getExtension("sceneweaver.ui");

// -- a loaded node gets its face back ---------------------------------------------

test("onConfigure relabels and narrows a node whose values were restored without callbacks", async () => {
  const FakeType = await driveBeforeRegisterNodeDef(EXTENSION, SCENE_NODE);
  const node = makeFakeNode(SCENE_NODE);
  FakeType.prototype.onNodeCreated.call(node);
  assert.equal(widget(node, "entity1_emitter_count").label, "Emitter count 1", "generic until a kind is set");

  // What a workflow load does: assign values, fire no callback, then onConfigure.
  widget(node, "entity1_kind").value = "vessel";
  FakeType.prototype.onConfigure.call(node);
  assert.equal(widget(node, "entity1_emitter_count").label, "Engine count 1");
});

test("onConfigure resets a mid-action set_all_fields value back to Off", async () => {
  const FakeType = await driveBeforeRegisterNodeDef(EXTENSION, SCENE_NODE);
  const node = makeFakeNode(SCENE_NODE);
  FakeType.prototype.onNodeCreated.call(node);
  widget(node, "set_all_fields").value = "Clear all";
  FakeType.prototype.onConfigure.call(node);
  assert.equal(widget(node, "set_all_fields").value, "Off");
});

test("a connection change re-derives the face too", async () => {
  const FakeType = await driveBeforeRegisterNodeDef(EXTENSION, SCENE_NODE);
  const node = makeFakeNode(SCENE_NODE);
  FakeType.prototype.onNodeCreated.call(node);
  widget(node, "entity1_kind").value = "vessel";
  FakeType.prototype.onConnectionsChange.call(node, 1, 0, true, null);
  assert.equal(widget(node, "entity1_emitter_count").label, "Engine count 1");
});

test("the pack adds no recreate entry of its own", async () => {
  const FakeType = await driveBeforeRegisterNodeDef(EXTENSION, SCENE_NODE);
  const node = makeFakeNode(SCENE_NODE);
  const inherited = node.getExtraMenuOptions;
  FakeType.prototype.onNodeCreated.call(node);
  assert.equal(node.getExtraMenuOptions, inherited);
});

// -- a hidden widget's socket never takes a drag ----------------------------------

test("a hidden, unlinked widget socket is parked off the node", async () => {
  const FakeType = await driveBeforeRegisterNodeDef(EXTENSION, SCENE_NODE);
  const base = [600, 100];
  const node = makeFakeNode(SCENE_NODE);
  FakeType.prototype.onNodeCreated.call(node);
  node.pos = [600, 100];
  const hidden = node.widgets.find((w) => w.hidden);
  const shown = node.widgets.find((w) => !w.hidden);
  assert.ok(hidden && shown, "the fake scene node hides some widgets");
  node.inputs = [
    { name: hidden.name, widget: { name: hidden.name }, link: null },
    { name: hidden.name, widget: { name: hidden.name }, link: 7 },
    { name: shown.name, widget: { name: shown.name }, link: null },
    { name: "entity_1_in", link: 3 },
  ];
  assert.equal(sw.isParkedSocket(node, 0), true);
  assert.equal(sw.isParkedSocket(node, 1), false, "a linked one keeps its place");
  assert.equal(sw.isParkedSocket(node, 2), false, "a shown widget's socket is untouched");
  assert.equal(sw.isParkedSocket(node, 3), false, "a real socket is untouched");

  const parked = FakeType.prototype.getInputPos.call(node, 0);
  assert.ok(parked[0] < base[0] - 1000 && parked[1] < base[1] - 1000, String(parked));
});

test("every other socket keeps the frontend's own position", async () => {
  class FakeType {
    getInputPos(slot) {
      return [this.pos[0] + 10, this.pos[1] + 10 + slot];
    }
  }
  await EXTENSION.beforeRegisterNodeDef(FakeType, { name: SCENE_NODE });
  const node = makeFakeNode(SCENE_NODE);
  FakeType.prototype.onNodeCreated.call(node);
  node.pos = [0, 0];
  node.inputs = [{ name: "entity_1_in", link: 3 }];
  assert.deepEqual(FakeType.prototype.getInputPos.call(node, 0), [10, 10]);
});
