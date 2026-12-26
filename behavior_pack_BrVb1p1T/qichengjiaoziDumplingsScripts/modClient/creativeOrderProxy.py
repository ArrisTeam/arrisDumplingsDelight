# -*- coding: utf-8 -*-
"""Guarded native inventory layout adapter; engine-side visual QA is required."""
import time
import mod.client.extraClientApi as clientApi
from . import creativeOrder

BaseProxy = clientApi.GetUIScreenProxyCls()


class CreativeOrderProxy(BaseProxy):
    def __init__(self, screenName, screenNode):
        BaseProxy.__init__(self, screenName, screenNode)
        self.node = screenNode
        self.placement = creativeOrder.CellPlacement()
        self.last_check = 0.0
        self.paths = None
        self.scan_root = None
        self.grid_paths = None
        self.next_discovery = 0.0
        self.cached_page = None
        self.signature = None
        self.disabled = False
        self.notes = set()
        self._note("created", "proxy-created v4 screen=%r" % screenName)

    def _note(self, key, message):
        # Once per reason per screen, at most 12 lines; never spam a render tick.
        if key not in self.notes and len(self.notes) < 12:
            self.notes.add(key)
            print("[Dumplings creative order] %s" % message)

    def OnCreate(self):
        self.paths = None
        self._note("on-create", "OnCreate v4")

    def _paths(self, parent):
        if parent != "/":
            return self._normalize_paths(parent, self.node.GetAllChildrenPath(parent) or [])
        # Native inventory inherits common.base_screen: its real first control
        # is named. '/' and '' are not guaranteed to address a native control.
        roots = [
            "variables_button_mappings_and_controls",
            "/variables_button_mappings_and_controls",
            "/", "",
        ]
        if self.scan_root is not None:
            roots.remove(self.scan_root)
            roots.insert(0, self.scan_root)
        for root in roots:
            paths = self.node.GetAllChildrenPath(root) or []
            if paths:
                self.scan_root = root
                self._note("root-found", "root-found v4 root=%r paths=%d" % (root, len(paths)))
                return self._normalize_paths(root, paths)
        self._note("root-missing", "root-not-ready v4 tried=%r" % roots)
        return []

    @staticmethod
    def _normalize_paths(parent, paths):
        result = []
        prefix = parent.strip("/")
        for path in paths:
            # Some native screen adapters return paths relative to the queried
            # control. Preserve already absolute/root-qualified paths.
            bare = path.lstrip("/")
            # Live native UI returns '/safezone_screen_matrix/...' relative to
            # the queried named root: a leading slash alone is NOT absolute.
            if prefix and not (bare == prefix or bare.startswith(prefix + "/")):
                path = parent.rstrip("/") + "/" + bare
            result.append(path.rstrip("/"))
        return result

    def _page_cells(self):
        # Use actual content identity, not a guessed label control or translation.
        # No partial list or page containing another mod's items may be moved.
        if self.cached_page is not None:
            path, grid, size, bindings = self.cached_page
            if grid.GetVisible() and tuple(grid.GetSize()) == size:
                cells = [((render.GetUiItem() or {}).get("itemName"), cell)
                         for render, cell in bindings]
                cells = [(name, cell) for name, cell in cells if name]
                if len(cells) == 42 and set(name for name, cell in cells) == creativeOrder.ITEM_SET:
                    return path, size, cells
            self.cached_page = None
        now = time.time()
        if now < self.next_discovery:
            return None
        self.next_discovery = now + 1.0
        if self.grid_paths is None:
            self.paths = self._paths("/")
            self.grid_paths = [path for path in self.paths
                               if path.rsplit("/", 1)[-1].rsplit(".", 1)[-1]
                               .rstrip("0123456789").lower().endswith("grid")]
            self._note("grid-paths", "grid-paths v4 count=%d sample=%r" %
                       (len(self.grid_paths), self.grid_paths[:3]))
        grid_stats = []
        for path in self.grid_paths:
            grid = self.node.GetBaseUIControl(path)
            if not grid or not grid.asGrid() or not grid.GetVisible():
                continue
            # Native enumeration paths are relative to the screen's named root,
            # even for nested queries. Reuse the already-normalized full tree.
            descendants = [child for child in self.paths if child.startswith(path + "/")]
            cells, bindings, seen = [], [], set()
            for child_path in descendants:
                # Vanilla names the child using $item_renderer, normally
                # "common.item_renderer", not the surrounding "item" panel.
                if child_path.rsplit("/", 1)[-1].rsplit(".", 1)[-1] != "item_renderer":
                    continue
                control = self.node.GetBaseUIControl(child_path)
                if control is None:
                    self._note("pending-renderer", "renderer-pending path=%r" % child_path)
                    continue
                render = control.asItemRenderer()
                if not render:
                    continue
                item = render.GetUiItem() or {}
                name = item.get("itemName")
                # Move the direct grid child, including renderer, hover and button.
                suffix = child_path[len(path):].lstrip("/")
                cell_path = path + "/" + suffix.split("/")[0]
                if cell_path in seen:
                    continue
                seen.add(cell_path)
                cell = self.node.GetBaseUIControl(cell_path)
                if cell is None:
                    continue
                bindings.append((render, cell))
                if name:
                    cells.append((name, cell))
            grid_stats.append((path, len(descendants), len(cells),
                               [name for name, cell in cells[:3]]))
            if len(cells) == 42 and set(name for name, cell in cells) == creativeOrder.ITEM_SET:
                size = tuple(grid.GetSize())
                self.cached_page = (path, grid, size, bindings)
                self._note("content-matched", "content-matched v4 cells=42 grid=%r" % path)
                return path, size, cells
        self._note("grid", "grid-not-ready v4 candidates=%r" % grid_stats[:3])
        # Refresh discovery on the next bounded attempt for lazy/native layouts.
        self.grid_paths = None
        return None

    def OnTick(self):
        if self.disabled:
            return
        now = time.time()
        if now - self.last_check < 0.2:
            return
        self.last_check = now
        try:
            if not creativeOrder.CREATIVE_OPEN:
                self._note("mode", "waiting-for-creative-open-event")
            page = self._page_cells() if creativeOrder.CREATIVE_OPEN else None
            if page is None:
                self.placement.restore()
                self.signature = None
                self.cached_page = None
                return
            path, size, cells = page
            signature = (path, size, tuple((name, cell.GetPath()) for name, cell in cells))
            if signature == self.signature:
                if not self.placement.is_stable():
                    raise ValueError("Native layout reset the placement; stopping to avoid jitter")
                return
            self.placement.restore()
            if self.placement.apply(cells):
                self.signature = signature
                self._note("applied", "positions-applied cells=42 moved=%d" % len(self.placement.moves))
            else:
                self._note("positions", "positions-not-ready sample=%r" %
                           [tuple(cell.GetPosition()) for name, cell in cells[:4]])
        except Exception as error:
            self.disabled = True
            try:
                self.placement.restore()
            except Exception:
                pass
            print("[Dumplings creative order] layout unchanged/disabled: %s" % error)

    def OnDestroy(self):
        try:
            self.placement.restore()
        except Exception:
            pass
        self.paths = None
        self.cached_page = None
