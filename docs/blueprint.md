# 蓝图入口

在项目根目录运行 `python3 build.py`。需要 Python 3.9+、[repak 和 UAssetStudio.Cli](toolchain.md)。Python 只负责构建。

| 场景 | 源文件 | Actor 类 |
| --- | --- | --- |
| 矿洞 | `src/InitCave.kms` | `InitCave_C` |
| 钻台 | `src/InitSpacerig.kms` | `InitSpacerig_C` |

默认只生成矿洞入口。需要钻台时复制源文件并同步改类名。只在钻台运行就只留钻台文件。每个入口都在自己的世界中创建，切图后重新取对象。

## 改哪里

- `mod.json` 的 `id` 用大写英文字母开头，只含字母和数字。发布后保持不变，升级改 `version`。例如 `RigNotes` 的矿洞入口打包到 `FSD/Content/RigNotes/InitCave.uasset`，对应 `/Game/RigNotes/InitCave.InitCave_C`。
- 在 `ReceiveBeginPlay` 初始化。示例跳过专用服务器，只将临时字段 `Active` 设为真。需要 UI 时另查本地控制器与角色，等它们就绪再创建控件。
- 在 `ReceiveEndPlay` 停止自己的计时器、解绑委托、移除自己的控件。示例只清除 `Active`。

## 武器模型替换

**替换蓝图只处理目标武器。** 即使只改涂装，也不要定时遍历所有职业的手持装备。

1. 先确认本地角色和职业，再取装备。角色信息未就绪就等待。矿洞中确认职业不匹配后，停止本蓝图的武器轮询。钻台切职业后重新判断。
2. 从装备事件或当前装备确认武器类型和归属。非目标武器立即返回，不读写其材质、不绑定其事件。切走时只清理原目标上的回调和改动。
3. 进矿验证目标武器的外观，再切同职业副武器、换其他职业，确认各自的特殊效果仍能触发。见[实机案例](troubleshooting.md#游戏内)。

## 武器动作

1. 优先复用原版动作。按目标版本核对字段归属和可写性。用 `OnItemEquipped` 筛选本地玩家的目标武器，确认动画集是否共享。只改当前实例，切枪或离图时解绑并恢复自己改过的值。
2. 握持先查 `GetCharacterAnimationSet` 返回的 `FP_Idle`、`FP_Walk`、`FP_Sprint`。满弹检视先查 `GunslingAnimations`，保留缺弹时的正常换弹。分支换弹可监听 `OnTryReloadEvent`，按剩余弹量配对手臂和枪械动作（如 `FP_ReloadAnimation` 与 `WPN_Reload`）。
3. 新动作放在 Mod 自己的目录。原路径覆盖和蓝图硬引用都可能在装备前加载动画。核对目标骨架，必须用匹配的 UE 4.27 工程按游戏目标平台 Cook，优先用引擎默认骨骼和曲线压缩设置。更换设置要从源动画重新压缩并 Cook，不能只改引用、写死编解码器编号或沿用旧压缩数据。
4. 从成品回读骨架、Montage 引用、压缩设置和实际编码标识。先单独启用新包，冷启动进钻台看配装，再进矿测持枪、开火、满弹检视、缺弹换弹、切枪、敬礼和返程。记录游戏版本与实测范围。加载失败见[排坑表](troubleshooting.md#构建与加载)。

## 构建范围

`bridge/ue427.json` 是公共包头。`tools/actor.json` 定义 Actor、默认对象、字段、导入表和两个空事件。`tools/blueprint.py` 先生成基础资产，再用 `compile --asset` 写入 KMS 逻辑。KMS 是 UAssetStudio 的文本格式。

模板只打包上述入口。改已有事件从 KMS 开始。增加字段、外部函数或控件前，先查目标构建的反射表及同版本资产，再同步基础资产的声明、引用和依赖。添加其他资产还要扩展构建清单和回读测试。把文件放进 src 不会自动收录。

构建会从 ZIP 重新解包，核对文件、类和事件，再运行 `verify`。在 Windows 上单独启用新包，检查进矿、返程、再次进矿。涉及联机时分别测主机和客户端。遇到异常查[排坑表](troubleshooting.md)。
