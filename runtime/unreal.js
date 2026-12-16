// UE4SSL host boundary. Objects can be invalidated while a map is unloading.
export function usable(object) {
  try {
    return object?.IsValid?.() === true;
  } catch {
    return false;
  }
}

export const identity = object => String(object.GetAddress());
export const field = (object, key) => GetProperty(object, key);
export const game = (object, method, ...args) => __umgDispatchSync(object, method, ...args);
export const add = (parent, child) => game(parent, "AddChild", child);

export function instance(name) {
  let objects;
  if (typeof FindAllInstancesOfClass === "function") objects = FindAllInstancesOfClass(name);
  else if (typeof FindAllOf === "function") objects = FindAllOf(name);
  else if (typeof FindFirstOf === "function") objects = [FindFirstOf(name)];
  else throw new Error("Missing UE4SSL object lookup API");
  return (objects || []).find(object => usable(object) && !object.GetName().startsWith("Default__"));
}

export function adapter(id, name) {
  const folder = `/Game/${id}`;
  const pkg = `${folder}/${name}`;
  const path = `${pkg}.${name}_C`;
  const existing = StaticFindObject(path);
  if (usable(existing)) return existing;

  const registry = StaticFindObject("/Script/AssetRegistry.Default__AssetRegistryHelpers");
  const type = game(registry, "GetAsset", {
    PackageName: pkg, PackagePath: folder, ObjectPath: path,
    AssetName: name + "_C", AssetClass: "BlueprintGeneratedClass",
  });
  if (!usable(type) || type.GetName() !== name + "_C") throw new Error(`Missing ${path}`);
  return type;
}

export function userWidget(type, world, pc) {
  if (typeof __umgCreateUserWidget === "function") return __umgCreateUserWidget(type, world, pc);
  const library = StaticFindObject("/Script/UMG.Default__WidgetBlueprintLibrary");
  return game(library, "Create", world, type, pc);
}

export function widget(page, type) {
  if (typeof __umgConstructWidget === "function") return __umgConstructWidget(page, type);
  const tree = field(page, "WidgetTree");
  return NewUObject(StaticFindObject("/Script/UMG." + type), usable(tree) ? tree : page);
}

function probe(read) {
  try { return read(); } catch { return null; }
}

function isLocal(pc) {
  return usable(pc) && probe(() => game(pc, "IsLocalPlayerController")) === true;
}

function fromWorld(world) {
  if (!usable(world)) return null;
  const library = StaticFindObject("/Script/Engine.Default__GameplayStatics");
  const pc = usable(library) && probe(() => game(library, "GetPlayerController", world, 0));
  if (isLocal(pc)) return { pc, world };

  const fsd = StaticFindObject("/Script/FSD.Default__GameFunctionLibrary");
  const pawn = usable(fsd) && probe(() => game(fsd, "GetLocalPlayerCharacter", world));
  const other = usable(pawn) && probe(() => game(pawn, "GetPlayerController"));
  return isLocal(other) ? { pc: other, world } : null;
}

export function localPlayer() {
  const engine = instance("GameEngine");
  const viewport = usable(engine) && probe(() => field(engine, "GameViewport"));
  if (!usable(viewport)) return fromWorld(instance("GameInstance"));

  const active = fromWorld(viewport);
  if (active) return active;

  // An old controller can still be valid during travel. Stay within this viewport.
  const owner = probe(() => field(viewport, "GameInstance")) || probe(() => field(engine, "GameInstance"));
  if (!usable(owner)) return null;
  const locals = probe(() => field(owner, "LocalPlayers"));
  for (const player of Array.isArray(locals) ? locals : []) {
    if (!usable(player)) continue;
    const view = probe(() => field(player, "ViewportClient"));
    if (usable(view) && identity(view) !== identity(viewport)) continue;
    const pc = probe(() => field(player, "PlayerController"));
    if (isLocal(pc)) return { pc, world: viewport };
  }
  return fromWorld(owner);
}
