# 饺子乐事开发约定

- 用简体中文写说明和提交信息。提交署名沿用维护者的 Git 配置。
- 先看 [README](README.md)、[实现说明](docs/ARCHITECTURE.md) 和[实机复测](docs/TESTING.md)。保持旧存档的物品、方块 ID 和已保存的数据结构兼容。
- 游戏端脚本使用 Python 2.7，工具使用 Python 3。分别维护 `behavior_pack_BrVb1p1T/` 与 `resource_pack_mo95A1Z9/`。保持行为包和资源包引用一致。
- 联动改动在附属包内完成。前置源码从本地同级目录或环境变量读取，避免提交前置副本、MC Studio 配置、缓存和本机路径。
- 修改后运行 `py -3 tools/run_tests.py`，并列出还需要进游戏验证的项目。测试指令保存在 `tests/fdqa/`，交付流程见 [docs/RELEASE.md](docs/RELEASE.md)。
