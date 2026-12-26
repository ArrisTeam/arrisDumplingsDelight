# -*- coding: utf-8 -*-
"""Server-owned platter state, food rewards and native crafting remainders."""
from __future__ import unicode_literals
import math
import time
from ..modCommon.medleyConfig import (
    MEDLEY_ID, MEDLEY_STAGES, MEDLEY_SERVINGS, GARLIC_EFFECT, serving_nutrition,
)


def item_name(item):
    return (item or {}).get("newItemName") or (item or {}).get("itemName", "")


class MedleyService(object):
    def __init__(self, api, level):
        self.api, self.level = api, level
        self.factory = api.GetEngineCompFactory()
        self.locks = {}
        self.regeneration = {}
        self.granting_regeneration = set()
        self.tip_times = {}
        self.closed = False

    def _block(self, pos, dim):
        return self.factory.CreateBlockInfo(self.level).GetBlockNew(pos, dim) or {}

    def _replace(self, pos, dim, original, target, aux=None, loot=False):
        current = self._block(pos, dim)
        if current.get("name") != original.get("name") or current.get("aux", 0) != original.get("aux", 0):
            return False
        value = {"name": target, "aux": original.get("aux", 0) if aux is None else aux}
        self.factory.CreateBlockInfo(self.level).SetBlockNew(pos, value, int(loot), dim)
        actual = self._block(pos, dim)
        return actual.get("name") == target and (target == "minecraft:air" or actual.get("aux", 0) == value["aux"])

    def _supported(self, pos, dim):
        below = self._block((pos[0], pos[1]-1, pos[2]), dim)
        info = self.factory.CreateBlockInfo(self.level).GetBlockBasicInfo(below.get("name", "")) or {}
        return bool(info.get("solid"))

    def _release(self, key):
        self.locks.pop(key, None)

    def _lock(self, pos, dim):
        key = (dim, pos)
        if key in self.locks:
            return False
        self.locks[key] = self.factory.CreateGame(self.level).AddTimer(0.05, self._release, key)
        return True

    def _target(self, args, player):
        if not player:
            return None
        pos = tuple(int(args[k]) for k in ("x", "y", "z"))
        dim = self.factory.CreateDimension(player).GetEntityDimensionId()
        location = self.factory.CreatePos(player).GetPos()
        distance = sum((float(location[i])-pos[i]-0.5)**2 for i in range(3))
        if not (distance <= 64):
            return None
        mode = self.factory.CreateGame(self.level).GetPlayerGameType(player)
        if mode not in (0, 1):
            return None
        return pos, dim, mode

    def on_request(self, args):
        if self.closed or not isinstance(args, dict):
            return False
        player = args.get("__id__")
        try:
            target = self._target(args, player)
            if target is None:
                return False
            pos, dim, mode = target
            item = self.factory.CreateItem(player).GetPlayerItem(
                self.api.GetMinecraftEnum().ItemPosType.CARRIED, 0, True) or {}
            if args.get("action") == "place":
                return self._place(args, player, pos, dim, mode, item)
            if args.get("action") != "use":
                return False
            block = self._block(pos, dim)
            servings = MEDLEY_SERVINGS.get(block.get("name"))
            if servings is None or block.get("name") != args.get("expected"):
                return False
            if not self._supported(pos, dim):
                return self._replace(pos, dim, block, "minecraft:air", aux=0, loot=True)
            if servings == 0:
                if not self._lock(pos, dim):
                    return False
                result = self._replace(pos, dim, block, "minecraft:air", aux=0, loot=True)
                if result:
                    self._sound(player, pos, "dig.wood")
                return result
            if item_name(item) not in ("", "minecraft:air") and int(item.get("count", 0)) > 0:
                self._tip(player, u"请空手右键食用拼盘中的水饺")
                return False
            enum = self.api.GetMinecraftEnum().AttrType
            attr = self.factory.CreateAttr(player)
            hunger = float(attr.GetAttrValue(enum.HUNGER))
            saturation = float(attr.GetAttrValue(enum.SATURATION))
            if mode != 1 and hunger >= 20:
                self._tip(player, u"饥饿值已满，消耗一些饥饿值后再食用")
                return False
            garlic = self.factory.CreateEffect(player).HasEffect(GARLIC_EFFECT)
            target_food, target_sat = serving_nutrition(servings, hunger, saturation, garlic)
            if not self._lock(pos, dim):
                return False
            next_id = MEDLEY_STAGES[servings-1]
            if not self._replace(pos, dim, block, next_id):
                return False
            if mode != 1:
                attr.SetAttrValue(enum.HUNGER, target_food)
                attr.SetAttrValue(enum.SATURATION, target_sat)
                if abs(attr.GetAttrValue(enum.HUNGER)-target_food) > 0.001 or abs(attr.GetAttrValue(enum.SATURATION)-target_sat) > 0.001:
                    attr.SetAttrValue(enum.HUNGER, hunger)
                    attr.SetAttrValue(enum.SATURATION, saturation)
                    if attr.GetAttrValue(enum.HUNGER) == hunger and attr.GetAttrValue(enum.SATURATION) == saturation:
                        self._replace(pos, dim, {"name": next_id, "aux": block.get("aux", 0)}, block["name"])
                    return False
            self._regenerate(player)
            self._sound(player, pos, "random.eat")
            return True
        except Exception as error:
            # Never retry a possibly committed reward after an ambiguous engine error.
            print("[Dumplings M4] medley transaction failed: %s" % error)
            return False

    def _place(self, args, player, clicked, dim, mode, item):
        if item_name(item) != MEDLEY_ID or int(item.get("count", 0)) < 1:
            return False
        offsets = ((0,-1,0),(0,1,0),(0,0,-1),(0,0,1),(-1,0,0),(1,0,0))
        face = int(args.get("face", -1))
        if face not in range(6):
            return False
        pos = tuple(clicked[i] + offsets[face][i] for i in range(3))
        original = self._block(pos, dim)
        if original.get("name") != "minecraft:air" or not self._supported(pos, dim):
            return False
        yaw = float(self.factory.CreateRot(player).GetRot()[1])
        direction = int(math.floor((yaw+45)/90.0)) % 4
        if not self._lock(pos, dim) or not self._replace(pos, dim, original, MEDLEY_STAGES[7], aux=direction):
            return False
        if mode != 1:
            component = self.factory.CreateItem(player)
            carried = self.api.GetMinecraftEnum().ItemPosType.CARRIED
            current = component.GetPlayerItem(carried, 0, True) or {}
            if current != item:
                self._replace(pos, dim, {"name": MEDLEY_STAGES[7], "aux": direction}, "minecraft:air", aux=0)
                return False
            remaining = dict(item)
            remaining["count"] -= 1
            component.SetEntityItem(carried, remaining if remaining["count"] else None, 0)
            actual = component.GetPlayerItem(carried, 0, True) or {}
            consumed = (not actual if not remaining["count"] else actual == remaining)
            if not consumed:
                # Roll back only after inventory is confirmed unchanged.
                if actual == item:
                    self._replace(pos, dim, {"name": MEDLEY_STAGES[7], "aux": direction}, "minecraft:air", aux=0)
                return False
        self._sound(player, pos, "dig.cloth")
        return True

    def on_block_use(self, args):
        if args.get("blockName") not in MEDLEY_SERVINGS or args.get("cancel"):
            return False
        args["cancel"] = True
        return self.on_request(dict(args, __id__=args.get("playerId"), action="use", expected=args["blockName"]))

    def on_neighbor(self, args):
        if args.get("blockName") not in MEDLEY_SERVINGS:
            return False
        pos = (args["posX"], args["posY"], args["posZ"])
        neighbor = (args["neighborPosX"], args["neighborPosY"], args["neighborPosZ"])
        if neighbor != (pos[0], pos[1]-1, pos[2]):
            return False
        dim = args["dimensionId"]
        current = self._block(pos, dim)
        if current.get("name") != args["blockName"] or self._supported(pos, dim):
            return False
        return self._replace(pos, dim, current, "minecraft:air", aux=0, loot=True)

    def on_acquired(self, args):
        # Only server-confirmed crafting acquisition; no client refund RPC.
        if args.get("acquireMethod") != 2 or item_name(args.get("itemDict")) != MEDLEY_ID:
            return False
        if args.get("qichengjiaozi_refunded"):
            return False
        count = int(args["itemDict"].get("count", 0))
        player = args.get("actor")
        if not player or not 1 <= count <= 64:
            return False
        args["qichengjiaozi_refunded"] = True
        item = {"newItemName": "minecraft:glass_bottle", "newAuxValue": 0, "count": count}
        component = self.factory.CreateItem(player)
        inventory = self.api.GetMinecraftEnum().ItemPosType.INVENTORY
        def bottle_count():
            return sum(int(value.get("count", 0)) for value in
                       (component.GetPlayerAllItems(inventory, True) or [])
                       if item_name(value) == "minecraft:glass_bottle")
        before = bottle_count()
        component.SpawnItemToPlayerInv(item, player)
        inserted = bottle_count() - before
        if not 0 <= inserted <= count:
            return False  # Ambiguous inventory outcome must never be paid twice.
        if inserted == count:
            return True
        item["count"] = count - inserted
        dim = self.factory.CreateDimension(player).GetEntityDimensionId()
        pos = self.factory.CreatePos(player).GetPos()
        return bool(self.api.GetSystem("Minecraft", "game").CreateEngineItemEntity(item, dim, pos))

    def _sound(self, player, pos, sound):
        try:
            self.factory.CreateCommand(self.level).SetCommand(
                "/playsound %s @a[x=%.1f,y=%.1f,z=%.1f,r=32] %.1f %.1f %.1f"
                % ((sound,) + tuple(float(n)+0.5 for n in pos)*2), player)
        except Exception:
            pass

    def _regenerate(self, player):
        effect = self.factory.CreateEffect(player)
        active = next((value for value in (effect.GetAllEffects() or [])
                       if value.get("effectName") == "regeneration"), None)
        if player not in self.regeneration and active and (
            active.get("amplifier", 0) > 0 or active.get("duration", 0) >= 3
        ):
            return  # Never shorten an existing stronger/longer regeneration.
        self.remove_player(player)
        self.granting_regeneration.add(player)
        try:
            # SDK duration accepts whole seconds; trim only our own grant at 2.5s.
            if effect.AddEffectToEntity(b"regeneration", 3, 0, False) is False:
                return
            self.regeneration[player] = self.factory.CreateGame(self.level).AddTimer(
                2.5, self._end_regeneration, player)
        finally:
            self.granting_regeneration.discard(player)

    def _end_regeneration(self, player):
        if self.regeneration.pop(player, None) is not None and not self.closed:
            self.factory.CreateEffect(player).RemoveEffectFromEntity(b"regeneration")

    def _tip(self, player, message):
        now = time.time()
        previous = self.tip_times.get(player)
        if previous is not None and now - previous < 1.0:
            return
        self.tip_times[player] = now
        try:
            self.factory.CreateGame(self.level).SetOneTipMessage(player, message.encode("utf-8"))
        except Exception:
            pass

    def on_effect_changed(self, args):
        player = args.get("entityId")
        if args.get("effectName") == "regeneration" and player in self.regeneration and player not in self.granting_regeneration:
            self.remove_player(player)  # Another source now owns its lifetime.

    def remove_player(self, player):
        self.tip_times.pop(player, None)
        timer = self.regeneration.pop(player, None)
        if timer is not None:
            self.factory.CreateGame(self.level).CancelTimer(timer)

    def destroy(self):
        self.closed = True
        self.tip_times.clear()
        if self.locks:
            game = self.factory.CreateGame(self.level)
            for timer in self.locks.values():
                game.CancelTimer(timer)
            self.locks.clear()
        for player in list(self.regeneration):
            self.remove_player(player)
