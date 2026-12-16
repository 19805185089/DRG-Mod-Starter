import { adapter, add, game, identity, usable, userWidget, widget } from "./unreal.js";

function mount(id, pc) {
  const view = userWidget(adapter(id, "Overlay"), pc, pc);
  const canvas = widget(view, "CanvasPanel");
  __umgSetUserWidgetRoot(view, canvas);
  const row = widget(view, "HorizontalBox");
  const slot = game(canvas, "AddChildToCanvas", row);
  game(slot, "SetAutoSize", true);
  game(slot, "SetPosition", { X: 0, Y: 0 });

  const label = widget(view, "TextBlock");
  const image = widget(view, "Image");
  const box = widget(view, "SizeBox");
  add(box, image);
  add(row, box);
  add(row, label);
  game(box, "SetVisibility", 1); // Collapsed
  game(view, "SetVisibility", 3); // HitTestInvisible
  game(view, "AddToViewport", 200);
  return { view, slot, label, image, box, visible: true };
}

function attached(view, pc) {
  if (!usable(view) || game(view, "IsInViewport") !== true) return false;
  const owner = game(view, "GetOwningPlayer");
  return usable(owner) && identity(owner) === identity(pc);
}

// One widget per local player. The brush holds the current texture, no global roots.
export function createHud(id, pc) {
  let panel;

  function reset(travel = false) {
    const old = panel;
    panel = null;
    if (!travel && usable(old?.view)) game(old.view, "RemoveFromParent");
  }

  function hide() {
    if (panel?.visible && usable(panel.view)) {
      game(panel.view, "SetVisibility", 1);
      panel.visible = false;
    }
  }

  function show(text, { x = 0.5, y = 0.15, icon = null, size = 40 } = {}) {
    if (![x, y].every(v => Number.isFinite(v) && v >= 0 && v <= 1)) {
      throw new RangeError("HUD anchors must be in [0, 1]");
    }
    if (icon && !(Number.isFinite(size) && size > 0)) throw new RangeError("Invalid icon size");
    if (panel && !attached(panel.view, pc)) reset();
    if (!panel) {
      panel = mount(id, pc);
      if (!attached(panel.view, pc)) {
        reset();
        throw new Error("HUD did not attach to the local viewport");
      }
    }
    if (x !== panel.x || y !== panel.y) {
      const anchor = { X: x, Y: y };
      game(panel.slot, "SetAnchors", { Minimum: anchor, Maximum: anchor });
      game(panel.slot, "SetAlignment", anchor);
      panel.x = x;
      panel.y = y;
    }
    if (icon && panel.icon !== icon) {
      const lib = StaticFindObject("/Script/Engine.Default__KismetRenderingLibrary");
      const texture = game(lib, "ImportFileAsTexture2D", pc, icon);
      if (!usable(texture)) throw new Error(`Cannot import image: ${icon}`);
      if (game(panel.image, "SetBrushFromTexture", texture, false) === false) {
        throw new Error(`Cannot set HUD image: ${icon}`);
      }
    }
    if (panel.text !== String(text)) {
      game(panel.label, "SetText", String(text));
      panel.text = String(text);
    }
    if (icon && panel.size !== size) {
      game(panel.box, "SetWidthOverride", size);
      game(panel.box, "SetHeightOverride", size);
      panel.size = size;
    }
    if (!!icon !== !!panel.icon) game(panel.box, "SetVisibility", icon ? 3 : 1);
    panel.icon = icon;
    if (!panel.visible) game(panel.view, "SetVisibility", 3);
    panel.visible = true;
  }

  return { show, hide, reset };
}
