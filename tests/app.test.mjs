import test from "node:test";
import assert from "node:assert/strict";
import { start } from "../runtime/app.js";
import { instance, localPlayer } from "../runtime/unreal.js";

const object = (id, props = {}) => ({
  IsValid: () => true, GetAddress: () => id, GetName: () => id, ...props,
});

function host() {
  const world = object("viewport");
  const engine = object("engine", { GameViewport: world });
  const api = { pc: object("pc"), world, logs: [], active: new Map() };
  let handle = 0;
  Object.assign(globalThis, {
    FindAllOf: name => name === "GameEngine" ? [object("Default__GameEngine"), engine] : [],
    StaticFindObject: path => object(path),
    GetProperty: (obj, key) => obj[key],
    __umgDispatchSync(obj, method) {
      if (method === "IsLocalPlayerController") return obj !== api.remote;
      if (method === "GetPlayerController") return api.pc;
      return null;
    },
    BindDelegateCallback(_owner, _event, callback) {
      api.active.set(++handle, callback);
      return handle;
    },
    UnbindDelegateCallback: id => api.active.delete(id),
    getGameDirectory: () => "FSD",
    RegisterLoadMapPreHook: fn => { api.pre = fn; },
    RegisterLoadMapPostHook: fn => { api.post = fn; },
    setInterval: fn => { api.tick = fn; },
    print: text => api.logs.push(text),
  });
  delete globalThis.FindAllInstancesOfClass;
  return api;
}

test("only current local controllers are considered even when the old viewport survives", () => {
  const api = host();
  api.remote = api.pc;
  const other = object("oldPlayer", { ViewportClient: object("oldViewport"), PlayerController: object("oldPC") });
  api.world.GameInstance = object("game", { LocalPlayers: [other] });
  assert.equal(localPlayer(), null);
  const pc = object("localPC");
  api.world.GameInstance.LocalPlayers.push(object("newPlayer", { ViewportClient: api.world, PlayerController: pc }));
  assert.equal(localPlayer().pc, pc);
  globalThis.FindAllInstancesOfClass = () => [pc];
  assert.equal(instance("test"), pc);
  delete globalThis.FindAllInstancesOfClass;
  delete globalThis.FindAllOf;
  globalThis.FindFirstOf = () => pc;
  assert.equal(instance("test"), pc);
});

test("travel cancels stale callbacks, prevents ticks and starts a fresh session without UI", () => {
  const api = host();
  const events = [];
  start({ id: "Test", version: "1.0.0" }, {
    onEnter({ pc, dir, listen }) {
      events.push(dir);
      listen(pc, "Changed", ([value]) => events.push(value));
    },
    onTick({ pc, hud }) { events.push([pc.GetName(), hud]); },
    onLeave() { events.push("leave"); },
  });
  api.tick();
  const callback = api.active.get(1);
  callback(null, ["current"]);
  api.pre();
  api.tick();
  callback(null, ["stale"]);
  assert.equal(api.active.size, 0);
  api.pc = object("new");
  api.post();
  api.tick();
  const dir = "FSD/Saved/SaveGames/Mods/Test";
  assert.deepEqual(events, [dir, ["pc", undefined], "current", "leave", dir, ["new", undefined]]);
  assert.equal(api.active.size, 1);
});

test("menu failure cannot block ticks, invalid owners release their HUD", () => {
  const api = host();
  const events = [];
  start({ id: "Demo", version: "1.0.0" }, {
    onTick: ({ pc }) => events.push(pc.GetName()),
  }, {
    createMenu: () => ({ ensure() { throw new Error("no menu"); }, reset() {} }),
    createHud: () => ({ reset: travel => events.push(travel) }),
  });
  api.tick();
  api.pc.IsValid = () => false;
  api.pc = object("replacement");
  api.tick();
  api.pre();
  assert.deepEqual(events, ["pc", false, "replacement", true]);
  assert.ok(api.logs.some(line => line.includes("no menu")));
});
