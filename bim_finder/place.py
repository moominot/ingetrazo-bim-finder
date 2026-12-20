# SPDX-License-Identifier: GPL-3.0-or-later
"""From a downloaded file (or a .zip with one inside) to a component of the drawing, placed the way IngeTrazo places any
component: it follows the pointer, a click drops it, one undo step."""
from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from . import gltf_names
from .service import FORMATS, Details

MAX_UNPACKED, MAX_ENTRIES = 600 << 20, 2000
METRES = (1.0, 0.01, 0.001, 0.0254, 0.3048)


class ModelError(Exception):
    """``kind``: "format" (nothing in it IngeTrazo reads), "empty", "unsafe" (a .zip not to be unpacked), "dwg"."""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(detail or kind)
        self.kind = kind


@dataclass(frozen=True)
class Origin:
    """What is kept in the drawing with the component."""
    name: str
    brand: str = ""
    product: str = ""
    file: str = ""
    page: str = ""
    category: str = ""

    def data(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v}


def unpack(data: bytes, suffix: str, folder: Path) -> Path:
    """``data`` on disk inside ``folder`` (new and empty) -> the file to read. Any thread."""
    folder.mkdir(parents=True, exist_ok=True)
    if data[:4] != b"PK\x03\x04":
        if suffix not in FORMATS:
            raise ModelError("format")
        path = folder / ("model" + suffix)
        path.write_bytes(data)
        return path
    best = None
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as packed:
            entries = [e for e in packed.infolist() if not e.is_dir()]
            if len(entries) > MAX_ENTRIES or sum(e.file_size for e in entries) > MAX_UNPACKED:
                raise ModelError("unsafe")
            root = folder.resolve()
            for entry in entries:
                name = PurePosixPath(entry.filename.replace("\\", "/"))
                if name.parts[:1] == ("__MACOSX",) or name.name.startswith("."):
                    continue
                target = (root / name).resolve()
                if ":" in entry.filename or not target.is_relative_to(root):
                    raise ModelError("unsafe")           # it would be written elsewhere
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(packed.read(entry))   # (textures and .mtl beside the model are needed too)
                end = target.suffix.lower()
                if end in FORMATS:
                    rank = (end != suffix, list(FORMATS).index(end), -entry.file_size)
                    if best is None or rank < best[0]:
                        best = (rank, target)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError) as exc:      # damaged, with a password…
        raise ModelError("format", str(exc)) from exc
    if best is None:
        raise ModelError("format")
    return best[1]


def prepare(path: Path):
    """The slow part that touches no drawing -> what ``build`` wants. Any thread."""
    suffix = path.suffix.lower()
    if suffix == ".skp":
        from formats import skp
        return skp.parse_skp(path)
    if suffix in (".dxf", ".dwg"):
        from formats import dwg_bridge, dxf_in
        if suffix == ".dxf":
            return dxf_in.open_document(path)
        try:
            drawing = dwg_bridge.dwg_to_dxf(path)
        except dwg_bridge.DwgBridgeError as exc:
            raise ModelError("dwg", str(exc)) from exc
        try:
            return dxf_in.open_document(drawing)
        finally:
            dwg_bridge.discard_temp_dxf(drawing)
    return None


def unit(span: float, size, guess: float) -> float:
    """Metres per unit of a file that does not say it, ``span`` units across: the one that gives the size BIMobject declares
    (taken as millimetres, or else inches); ``guess`` when there is no size or none fits."""
    if size and span > 0:
        for declared in (max(size) * 0.001, max(size) * 0.0254):
            near = min(METRES, key=lambda m: abs(span * m / declared - 1))
            if abs(span * near / declared - 1) < 0.2:
                return near
    return guess


def _span(scene) -> float:
    """The longest side of the box round everything in ``scene``, in metres."""
    import numpy as np
    from core.group import placement_points
    parts = [np.array([(v.position.x(), v.position.y(), v.position.z()) for v in scene.mesh.vertices]).reshape(-1, 3)]
    parts += [np.asarray(placement_points(g)).reshape(-1, 3) for g in scene.groups]
    points = np.concatenate(parts)
    return float((points.max(axis=0) - points.min(axis=0)).max()) if len(points) else 0.0


def build(path: Path, ready, size=(), name: str = "") -> tuple[Path, float, bool]:
    """(the component's .igz, how big it is across, whether it has faces). On the main thread: it builds IngeTrazo's own
    geometry. ``name``: the object's, for the materials the file gives no name."""
    from core.scene import Scene
    from formats import igz
    suffix = path.suffix.lower()

    def load(scale: float = 1.0) -> Scene:
        scene = Scene()
        if suffix == ".skp":
            from formats import skp
            skp.apply_payload(scene, ready)
        elif suffix == ".glb":
            from formats import glb
            glb.load_glb(scene, path)
        elif suffix == ".dae":
            from formats import dae
            dae.load_dae(scene, path)
        elif suffix == ".obj":
            from formats import obj
            obj.load_obj(scene, path, scale=scale)
        elif suffix == ".stl":
            from formats import stl
            stl.load_stl(scene, path, scale=scale)
        else:
            from formats import dxf_in
            dxf_in.load_dxf(scene, path, scale=scale, doc=ready, name=path.stem)
        return scene

    if suffix in (".obj", ".stl"):
        scene = load()                                   # as if it were in metres, to see how big it is
        span = _span(scene)
        scale = unit(span, size, 0.001 if span > 2000 else 0.01 if span > 20 else 1.0)
        if scale != 1.0:
            scene = load(scale)
    elif suffix in (".dxf", ".dwg"):
        from formats.dxf_in import suggest_unit_scale
        scene = load(suggest_unit_scale(ready)[0] or 1.0)
    else:
        scene = load()
    across = _span(scene)
    if across <= 0:
        raise ModelError("empty")
    gltf_names.name_materials(scene, path, name or None)     # so that they can be chosen and edited
    target = path.with_name("component.igz")
    igz.save_scene(scene, target)
    return target, across, bool(scene.mesh.faces) or any(_faces(g) for g in scene.groups)


def show_box(tool, group) -> None:
    """The placement tool in hand shows the box ``group`` takes up. By itself it draws the first 2,000 edges of the model: one
    with more looked as if part of it were missing."""
    if group is None or getattr(tool, "_group", None) is not group or not hasattr(tool, "_bbox_segments"):
        return                                           # (another tool, or an IngeTrazo that does it another way)
    try:
        tool._segments = tool._bbox_segments(group) or tool._segments
    except Exception:  # noqa: BLE001 - only how it looks on the way
        pass


def _faces(group) -> bool:
    return bool(group.mesh.faces) or any(_faces(c) for c in group.children or ())


# -- what it is --------------------------------------------------------------------------------------------------------

#: Words of BIMobject's categories (in English) -> IFC class, for a product that does not say its own.
WORDS = (("sanitary", "IfcSanitaryTerminal"), ("lighting", "IfcLightFixture"), ("furniture", "IfcFurniture"),
         ("door", "IfcDoor"), ("window", "IfcWindow"), ("appliance", "IfcElectricAppliance"), ("stair", "IfcStair"))
OTHER_NAMES = {"furnishingelement": "IfcFurniture", "systemfurniture": "IfcSystemFurnitureElement",
               "wallstandardcase": "IfcWall", "doorstandardcase": "IfcDoor", "windowstandardcase": "IfcWindow",
               "doorstyle": "IfcDoor", "windowstyle": "IfcWindow"}


def ifc_class(details: Details) -> str:
    from core.bim import IFC_CLASSES
    bare = re.sub(r"[^a-z]", "", details.ifc.lower()).removeprefix("ifc")
    known = {c.lower().removeprefix("ifc"): c for c in IFC_CLASSES}
    for name in (bare, bare.removesuffix("type")):
        cls = known.get(name) or OTHER_NAMES.get(name)
        if cls in IFC_CLASSES:
            return cls
    words = details.category.lower()
    return next((c for w, c in WORDS if w in words and c in IFC_CLASSES), "IfcBuildingElementProxy")


def classify(scene, group, origin: Origin, key: str) -> str:
    """The object on the layer of its category, inside the folder «BIM objects» of the Layers panel -> the layer's name (""
    when it is hidden or locked: nothing new is put out of sight)."""
    from core import layers as L
    from .texts import tr
    folder = tr("BIM objects")
    name = origin.category or folder
    group.ext = {**(getattr(group, "ext", None) or {}), key: origin.data()}

    def ours(layer) -> bool:
        return layer.folder == folder or any(origin_of(g, key) and L.layer_of(g) == layer.name for g in scene.groups)

    layer = scene.layer(name)
    if layer is not None and name != folder and not ours(layer):     # the drawing's own, with the same name
        name = f"{folder} - {name}"
        layer = scene.layer(name)
    if layer is None:
        layer = L.Layer(name)
        scene.layers.append(layer)
        L.move_to_folder(scene, [name], folder)
    if not layer.visible or layer.locked:
        return ""
    L.assign_layer(group, name)
    return name


def finish(scene, group, origin: Origin, details: Details, key: str) -> str:
    """Name, BIM data and layer of the component in hand -> its layer."""
    from core import bim
    group.name = origin.name
    group.source = None                                  # (the download does not outlive the session: no «Reload»)
    bim.tag_group(group, ifc_class(details), " ".join(t for t in (origin.brand, origin.name) if t))
    return classify(scene, group, origin, key)


def origin_of(group, key: str) -> dict | None:
    data = (getattr(group, "ext", None) or {}).get(key)
    return data if isinstance(data, dict) and data.get("name") else None


def outliner_kind(group, key: str) -> dict | None:
    data = origin_of(group, key)
    if data is None:
        return None
    from .texts import tr
    return {"type": "BIM", "props": [(tr(label), str(data[k])) for label, k in
                                     (("Brand", "brand"), ("Category", "category"), ("File", "file")) if data.get(k)]}
