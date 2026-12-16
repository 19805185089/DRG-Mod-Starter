function accepts(spec, value) {
  if (spec.type === "toggle") return typeof value === "boolean";
  return typeof value === "string" && Object.hasOwn(spec.options, value);
}

function validate(key, spec) {
  const invalid = () => { throw new Error(`Invalid setting definition: ${key}`); };
  if (!spec || typeof spec.label !== "string" || !spec.label.trim()) invalid();
  if (spec.type === "select") {
    if (!spec.options || typeof spec.options !== "object" || Array.isArray(spec.options)) invalid();
    const labels = Object.values(spec.options);
    if (labels.some(label => typeof label !== "string" || !label.trim())) invalid();
    if (new Set(labels).size !== labels.length) invalid();
  } else if (spec.type !== "toggle") invalid();
  if (!accepts(spec, spec.default)) invalid();
}

export function createSettings(path, fields, log) {
  const values = Object.create(null);
  const entries = Object.entries(fields);
  let dirty = false;
  let saved;
  for (const [key, spec] of entries) validate(key, spec);

  if (entries.length) {
    try {
      const raw = readFile(path);
      if (raw) saved = JSON.parse(raw);
    } catch (error) {
      log(`Cannot read settings: ${error}`);
    }
  }
  for (const [key, spec] of entries) {
    const value = saved?.[key];
    values[key] = accepts(spec, value) ? value : spec.default;
  }

  function get(key) {
    if (!Object.hasOwn(values, key)) throw new Error(`Unknown setting: ${key}`);
    return values[key];
  }

  function flush() {
    if (!dirty) return;
    try {
      if (writeFile(path, JSON.stringify(values)) === false) throw new Error("writeFile failed");
      dirty = false;
    } catch (error) {
      log(`Settings pending: ${error}`);
    }
  }

  function set(key, value) {
    if (get(key) === value) return;
    if (!accepts(fields[key], value)) throw new TypeError(`Invalid value for ${key}`);
    values[key] = value;
    dirty = true;
    flush();
  }

  return { get, set, flush };
}
