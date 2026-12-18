const twoDigits = value => String(value).padStart(2, "0");

export default {
  intervalMs: 500,
  fields: {
    enabled: { type: "toggle", label: "Show clock", default: true },
    format: {
      type: "select",
      label: "Time format",
      default: "minutes",
      options: { minutes: "HH:MM", seconds: "HH:MM:SS" },
    },
  },

  onTick({ hud, settings }, now) {
    if (!settings.get("enabled")) return hud.hide();
    const time = new Date(now);
    const parts = [time.getHours(), time.getMinutes()];
    if (settings.get("format") === "seconds") parts.push(time.getSeconds());
    hud.show(parts.map(twoDigits).join(":"), { x: 0.5, y: 0.08 });
  },
};
