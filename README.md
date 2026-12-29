# SAEngine Libraries

The engineer defines the materials and object types of a project here: concrete, rebar, steel, masonry and other materials, and the beam, column, slab, wall, stair, footing and pile types that use them. The section designer draws general cross-sections and gives their properties and capacity curves. Members in the floor plan and the building model refer to types from this library.

> **Status: first export, 0.1.0.** This repository holds the code of SAEngine Libraries: its Python modules, its screens, its tests and its program definition; the history of its files comes from [saengine](https://github.com/Prince-Khan-workspace/saengine), at commit `4f87f7a1925b`. Exported files are edited there and arrive here with the next export; this repository's own files are described in [AGENTS.md](AGENTS.md).

## Tabs

| Tab | What is on it |
| --- | --- |
| **Materials** | The material list and form, and the concrete, masonry and timber, steel, compliance, test data and mapping tools. |
| **Sections** | Rectangular, circular, hollow, I, T, angle and channel profiles, the steel section catalogue, and the effective and composite section tools. |
| **Objects** | Object types by kind with their reinforcement, modifiers and design overwrites, assignment and purge tools, and the rebar, wall and slab, bolt and weld and library check tools. |
| **Section Designer** | The section canvas, shapes and bar layout, section properties, interaction and moment-curvature curves, DXF export and saving a section as a type. |

## What the code already does

These exist in the single app today and move here.

- Defines materials with mechanical, concrete, steel, masonry, timber, aluminium and glass properties, mixes and a recorded source. ([materials.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/materials.py))
- Defines object types with a material, profile, reinforcement, stiffness modifiers and design overwrites. ([objects.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/objects.py))
- Edits materials and object types in a list and form view with units, checks and undo. ([libraryEditor.ts](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineLibrary/browser/libraryEditor.ts))
- Draws general cross-sections with bars in the Section Designer and saves them in the project. ([sectionDesignerEditor.ts](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineLibrary/browser/sectionDesignerEditor.ts))
- Computes moment-curvature curves of designed sections, and plastic interaction curves of sections without concrete, by fibre integration. ([section_capacity.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/section_capacity.py))
- Provides a table of rolled and hollow steel sections with properties computed from their dimensions. ([steel_sections.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/steel_sections.py))
- Offers concrete tools for trial mixes, water-cement ratio, durability limits and cube and cylinder test acceptance. ([materials_concrete.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/features/materials_concrete.py))
- Offers rebar tools for bar sizes, hooks, anchorage and lap lengths, cut lists and bar bending schedules. ([objects_rebar.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/features/objects_rebar.py))
- Offers bolt, weld and anchor tools for joint checks. ([objects_bolts_welds.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/features/objects_bolts_welds.py))

## Project files

**Edits or publishes**

- 03 Materials/materials.json
- 04 Objects/objects.json
- 04 Objects/sections/&lt;id>.json (designed sections)
- 03 Materials/exports/ and 04 Objects/exports/ (schedules, mappings and test records)

**Reads, never edits**

| What | From |
| --- | --- |
| Active code pack, exposure and code values in 02 Project Settings/project-settings.json | [SAEngine Codes](https://github.com/Prince-Khan-workspace/saengine-codes) |
| Members and their type references in 05 Floor Plan/floor-plan.json, for assignment and purge tools | [SAEngine Floor Plan](https://github.com/Prince-Khan-workspace/saengine-floorplan) |
| Elements in 06 BIM/bim.json, for usage counts and material tools | [SAEngine 3D BIM](https://github.com/Prince-Khan-workspace/saengine-bim) |
| Quantities in 10 BOQ/boq.json, for the sampling, compliance and check tools | [SAEngine BOQ](https://github.com/Prince-Khan-workspace/saengine-boq) |
| Planned: the published bar bending schedule, for the rebar tools that need the bars of the whole project | [SAEngine Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings) |
| Material, object and section data models and the steel section table | [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core) |

## The work, in order

1. Move report.clauses, the material densities and the carbon factor reader into the core.
2. Split the bar bending and detailing rules from the drawing code and place them in the shared calculations. Change the rebar tools that need the whole project's bars to read a published bar schedule.
3. Move the concrete, steel, masonry, timber and connection rule functions into the shared calculations, with their tests.
4. Keep the material, object and section data models in [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core), because analysis, design and drawings all parse them, and remove their own imports of design code.
5. Separate the library and section designer editors from the saengineLibrary contribution. Move the form and JSON editor base classes, which the BOQ, report and special structure editors also import, and the chart and SVG helpers borrowed from the FEM and Soil contributions into [SAEngine Shell](https://github.com/Prince-Khan-workspace/saengine-shell).
6. Make this program the only writer of objects.json: reinforcement proposals from FEM, sections edited in the floor plan workbook and types from imported models are published as proposals and applied here through the project store.
7. Build the program with its own ribbon and installer, and run the material, object and section tests in this repository.

## Done when

- [ ] Materials, object types and designed sections can be created, edited and saved with no other SAEngine program installed.
- [ ] The import check reports no import from the materials and objects modules into another program.
- [ ] Section properties and capacity curves of the section tests match those of the single app.
- [ ] A changed column size appears in an open Floor Plan window through the project store.

## What has to be untangled first

41 imports in this program's code reach into another program today.

| With | Imports | Repair |
| --- | ---: | --- |
| [SAEngine FEM](https://github.com/Prince-Khan-workspace/saengine-fem) (design.*) | 21 | Move the member and connection rule functions these tools call into the structural calculations of [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core): concrete section and detailing rules, bars, torsion, walls, anchors, steel connections, fatigue, steel seismic rules, masonry and timber. |
| [SAEngine Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings) (report.clauses, drawings.bbs, drawings.detailing) | 18 | Thirteen are report.clauses, which moves into the core. The other five use bar shapes, hooks, laps and lengths, which move into the shared calculations. The rebar tools that build the bar schedule of the whole project read the schedule that Drawings publishes instead. |
| [SAEngine BOQ](https://github.com/Prince-Khan-workspace/saengine-boq) (boq.costing, boq.quantities) | 2 | Move the cement, sand and stone densities and the carbon factor reader with its default data into [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core), so BOQ and Libraries use one source. |

<details>
<summary>Code that moves in</summary>

| Path in the single app | What |
| --- | --- |
| `python/src/saengine/features/materials_*.py` | Ribbon functions for materials, concrete, steel, masonry, tests, compliance and mapping |
| `python/src/saengine/features/objects_*.py` | Ribbon functions for object types, sections, rebar, walls, bolts and welds, checks and the section designer |
| [`workbench/src/vs/workbench/contrib/saengineLibrary/browser/libraryEditor.ts`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineLibrary/browser/libraryEditor.ts) | Materials and object types editor |
| [`workbench/src/vs/workbench/contrib/saengineLibrary/browser/libraryDataPanels.contribution.ts`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineLibrary/browser/libraryDataPanels.contribution.ts) | Data panels for materials, designed sections, section capacity and the steel catalogue |
| [`workbench/src/vs/workbench/contrib/saengineLibrary/browser/sectionDesignerEditor.ts`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineLibrary/browser/sectionDesignerEditor.ts) | Section Designer editor, with its input, model and contribution files beside it |
| [`python/tests/features_known_answers/test_materials.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/tests/features_known_answers/test_materials.py) | Known-answer tests of the material tools |
| [`python/tests/features_known_answers/test_objects.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/tests/features_known_answers/test_objects.py) | Known-answer tests of the object type tools |
| [`docs/manual/03-materials.md`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/docs/manual/03-materials.md) | User manual chapter on materials |
| [`docs/manual/04-objects.md`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/docs/manual/04-objects.md) | User manual chapter on object types |

</details>

## Not here

- The Python data models of materials, object types and sections (python/src/saengine/library): in [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core)
- Placing members on the plan: in [SAEngine Floor Plan](https://github.com/Prince-Khan-workspace/saengine-floorplan)
- Reinforcement design from analysis results: in [SAEngine FEM](https://github.com/Prince-Khan-workspace/saengine-fem)
- Bar bending schedules of the whole building and detail sheets: in [SAEngine Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings)
- Rates and cost totals: in [SAEngine BOQ](https://github.com/Prince-Khan-workspace/saengine-boq)
- Wall, door, window and room types of the architecture: in [SAEngine Floor Plan](https://github.com/Prince-Khan-workspace/saengine-floorplan)

## The suite

| | |
| --- | --- |
| Shared | [Core](https://github.com/Prince-Khan-workspace/saengine-core) · [Shell](https://github.com/Prince-Khan-workspace/saengine-shell) |
| Hub | [Hub](https://github.com/Prince-Khan-workspace/saengine-hub) |
| Setup | [Soil](https://github.com/Prince-Khan-workspace/saengine-soil) · [Codes](https://github.com/Prince-Khan-workspace/saengine-codes) · **Libraries** |
| Modeling | [Floor Plan](https://github.com/Prince-Khan-workspace/saengine-floorplan) · [3D BIM](https://github.com/Prince-Khan-workspace/saengine-bim) |
| MEP | [Plumbing](https://github.com/Prince-Khan-workspace/saengine-plumbing) · [HVAC](https://github.com/Prince-Khan-workspace/saengine-hvac) · [Electrical](https://github.com/Prince-Khan-workspace/saengine-electrical) · [Fire](https://github.com/Prince-Khan-workspace/saengine-fire) · [Coordination](https://github.com/Prince-Khan-workspace/saengine-coordination) |
| Analysis | [FEM](https://github.com/Prince-Khan-workspace/saengine-fem) · [Substructure](https://github.com/Prince-Khan-workspace/saengine-substructure) |
| Deliverables | [BOQ](https://github.com/Prince-Khan-workspace/saengine-boq) · [Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings) |

The programs install and run separately. They work on the same project folder.

## Licence

AGPL-3.0. See [LICENSE](LICENSE).
