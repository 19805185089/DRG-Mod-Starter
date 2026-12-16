# PAK 与蓝图工具

工具通过子进程执行，工程不需要把它们打进游戏包。已有可执行文件时，在项目根目录运行 `python3 tools/ue.py doctor`，确认工具的版本和实际路径。

## 识别工具

查找顺序为环境变量 `DRG_TOOLS` 指定的目录、项目根目录下的 `.bin/`、系统 `PATH`。两种工具可以分别配置。

| 平台 | 工具文件名 | 已有工具时的配置示例 |
| --- | --- | --- |
| macOS / Linux | `repak`、`UAssetStudio.Cli` | `export DRG_TOOLS="$HOME/ue-tools/bin"` |
| Windows PowerShell | `repak.exe`、`UAssetStudio.Cli.exe` | `$env:DRG_TOOLS = "C:\ue-tools\bin"` |

Windows 下可用 `py -3` 替换命令中的 `python3`。不同平台请使用对应架构的程序。[repak 发布页](https://github.com/trumank/repak/releases) 提供部分平台的成品。UAssetStudio 可以从下方指定源码构建。

## 命令示例

输入、输出均可用绝对路径。每次选一个尚不存在的输出位置，避免混入上一次的文件。打包目标请放在源目录外。

```sh
python3 tools/ue.py unpack Example.pak dist/extracted
python3 tools/ue.py pack dist/extracted dist/Rebuilt.pak
python3 tools/ue.py analyze dist/extracted/FSD/Content/Example/InitCave.uasset dist/analysis
python3 tools/ue.py verify dist/extracted/FSD/Content/Example/InitCave.uasset dist/roundtrip
```

- `analyze` 导出 JSON、KMS 脚本、元数据和控制流文件。保留资产旁边原有的同名 `.uexp`、`.ubulk`。
- `verify` 执行上游反编译和回编译校验。如需确认二进制完全一致，另比对 `.new.uasset` 和 `.new.uexp` 与对应原件的 SHA-256。
- 蓝图默认按 DRG 使用的 UE 4.27 解析。UE5 可显式传入 `--ue-version VER_UE5_6 --mappings /path/to/game.usmap`。映射需与具体游戏构建匹配，模板的 Mod Hub 桥接仍面向 DRG。
- `repak pack` 使用所安装版本的默认参数。0.2.3 默认 V8B、挂载点 `../../../`。需要不同 PAK 版本或压缩方式时直接调用 `repak pack --help`。首次使用 Oodle 时上游可能联网下载动态库。

## 在 Apple Silicon 从源码构建

需要 Git、Xcode 命令行工具、Rust stable 与 .NET 9 SDK。在项目根目录的同一终端执行下方命令。外部源码放入新的临时目录，产物放在该目录的 `bin/`，可整体移动到自己的工具目录。

```sh
template="$PWD"
workspace="$(mktemp -d)"
export DRG_TOOLS="$workspace/bin"
mkdir -p "$DRG_TOOLS"
cd "$workspace"
git clone https://github.com/trumank/repak.git
git -C repak checkout --detach 355b5f62f51959c7cc6dd5a51708646ef483065d
cargo build --manifest-path repak/Cargo.toml --release --locked -p repak_cli
cp repak/target/release/repak "$DRG_TOOLS/"
```

[UAssetStudio](https://github.com/iris-cat-dev/UAssetStudio) 的子模块使用相对 URL。下方从 [UAssetAPI](https://github.com/atenfyr/UAssetAPI) 取出该提交指定的版本。可选的 [mac.patch](../tools/mac.patch) 保留仅含 ASCII 字符的 Unicode 常量类型，并自动创建反编译输出目录。

```sh
git clone https://github.com/iris-cat-dev/UAssetStudio.git studio
git -C studio checkout --detach 9efb8655f6848816e238df81b075a6f41436c46f
mkdir -p studio/UAssetAPI
git -C studio/UAssetAPI init
git -C studio/UAssetAPI remote add origin https://github.com/atenfyr/UAssetAPI.git
git -C studio/UAssetAPI fetch --depth 1 --filter=blob:none origin 8aa90add4da7bc17be87229044d02b3b94247ecf
git -C studio/UAssetAPI sparse-checkout set UAssetAPI
git -C studio/UAssetAPI checkout --detach FETCH_HEAD
git -C studio apply "$template/tools/mac.patch"
dotnet publish studio/UAssetStudio.Cli/UAssetStudio.Cli.csproj \
  -c Release -r osx-arm64 --self-contained true \
  -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true \
  -p:EnableCompressionInSingleFile=true -p:DebugType=None -o "$workspace/published"
cp published/UAssetStudio.Cli "$DRG_TOOLS/"
cd "$template"
python3 tools/ue.py doctor
```

如果在其他平台构建，选择相符的 .NET 运行时标识，如 `win-x64` 或 `linux-x64`。安装时保留上游所需的许可证与声明。私有账号配置、授权令牌、外部可执行文件与游戏映射留在本机。
