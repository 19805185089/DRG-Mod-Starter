# 代码和工具来源

| 模块 | 来源与用途 |
| --- | --- |
| JS 运行时 | 从 [Custom Kill Feed 1.1.1](https://github.com/19805185089/DRG-Custom-Kill-Feed/tree/ca3b7cb378c247d8ba5f9c5bf68db8231002b1fe/runtime/js) 提取本地控制器解析、切图、设置、UMG 和菜单注册逻辑。示例不依赖原项目的资源、音频程序或原生入口。 |
| 菜单蓝图 | 来源及上游授权情况见 [bridge/README.md](bridge/README.md)。在公开分发模板及衍生包之前请确认这些文件的授权范围。 |
| 游戏与宿主接口 | [FSD-Template](https://github.com/DRG-Modding/FSD-Template)、[UE4SS.Lite](https://github.com/iris-cat-dev/UE4SS.Lite/tree/b098458bc3d9a48df2685bd9a22d1f8dfa51ba3e/docs/api/javascript)、[MintCat](https://github.com/iris-cat-dev/mintcat)、[Mod Hub](https://mod.io/g/drg/m/mod-hub)、[Unified UI](https://github.com/trumank/drg-unified-ui) 用于核对接口和安装结构。 |
| 资产工具 | [repak](https://github.com/trumank/repak)、[UAssetStudio](https://github.com/iris-cat-dev/UAssetStudio)、[UAssetAPI](https://github.com/atenfyr/UAssetAPI)。适配脚本和本地 Mac 构建补丁见 [工具说明](docs/toolchain.md)。 |

外部工具、游戏文件和账号凭据无需提交至源码仓库。这里的来源说明不授予第三方代码、资产或商标的使用许可。
