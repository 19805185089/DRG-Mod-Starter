import assert from "node:assert/strict";
import test from "node:test";
import { createMenu } from "../runtime/menu.js";

const fields = {
  visible: { type: "toggle", label: "显示", default: true },
  position: { type: "select", label: "位置", default: "top", options: { top: "上", bottom: "下" } },
};

function harness() {
  let sequence = 0;
  function object(name, data = {}) {
    const address = ++sequence;
    return {
      ...data, IsValid: () => true, GetAddress: () => address, GetName: () => name,
      GetClass: () => object(name),
    };
  }

  const actors = {};
  const bindings = new Map();
  const values = { visible: true, position: "top" };
  const saves = [];
  const errors = [];
  const context = { pc: object("Player"), world: object("World") };
  const hub = object("Mod_ModHub_C", {
    RegisteredMods: [], Widget_ModHub: object("Widget", { MenuItemList: object("List", { MenuItems: [] }) }),
  });
  const unified = object("MOD_UnifiedUI_C", { RegisteredMods: [], Menu: object("Unified") });
  const mod = object("InitSpacerig_C");
  const settings = {
    get: key => values[key],
    set(key, value) { saves.push([key, value]); values[key] = value; },
  };

  Object.assign(globalThis, {
    FindAllOf: name => actors[name] ? [object(name)] : [],
    StaticFindObject(path) {
      if (path === "/Game/_ModHub/IHubMod.IHubMod_C") return actors.api;
      if (path.startsWith("/Game/") && !path.startsWith("/Game/Example/")) return null;
      return object(path.split(".").pop());
    },
    GetProperty: (obj, key) => obj[key],
    SetProperty: (obj, key, value) => { obj[key] = value; return true; },
    __umgCreateUserWidget: (type, owner) => object(type.GetName(), { owner }),
    __umgConstructWidget: (_page, type) => object(type),
    __umgSetUserWidgetRoot: (page, root) => { page.root = root; },
    __umgDispatchSync(obj, method, value, type) {
      switch (method) {
        case "GetActorOfClass":
          assert.equal(value, context.world);
          return actors[type.GetName()];
        case "RegisterMod":
          assert.ok(value.SettingsPages[0], "register only after page assignment");
          return obj.RegisteredMods.push(value);
        case "AddModToUI":
          return obj.MenuItemList.MenuItems.push(object("Row", { UserMod: value }));
        case "RefreshPages":
          obj.refreshes = (obj.refreshes || 0) + 1;
          return;
        case "AddChild": return object("Slot");
        case "SetIsChecked":
        case "SetSelectedOption": obj.value = value; return;
        case "AddOption":
        case "SetText":
        case "SetPadding": return;
        default: throw new Error(`Unexpected call: ${method}`);
      }
    },
    BindDelegateCallback(control, event, callback) {
      const handle = ++sequence;
      bindings.set(handle, { control, event, callback });
      return handle;
    },
    UnbindDelegateCallback: handle => bindings.delete(handle),
  });

  const menu = createMenu({ id: "Example", fields, settings, log: message => errors.push(message) });
  const ensure = () => menu.ensure(context);
  return { actors, bindings, context, ensure, errors, hub, menu, mod, object, saves, settings, unified, values };
}

test("optional menus, late actors and rebuilt menus do not duplicate a page or row", () => {
  const { actors, bindings, ensure, errors, hub, mod, object, unified } = harness();
  actors.InitSpacerig_C = mod;
  ensure();
  assert.equal(mod.SettingsPages, undefined);

  actors.Mod_ModHub_C = hub;
  actors.MOD_UnifiedUI_C = unified;
  delete actors.InitSpacerig_C;
  ensure();
  assert.equal(bindings.size, 0);
  actors.InitSpacerig_C = mod;
  ensure();
  ensure();
  const page = mod.SettingsPages[0];
  assert.equal(page.GetName(), "SettingsPage_C");
  assert.equal(page.owner, hub);
  assert.equal(bindings.size, 2);
  assert.deepEqual(hub.RegisteredMods, [mod]);
  assert.deepEqual(unified.RegisteredMods, [mod]);
  assert.equal(hub.refreshes, 1);
  assert.equal(unified.refreshes, 1);
  assert.equal(hub.Widget_ModHub.MenuItemList.MenuItems.length, 1);

  hub.Widget_ModHub = object("NewWidget");
  ensure();
  hub.Widget_ModHub.MenuItemList = object("NewList", { MenuItems: [] });
  mod.SettingsPages = [];
  ensure();
  ensure();
  assert.equal(hub.Widget_ModHub.MenuItemList.MenuItems.length, 1);
  assert.equal(mod.SettingsPages[0], page);
  assert.deepEqual(hub.RegisteredMods, [mod]);
  assert.equal(hub.refreshes, 2);
  assert.equal(unified.refreshes, 2);
  unified.Menu = object("Replacement");
  ensure();
  assert.equal(unified.refreshes, 3);
  assert.deepEqual(unified.RegisteredMods, [mod]);
  assert.deepEqual(errors, []);
});

test("selection saves the option key synchronously and ignores stale or malformed callbacks", () => {
  const { actors, bindings, ensure, mod, object, saves, values, menu } = harness();
  actors.api = object("IHubMod");
  actors.InitSpacerig_C = mod;
  ensure();
  const [toggle, select] = bindings.values();
  assert.equal(toggle.event, "OnCheckStateChanged");
  assert.equal(select.event, "OnSelectionChanged");
  assert.equal(toggle.control.value, true);
  assert.equal(select.control.value, "上");
  toggle.callback(null, ["false"]);
  select.callback(null, ["未知"]);
  select.callback(null, ["上"]);
  assert.deepEqual(saves, []);
  toggle.callback(null, [false]);
  select.callback(null, ["下", 1]);
  select.callback(null, ["下", 1]);
  assert.deepEqual(saves, [["visible", false], ["position", "bottom"]]);
  values.position = "top";
  ensure();
  assert.equal(select.control.value, "上");
  menu.reset();
  menu.reset();
  assert.equal(bindings.size, 0);
  select.callback(null, ["下"]);
  assert.equal(values.position, "top");
});

test("travel retires the old host even while its Unreal objects remain valid", () => {
  const { actors, bindings, context, ensure, hub, mod, object, saves, unified } = harness();
  actors.Mod_ModHub_C = hub;
  actors.InitSpacerig_C = mod;
  ensure();
  const old = bindings.values().next().value;
  context.world = object("Cave");
  delete actors.InitSpacerig_C;
  delete actors.Mod_ModHub_C;
  actors.MOD_UnifiedUI_C = unified;
  actors.InitCave_C = object("InitCave_C");
  ensure();
  old.callback(null, [false]);
  assert.equal(bindings.size, 2);
  assert.equal(saves.length, 0);
  assert.notEqual(mod.SettingsPages[0], actors.InitCave_C.SettingsPages[0]);
  assert.deepEqual(unified.RegisteredMods, [actors.InitCave_C]);
});

test("binding failure releases partial controls and the next poll retries", () => {
  const { actors, bindings, ensure, hub, mod } = harness();
  actors.Mod_ModHub_C = hub;
  actors.InitSpacerig_C = mod;
  const bind = globalThis.BindDelegateCallback;
  globalThis.BindDelegateCallback = (...args) => bindings.size ? -1 : bind(...args);
  assert.throws(ensure, /position/);
  assert.equal(bindings.size, 0);
  globalThis.BindDelegateCallback = bind;
  ensure();
  assert.equal(bindings.size, 2);
});
