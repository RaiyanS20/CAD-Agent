# Firm defaults

The agent reads this file before it asks anything. Keep it up to date, and the agent will ask fewer questions.

- Project files only record where a project differs from this file.
- Items marked **(confirm)** were learned from one reference project. Check them and remove the marker.
- Engineers may edit this file. Commit changes so everyone gets them.

## Units and scale

- Drawings in mm, full size.
- Plans at 1:200 on A1 landscape, unless the architect's sheets suggest otherwise. Large residential sheets have used A0 at 1:40.

## Our layers

| Layer | Colour | Holds |
|---|---|---|
| `ELE SMALL POWER` | 7 | Sockets, isolators, floor boxes |
| `ELE LIGHTING` | 5 | Luminaires, switches, lighting circuits |
| `ELE RETICULATION` | 7 | Containment and sub-mains between boards |
| `ELE DB BOARDS` | 7 | Distribution boards and their labels |
| `ELE DATA` | 7 | Data and electronics points |

- All layers Continuous. New entities ByLayer.
- Review layers, colour 1, set not to plot: `Z-REVIEW-ARCH-CHANGES`, `Z-REVIEW-FLAGS`, `Z-REVIEW-PROPOSED`, `Z-REVIEW-FEEDBACK`.

## Background

- Default option: keep the architect's layer names, recoloured grey. **(confirm, or change the firm default to a single `ARCH-BG` layer)**
- Walls, columns and structure: colour 8. Everything else: colour 9.
- Entities ByLayer, block contents ByBlock, dimension colours ByBlock. Strip colour codes from multiline text.
- Keep the copy of the plan that the architect's floor plan sheets show. Erase other copies, schedules, site plans and details outside it.
- Remove: loose furniture, hatching (except wall hatches), landscaping, the title block, section markers, area tags and the architect's paper layouts.
- Keep: walls, doors, windows, columns, grids and bubbles, room names, levels, stairs, sanitaryware and fixed fittings.
- Design jobs: also keep benches, counters, sinks and furniture, on their own layer (`ARCH-BG-FURNITURE` or the architect's), so they can be switched off.
- A layer you don't recognise: keep it and grey it, and list it in the report.
- Flatten stray Z values on entities with a +Z extrusion.

## Symbols

- Use the blocks in `resources/blocks/` first.
- Small power: one block per mounting height, such as `SSO + 2EURO_460AFFL`, `SSO + 2EURO_1200AFFL` and `DSO_1200AFFL`. **(confirm the names once the library is filled)**
- The insertion point sits on the wall face, at the symbol's back edge. +Y points into the room. Rotate in 90 degree steps.
- A height that differs from the block's gets a leader note, such as "1100mm AFFL".
- Lighting: a type code above each symbol. L for point fittings, LN for linear fittings, PD for pendants.
- DBs: the `DB BOARD` block on `ELE DB BOARDS`, with its name as text beside it, named `<area>-DB`.

## Circuits

- Small power: a `MISC CIRCLE` bubble (attribute `REF`) on each outlet or group. No wiring lines. **(confirm)**
- Lighting: circuit lines as two-point bulged polylines from the switch to the fittings. **(confirm)**

## Reticulation

- At this firm, reticulation means containment and sub-mains between boards: cable baskets, wiring ducts, sleeves, manholes and DB feed notes, with a RETICULATION LEGEND table.

## Text and legends

- Notes Arial 125. DB labels Standard 150 to 200. Legend text 150 to 450. **(confirm)**
- Each service has a SYMBOL | QTY | DESCRIPTION legend, such as LIGHTING LEGEND, with numbered NOTES below.
- Count quantities from the drawing, per sheet. Ratings go in the description, never in QTY.

## Sheets and title block

- Sheet numbers: `<job no>-<service>-LYT-<floor>-<nn>`.
  - Services: 100 reticulation, 200 lighting, 300 small power, 500 electronics.
  - Floors: 00 site, 01 ground, 02 first.
- Title block: the firm's A1 landscape title block from the reference projects. Its fields are loose text. Edit them by position and say so in the report.
- Lock the plan viewports once their scale is set.

## Revisions and versions

- Architect revisions keep the architect's numbering, such as rev18 or Rev D.
- Our drafts are v1, v2 and so on. The final drawing after review is `<drawing>-ELEC-rev<X>.dwg`.
- Revision comparison: tolerance 5 mm, move search 2 000 mm, wall distance 300 mm, proposals for wall moves up to 1 000 mm, raster zoning with 100 mm cells and a 500 mm buffer.

## Outputs

- PDFs only when asked.
- Block counts for the BOQ go in the report.

## Default mode

- First job on a project: careful mode.
- Later jobs on the same project: quick mode, unless the engineer says otherwise.
