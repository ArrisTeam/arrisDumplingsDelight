"""检查当前包，按 release.json 中的目录生成交付 ZIP。"""
import argparse
import json
import re
import uuid
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require(condition, message):
    if not condition:
        raise SystemExit(str(message))


def inspect():
    config = read(ROOT / "release.json")
    bp, rp = [ROOT / name for name in config["packs"]]
    files = {}
    seen = set()
    for folder in (bp, rp):
        for f in sorted(folder.rglob("*")):
            if f.relative_to(folder).parts[:2] == ("functions", "fdqa"):
                continue
            require(not f.is_symlink(), f)
            if f.is_dir():
                continue
            require(f.suffix in {".png", ".lang", ".json", ".py", ".mcfunction"}, f)
            if f.suffix == ".json":
                read(f)
            if f.suffix == ".png":
                require(f.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), f)
            name = f.relative_to(ROOT).as_posix()
            require(name.lower() not in seen, f)
            seen.add(name.lower())
            files[name] = f
    behavior, resource = [read(d / "manifest.json") for d in (bp, rp)]
    ids = set()
    version = behavior["header"]["version"]
    require(len(version) == 3 and all(type(x) is int and x >= 0 for x in version), version)
    for manifest, kind in [(behavior, "data"), (resource, "resources")]:
        require([m["type"] for m in manifest["modules"]] == [kind], kind)
        for part in [manifest["header"]] + manifest["modules"]:
            u = uuid.UUID(part["uuid"])
            require(u not in ids and part["version"] == version, part)
            ids.add(u)
    require(behavior["dependencies"] == [
        {"uuid": resource["header"]["uuid"], "version": version}
    ], "行为包与资源包关联不一致")
    label = "v" + ".".join(map(str, version))
    script = (bp / config["versionFile"]).read_text(encoding="utf-8-sig")
    pattern = r'(?:\bversion|^MOD_VERSION)\s*=\s*"' + re.escape(label[1:]) + '"'
    require(re.search(pattern, script, re.M), "脚本版本与 manifest 不一致")
    def identifiers(folder, section):
        values = [read(f)[section]["description"]["identifier"] for f in folder.rglob("*.json")]
        require(values and len(values) == len(set(values)), folder)
        return set(values)
    items = identifiers(bp / "netease_items_beh", "minecraft:item")
    require(items == identifiers(rp / "netease_items_res", "minecraft:item"), "双端物品 ID 不一致")
    blocks = identifiers(bp / "netease_blocks", "minecraft:block")
    for f in (bp / "netease_blocks").glob("*.json"):
        table = read(f)["minecraft:block"]["components"].get("minecraft:loot", {}).get("table")
        if table:
            require((bp / table).is_file(), table)
    for atlas in ["item", "terrain"]:
        for icon in read(rp / "textures" / (atlas + "_texture.json"))["texture_data"].values():
            paths = icon["textures"]
            for path in paths if isinstance(paths, list) else [paths]:
                require(path in config["vanillaTextures"] or (rp / (path + ".png")).is_file(), path)
    qa = list((ROOT / "tests" / "fdqa").glob("*.mcfunction"))
    require({p.stem for p in qa} == set(config["testFunctions"]), "测试指令清单不匹配")
    for f in qa:
        lines = f.read_text(encoding="utf-8-sig").splitlines()
        require(lines and all(re.fullmatch(r"give @s [a-z0-9_]+:[a-z0-9_]+ [1-9]\d*( \d+)?", line)
                              for line in lines), f)
    print(config["name"], label, len(files), "files,", len(items), "items,",
          len(blocks), "blocks,", len(qa), "test functions excluded")
    return config["name"], label, files


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--dry-run", action="store_true")
    args.add_argument("--tag", help="检查标签是否与包版本一致")
    opts = args.parse_args()
    name, version, files = inspect()
    if opts.tag is not None:
        require(opts.tag == version, "标签和包版本不一致")
    if opts.dry_run:
        return
    target = ROOT / "dist" / (name + "_" + version + ".zip")
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w", ZIP_DEFLATED) as out:
        for entry, path in files.items():
            out.write(path, entry)
    with ZipFile(target) as check:
        require(set(check.namelist()) == set(files) and check.testzip() is None, target)
    print(target)


if __name__ == "__main__":
    main()
