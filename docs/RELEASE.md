# 饺子乐事交付与发版

1. 在干净的工作树中复核两个 manifest 的 header、modules 和行为包对资源包的依赖。版本应与 `behavior_pack_BrVb1p1T/qichengjiaoziDumplingsScripts/modCommon/constants.py` 一致。沿用当前工程的两包结构，任何 UUID 变更都需核查旧存档升级。
2. 在配好前置源码的环境运行 `py -3 tools/run_tests.py`，按[复测清单](TESTING.md)进游戏验收并记录阻塞项。核对[第三方来源](../THIRD_PARTY_NOTICES.md)和发布权限。
3. 在仓库根目录运行 `py -3 tools/release.py --dry-run`，核对版本、文件数和资源关联。去掉 `--dry-run` 后得到 `dist/arrisDumplingsDelight_v版本.zip`。打包器只读取 `behavior_pack_BrVb1p1T/` 和 `resource_pack_mo95A1Z9/`，跳过 `functions/fdqa/`，保留现有版本与 UUID。
4. 在测试存档单独导入 ZIP 并加载农夫乐事前置，确认不包含测试命令。平台上将农夫乐事前置设为依赖。
5. 审核通过后由维护者推送与 manifest 一致的 `vX.Y.Z` 标签。GitHub Actions 会校验标签、打包并创建带附件的 Release 草稿，需维护者复核后发布。若失败，先查看 Actions 中的失败步骤和标签所指提交。

主分支推送及拉取请求只在 Linux 上检查包体和打包。需要 Python 2.7 及其他仓库的联装用例要在本地执行。

团队构建机由仓库变量 `ARRIS_RUNNER` 指定。外部 fork 的拉取请求只在 GitHub 托管环境执行。检查排队时，先核对运行器组是否允许此仓库、机器是否在线。
