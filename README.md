# 棱花 Arris · 网易版饺子乐事（arrisDumplingsDelight）

网易版农夫乐事的附属。种白菜、茄子、茴香、韭菜、大蒜和大葱，用厨锅做 18 种水饺和 3 种馄饨。还可以酿醋、摆一盘能吃七次的饺子，或带上大蒜给饺子加餐。

先试白菜猪肉水饺。往厨锅里放面团、生猪排、卷心菜叶和大葱，每样一格，煮好直接取出一份。多放一格干海带，成品就换成要用碗盛的白菜猪肉馄饨。把第一份里的大葱换成洋葱，则会做出农夫乐事原有的两个饺子。

## 工程结构

本次接手版本为 **0.1.1**，保留原工程的包 UUID 和 `qichengjiaozi:` 命名空间。在 MC Studio / MCDK 中加载下列两个目录，另行启用农夫乐事前置。

| 包 | 文件夹 | 内容 |
| --- | --- | --- |
| 饺子乐事行为包 | [`behavior_pack_BrVb1p1T/`](behavior_pack_BrVb1p1T/) | 方块、物品、配方、掉落和 Python 脚本 |
| 饺子乐事资源包 | [`resource_pack_mo95A1Z9/`](resource_pack_mo95A1Z9/) | 客户端物品定义、模型、贴图和语言文件 |

## 和其他模组一起用

- 联调基准是[农夫乐事前置 1.0.7](https://github.com/ArrisTeam/arrisFarmersDelight/tree/3960724dbda2fd2d35193ddb446ac9ec4ec69c7e) 的 `bp/` 和 `rp/`。全部内容都在前置里。上架时在开发者平台设置前置依赖。
- 通过农夫乐事扩展接口登记 21 种厨锅配方、2 项砧板配方、12 项堆肥材料。用刀切白菜得 3 片白菜叶，切大蒜得 5 个蒜瓣。
- 六种作物接入农夫乐事作物接口，支持沃土耕地和调用该接口的种收模组。成熟茄子采收后能从第 5 阶继续生长。
- 拼盘、食用效果、探索掉落和玩家收集进度由本附属维护。联装时建议另测沉浸式厨锅、砧板与工作台的取物和容器返还。

## 开发与实测

- 仓库根目录运行 `py -3 tools/run_tests.py --static` 检查包体。完整离线测试运行 `py -3 tools/run_tests.py`，另需 Python 2.7，可用 `FD_PY2` 指定其可执行文件。
- 默认在同级目录查找 `arrisFarmersDelight`，也可以用 `DD_FD_DIR` 指向该仓库根目录。默认跑普通和扩展标签两套配方。用 `py -3 tools/run_tests.py tags` 可只跑扩展标签。
- [实机清单](docs/TESTING.md)包含七组领料命令、操作与预期。测试函数在 [tests/fdqa](tests/fdqa)，复制到行为包的 `functions/fdqa/` 后完整重启。建议从 `/function fdqa/pot` 开始。离线测试使用模拟引擎，实机效果需另行确认。
- [模块与联动说明](docs/ARCHITECTURE.md) · [开发约定](AGENTS.md)

## 发版

用 `py -3 tools/release.py --dry-run` 检查，去掉 `--dry-run` 生成 `arrisDumplingsDelight_v0.1.1.zip`。标签工作流生成 Release 草稿，详见[交付步骤](docs/RELEASE.md)。

## 许可与来源

原工程未附统一许可文件。公开分发前需核实[源码及资源授权](THIRD_PARTY_NOTICES.md)。
