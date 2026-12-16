import assert from "node:assert/strict";
import test from "node:test";
import { createHud } from "../runtime/hud.js";

function harness() {
  const views = [], imports = [];
  const pc = { IsValid: () => true, GetAddress: () => 1 };
  Object.assign(globalThis, {
    StaticFindObject: path => ({ path, IsValid: () => true }),
    __umgCreateUserWidget(type, world, owner) {
      assert.equal(type.path, "/Game/Example/Overlay.Overlay_C");
      const view = { owner, IsValid: () => true };
      views.push(view);
      return view;
    },
    __umgConstructWidget: (view, type) => (view[type] = {}),
    __umgSetUserWidgetRoot() {},
    __umgDispatchSync(obj, method, arg, path) {
      switch (method) {
        case "AddChild": return {};
        case "AddChildToCanvas": return (obj.slot = {});
        case "AddToViewport": obj.attached = true; return;
        case "IsInViewport": return obj.attached;
        case "GetOwningPlayer": return obj.owner;
        case "RemoveFromParent": obj.attached = false; return;
        case "ImportFileAsTexture2D":
          assert.equal(arg, pc);
          if (path === "missing.png") return null;
          imports.push(path);
          return { path, IsValid: () => true };
        default:
          assert.match(method, /^Set/);
          obj[method.slice(3)] = arg;
      }
    },
  });
  return { hud: createHud("Example", pc), views, imports };
}

test("HUD updates in place, reuses a texture and restores visibility after hide", () => {
  const { hud, views, imports } = harness();
  hud.show("A", { icon: "a.png" });
  const [view] = views;
  assert.equal(view.TextBlock.Text, "A");
  hud.hide();
  assert.equal(view.Visibility, 1);
  hud.show("B", { icon: "a.png", size: 48, x: 0.2 });
  assert.equal(view.Visibility, 3);
  assert.equal(view.TextBlock.Text, "B");
  assert.equal(view.SizeBox.WidthOverride, 48);
  assert.equal(view.CanvasPanel.slot.Anchors.Minimum.X, 0.2);
  assert.throws(() => hud.show("Missing", { icon: "missing.png" }), /Cannot import/);
  assert.equal(view.TextBlock.Text, "B");
  assert.equal(view.Image.BrushFromTexture.path, "a.png");
  hud.show("B", { icon: "b.png" });
  assert.equal(view.Image.BrushFromTexture.path, "b.png");
  assert.deepEqual(imports, ["a.png", "b.png"]);
  hud.show("C");
  assert.equal(view.SizeBox.Visibility, 1);
  assert.equal(views.length, 1);
});

test("detachment and changed ownership remount, map travel leaves teardown to Unreal", () => {
  const { hud, views } = harness();
  hud.show("A");
  views[0].attached = false;
  hud.show("A");
  views[1].owner = { IsValid: () => true, GetAddress: () => 2 };
  hud.show("A");
  assert.equal(views[1].attached, false);
  hud.reset(true);
  assert.equal(views[2].attached, true);
  hud.show("A");
  assert.equal(views[3].TextBlock.Text, "A");
  hud.reset();
  assert.equal(views[3].attached, false);
});
