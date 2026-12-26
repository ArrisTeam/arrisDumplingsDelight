# -*- coding: utf-8 -*-
"""Register the add-on through the server-side Farmer's Delight extension."""

from ..modCommon.contentConfig import (
    COOKING_INGREDIENTS,
    COOKING_POT_RECIPES,
    CUTTING_RECIPES,
    NAMESPACE,
    build_composter_patch,
)


class ArrisCompatibility(object):
    def __init__(self, crops):
        self._crops = crops
        self._registered = None

    def register(self, ext):
        """Stable IDs allow a failed registration to retry without appending."""
        if ext is None:
            return False
        if self._registered is ext:
            return True
        try:
            for capability in ("cooking_recipes", "cutting_recipes", "compostables"):
                if not ext.hasCapability(capability):
                    print("[饺子乐事] 农夫乐事缺少联动接口 %s" % capability)
                    return False
            failed = [answer for answer in self._register_content(ext)
                      if not answer.get("ok")]
        except Exception as error:
            print("[饺子乐事] 农夫乐事联动异常 %r" % error)
            return False
        if failed:
            print("[饺子乐事] 农夫乐事联动部分失败 %r" % failed)
            return False
        self._registered = ext
        print("[饺子乐事] 农夫乐事联动注册完成")
        return True

    def _register_content(self, ext):
        for name, title, tokens in COOKING_POT_RECIPES:
            item = NAMESPACE + ":" + name
            recipe = ext.recipes.createBuilder(NAMESPACE + ":cooking/" + name, "cooking")
            for token in ("dough " + tokens).split():
                recipe.ingredient(*COOKING_INGREDIENTS[token])
            # The legacy pot gave one XP per portion. New recipes default to zero.
            recipe.output(item).text(title).cookingTime(200).experience(1.0)
            if name.endswith("_wonton"):
                recipe.container("minecraft:bowl")
                if ext.hasCapability("remainders"):
                    yield ext.registerRemainder(item, "minecraft:bowl")
            yield recipe.register()

        for source, result, count in CUTTING_RECIPES:
            recipe_id = NAMESPACE + ":cutting/" + source.split(":", 1)[1]
            recipe = ext.recipes.createBuilder(recipe_id, "cutting")
            yield recipe.ingredient(source).tool("knife").output(result, count).register()

        for (item, aux), chance in build_composter_patch().items():
            yield ext.registerCompostable(item, chance, aux)
        if ext.hasCapability("crop_handlers"):
            yield ext.crops.registerHandler(self._crops)
