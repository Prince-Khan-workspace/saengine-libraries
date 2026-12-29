# SAEngine: Structural Analysis Engine
# Copyright (C) 2026 SAEngine contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Libraries' JSON-RPC methods (registered by :mod:`saengine.rpc.host`).

- ``section/analyse`` ``{text, materialsText?, projectRoot?, capacity?, surface?,
  momentCurvature?, contourAt?}`` -> a designed section's properties, interaction diagrams,
  P-Mx-My surface, moment-curvature curve and M-M contour (Section Designer)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from saengine.jsonable import finite
from saengine.rpc.common import register_steel_sections_table
from saengine.rpc.shared import _first_line, _read_text


def library_material_summary(
    project_root: str, *, fc: float = 28.0, mix_ratio: str = "1:2:4"
) -> dict[str, Any]:
    """Project material properties, concrete modulus/rupture, nominal mix, plausibility and code bar sizes."""
    from saengine.codes import bars
    from saengine.codes.report_clauses import in_force
    from saengine.library import materials as mat_lib

    root = Path(project_root)
    mat_text = _read_text(root / "03 Materials/materials.json")
    problems: list[str] = []
    notes: list[str] = []
    try:
        with in_force(root) as pack_problems:
            problems.extend(pack_problems)
            rows: list[dict[str, Any]] = []
            if mat_text:
                lib = mat_lib.MaterialLibrary.model_validate_json(mat_text)
                for m in lib.materials:
                    plaus = mat_lib.plausibility(m)
                    fc_val = float(m.concrete.fc) if m.concrete is not None else None
                    rows.append(
                        {
                            "id": m.id,
                            "category": m.category,
                            "name": m.name or m.id,
                            "density": m.mechanical.density,
                            "e": m.mechanical.E,
                            "nu": m.mechanical.nu,
                            "fc": fc_val,
                            "fy": float(m.steel.fy) if m.steel else None,
                            "ecCalc": round(mat_lib.concrete_modulus(fc_val), 1)
                            if fc_val
                            else None,
                            "frCalc": round(mat_lib.modulus_of_rupture(fc_val), 2)
                            if fc_val
                            else None,
                            "warnings": "; ".join(f"{w[0]}: {w[1]}" for w in plaus)
                            if plaus
                            else "OK",
                        }
                    )
            else:
                notes.append("03 Materials/materials.json not found.")

            fc_in = max(1.0, float(fc))
            ratio_parts = [float(p) for p in mix_ratio.replace(",", ":").split(":") if p.strip()]
            mix_fc = mat_lib.nominal_mix_strength(ratio_parts) if len(ratio_parts) == 3 else None
            bar_masses = bars.pack_bar_masses()
            bar_rows = [
                {"diameterMm": d, "massKgPerM": mass} for d, mass in sorted(bar_masses.items())
            ]
            return finite(
                {
                    "materials": rows,
                    "calculator": {
                        "fc": fc_in,
                        "ecMpa": round(mat_lib.concrete_modulus(fc_in), 1),
                        "frMpa": round(mat_lib.modulus_of_rupture(fc_in), 2),
                        "mixRatio": mix_ratio,
                        "nominalMixFc": round(mix_fc, 1) if mix_fc is not None else None,
                    },
                    "barSizes": bar_rows,
                    "notes": notes,
                    "problems": problems,
                }
            )
    except Exception as error:  # noqa: BLE001
        return {"materials": [], "barSizes": [], "notes": notes, "problems": [_first_line(error)]}


def library_object_sections(project_root: str) -> dict[str, Any]:
    """Geometric section properties and stiffness modifiers for every object type (and member overrides)."""
    from saengine.library import modifiers, sections
    from saengine.library.floorplan import FloorPlan
    from saengine.library.objects import ObjectLibrary

    root = Path(project_root)
    obj_text = _read_text(root / "04 Objects/objects.json")
    fp_text = _read_text(root / "05 Floor Plan/floor-plan.json")
    notes: list[str] = []
    problems: list[str] = []
    if not obj_text:
        return {
            "objects": [],
            "modifiers": [],
            "notes": ["04 Objects/objects.json not found."],
            "problems": [],
        }
    try:
        lib = ObjectLibrary.model_validate_json(obj_text)
        obj_map = {o.id: o for o in lib.objects}
        obj_rows: list[dict[str, Any]] = []
        mod_rows: list[dict[str, Any]] = []
        for obj in lib.objects:
            prof = getattr(obj, "profile", None)
            props: dict[str, Any] = {}
            if prof is not None:
                try:
                    sp = sections.section_properties(prof)
                    props = {
                        "areaMm2": round(sp.area, 1),
                        "ixMm4": round(sp.ix, 1),
                        "iyMm4": round(sp.iy, 1),
                        "jMm4": round(sp.j, 1),
                        "rxMm": round(sp.rx, 1),
                        "ryMm": round(sp.ry, 1),
                        "zxMm3": round(sp.zx, 1),
                        "zyMm3": round(sp.zy, 1),
                    }
                except Exception as exc:  # noqa: BLE001
                    notes.append(f"{obj.id}: section properties skipped ({_first_line(exc)})")
            mods = modifiers.modifiers_of(obj)
            obj_rows.append(
                {
                    "id": obj.id,
                    "kind": obj.kind,
                    "material": getattr(obj, "material", "") or "",
                    "shape": getattr(prof, "shape", "") if prof else "",
                    **props,
                    "modifiersCount": len(mods),
                }
            )
            if mods:
                mod_rows.append(
                    {
                        "target": obj.id,
                        "scope": "Object Type",
                        "kind": obj.kind,
                        **{k: v for k, v in mods.items()},
                    }
                )

        if fp_text:
            try:
                fp = FloorPlan.model_validate_json(fp_text)
                for member in [*fp.beams, *fp.columns, *fp.walls, *fp.slabs]:
                    otype = obj_map.get(member.type)
                    resolved = modifiers.resolve_modifiers(member, otype)
                    if resolved:
                        mod_rows.append(
                            {
                                "target": member.id,
                                "scope": "Member",
                                "kind": member.type,
                                **{k: f"{v} ({src})" for k, (v, src) in resolved.items()},
                            }
                        )
            except Exception as exc:  # noqa: BLE001
                notes.append(f"Floor plan modifiers skipped: {_first_line(exc)}")

        return finite(
            {"objects": obj_rows, "modifiers": mod_rows, "notes": notes, "problems": problems}
        )
    except Exception as error:  # noqa: BLE001
        return {"objects": [], "modifiers": [], "notes": notes, "problems": [_first_line(error)]}


def library_designed_sections(
    project_root: str,
    *,
    section_id: str | None = None,
    capacity: bool = True,
    moment_curvature: bool = False,
    axial_kn: float = 0.0,
) -> dict[str, Any]:
    """List designed sections (`04 Objects/sections/*.json`) and optionally run fibre capacity/M-κ."""
    from saengine.library import section_designer as sd
    from saengine.library.materials import MaterialLibrary

    root = Path(project_root)
    mat_text = _read_text(root / "03 Materials/materials.json")
    notes: list[str] = []
    problems: list[str] = []
    try:
        ids = sd.list_sections(root)
        materials = MaterialLibrary.model_validate_json(mat_text) if mat_text else MaterialLibrary()
        inventory: list[dict[str, Any]] = []
        for sid in ids:
            sec = sd.load_section(root, sid)
            g_probs = sd.geometry_problems(sec)
            props = None
            if not g_probs:
                try:
                    sp = sd.properties(sec, materials)
                    props = {
                        "area": round(sp.area, 1),
                        "ix": round(sp.ix, 1),
                        "iy": round(sp.iy, 1),
                    }
                except Exception as exc:  # noqa: BLE001
                    g_probs = [_first_line(exc)]
            inventory.append(
                {
                    "id": sid,
                    "regions": len(sec.regions),
                    "bars": len(sec.bars),
                    "areaMm2": props["area"] if props else None,
                    "ixMm4": props["ix"] if props else None,
                    "iyMm4": props["iy"] if props else None,
                    "status": "Fail" if g_probs else "Pass",
                    "note": "; ".join(g_probs) if g_probs else "OK",
                }
            )

        target = section_id if section_id and section_id in ids else (ids[0] if ids else None)
        analysis: dict[str, Any] | None = None
        if target:
            sec_text = _read_text(sd.section_path(root, target))
            if sec_text:
                mc_req = {"axial": float(axial_kn) * 1e3} if moment_curvature else None
                analysis = sd.analyse(
                    sec_text,
                    mat_text,
                    root,
                    capacity=bool(capacity),
                    moment_curvature=mc_req,
                )
        elif not ids:
            notes.append(
                "No designed sections found in 04 Objects/sections/. Use Section Designer to create one."
            )

        return finite(
            {
                "availableSections": ids,
                "sectionId": target,
                "sections": inventory,
                "analysis": analysis,
                "notes": notes,
                "problems": problems,
            }
        )
    except Exception as error:  # noqa: BLE001
        return {
            "availableSections": [],
            "sectionId": section_id,
            "sections": [],
            "analysis": None,
            "notes": notes,
            "problems": [_first_line(error)],
        }


def library_sheet_piles(*, shape: str | None = None) -> dict[str, Any]:
    """Steel sheet pile section catalogue (U and Z sections)."""
    from saengine.library import sheet_piles

    rows = [
        {
            "name": s.name,
            "shape": s.shape,
            "widthMm": s.width,
            "heightMm": s.height,
            "wCm3PerM": s.W,
            "iCm4PerM": s.I,
            "massKgPerM2": s.mass,
            "nominal": s.nominal,
        }
        for s in sheet_piles.SECTIONS
        if not shape or shape == "all" or s.shape.upper() == shape.upper()
    ]
    return finite({"sections": rows, "problems": []})


def library_arch_types(project_root: str, *, category: str | None = None) -> dict[str, Any]:
    """Architectural types library and parametric component starter catalogue / schedule."""
    from saengine.library import architecture as arch_lib
    from saengine.library import components, types_library

    root = Path(project_root)
    arch_text = _read_text(root / arch_lib.ARCHITECTURE_FILE)
    notes: list[str] = []
    try:
        arch = arch_lib.parse(arch_text)
        cat = category if category and category != "all" else None
        types = types_library.list_types(arch, cat)  # type: ignore[arg-type]
        starter = [c.model_dump(mode="json") for c in components.starter_component_types()]
        sched = components.component_schedule(arch)
        if not arch_text:
            notes.append(
                "05 Floor Plan/architecture.json not found; showing starter types and components."
            )
        return finite(
            {
                "types": types,
                "starterComponents": starter,
                "componentSchedule": sched,
                "notes": notes,
                "problems": [],
            }
        )
    except Exception as error:  # noqa: BLE001
        return {
            "types": [],
            "starterComponents": [],
            "componentSchedule": {},
            "notes": notes,
            "problems": [_first_line(error)],
        }


def library_validate_all(project_root: str) -> dict[str, Any]:
    """Validate 03 Materials and 04 Objects together (references, coverage warnings, code pack rules)."""
    from saengine.library.check import check_library

    root = Path(project_root)
    mat_text = _read_text(root / "03 Materials/materials.json")
    obj_text = _read_text(root / "04 Objects/objects.json")
    set_text = _read_text(root / "02 Project Settings/project-settings.json")
    rows: list[dict[str, Any]] = []
    notes: list[str] = []
    try:
        if mat_text:
            for p in check_library("materials", mat_text, None, set_text):
                sev = "Warning" if p.get("severity") == "warning" else "Error"
                rows.append(
                    {
                        "file": "03 Materials",
                        "index": p.get("index"),
                        "path": p.get("path", ""),
                        "message": p.get("message", ""),
                        "severity": sev,
                    }
                )
        else:
            notes.append("03 Materials/materials.json not found.")
        if obj_text:
            for p in check_library("objects", obj_text, mat_text, set_text):
                sev = "Warning" if p.get("severity") == "warning" else "Error"
                rows.append(
                    {
                        "file": "04 Objects",
                        "index": p.get("index"),
                        "path": p.get("path", ""),
                        "message": p.get("message", ""),
                        "severity": sev,
                    }
                )
        else:
            notes.append("04 Objects/objects.json not found.")
        return finite({"findings": rows, "notes": notes, "problems": []})
    except Exception as error:  # noqa: BLE001
        return {"findings": [], "notes": notes, "problems": [_first_line(error)]}


def register(server: Any) -> None:
    """Adds Libraries' methods."""
    from saengine.rpc.host import _in_worker, _plain

    register_steel_sections_table(server)

    @_in_worker
    def _section_analyse_worker(params: Any) -> dict[str, Any]:
        from saengine.library.section_designer import analyse

        args = _plain(params)
        return analyse(
            args["text"],
            args.get("materialsText"),
            args.get("projectRoot"),
            capacity=args.get("capacity", True),
            surface=args.get("surface", False),
            moment_curvature=args.get("momentCurvature"),
            contour_at=args.get("contourAt"),
        )

    @server.feature("section/analyse")
    async def _section_analyse(params: Any) -> dict[str, Any]:
        # The first imports of numpy, sectionproperties and concreteproperties are not safe from
        # two threads at once (numpy's C extension half-initialised): done here, on the server's
        # thread, before the analysis goes to a worker.
        import concreteproperties.concrete_section  # noqa: F401
        import sectionproperties.analysis.section  # noqa: F401

        import saengine.library.section_designer  # noqa: F401

        return await _section_analyse_worker(params)

    @server.feature("library/materialSummary")
    def _library_material_summary(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return library_material_summary(
            args["projectRoot"],
            fc=float(args.get("fc") or 28.0),
            mix_ratio=str(args.get("mixRatio") or "1:2:4"),
        )

    @server.feature("library/objectSections")
    @_in_worker
    def _library_object_sections(params: Any) -> dict[str, Any]:
        return library_object_sections(_plain(params)["projectRoot"])

    @server.feature("library/designedSections")
    async def _library_designed_sections(params: Any) -> dict[str, Any]:
        import concreteproperties.concrete_section  # noqa: F401
        import sectionproperties.analysis.section  # noqa: F401

        import saengine.library.section_designer  # noqa: F401

        def run(p: Any) -> dict[str, Any]:
            args = _plain(p)
            return library_designed_sections(
                args["projectRoot"],
                section_id=args.get("sectionId"),
                capacity=args.get("capacity") is not False,
                moment_curvature=bool(args.get("momentCurvature")),
                axial_kn=float(args.get("axialKn") or 0.0),
            )

        return await _in_worker(run)(params)

    @server.feature("library/sheetPiles")
    def _library_sheet_piles(params: Any) -> dict[str, Any]:
        args = _plain(params) or {}
        return library_sheet_piles(shape=args.get("shape"))

    @server.feature("library/archTypes")
    def _library_arch_types(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return library_arch_types(args["projectRoot"], category=args.get("category"))

    @server.feature("library/validateAll")
    def _library_validate_all(params: Any) -> dict[str, Any]:
        return library_validate_all(_plain(params)["projectRoot"])
