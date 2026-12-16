import { identity, localPlayer, usable } from "./unreal.js";
import { createSettings } from "./settings.js";

function logger(id) {
  const last = new Map();
  return message => {
    const now = Date.now();
    if (now - last.get(message) < 5000) return;
    if (last.size >= 32) last.clear();
    last.set(message, now);
    print(`[${id}] ${message}`);
  };
}

// Only the current player owns delegates. Ignore callbacks queued before unbinding.
function session(player, shared, createHud) {
  const { id, log } = shared;
  const hud = createHud?.(id, player.pc);
  const handles = [];
  let alive = true;

  function listen(owner, event, callback) {
    if (!alive) throw new Error("Session has ended");
    const handle = BindDelegateCallback(owner, event, (source, params) => {
      if (!alive) return;
      try { callback(params, source); } catch (error) { log(`${event}: ${error}`); }
    });
    if (!Number.isInteger(handle) || handle < 0) throw new Error(`Cannot bind ${event}`);
    handles.push(handle);
  }

  function close(travel) {
    alive = false;
    for (const handle of handles) {
      try { UnbindDelegateCallback(handle); } catch (error) { log(String(error)); }
    }
    hud?.reset(travel);
  }

  return { context: { ...player, ...shared, hud, listen }, close };
}

export function start({ id, version }, mod, ui = {}) {
  const { fields = {}, intervalMs = 250 } = mod;
  if (!Number.isInteger(intervalMs) || intervalMs < 1 || intervalMs > 2147483647) {
    throw new RangeError("Invalid intervalMs");
  }
  const log = logger(id);
  const dir = getGameDirectory() + "/Saved/SaveGames/Mods/" + id;
  const settings = createSettings(dir + "/settings.json", fields, log);
  const menu = ui.createMenu?.({ id, fields, settings, log });
  const shared = { id, dir, settings, log };
  let current = null;
  let loading = false;
  let nextLookup = 0;
  let nextMenu = 0;
  let nextFlush = 0;

  function attempt(label, fn) {
    try { fn(); } catch (error) { log(`${label}: ${error}`); }
  }

  function leave(travel) {
    const old = current;
    current = null;
    nextMenu = 0;
    attempt("menu reset", () => menu?.reset());
    if (!old) return;
    attempt("cleanup", () => old.close(travel));
    attempt("onLeave", () => mod.onLeave?.());
  }

  function locate(now) {
    const previous = current?.context;
    if (previous && (!usable(previous.pc) || !usable(previous.world))) {
      leave(false);
      nextLookup = 0;
    }
    if (now < nextLookup) return;
    nextLookup = now + 1000;
    const player = localPlayer();
    if (current && player && identity(player.pc) === identity(previous.pc)
        && identity(player.world) === identity(previous.world)) return;

    if (current) leave(false);
    if (!player) return;
    current = session(player, shared, ui.createHud);
    try {
      mod.onEnter?.(current.context);
    } catch (error) {
      leave(false);
      throw error;
    }
  }

  function tick() {
    if (loading) return;
    const now = Date.now();
    if (now >= nextFlush) {
      settings.flush();
      nextFlush = now + 2500;
    }
    locate(now);
    if (!current) return;
    if (menu && now >= nextMenu) {
      nextMenu = now + 2500;
      attempt("menu", () => menu.ensure(current.context));
    }
    mod.onTick?.(current.context, now);
  }

  RegisterLoadMapPreHook(() => {
    loading = true;
    leave(true);
    settings.flush();
  });
  RegisterLoadMapPostHook(() => {
    if (!loading) leave(true);
    nextLookup = 0;
    loading = false;
  });
  // UE4SSL shares its timer dispatcher across mods. Never schedule timers in delegates.
  setInterval(() => attempt("tick", () => {
    if (typeof __withExecBudget === "function") __withExecBudget(2200, tick);
    else tick();
  }), intervalMs);
  log(`Loaded ${version}`);
}
