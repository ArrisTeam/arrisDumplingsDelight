# -*- coding: utf-8 -*-
"""Python 2.7 离线联装测试。加 --tags 时合并两包的物品标签并模拟第三方材料。"""
from __future__ import print_function

import glob
import itertools
import json
import os
import sys
import types
from collections import defaultdict

if not __debug__:
    sys.exit("请关闭 Python 优化模式，以启用断言。")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, 'behavior_pack_BrVb1p1T')
FD = os.path.join(os.environ.get('DD_FD_DIR') or os.path.join(
    os.path.dirname(ROOT), 'arrisFarmersDelight'), 'bp')
if not os.path.isdir(os.path.join(FD, 'arrisFarmersDelightScripts')):
    sys.exit('请设置 DD_FD_DIR，指向 arrisFarmersDelight 仓库根目录。')
sys.path[:0] = [PACK, FD]

from arrisFarmersDelightScripts.Api.ExtensionApi import getExtensionApi, Crops, Ready, CropBoost
from arrisFarmersDelightScripts.Shared.Data.Farming import ComposterItemDict
from arrisFarmersDelightScripts.Shared.Data.CookingPotRecipes import CookingPotRecipeList
from arrisFarmersDelightScripts.Shared.Rules import ItemTags


def documents(path):
    for filename in sorted(glob.glob(os.path.join(path, '*.json'))):
        with open(filename, 'rb') as stream:
            yield json.loads(stream.read().decode('utf-8-sig'))


class TagPort(object):
    def __init__(self):
        members = defaultdict(list)
        for pack in (FD, PACK):
            for row in documents(os.path.join(pack, 'netease_tags')):
                if row['type'] == 'item':
                    members[str(row['identifier'])].extend(map(str, row['items']))
        members['common:knife'].append('extra:test_knife')
        members['common:raw_pork'].append('extra:test_pork')

        def expand(tag, seen):
            assert tag not in seen, (tag, seen)
            for member in members.get(tag, []):
                if member.startswith('#'):
                    for item in expand(member[1:], seen + [tag]):
                        yield item
                else:
                    yield member

        self.table = {tag: sorted(set(expand(tag, []))) for tag in members}

    def ready(self):
        return True

    def itemsOf(self, tag):
        return self.table.get(tag, [])

    def tagsOf(self, name, aux=0):
        return [tag for tag, items in self.table.items() if name in items]


class Factory(object):
    failed = False
    faildrop = False

    def __init__(self):
        self.data = {}
        self.broken = []
        self.items = []

    def CreateBlockInfo(self, level):
        return self

    def CreateGame(self, level):
        return self

    def GetBlockNew(self, pos, dim):
        return {'name': self.nameAt(pos, dim)}

    def nameAt(self, pos, dim):
        return self.data.get((dim, pos), 'minecraft:air')

    def SetBlockNew(self, pos, block, handling, dim):
        assert type(block['name']) is str
        if self.failed:
            return False
        if handling:
            self.broken.append(self.nameAt(pos, dim))
        self.data[dim, pos] = block['name']
        return True

    def GetGameRulesInfoServer(self):
        return {'option_info': {'tile_drops': True}}

    def CreateEngineItemEntity(self, item, dim, pos):
        if self.faildrop:
            return '-1'
        self.items.append(item)
        return '1'


class System(object):
    def __init__(self, *args):
        self.listeners = {}

    def ListenForEvent(self, ns, system, evt, obj, cb):
        assert (ns, system, evt) not in self.listeners
        self.listeners[ns, system, evt] = cb

    def UnListenForEvent(self, ns, system, evt, obj, cb):
        assert self.listeners.pop((ns, system, evt)) == cb

    def BroadcastEvent(self, evt, args):
        self.listeners['arrisFarmersDelight', 'ExtensionApi', evt](args)


class HostCrops(object):
    def seedPlanting(self, seed):
        return None

    def matureState(self, name):
        return None


def install_engine(factory):
    for k in ('mod', 'mod.server', 'mod.server.extraServerApi'):
        sys.modules[k] = types.ModuleType(k)
    sys.modules['mod'].server = sys.modules['mod.server']
    api = sys.modules['mod.server'].extraServerApi = sys.modules['mod.server.extraServerApi']
    api.GetServerSystemCls = lambda: System
    api.GetLevelId = lambda: 1
    api.GetEngineNamespace = lambda: 'Minecraft'
    api.GetEngineSystemName = lambda: 'game'
    api.GetEngineCompFactory = lambda: factory
    api.GetSystem = lambda a, b: factory
    Crops.provide(own=HostCrops(), nameAt=factory.nameAt, statesAt=lambda *args: None)


def register(ext):
    from qichengjiaoziDumplingsScripts.modServer.serverSystem import QichengJiaoziDumplingsServerSystem
    from qichengjiaoziDumplingsScripts.modServer.arrisCompat import ArrisCompatibility

    def counts():
        return (len(ext.recipes.getRecipesOfType('cooking')),
                len(ext.recipes.getRecipesOfType('cutting')),
                len(ComposterItemDict), len(Crops._handlers))

    start = counts()
    expected = tuple(v + n for v, n in zip(start, (21, 2, 12, 1)))
    server = QichengJiaoziDumplingsServerSystem('q', 's')
    assert not server.arris.register(None)
    assert counts() == start
    assert Ready.publish('server', lambda: server) == 'sent'
    assert counts() == expected, (expected, counts())
    server.on_arris_ready(Ready.payloadOf('server'))
    assert server.arris.register(ext)
    assert ArrisCompatibility(server.crop).register(ext)
    assert counts() == expected
    return server


def check_host(recipes, baseline):
    count = 0
    for row in baseline:
        for variant in row['Recipe']:
            hit = recipes.matchCooking(list(reversed(variant)))
            assert hit and hit['result']['newItemName'] == row['CookResult'][0], (variant, hit)
            assert hit['result']['count'] == row.get('CookCount', 1), hit
            assert hit['container'] == row.get('Vessel'), hit
            count += 1
    assert count
    return count


def check_recipes(ext, tags):
    # 静态表保留旧版 45 种材料组合，和当前注册代码独立。
    recipes = ext.recipes
    tested = 0
    with open(os.path.join(ROOT, 'tests', 'legacy_meals.json'), 'rb') as stream:
        meals = json.load(stream)
    assert len(meals) == 21
    for meal in meals:
        out = str(meal['item'])
        rid = out.replace(':', ':cooking/')
        view = recipes.getRecipeById(rid)
        assert view['result']['item'] == out and view['experience'] == 1.0
        assert view['cookingtime'] == 200 and view['text'].decode('utf-8') == meal['title']
        vessel = ('minecraft:bowl', 0) if out.endswith('_wonton') else None
        assert ext.remainderOf(out) == (vessel[0] if vessel else None)
        for inputs in itertools.product(*meal['slots']):
            variant = [(str(name), 0) for name in reversed(inputs)]
            hit = recipes.matchCooking(variant)
            assert hit and hit['id'] == rid and hit['container'] == vessel, (variant, hit)
            assert hit['result']['count'] == 1 and not hit['pushItems'], hit
            tested += 1
    assert tested == 45
    expanded = 0
    for row in CookingPotRecipeList:
        if not row['Id'].startswith('qichengjiaozi:'):
            continue
        assert len(row['Recipe']) == len(set(tuple(sorted(x)) for x in row['Recipe']))
        for variant in row['Recipe']:
            hit = recipes.matchCooking(variant)
            assert hit and hit['id'] == row['Id'], (variant, hit)
            expanded += 1
    assert expanded >= tested
    for egg in ('blue_egg', 'brown_egg'):
        inputs = ['arris:wheat_dough', 'arris:tomato', 'qichengjiaozi:greenonion', 'minecraft:' + egg]
        assert recipes.matchCooking(inputs)['id'] == 'qichengjiaozi:cooking/tomato_egg_boiled_dumpling'
    cabbage = ['arris:cabbage']
    pork = ['arris:bacon']
    if tags:
        assert 'qichengjiaozi:greenonion' not in tags.itemsOf('common:onion')
        assert 'qichengjiaozi:chinese_cabbage' in tags.itemsOf('common:leafy_green')
        assert 'qichengjiaozi:chinese_cabbage_seeds' in tags.itemsOf('common:seed')
        cabbage = tags.itemsOf('common:cabbage')
        pork = tags.itemsOf('common:raw_pork')
        assert 'qichengjiaozi:chinese_cabbage' in cabbage and 'extra:test_pork' in pork
    for veg, meat in itertools.product(cabbage, pork):
        filling = ['arris:wheat_dough', veg, meat]
        host = recipes.matchCooking(filling + ['arris:onion'])
        addon = recipes.matchCooking(filling + ['qichengjiaozi:greenonion'])
        assert host['id'] == 'farmersdelight:cooking/dumplings' and host['result']['count'] == 2
        assert addon['id'] == 'qichengjiaozi:cooking/pork_cabbage_boiled_dumpling'
        assert addon['result']['count'] == 1
    print('PASS cooking: %d legacy variants, %d expanded variants' % (tested, expanded))


def check_cutting_and_compost(recipes, tags):
    knives = ['arris:' + material + '_knife' for material in
              ('flint', 'golden', 'iron', 'diamond', 'netherite')]
    if tags:
        knives.append('extra:test_knife')
    ns = 'qichengjiaozi:'
    for source, output, count in [('chinese_cabbage', 'chinese_cabbage_leaf', 3),
                                  ('garlic', 'garlic_clove', 5)]:
        for knife in knives:
            cut = recipes.findRecipe('cutting', ns + source, tool=knife)
            assert cut and cut['result'] == [{'item': ns + output, 'count': count}], (knife, cut)
        assert not recipes.findRecipe('cutting', ns + source, tool='minecraft:stick')
    for item in ('chinese_cabbage_seeds', 'eggplant_seeds', 'fennel_seeds',
                 'garlic_chive_seeds', 'chinese_cabbage_leaf', 'garlic_clove'):
        assert ComposterItemDict[ns + item, 0] == 30
    for item in ('chinese_cabbage', 'eggplant', 'fennel', 'garlic_chive', 'garlic', 'greenonion'):
        assert ComposterItemDict[ns + item, 0] == 65
    print('PASS cutting and compost')


def check_crops(crops, factory):
    seeds = 0
    pos, below, dim = (0, 1, 0), (0, 0, 0), 2
    for doc in documents(os.path.join(PACK, 'netease_items_beh')):
        item = doc['minecraft:item']
        seed = item['components'].get('minecraft:seed')
        if not seed:
            continue
        seeds += 1
        name = str(item['description']['identifier'])
        spec = crops.seedPlanting(name)
        assert spec and spec['crop'] == seed['crop_result'], (name, spec)
        assert set(spec['soils']) == set(seed['plant_at']) and spec['medium'] == 'air'
        prefix = spec['crop'][:-1]
        assert crops.matureState(prefix + '7') == {'state': None, 'value': None}
        assert not crops.matureState(prefix + '6')
        factory.data.clear()
        assert not crops.plant(name, pos, dim, True)
        for soil in spec['soils']:
            factory.data[dim, below] = soil
            assert crops.plant(name, pos, dim, True) and factory.nameAt(pos, dim) == 'minecraft:air'
        factory.failed = True
        assert not crops.plant(name, pos, dim)
        factory.failed = False
        assert crops.plant(name, pos, dim)
        assert not crops.plant(name, pos, dim) and not crops.harvest(pos, dim)
        assert CropBoost.askHandlers(prefix + '0', pos, dim)
        assert factory.nameAt(pos, dim) in [prefix + str(i) for i in range(2, 6)]
        assert not CropBoost.askHandlers(prefix + '0', pos, dim)
        factory.data[dim, pos] = prefix + '6'
        assert CropBoost.askHandlers(prefix + '6', pos, dim)
        assert not CropBoost.askHandlers(prefix + '7', pos, dim)
        factory.failed = True
        assert not crops.harvest(pos, dim) and factory.nameAt(pos, dim) == prefix + '7'
        factory.failed = False
        for replant in (True, False):
            factory.data[dim, pos] = prefix + '7'
            if 'eggplant' in name:
                factory.faildrop = True
                assert not crops.harvest(pos, dim) and factory.nameAt(pos, dim) == prefix + '7'
                factory.faildrop = False
            before = (len(factory.broken), len(factory.items))
            assert crops.harvest(pos, dim, replant=replant) and not crops.harvest(pos, dim)
            if 'eggplant' in name:
                assert factory.nameAt(pos, dim) == prefix + '5' and len(factory.items) == before[1] + 1
            else:
                assert factory.nameAt(pos, dim) == (prefix + '0' if replant else 'minecraft:air')
                assert len(factory.broken) == before[0] + 1
    assert seeds == 6
    print('PASS planting, growth and harvest of six crops')


def main():
    factory = Factory()
    install_engine(factory)
    ext = getExtensionApi('server')
    baseline = list(CookingPotRecipeList)
    before = check_host(ext.recipes, baseline)
    tags = TagPort() if '--tags' in sys.argv else None
    if tags:
        ItemTags.setPort('server', tags)
    server = register(ext)
    assert check_host(ext.recipes, baseline) == before
    print('PASS registration and %d host variants' % before)
    check_recipes(ext, tags)
    check_cutting_and_compost(ext.recipes, tags)
    check_crops(ext.crops, factory)
    assert server.crop.boneMeal('other:crop', (0, 1, 0), 2) is None
    server.Destroy()
    assert not server.listeners
    print('PASS unregister')


if __name__ == '__main__':
    main()
