# 参与开发

本仓库是应用的界面与 Go 运行时。环境、构建、测试与站源模块接口见 [DEVELOPMENT.md](DEVELOPMENT.md)。

## 快速验证

按 DEVELOPMENT.md 编好 Go 核心，再把示例模块 `native/module_example/jsexample` 放进数据目录的 `modules` 下：目录、分类、搜索、详情都能走通，点播放会提示不可用（示例模块只返回假数据，不访问网络）。

## 提交 PR

- 用户能感知的改动，在 `CHANGELOG.md` 当前版本一节补一条。
- 界面改动不写单元测试，在 PR 里写清楚在哪个平台、哪个页面验证过。
- 逻辑层改动请补 `test/` 下的用例，并把 `dart analyze` 与 `go test ./...` 跑到干净。
- 不新增解释性代码注释，靠命名和模块边界表达意图。
- 不要提交 `android/app/src/main/jniLibs`、`windows/runner/*.dll` 等构建产物，也不要提交 `android/key.properties`、`*.jks` 等签名材料。
- 自行出包时设置环境变量 `PACKAGE_NAME` 为自己的包名，避免覆盖安装官方版本。

## 站源

站源是运行时加载的 JS 模块，本仓库不含站源实现，只提供宿主与模块接口：

- 官方包内置红果模块，其代码在独立仓库，编译时由 `scripts/build_native.py --bundle` 放进 `native/core/bundled/` 并 `go:embed` 进二进制；该目录除 `.gitkeep` 外不入库。
- 内置模块支持从 GitHub 检查热更新（Ed25519 签名 + SHA-256 校验，版本只升不降，失败回落内置），细节见 DEVELOPMENT.md 的[站源模块](DEVELOPMENT.md#站源模块)。
- 模块接口改动（新增 `host` 能力、调整清单字段）欢迎直接提 PR 到本仓库，并在 `CHANGELOG.md` 写明；不兼容的改动会升级 `api` 版本号。
- 模块的使用与分发责任由其作者和使用者承担。
