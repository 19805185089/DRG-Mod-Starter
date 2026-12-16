import { adapter, add, field, game, identity, instance, usable, userWidget, widget } from "./unreal.js";

function same(a, b) {
  return usable(a) && usable(b) && identity(a) === identity(b);
}

// A globally discovered actor can still belong to the previous map. Only borrow its class.
function findHost(world, library, name) {
  try {
    const candidate = instance(name);
    if (usable(candidate)) return game(library, "GetActorOfClass", world, candidate.GetClass());
  } catch {
    // The corresponding menu mod is optional.
  }
  return null;
}

function findMod(world, library, id) {
  for (const name of ["InitSpacerig", "InitCave"]) {
    const type = StaticFindObject(`/Game/${id}/${name}.${name}_C`);
    if (!usable(type)) continue;
    const actor = game(library, "GetActorOfClass", world, type);
    if (usable(actor)) return actor;
  }
  return null;
}

function refreshHub(state, host, pageChanged) {
  const ui = field(host, "Widget_ModHub");
  if (!usable(ui)) return;
  const registered = () => (field(host, "RegisteredMods") || []).some(mod => same(mod, state.mod));
  if (!registered()) {
    game(host, "RegisterMod", state.mod);
    if (!registered()) return;
    pageChanged = true;
  }

  const list = field(ui, "MenuItemList");
  if (!usable(list)) return;
  const hasRow = (field(list, "MenuItems") || []).some(row =>
    usable(row) && same(field(row, "UserMod"), state.mod));
  if (!hasRow) game(ui, "AddModToUI", state.mod);
  if (!hasRow || pageChanged || !same(state.list, list)) {
    game(host, "RefreshPages");
    state.list = list;
  }
}

function refreshUnified(state, host, pageChanged) {
  const menu = field(host, "Menu");
  if (!usable(menu)) return;
  // Unified UI may discover the actor before the JS settings page exists.
  if (!same(state.unified, host)) {
    game(host, "RegisterMod", state.mod);
    state.unified = host;
    pageChanged = true;
  }
  if (pageChanged || !same(state.menu, menu)) {
    state.menu = null;
    game(host, "RefreshPages");
    state.menu = menu;
  }
}

function addControl(page, column, spec) {
  const label = widget(page, "TextBlock");
  game(label, "SetText", spec.label);
  const row = widget(page, "VerticalBox");
  game(add(column, row), "SetPadding", { Left: 16, Top: 8, Right: 16, Bottom: 8 });

  if (spec.type === "toggle") {
    const box = widget(page, "CheckBox");
    add(box, label);
    add(row, box);
    return {
      control: box,
      event: "OnCheckStateChanged",
      read: checked => typeof checked === "boolean" ? checked : undefined,
      show: value => game(box, "SetIsChecked", value),
    };
  }

  const combo = widget(page, "ComboBoxString");
  const values = new Map();
  for (const [value, text] of Object.entries(spec.options)) {
    values.set(text, value);
    game(combo, "AddOption", text);
  }
  game(add(row, label), "SetPadding", { Left: 0, Top: 0, Right: 0, Bottom: 8 });
  add(row, combo);
  return {
    control: combo,
    event: "OnSelectionChanged",
    read: text => values.get(text),
    show: value => game(combo, "SetSelectedOption", spec.options[value]),
  };
}

export function createMenu({ id, fields, settings, log }) {
  const entries = Object.entries(fields);
  let current = null;

  function reset() {
    const previous = current;
    current = null;
    if (!previous) return;
    // Unreal owns the outgoing widget. Only retire our JS callbacks during travel.
    for (const handle of previous.handles) {
      try { UnbindDelegateCallback(handle); } catch (error) { log(String(error)); }
    }
  }

  function bind(state, column, key, spec) {
    const { control, event, read, show } = addControl(state.page, column, spec);
    let displayed = settings.get(key);
    show(displayed);
    const handle = BindDelegateCallback(control, event, (_owner, params) => {
      if (state !== current) return;
      const value = read(params?.[0]);
      if (value === undefined) return;
      displayed = value;
      try {
        if (value !== settings.get(key)) settings.set(key, value);
      } catch (error) {
        log(`${key}: ${error}`);
      }
    });
    if (!Number.isInteger(handle) || handle < 0) throw new Error(`Cannot bind setting ${key}`);
    state.handles.push(handle);
    state.sync.push(() => {
      const value = settings.get(key);
      if (displayed !== value) show(value);
      displayed = value;
    });
  }

  function mount(key, owner, pc, mod) {
    const page = userWidget(adapter(id, "SettingsPage"), owner, pc);
    const scroll = widget(page, "ScrollBox");
    const column = widget(page, "VerticalBox");
    add(scroll, column);
    __umgSetUserWidgetRoot(page, scroll);
    current = { key, page, mod, handles: [], sync: [] };
    try {
      for (const [name, spec] of entries) bind(current, column, name, spec);
    } catch (error) {
      reset();
      throw error;
    }
  }

  function ensure({ world, pc }) {
    if (!entries.length || !usable(world) || !usable(pc)) return reset();
    const library = StaticFindObject("/Script/Engine.Default__GameplayStatics");
    if (!usable(library)) return reset();
    const host = findHost(world, library, "Mod_ModHub_C");
    const unified = findHost(world, library, "MOD_UnifiedUI_C");
    if (!usable(host) && !usable(unified) && !usable(StaticFindObject("/Game/_ModHub/IHubMod.IHubMod_C"))) {
      return reset();
    }

    const mod = findMod(world, library, id);
    if (!usable(mod)) return reset();
    const owner = usable(host) ? host : world;
    const key = [world, pc, owner, mod].map(identity).join("/");
    if (current?.key !== key || !usable(current.page)) {
      reset();
      mount(key, owner, pc, mod);
    }
    for (const sync of current.sync) sync();

    const pageChanged = !same(field(mod, "SettingsPages")?.[0], current.page);
    if (pageChanged && SetProperty(mod, "SettingsPages", [current.page]) === false) {
      throw new Error("Cannot assign SettingsPages");
    }
    if (usable(unified)) {
      try { refreshUnified(current, unified, pageChanged); }
      catch (error) { log(`Unified UI: ${error}`); }
    }
    if (usable(host)) refreshHub(current, host, pageChanged);
  }

  return { ensure, reset };
}
