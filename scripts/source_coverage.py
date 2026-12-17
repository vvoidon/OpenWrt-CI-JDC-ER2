#!/usr/bin/env python3
"""Record RE-CS-08 build inputs and filter upstream changes."""
import json
import re
import subprocess
import sys
from pathlib import Path


def read_state(path):
    return dict(line.split() for line in Path(path).read_text().splitlines())


def source_directory(root, name):
    return root if name == "source" else root / "feeds" / name


def metadata(path):
    """Keep source-level host dependencies alongside each binary package."""
    source = None
    package = None
    records = {}
    packages = {}
    # Feed metadata can include non-UTF-8 text. Preserve the original bytes.
    for line in Path(path).read_text(encoding="utf-8", errors="surrogateescape").splitlines():
        key, separator, value = line.partition(": ")
        if key == "Source-Makefile" and separator:
            source = value
            records.setdefault(source, {"packages": [], "build": []})
            package = None
        elif source and key.startswith("Build-Depends") and separator:
            records[source]["build"].extend(value.split())
        elif source and key == "Package" and separator:
            package = value
            records[source]["packages"].append(package)
            packages[package] = {"source": source}
        elif package and separator:
            packages[package][key] = value
    return records, packages


def selections(path):
    return dict(re.findall(r"^CONFIG_PACKAGE_(.+)=([ym])$", Path(path).read_text(), re.M))


def footprint(root, state):
    revisions = read_state(state)
    directories = {name: source_directory(root, name) for name in revisions if name != "recipe"}
    roots = sorted(directories.items(), key=lambda item: len(str(item[1])), reverse=True)
    records, packages = metadata(root / "tmp/.packageinfo")
    selected = set(selections(root / ".config"))
    active = {source for source, record in records.items() if selected.intersection(record["packages"])}
    by_name = {}
    for source, record in records.items():
        for name in [Path(source).parent.name, *record["packages"]]:
            by_name.setdefault(name, set()).add(source)
    pending = list(active)
    while pending:
        record = records[pending.pop()]
        deps = list(record["build"])
        for name in record["packages"]:
            deps.extend(packages[name].get("Depends", "").split())
        for dependency in deps:
            name = dependency.rsplit(":", 1)[-1].lstrip("+@").split("/")[0]
            name = re.split(r"[<>=()]", name)[0]
            for source in by_name.get(name, ()):
                if source not in active:
                    active.add(source)
                    pending.append(source)
    result = {name: {"revision": revisions[name], "known": [], "used": []}
              for name in directories}
    for source in records:
        directory = (root / source).resolve().parent
        for repo, checkout in roots:
            if directory.is_relative_to(checkout.resolve()):
                relative = directory.relative_to(checkout.resolve()).as_posix()
                result[repo]["known"].append(relative)
                if source in active:
                    result[repo]["used"].append(relative)
                break
        else:
            raise ValueError(f"Package outside locked sources: {source}")
    for record in result.values():
        for key in ("known", "used"):
            if key in record:
                record[key] = sorted(set(record[key]))
    # Follow the board's DTS include closure, not similar device names.
    dts_directory = root / "target/linux/qualcommbe/dts"
    pending_dts = [dts_directory / "ipq5322-re-cs-08.dts"]
    used_dts = set()
    while pending_dts:
        path = pending_dts.pop()
        if path in used_dts or not path.is_file():
            continue
        used_dts.add(path)
        for included in re.findall(r'(?:#include|/include/)\s*"([^"]+)"', path.read_text()):
            candidate = path.parent / included
            if candidate.is_file():
                pending_dts.append(candidate)
    return {"version": 1, "sources": result,
            "dts": sorted(path.relative_to(root).as_posix() for path in used_dts)}


def relevant_path(repo, kind, path, coverage=None):
    parts = Path(path).parts
    if (parts[0] in {".github", "docs"} or Path(path).name in {"README", "LICENSE"}
            or Path(path).name.startswith(("README.", "LICENSE."))):
        return False
    if kind == "firmware" and re.fullmatch(
            r"package/boot/uboot-tools/uboot-envtools/files/qualcommbe_ipq(?!53xx)[0-9]+xx", path):
        return False
    if kind == "firmware" and path.startswith("target/linux/"):
        if len(parts) == 3:  # Shared build files such as target/linux/Makefile
            return True
        if not path.startswith(("target/linux/qualcommbe/", "target/linux/generic/")):
            return False
        if path.startswith("target/linux/qualcommbe/dts/") and coverage and coverage["dts"]:
            return path in coverage["dts"]
        match = re.match(r"target/linux/qualcommbe/(ipq\d+xx)/", path)
        if match and match[1] != "ipq53xx":
            return False
        if re.fullmatch(r"target/linux/qualcommbe/image/ipq\d+xx\.mk", path):
            return path.endswith("/ipq53xx.mk")
        return True
    record = (coverage or {}).get("sources", {}).get(repo)
    if not record:
        return True

    def within(directory):
        return directory == "." or path == directory or path.startswith(directory + "/")

    if any(within(directory) for directory in record["used"]):
        return True
    # Unknown/new packages and shared files rebuild conservatively.
    return not any(within(directory) for directory in record["known"])


def device_projection(text):
    """Keep shared image rules and the selected device's definition/inheritance."""
    blocks = dict(re.findall(r"(?ms)^define (Device/[^\n]+)\n(.*?)^endef\s*$", text))
    devices = set(re.findall(r"(?m)^TARGET_DEVICES\s*\+=\s*([\w-]+)\s*$", text))
    keep = {"Device/jdcloud_re-cs-08"}
    pending = list(keep)
    while pending:
        body = blocks.get(pending.pop(), "")
        if "Device/$(" in body:
            return text
        for name in re.findall(r"Device/[\w-]+", body):
            if name not in keep:
                keep.add(name)
                pending.append(name)
    def replace(match):
        name = match[1]
        return "" if name.removeprefix("Device/") in devices and name not in keep else match[0]
    projected = re.sub(r"(?ms)^define (Device/[^\n]+)\n.*?^endef[^\n]*\n?", replace, text)
    projected = re.sub(r"(?m)^TARGET_DEVICES\s*\+=\s*(?!jdcloud_re-cs-08\s*$)[\w-]+\s*$", "", projected)
    return "\n".join(line.rstrip() for line in projected.splitlines() if line.strip())



def needs_build(root, current, baseline):
    before = read_state(baseline / "source-state.txt")
    after = read_state(current)
    if before.keys() != after.keys() or before["recipe"] != after["recipe"]:
        return True
    coverage = json.loads((baseline / "source-coverage.json").read_text())
    for name, revision in after.items():
        if name == "recipe" or revision == before[name]:
            continue
        previous = before[name]
        record = coverage["sources"].get(name)
        if not record or record["revision"] != previous or not re.fullmatch(r"[0-9a-f]{40}", previous):
            return True
        directory = source_directory(root, name)
        git = ["git", "-C", str(directory)]
        if subprocess.run([*git, "cat-file", "-e", f"{previous}^{{commit}}"],
                          stderr=subprocess.DEVNULL).returncode:
            if subprocess.run([*git, "fetch", "--quiet", "--no-tags", "--depth=1", "origin", previous]).returncode:
                print(f"Previous revision of {name} unavailable; rebuilding", file=sys.stderr)
                return True
        paths = subprocess.check_output(
            [*git, "diff", "--no-renames", "--name-only", "-z", previous, revision, "--"], text=True
        ).split("\0")
        for path in filter(None, paths):
            if not relevant_path(name, "firmware" if name == "source" else "feed", path, coverage):
                continue
            if name == "source" and path == "target/linux/qualcommbe/image/ipq53xx.mk":
                try:
                    projections = [device_projection(subprocess.check_output(
                        [*git, "show", f"{sha}:{path}"], text=True, stderr=subprocess.DEVNULL))
                        for sha in (previous, revision)]
                except subprocess.CalledProcessError:
                    pass
                else:
                    if projections[0] == projections[1]:
                        continue
            print(f"Relevant change: {name}/{path}", file=sys.stderr)
            return True
    return False


if __name__ == "__main__":
    action, state, destination = sys.argv[1:]
    if action == "record":
        Path(destination).write_text(json.dumps(footprint(Path.cwd(), state), indent=2) + "\n")
    else:
        try:
            build = needs_build(Path.cwd(), state, Path(destination))
        except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
            print(f"Cannot verify previous build inputs: {error}; rebuilding", file=sys.stderr)
            build = True
        print("true" if build else "false")
