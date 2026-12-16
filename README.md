# DRG Mod Template

给《深岩银河》做 MintCat JavaScript Mod 的脚手架。改 [mod.json](mod.json) 定义模组身份，在 [src/mod.js](src/mod.js) 里写功能，运行 `python3 build.py` 生成 MintCat ZIP。

示例 **Local Clock** 在屏幕上方显示本机时间。打开 Mod Hub 或 Unified UI 可以关闭时钟、切换是否显示秒。没有安装设置菜单时，时钟沿用存档或默认配置。

## 新建一个 Mod

需要 Python 3.9 或更高版本，构建脚本只用标准库。下列命令在模板根目录执行。

**纯脚本**只需要 Python。生成的示例在本地玩家就绪时往 UE4SS 日志写一行消息。

```sh
python3 new.py ../RigNotes --author "Your name" --script-only
python3 ../RigNotes/build.py
```

**带设置页和 HUD** 需要 [repak 和 UAssetStudio.Cli](docs/toolchain.md)。把工具放入 PATH 或用环境变量 `DRG_TOOLS` 指定工具目录。若只在模板的 `.bin/` 下安装工具，新建时加 `--link-tools` 让新项目共享它们。

```sh
python3 tools/ue.py doctor
python3 new.py ../RigStatus --name "Rig Status" --author "Your name"  # 使用模板 .bin 时追加 --link-tools
python3 ../RigStatus/build.py
```

把生成的 `../RigStatus/dist/RigStatus-1.0.0.zip` 整包添加到 MintCat，启用 UE4SS 并应用。新建示例会显示自己的 ID。想先体验时钟，直接在模板根目录运行 `python3 build.py`。

## 模块划分图

实线表示构建或调用关系，虚线表示仅 UI 模式需要的部分。开发工具在电脑上执行，游戏包只包含 JS 和可选的 PAK。

```mermaid
flowchart TB
  subgraph dev["开发与构建"]
    init["new.py · 新建工程"] --> source["mod.json + src/mod.js"]
    skill["drg-mod-dev · 开发指引"] --> source
    source --> build["build.py · 打包"]
    bridge["bridge/ · 蓝图模板"] -.-> assets["tools/bridge.py"]
    tools["UAssetStudio + repak"] -.-> assets
    assets -.-> |"UI 蓝图 PAK"| build
  end

  build --> zip["MintCat ZIP"]
  zip --> entry

  subgraph game["游戏内 · UE4SSL"]
    entry["js/main.js · 加载入口"] --> life["app.js · 生命周期"]
    life --> player["unreal.js · 本地玩家"]
    life --> logic["src/mod.js · 业务回调"]
    life --> prefs["settings.js · 配置"]
    life -.-> menu["menu.js · 设置页"]
    menu --> prefs
    logic -.-> hud["hud.js · 文字和图片"]
    menu -.-> hub["Mod Hub / Unified UI"]
  end
  classDef core fill:#dbeafe,stroke:#2563eb,color:#172554
  classDef optional fill:#dcfce7,stroke:#16a34a,color:#14532d
  class build,zip,life,logic core
  class bridge,assets,tools,menu,hud,hub optional
```

| 日常任务 | 修改位置 | 运行时负责的部分 |
| --- | --- | --- |
| 改名称和版本 | [mod.json](mod.json) | 隔离资产路径、蓝图身份和存档目录 |
| 增加功能 | [src/mod.js](src/mod.js) | 找本地玩家、切图重建、解绑旧委托 |
| 增加设置或提示 | [fields 与 HUD 示例](docs/runtime.md) | 创建控件、校验配置、保存和失败重试 |
| 检查游戏资产 | [tools/ue.py](tools/ue.py) | 构建机上解包、导出 JSON、KMS、控制流和回编译校验 |

## 最小示例

下例用于 `ui: true` 的项目。切换设置时只更新配置，下一次轮询刷新画面。

```js
export default {
  fields: {
    enabled: { type: "toggle", label: "Show status", default: true },
  },

  onTick({ settings, hud }) {
    if (settings.get("enabled")) hud.show("Ready", { x: 0.5, y: 0.1 });
    else hud.hide();
  },
};
```

完整回调、图片路径和事件绑定见 [运行时说明](docs/runtime.md)。纯脚本模式不包含 HUD 和菜单模块。生成器不会覆盖已有目录，也不会复制本地工具、账号配置或历史构建产物。

## Codex Skill

[drg-mod-dev](skills/drg-mod-dev/SKILL.md) 和模板一起维护。仓库内的 `.agents/skills/drg-mod-dev` 指向这份源码。要在其他项目中调用，也可以在模板根目录建立用户级链接。已有同名 Skill 时先确认指向。

```sh
mkdir -p "$HOME/.codex/skills"
target="$HOME/.codex/skills/drg-mod-dev"
if [ ! -e "$target" ] && [ ! -L "$target" ]; then ln -s "$PWD/skills/drg-mod-dev" "$target"; fi
```

> 使用 $drg-mod-dev 创建一个名为 RigStatus 的深岩银河 Mod，在 HUD 上显示 Ready，能从 H 菜单关闭，打包为 MintCat ZIP。

## 验证与来源

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
```

JS 测试使用 Node.js 内置测试器，建议 Node.js 20+。Python 测试在缺少本机工具时跳过对应的真实资产测试。模拟宿主可以检查菜单、切图和存档行为，Windows 实机仍要验证挂载、场景切换和显示效果。

[工具安装与源码构建](docs/toolchain.md) · [蓝图结构与许可说明](bridge/README.md) · [上游来源](SOURCES.md)
