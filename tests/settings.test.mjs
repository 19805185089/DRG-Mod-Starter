import assert from "node:assert/strict";
import test from "node:test";
import { createSettings } from "../runtime/settings.js";

const fields = {
  visible: { type: "toggle", label: "Enabled", default: true },
  mode: { type: "select", label: "Mode", default: "a", options: { a: "One", b: "Two" } },
};

test("saved settings are validated separately, defaults are never written on startup", () => {
  let raw = '{"mode":"missing","visible":false}';
  globalThis.readFile = () => raw;
  globalThis.writeFile = () => assert.fail("unexpected write");
  const logs = [];
  const load = () => createSettings("settings.json", fields, error => logs.push(error));
  const saved = load();
  assert.equal(saved.get("mode"), "a");
  assert.equal(saved.get("visible"), false);
  saved.set("visible", false);
  saved.flush();
  assert.throws(() => saved.set("mode", "toString"), /Invalid/);
  assert.throws(() => saved.set("visible", 1), /Invalid/);
  assert.throws(() => saved.get("typo"), /Unknown/);
  raw = "{";
  assert.equal(load().get("visible"), true);
  assert.equal(logs.length, 1);
});

test("a failed write retries only the latest snapshot", () => {
  const writes = [];
  globalThis.readFile = () => null;
  globalThis.writeFile = (path, raw) => writes.push([path, JSON.parse(raw)]) > 2;
  const settings = createSettings("prefs", fields, () => {});
  settings.set("mode", "b");
  settings.set("visible", false);
  settings.flush();
  settings.flush();
  assert.equal(writes.length, 3);
  assert.deepEqual(writes[2], ["prefs", { visible: false, mode: "b" }]);
});

test("invalid defaults and ambiguous select labels fail before the menu mounts", () => {
  for (const options of [{ a: "One", b: "One" }, { b: "Two" }, { a: " " }]) {
    const mode = { ...fields.mode, options };
    assert.throws(() => createSettings("", { mode }, () => {}), /Invalid setting/);
  }
});
