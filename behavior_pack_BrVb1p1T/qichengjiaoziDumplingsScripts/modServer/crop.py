# -*- coding: utf-8 -*-
"""Server-authoritative, event-driven growth for six crop families."""

from __future__ import unicode_literals

import random
import time

from ..modCommon.contentConfig import (
    BONE_MEAL_ID,
    CROP_NEXT_STAGE,
    CROP_STAGES,
    CROP_STAGE_INDEX,
    IMMATURE_CROP_STAGE_IDS,
    SEED_CROPS,
    VALID_CROP_SUBSTRATES,
    EGGPLANT_ID,
    EGGPLANT_MATURE_ID,
    EGGPLANT_REGROW_ID,
    EGGPLANT_SEEDS_ID,
    EGGPLANT_STAGE_IDS,
)


class CabbageCropService(object):
    """Six-crop dispatcher; retain the M0 class name for existing imports."""

    REQUEST_DEDUP_SECONDS = 0.08
    GROWTH_HARVEST_GUARD_SECONDS = 0.25

    __slots__ = (
        "_server_api",
        "_factory",
        "_level_id",
        "_random",
        "_clock",
        "_recent_requests",
    )

    def __init__(self, server_api, level_id, random_source=None, clock=None):
        self._server_api = server_api
        self._factory = server_api.GetEngineCompFactory()
        self._level_id = level_id
        self._random = random_source or random
        self._clock = clock or time.time
        self._recent_requests = {}

    # Farmer's Delight crop handler. These callbacks are server-side only.
    @staticmethod
    def matureState(blockName):
        crop = CROP_STAGE_INDEX.get(blockName)
        return {"state": None, "value": None} if crop and crop[1] == 7 else None

    @staticmethod
    def seedPlanting(seedName):
        crop = SEED_CROPS.get(seedName)
        if crop is None:
            return None
        return {"crop": crop, "soils": sorted(VALID_CROP_SUBSTRATES), "medium": "air"}

    def plant(self, seedName, pos, dimensionId, simulate=False):
        crop = SEED_CROPS.get(seedName)
        below = (pos[0], pos[1] - 1, pos[2])
        if crop is None or self._block_id(below, dimensionId) not in VALID_CROP_SUBSTRATES:
            return False
        if simulate:
            return self._block_id(pos, dimensionId) == "minecraft:air"
        return self._replace_if_current(pos, dimensionId, "minecraft:air", crop, 0)

    def harvest(self, pos, dimensionId, actorId=None, replant=True):
        source = self._block_id(pos, dimensionId)
        if self.matureState(source) is None:
            return False
        if source == EGGPLANT_MATURE_ID:
            # Picking leaves a stage-5 plant even when replanting is disabled.
            return self._pick_eggplant(pos, dimensionId, actorId)
        if not self._replace_if_current(pos, dimensionId, source, "minecraft:air", 1):
            return False
        # A successful break has already paid out the native loot table.
        if replant:
            below = (pos[0], pos[1] - 1, pos[2])
            if self._block_id(below, dimensionId) in VALID_CROP_SUBSTRATES:
                first = CROP_STAGES[CROP_STAGE_INDEX[source][0]][0]
                self._replace_if_current(pos, dimensionId, "minecraft:air", first, 0)
        return True

    def _bone_meal_target(self, source):
        name, stage = CROP_STAGE_INDEX[source]
        return CROP_STAGES[name][min(7, stage + int(self._random.randint(2, 5)))]

    def boneMeal(self, blockName, pos, dimensionId):
        # Rich soil already rolled its chance and supplies the particles.
        if blockName not in CROP_STAGE_INDEX:
            return None
        if blockName not in IMMATURE_CROP_STAGE_IDS:
            return False
        target = self._bone_meal_target(blockName)
        return self._replace_if_current(pos, dimensionId, blockName, target, 0)

    def on_random_tick(self, args):
        """Advance one stage on a qualifying engine random tick."""
        if not isinstance(args, dict):
            return False
        source_id = args.get("fullName", "")
        target_id = CROP_NEXT_STAGE.get(source_id)
        if target_id is None:
            return False
        try:
            brightness = int(args.get("brightness", -1))
        except (TypeError, ValueError):
            return True
        if brightness < 9 or brightness > 15:
            return True
        position = self._event_position(args, "posX", "posY", "posZ")
        dimension_id = self._integer(args.get("dimensionId"), 0)
        return self._replace_if_current(
            position, dimension_id, source_id, target_id, 0
        )

    def on_neighbor_changed(self, args):
        """Break a stage with its loot when the lower substrate is invalid."""
        if not isinstance(args, dict):
            return False
        crop_id = args.get("blockName", "")
        if crop_id not in CROP_STAGE_INDEX:
            return False
        position = self._event_position(args, "posX", "posY", "posZ")
        neighbor = self._event_position(
            args, "neighborPosX", "neighborPosY", "neighborPosZ"
        )
        if neighbor != (position[0], position[1] - 1, position[2]):
            return True
        dimension_id = self._integer(args.get("dimensionId"), 0)
        below_id = self._block_id(neighbor, dimension_id)
        if below_id in VALID_CROP_SUBSTRATES:
            return True
        return self._replace_if_current(
            position, dimension_id, crop_id, "minecraft:air", 1
        )

    @staticmethod
    def cancel_server_bone_meal(args):
        """Mirror client cancellation for bone meal and mature eggplant use."""
        if not isinstance(args, dict) or args.get("ret", False):
            return False
        item_id = CabbageCropService._item_name(args.get("itemDict") or {})
        if args.get("blockName", "") == EGGPLANT_MATURE_ID:
            args["ret"] = True
            return True
        if (
            item_id == BONE_MEAL_ID
            and args.get("blockName", "") in IMMATURE_CROP_STAGE_IDS
        ):
            args["ret"] = True
            return True
        return False

    def on_bone_meal_request(self, args):
        """Authenticate the client intent, grow 2-5 stages, then consume once."""
        trusted = self._authenticate_bone_meal(args)
        if trusted is None:
            return False
        player_id, position, dimension_id, source_id, carried = trusted
        request_key = player_id
        now = float(self._clock())
        previous = self._recent_requests.get(request_key)
        if (
            previous is not None
            and previous[1] == dimension_id
            and previous[2] == position
            and now - previous[0] < self.REQUEST_DEDUP_SECONDS
        ):
            return True

        target_id = self._bone_meal_target(source_id)
        if not self._replace_if_current(
            position, dimension_id, source_id, target_id, 0
        ):
            return False
        consume_result = self._consume_one_bone_meal(player_id, carried)
        if consume_result is None:
            self._recent_requests[request_key] = (now, dimension_id, position)
            self._play_growth_feedback(position, player_id)
            self._error("骨粉库存状态无法确认，保留已提交的作物成长")
            return True
        if consume_result is False:
            for unused_attempt in range(2):
                if self._replace_if_current(
                    position, dimension_id, target_id, source_id, 0
                ):
                    return False
            final_id = self._block_id(position, dimension_id)
            if final_id == target_id:
                if self._ensure_one_bone_meal_consumed(player_id, carried):
                    self._recent_requests[request_key] = (
                        now, dimension_id, position
                    )
                    self._play_growth_feedback(position, player_id)
                    return True
                self._error("骨粉扣除与作物阶段回滚均失败")
            elif final_id != source_id:
                self._error("骨粉事务后的作物阶段未知，已停止重复处理")
            return False

        self._recent_requests[request_key] = (now, dimension_id, position)
        self._play_growth_feedback(position, player_id)
        return True

    def remove_player(self, player_id):
        self._recent_requests.pop(player_id, None)

    def on_block_use(self, args):
        """Empty-hand and native block uses share the same harvest transaction."""
        if not isinstance(args, dict) or args.get("cancel", False):
            return False
        if args.get("blockName") != EGGPLANT_MATURE_ID:
            return False
        args["cancel"] = True
        return self.on_harvest_request({
            "__id__": args.get("playerId"),
            "x": args.get("x"), "y": args.get("y"), "z": args.get("z"),
        })

    def on_harvest_request(self, args):
        """Re-read identity, reach and maturity before yielding once per plant."""
        if not isinstance(args, dict) or not args.get("__id__"):
            return False
        player_id = args["__id__"]
        try:
            position = tuple(int(args[key]) for key in ("x", "y", "z"))
            dimension = self._factory.CreateDimension(player_id).GetEntityDimensionId()
            player_pos = self._factory.CreatePos(player_id).GetPos()
            if not player_pos or not all(
                abs(float(player_pos[i]) - position[i] - 0.5) <= 8.0
                for i in range(3)
            ):
                return False
            if sum((float(player_pos[i]) - position[i] - 0.5) ** 2 for i in range(3)) > 64.0:
                return False
            game = self._factory.CreateGame(self._level_id)
            if game.GetPlayerGameType(player_id) not in (0, 1):
                return False
            if args.get("expected", EGGPLANT_MATURE_ID) != EGGPLANT_MATURE_ID:
                return False
            recent = self._recent_requests.get(player_id)
            if (recent is not None and recent[1:] == (dimension, position)
                    and 0 <= float(self._clock()) - recent[0] < self.GROWTH_HARVEST_GUARD_SECONDS):
                return False
        except Exception:
            return False
        return self._pick_eggplant(position, dimension, player_id)

    def _pick_eggplant(self, position, dimension, player_id):
        try:
            game = self._factory.CreateGame(self._level_id)
            engine = self._server_api.GetSystem("Minecraft", "game")
            if engine is None:
                return False
        except Exception:
            return False
        if not self._replace_if_current(
            position, dimension, EGGPLANT_MATURE_ID, EGGPLANT_REGROW_ID, 0
        ):
            return False
        try:
            # Respect doTileDrops just as a block harvest would.
            rules = game.GetGameRulesInfoServer() or {}
            if rules.get("option_info", {}).get("tile_drops", True):
                entity_id = engine.CreateEngineItemEntity(
                    {b"itemName": str(EGGPLANT_ID), b"count": self._random.randint(1, 2)},
                    dimension, (position[0] + 0.5, position[1] + 0.5, position[2] + 0.5),
                )
                if not entity_id or entity_id == "-1":
                    self._replace_if_current(
                        position, dimension, EGGPLANT_REGROW_ID, EGGPLANT_MATURE_ID, 0
                    )
                    return False
        except Exception:
            # A throwing engine call can have spawned; never retry a paid crop.
            self._error("茄子掉落结果无法确认，保留 stage5 防止重复发放")
            return False
        if not player_id:
            return True
        try:
            self._factory.CreateCommand(self._level_id).SetCommand(
                "/playsound block.sweet_berry_bush.pick @a[x=%.1f,y=%.1f,z=%.1f,r=32] %.1f %.1f %.1f"
                % ((position[0] + 0.5, position[1] + 0.5, position[2] + 0.5) * 2),
                player_id,
            )
        except Exception:
            pass
        return True

    def on_entity_inside(self, args):
        """Only eggplant collision callbacks inspect ravagers and mobGriefing."""
        if not isinstance(args, dict) or args.get("cancel", False):
            return False
        source_id = args.get("blockName", "")
        definition = CROP_STAGE_INDEX.get(source_id)
        if definition is None or definition[0] != "eggplant":
            return False
        entity_id = args.get("entityId")
        if not entity_id:
            return False
        try:
            if self._factory.CreateEngineType(entity_id).GetEngineTypeStr() != "minecraft:ravager":
                return False
            rules = self._factory.CreateGame(self._level_id).GetGameRulesInfoServer() or {}
            if rules.get("cheat_info", {}).get("mob_griefing") is not True:
                return False
            dimension = self._factory.CreateDimension(entity_id).GetEntityDimensionId()
            position = tuple(int(args[key]) for key in ("blockX", "blockY", "blockZ"))
            handling = 1 if rules.get("option_info", {}).get("tile_drops", True) else 0
            return self._replace_if_current(position, dimension, source_id, "minecraft:air", handling)
        except Exception:
            return False

    def destroy(self):
        self._recent_requests.clear()

    def _authenticate_bone_meal(self, args):
        if not isinstance(args, dict):
            return None
        player_id = args.get("__id__", "")
        if not player_id:
            return None
        try:
            position = (
                int(args.get("x")), int(args.get("y")), int(args.get("z"))
            )
            dimension_id = int(
                self._factory.CreateDimension(player_id).GetEntityDimensionId()
            )
            player_position = self._factory.CreatePos(player_id).GetPos()
            if not player_position:
                return None
            center = (
                position[0] + 0.5,
                position[1] + 0.5,
                position[2] + 0.5,
            )
            distance_squared = sum(
                (float(player_position[index]) - center[index]) ** 2
                for index in range(3)
            )
            if distance_squared > 64.0:
                return None
            source_id = self._block_id(position, dimension_id)
            if source_id not in IMMATURE_CROP_STAGE_IDS:
                return None
            if args.get("expected", source_id) != source_id:
                return None
            if self._factory.CreateGame(self._level_id).GetPlayerGameType(player_id) not in (0, 1):
                return None
            item_component = self._factory.CreateItem(player_id)
            carried = item_component.GetPlayerItem(
                self._server_api.GetMinecraftEnum().ItemPosType.CARRIED,
                0,
                True,
            ) or {}
            if self._item_name(carried) != BONE_MEAL_ID:
                return None
            if int(carried.get("count", 0)) <= 0:
                return None
            return player_id, position, dimension_id, source_id, carried
        except Exception:
            return None

    def on_pick_seeds_request(self, args):
        """Creative-only pick, preserving non-crop stacks and reusing seeds."""
        if not isinstance(args, dict) or not args.get("__id__"):
            return False
        player = args["__id__"]
        try:
            if self._factory.CreateGame(self._level_id).GetPlayerGameType(player) != 1:
                return False
            position = tuple(int(args[k]) for k in ("x", "y", "z"))
            dim = self._factory.CreateDimension(player).GetEntityDimensionId()
            location = self._factory.CreatePos(player).GetPos()
            if not location or not sum((float(location[i])-position[i]-0.5)**2 for i in range(3)) <= 64.0:
                return False
            if self._block_id(position, dim) not in EGGPLANT_STAGE_IDS:
                return False
            item = self._factory.CreateItem(player)
            inventory_type = self._server_api.GetMinecraftEnum().ItemPosType.INVENTORY
            inventory = item.GetPlayerAllItems(inventory_type, True) or []
            selected = int(item.GetSelectSlotId())
            if len(inventory) != 36 or not 0 <= selected < 9:
                return False
            seed_slot = next((i for i,value in enumerate(inventory)
                              if self._item_name(value) == EGGPLANT_SEEDS_ID and value.get("count", 0) > 0), None)
            if seed_slot is None:
                seed_slot = next((i for i,value in enumerate(inventory)
                                  if not value or value.get("count", 0) <= 0
                                  or self._item_name(value) in EGGPLANT_STAGE_IDS), None)
                if seed_slot is None:
                    self._factory.CreateGame(self._level_id).SetOneTipMessage(
                        player, u"背包已满，请空出一格再选取茄子种子".encode("utf-8"))
                    return False
                snapshot = item.GetPlayerItem(inventory_type, seed_slot, True)
                if (snapshot or {}) != (inventory[seed_slot] or {}):
                    return False
                item.SpawnItemToPlayerInv({b"newItemName": EGGPLANT_SEEDS_ID,
                                          b"newAuxValue": 0, b"count": 1}, player, seed_slot)
                created = item.GetPlayerItem(inventory_type, seed_slot, True) or {}
                if self._item_name(created) != EGGPLANT_SEEDS_ID or created.get("count", 0) <= 0:
                    return False
            if seed_slot >= 9:
                destination = next((i for i in range(9) if not inventory[i]
                                    or inventory[i].get("count", 0) <= 0), selected)
                if item.SetInvItemExchange(seed_slot, destination) is False:
                    return False
                seed_slot = destination
            return self._factory.CreatePlayer(player).ChangeSelectSlot(seed_slot) is not False
        except Exception as error:
            self._error("茄子中键选取失败: %s" % error)
            return False

    def _consume_one_bone_meal(self, player_id, snapshot):
        try:
            game_type = self._factory.CreateGame(
                self._level_id
            ).GetPlayerGameType(player_id)
            if game_type == 1:
                return True
            item_component = self._factory.CreateItem(player_id)
            item_position = self._server_api.GetMinecraftEnum().ItemPosType.CARRIED
            original = dict(snapshot)
            remaining = int(original.get("count", 0)) - 1
            updated = dict(original)
            updated["count"] = remaining
            payload = updated if remaining > 0 else None
            item_component.SetEntityItem(item_position, payload, 0)
            state = self._bone_meal_consumption_state(
                item_component, item_position, original, remaining
            )
            if state is not None:
                return state
            item_component.SetEntityItem(item_position, original, 0)
            restored = self._bone_meal_consumption_state(
                item_component, item_position, original, remaining
            )
            return False if restored is False else None
        except Exception:
            return None

    def _ensure_one_bone_meal_consumed(self, player_id, original):
        """世界无法回滚时按权威手持数量补扣一次，防止免费成长。"""
        try:
            item_component = self._factory.CreateItem(player_id)
            item_position = self._server_api.GetMinecraftEnum().ItemPosType.CARRIED
            current = item_component.GetPlayerItem(
                item_position, 0, True
            ) or {}
            expected = max(0, int(original.get("count", 0)) - 1)
            if expected == 0 and not current:
                return True
            if (
                self._item_name(current) == BONE_MEAL_ID
                and int(current.get("count", -1)) == expected
            ):
                return True
            if not self._same_bone_meal_stack(current, original):
                return False
            updated = dict(current)
            updated["count"] = expected
            payload = updated if expected > 0 else None
            if item_component.SetEntityItem(item_position, payload, 0) is False:
                return False
            verified = item_component.GetPlayerItem(
                item_position, 0, True
            ) or {}
            if expected == 0:
                return not verified or self._item_name(verified) != BONE_MEAL_ID
            return (
                self._item_name(verified) == BONE_MEAL_ID
                and int(verified.get("count", -1)) == expected
            )
        except Exception:
            return False

    def _bone_meal_consumption_state(
        self, item_component, item_position, original, expected_count
    ):
        """Return True=consumed, False=unchanged, None=ambiguous."""
        try:
            current = item_component.GetPlayerItem(
                item_position, 0, True
            ) or {}
        except Exception:
            return None
        if expected_count <= 0 and not current:
            return True
        if (
            self._item_name(current) == BONE_MEAL_ID
            and int(current.get("count", -1)) == expected_count
            and current.get("newAuxValue", 0)
            == original.get("newAuxValue", 0)
        ):
            return True
        if self._same_bone_meal_stack(current, original):
            return False
        return None

    @staticmethod
    def _same_bone_meal_stack(current, original):
        return (
            CabbageCropService._item_name(current) == BONE_MEAL_ID
            and CabbageCropService._item_name(original) == BONE_MEAL_ID
            and int(current.get("count", -1))
            == int(original.get("count", -2))
            and current.get("newAuxValue", 0)
            == original.get("newAuxValue", 0)
        )

    def _replace_if_current(
        self, position, dimension_id, source_id, target_id, old_block_handling
    ):
        if self._block_id(position, dimension_id) != source_id:
            return False
        try:
            block = self._factory.CreateBlockInfo(self._level_id)
            result = block.SetBlockNew(
                position,
                {b"name": str(target_id), b"aux": 0},
                int(old_block_handling),
                dimension_id,
            )
            if result is False:
                return False
            return self._block_id(position, dimension_id) == target_id
        except Exception:
            return False

    def _block_id(self, position, dimension_id):
        try:
            value = self._factory.CreateBlockInfo(
                self._level_id
            ).GetBlockNew(position, dimension_id) or {}
            return value.get("name", "")
        except Exception:
            return ""

    def _play_growth_feedback(self, position, player_id):
        try:
            command = self._factory.CreateCommand(self._level_id)
            command.SetCommand(
                ("/playsound item.bone_meal.use "
                "@a[x=%.1f,y=%.1f,z=%.1f,r=32] %.1f %.1f %.1f 1.0 1.0"
                % (
                    position[0] + 0.5,
                    position[1] + 0.5,
                    position[2] + 0.5,
                    position[0] + 0.5,
                    position[1] + 0.5,
                    position[2] + 0.5,
                )).encode("utf-8"),
                player_id,
            )
            command.SetCommand(
                ("/particle minecraft:crop_growth_emitter %.1f %.1f %.1f"
                % (position[0] + 0.5, position[1] + 0.5, position[2] + 0.5)).encode("utf-8"),
                player_id,
            )
        except Exception:
            pass

    @staticmethod
    def _event_position(args, x_key, y_key, z_key):
        return (
            CabbageCropService._integer(args.get(x_key), 0),
            CabbageCropService._integer(args.get(y_key), 0),
            CabbageCropService._integer(args.get(z_key), 0),
        )

    @staticmethod
    def _integer(value, default):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _item_name(item):
        if not item:
            return ""
        return (
            item.get("newItemName", "")
            or item.get("itemName", "")
            or item.get("name", "")
        )

    @staticmethod
    def _error(message):
        try:
            output = (u"[饺子乐事][错误] %s" % message).encode("utf-8")
        except (AttributeError, UnicodeDecodeError):
            output = message
        print(output)
