---
name: drg-mod-dev
description: 创建、修改和排查《深岩银河》DRG 的 MintCat 蓝图 Mod、资产替换包或 UE4SS JavaScript Mod。用 repak 和 UAssetStudio 检查 UE 4.27 资产、KMS、地图入口和安装包。
---

# DRG Mod 开发

## 先选路径

先看目标目录、已有构建脚本和最后可用的包。修改现有项目时保留 ID、存档和部署方式，按用户指定基线改动。只做分析时无需生成工程。

- 静态替换只按原路径打 PAK。先核对共享引用，避免影响其他对象。
- 改握持、检视或换弹先看[武器动作](../../docs/blueprint.md#武器动作)。优先复用原版动作。新增动画须核对骨架、压缩数据和加载依赖，单独验证冷启动。
- 新增游戏逻辑优先用[蓝图入口](../../docs/blueprint.md)。默认只进矿，按需加钻台。菜单可选时，业务入口独立于菜单。
- 需要 UE4SS 绑定或维护现有 JS 项目时才选 [JS](../../docs/runtime.md)。用 `--js` 带 HUD 和菜单，`--script-only` 只打脚本。

## 创建项目

解析本文件的真实路径，上三级是 Starter 根目录。在该目录执行以下命令，按需替换项目名。只在模板 `.bin/` 安装工具时给生成命令加 `--link-tools`。

```sh
python3 tools/ue.py doctor
python3 new.py ../RigNotes
python3 ../RigNotes/build.py
```

纯脚本不用检查外部工具。将新功能写进新工程，保留模板示例。

## 修改与验收

1. 按[工具链](../../docs/toolchain.md)解包并分析同版本资产。查反射表确认字段所有者、类型、函数签名和参数顺序。保留同名 uexp 和 ubulk。
2. 入口逻辑改 KMS。新增导入、字段或函数时同步 Actor 结构。只操作本地玩家和自己创建的对象。切图、换装、关页和加载失败见[排坑表](../../docs/troubleshooting.md)。
3. 从成品 ZIP 解包检查 PAK 路径、事件和依赖。改已有包时比对无关资产哈希。纯蓝图包不应混入脚本或 UE4SS 依赖。
4. 交付安装包路径、已验证项和实机待测项。离线往返不能证明游戏运行正常。发布前核对[授权](../../SOURCES.md)，只在用户要求时发布。
