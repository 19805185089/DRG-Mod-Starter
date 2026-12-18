# UE4SS JavaScript 模式

从 Starter 运行 `python3 new.py ../RigClock --js --author "Your name"` 创建时钟示例。只需要脚本时换成 `--script-only`，示例会在本地玩家就绪时写一行日志。两种模式都在 `src/mod.js` 写逻辑。

在新项目根目录运行 `python3 build.py`，得到 `dist/<id>-<version>.zip`。把整个 ZIP 导入 MintCat 并启用 UE4SS。开发工具的配置见 [toolchain.md](toolchain.md)。

## 配置

| mod.json 字段 | 含义 |
| --- | --- |
| `id` | 以大写英文字母开头的字母数字串，最多 64 位。用于 UE 包路径、文件名和本地存档。给不同 Mod 取不同 ID，更新版本时保持不变。 |
| `name`、`author`、`version` | Mod Hub 显示的信息。版本形如 `1.0.0` 或 `1.0.0-rc.1`。 |
| `ui` | `true` 构建设置页和 HUD 所需的 PAK。设为 `false` 时只打包脚本，入口不加载菜单或 HUD，业务代码也应去掉对 `hud` 的调用。 |
| `pageTitle` | UI 模式下的设置页标题。 |

## 入口和生命周期

`src/mod.js` 默认导出一个对象。用相对路径导入其他模块。构建时保留 `src/` 和 `runtime/` 的目录结构，入口 `js/main.js` 由构建脚本生成。宿主是 UE4SSL 的 QuickJS，使用同步回调。Node.js 仅用于开发测试。

```js
export default {
  intervalMs: 500,
  fields: {
    enabled: { type: "toggle", label: "Show status", default: true },
    side: {
      type: "select", label: "Position", default: "left",
      options: { left: "Left", right: "Right" },
    },
  },
  onEnter({ log }) {
    log("Local player ready");
  },
  onTick({ settings, hud }) {
    if (!settings.get("enabled")) return hud.hide();
    const x = settings.get("side") === "left" ? 0.1 : 0.9;
    hud.show("Ready", { x, y: 0.12 });
  },
};
```

| 回调 | 调用时机 |
| --- | --- |
| `onEnter(ctx)` | 确认本地玩家和当前世界后调用。适合初始化本局状态和绑定事件。 |
| `onTick(ctx, now)` | 存在有效本地玩家时才会调用，默认间隔 250 毫秒。第二个参数是毫秒时间戳。菜单刷新独立限频。 |
| `onLeave()` | 切图、离开或更换本地控制器时，运行时先解除委托并丢弃旧 UI，再调用此函数。只清理自己的 JS 状态，避免在这里读取旧 UObject。 |

三个回调都可选。`ctx` 包含本次会话的 `pc`（本地控制器）、`world`（世界上下文对象）、`id`、`dir`、`log(message)`、`settings`、`listen` 和 UI 模式下的 `hud`。用 `import { field, game, usable } from "../runtime/unreal.js"` 读取属性、调用游戏方法和检查对象。对象名和参数要以目标游戏版本为准。

- `ctx.listen(owner, event, (params, source) => { ... })` 绑定多播委托，先传参数数组，再传来源对象。在 `onEnter` 中绑定一次即可。切图自动解绑，已排队的旧回调会失效。委托只收集状态，下一次 tick 再修改 UMG。
- `ctx.settings.get(key)` / `set(key, value)` 使用声明的类型。下拉框保存内部键，显示名称必须唯一。存档为 `FSD/Saved/SaveGames/Mods/<id>/settings.json`。读取到非法值时按字段回退默认值，写入失败时保留最新状态重试。
- `ctx.hud.show(text, { x, y, icon, size })` 显示文本和可选图片，`x`、`y` 是 0 到 1 的视口锚点，默认 0.5 和 0.15。可传 `icon: ctx.dir + "/badge.png"` 显示本机已有的图片，默认边长 40。安装包仅自动收录 JS 和生成的 PAK。用 `ctx.hud.hide()` 隐藏。
- 菜单检测失败不阻塞业务回调。Mod Hub、Unified UI 负责自己的菜单快捷键。没有安装设置菜单时沿用存档或默认值。错误带 `[id]` 前缀输出到 UE4SS 日志。

## 验收

运行 `node --test tests/*.test.mjs`、`python3 -m unittest discover -s tests -v`。Windows 上依次检查不打开设置页进入矿洞、打开设置页改配置、返回钻台、重启读档。对联机功能另测客户端与主机，确认客户端只跟踪自己的玩家。工具可独立验证资产与包结构，游戏内的载入、绘制和交互仍需实机验证。
