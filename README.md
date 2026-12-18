# DRG Mod Starter

给《深岩银河》创建 MintCat Mod。默认生成 **UE 4.27 蓝图项目**，安装包只有一个 PAK，无需 UE4SS。

## 第一次构建

准备 Python 3.9+、[repak 和 UAssetStudio.Cli](docs/toolchain.md)。在仓库根目录执行。工具放在 `.bin/` 时，第二行加 `--link-tools`。用 `DRG_TOOLS` 或 `PATH` 时直接运行即可。

```sh
python3 tools/ue.py doctor
python3 new.py ../RigNotes
python3 ../RigNotes/build.py
```

把 `../RigNotes/dist/RigNotes-1.0.0.zip` 导入 MintCat。示例只在进矿和离开时切换内部状态，**屏幕上没有提示**。在新项目的 `src/InitCave.kms` 写逻辑，改 `mod.json` 更新版本。

## 选哪种方式

| 需求 | 入口 |
| --- | --- |
| 进矿、上钻台时运行逻辑 | 默认[蓝图模板](docs/blueprint.md)，支持两个场景入口 |
| 只替换已有资产 | 用 [tools/ue.py](docs/toolchain.md) 按原路径打包，无需入口 Actor |
| 使用 UE4SS 的 JS 接口 | `new.py` 加 `--js` 生成[时钟和设置页](examples/clock.js)，或加 `--script-only` 只生成脚本。见 [JS 运行时](docs/runtime.md) |

## 模块划分

```mermaid
flowchart TB
  init["new.py"] --> bp["蓝图 · src/*.kms"]
  init --> js["可选 JS · src/mod.js"]
  bp --> compiler["tools/blueprint.py"]
  base["UE 4.27 包头 + Actor 模板"] --> compiler
  compiler --> pak["UAssetStudio + repak"]
  pak --> build["build.py"]
  js --> runtime["runtime/"]
  runtime --> build
  js -.->|"仅 JS 设置页和 HUD"| bridge["tools/bridge.py"]
  bridge --> build
  build --> zip["MintCat ZIP"]
  zip -.->|"蓝图模式"| check["解包核对入口和事件"]
```

## 开发参考

[常见问题](docs/troubleshooting.md) · [Codex Skill](skills/drg-mod-dev/SKILL.md) · [来源与授权](SOURCES.md)

仓库里的 `$drg-mod-dev` 会按需求选择模板。示例指令「创建 RigNotes，只在矿洞运行，打包后检查入口蓝图」。

```sh
python3 -m unittest discover -s tests -v
node --test tests/*.test.mjs
```

缺少本机工具会跳过部分 Python 测试。Node.js 20+ 只用于 JS 测试。挂载、切图和显示效果要在 Windows 游戏内验证。
