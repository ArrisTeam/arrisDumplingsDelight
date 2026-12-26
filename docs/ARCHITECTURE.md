# 饺子乐事实现场景

所有 Python 模块都在 [qichengjiaoziDumplingsScripts](../behavior_pack_BrVb1p1T/qichengjiaoziDumplingsScripts) 下。客户端入口位于 `modClient/clientSystem.py`，服务端入口位于 `modServer/serverSystem.py`。

## 配方、砧板和堆肥

服务端监听 `ServerExtensionApiReady`，交给 `modServer/arrisCompat.py`。注册前检查厨锅、切割和堆肥能力，用稳定的配方 ID 支持失败重试。相同接口实例注册成功后不会重复添加。作物处理和余留物按前置声明的能力启用。

- 在 `modCommon/contentConfig.py` 查原料别名、18 种水饺、3 种馄饨、2 项切割和 12 项堆肥。每份厨锅配方用时 200 刻，馄饨需要碗。复测时区分附属大葱、农夫乐事洋葱以及两种白菜。
- [旧配方样本](../tests/legacy_meals.json) 用于检查升级后是否还接受原配方。修改配方时检查与原农夫饺子的重叠，并核对兼容测试中的标签展开结果。

## 六种作物

`modServer/crop.py` 负责种植、生长、骨粉、采收和外部调用。各作物分 0 至 7 阶，检查普通耕地和干湿沃土耕地。茄子成熟采摘后保留第 5 阶，自动采收与玩家采收都需要覆盖。

## 食用与进度

- 拼盘操作看 `modServer/medley.py` 和 `modCommon/medleyConfig.py`。重点检查七份食物的扣减、空盘返碗、破坏掉落与多人最后一份。
- `modServer/foodEffects.py` 对应大蒜和特殊食物效果，`modServer/exploration.py` 对应探索掉落。
- `modServer/progression.py` 用玩家数据保存收集进度。保留现有键名与食物位序。获得与食用分开记录，测首获时请使用新测试存档。

## 测试边界

`tests/test_compat.py` 在模拟引擎中调用农夫乐事源码，分别检查默认材料和扩展标签。客户端交互、存档持久化、随机掉落与多人并发仍按[实测清单](TESTING.md)验收。
