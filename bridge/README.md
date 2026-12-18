# JS 模式的菜单与 HUD 蓝图

默认蓝图项目只复用本目录的 `ue427.json` 包头。下面三个接口模板只供 `--js` 使用。

[构建器](../tools/bridge.py) 将公共 UE 4.27 序列化字段和三个接口模板合成四个资源。每个资源由一对 `.uasset`、`.uexp` 文件组成。包内路径为 `FSD/Content/<id>/`，引擎类路径为 `/Game/<id>/<资源名>.<资源名>_C`。

| 模板 | 资源 | 职责 |
| --- | --- | --- |
| actor.json | InitSpacerig、InitCave | 让 MintCat 在钻台、矿洞创建当前地图的 actor。向 IHubMod 提供名称、作者、版本与 SettingsPages。 |
| page.json | SettingsPage | 实现菜单页接口，返回 pageTitle。控件由 JS 创建。 |
| overlay.json | Overlay | 独立 UserWidget，无菜单接口依赖。 |

保持 `id` 稳定。包 GUID 与本地化键由路径和字段生成，改显示名、版本或译文不改变包身份。占位符按完整 JSON 字符串匹配，一次替换并转义。模板保留了 UAssetAPI 所需的导入、导出和依赖索引。调整结构后运行 `python3 -m unittest discover -s tests -p test_bridge.py -v`。安装[外部工具](../docs/toolchain.md)时，测试还会解包成品并重新读取资产。

## 来源

接口模板从 [Custom Kill Feed 1.1.1 菜单资产](https://github.com/19805185089/DRG-Custom-Kill-Feed/tree/ca3b7cb378c247d8ba5f9c5bf68db8231002b1fe/runtime/bridge) 的 UE 4.27 接口结构提取，合并了两个场景入口，去除原项目文案、名称、无用引用和序列化偏移量。上游骨架来自 [muzhouyi/drg-chat-translator 的两份接口 JSON](https://github.com/muzhouyi/drg-chat-translator/tree/1dfc7c954bf1dd8fe23990b12041ecd77363ea4a/bridge/generated)。未查到该提交明确的再分发许可，公开分发前请确认模板的授权范围。工具本身及游戏资源未随这些模板分发。
