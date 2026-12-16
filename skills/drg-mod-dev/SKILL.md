---
name: drg-mod-dev
description: 为《深岩银河》DRG 创建、修改或排查 MintCat / UE4SSL JavaScript Mod，接入 Mod Hub、Unified UI、HUD、配置和地图生命周期，使用 repak 与 UAssetStudio 分析蓝图并构建安装包。仅制作 Custom Kill Feed 风格素材时使用 drg-kill-assets。
---

# DRG Mod 开发

## 定位项目

先分清用户要分析现有资产、修改已有 Mod，还是新建独立项目。优先检查用户给定目录中的 mod.json、src/mod.js、runtime/ 和 build.py。保留已有 ID、素材及部署约定。只做评估时给出证据和限制。

本 Skill 随 DRG-Mod-Template 分发。解析当前 SKILL.md 的真实路径，其上三级目录是模板根目录。使用模板根下的 new.py 创建新工程，切勿把示例 Mod 直接改成用户项目。若只有 Skill 副本，找包含 new.py、build.py 和 bridge/ 的模板仓库。只分析蓝图时无需新建项目。

## 创建和修改

1. 选择唯一且稳定的 PascalCase 英文 ID，在新目录运行生成器。示例命令在模板根执行，替换路径和作者。需要设置或 HUD 时保留 UI 模式。仅使用脚本时加 `--script-only`。本机已有模板 .bin 且支持软链接时可加 `--link-tools`，也可使用 DRG_TOOLS。
   ```sh
   python3 new.py ../RigNotes --author "Example" --name "Rig Notes"
   ```
2. 阅读目标工程 [运行时契约](../../docs/runtime.md)，编辑 mod.json 和 src/mod.js。宿主是共享上下文的 QuickJS。接口名、属性类型和参数顺序以目标版本的游戏类、蓝图及 UE4SSL 绑定为准。优先使用已有的 field、game、usable 和 ctx.listen。
3. 在 onEnter 初始化本地玩家状态，在 onTick 处理显示更新。地图切换后重新取得当前对象。委托由会话管理，勿在每一帧重复绑定。菜单可缺席，HUD 和业务逻辑不能依靠菜单打开才能启动。
4. 新增配置用 fields 和 settings。下拉选项内部键与显示名分离。只在确有需要时扩展 runtime/ 或桥接模板，保证纯脚本包无需外部工具即可构建。

## 分析 PAK 或蓝图

按 [工具链](../../docs/toolchain.md) 找本机程序，运行 `python3 tools/ue.py doctor`。用 unpack 提取至新目录，analyze 导出同一资产的 JSON、KMS 和控制流。UE4.27 默认无需映射，UE5 应指定匹配该游戏构建的 usmap。保留同名 uexp。修改后用 verify 和文件对比复核，避免写回唯一原件。区分公开源码、反编译推断和游戏实测。

## 交付

在目标工程运行 `python3 build.py`，核对 ZIP 根下的 js/main.js、业务模块和可选的 <id>_P.pak。运行 `python3 -m unittest discover -s tests -v` 和 `node --test tests/*.test.mjs`，补测用户要求的新行为。报告安装包路径、验证范围和仍需实机验证的场景。公开发布前核对 [来源与授权](../../SOURCES.md)，只在用户请求时发布。
