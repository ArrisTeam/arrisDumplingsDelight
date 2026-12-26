# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from ..modCommon.medleyConfig import DUMPLING_IDS, GARLIC_EFFECT


class FoodEffects(object):
    def __init__(self, api):
        self.api = api
        self.factory = api.GetEngineCompFactory()

    def on_eat(self, args):
        item = args.get("itemDict") or {}
        if (item.get("newItemName") or item.get("itemName")) not in DUMPLING_IDS:
            return False
        player = args.get("playerId")
        if not player or not self.factory.CreateEffect(player).HasEffect(GARLIC_EFFECT):
            return False
        # This event is raised at consumption but before native food application.
        # Keep the original saturation gain: garlic adds hunger only.
        food = max(0, int(args.get("hunger", 0)))
        nutrition = max(0.0, float(args.get("nutrition", 0.0)))
        args["hunger"] = food + 1
        args["nutrition"] = nutrition * food / float(food + 1)
        return True
