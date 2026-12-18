# GTNH-PBR-Fixes

A merge pack that makes four PBR pack families work together on GTNH 2.9.2 with Modernity textures, under the Eclipse KuraEdit (Chroma Patch) shader in Angelica. Photonics NH reads the same maps.

It overrides files only. It edits no mod and no shader pack. Keep it at the top of the resource pack list.

## Terms

- **Texture**: the block picture (`block.png`).
- **Bump map** (normal map, `block_n.png`): surface direction per pixel. Blue holds ambient occlusion and alpha holds height.
- **Material map** (specular map, `block_s.png`), one setting per channel: red is smoothness, green is reflectance (230 and up means metal), blue is porosity or subsurface, alpha is glow (emission, 1-254).

## Source packs

| Pack | Drawn for | Gives |
|---|---|---|
| Modernity-GTNH-LabPBR-Full 1.0.0 | Modernity textures | bump maps for nearly everything, matte material maps, some glow |
| Neon.Modernity v1.2 (plant maps removed) | Modernity textures | glossy material maps, some glow, no bump maps |
| Neon.Horizons v1.2 (plant maps removed) | default GT textures | glossy material maps, some glow, no bump maps |
| Kura packs (KuraNeon, KuraReflections, KuraNeonExtras, KuraBetterCoils) | default GT textures (Extras and BetterCoils ship their own art) | Neon tuned down for Eclipse, extra glow, coil art |

Modernity retextures 83% of GregTech block textures but only 38% of all mods' block textures. The rest keep default art, so each texture needs maps drawn for whichever art it actually shows.

## Design language

Glossy and reflective (Neon style), with glow from every pack. Wood, stone and similar materials stay matte. On mixed blocks only the metal part shines (for example the brass trim on the Algae Casing).

## What the pack does

### 1. Material maps, chosen per texture by the art it shows
- **Modernity art**: the Neon.Modernity map, with its smoothness matched to Neon.Horizons' gloss level for the same block. If there is none, the LabPBR map converted to Neon values (a lookup learned from blocks that both packs cover).
- **Default art**: the Neon.Horizons map. If there is none, converted LabPBR, then Kura.
- **Kura's own art**: Kura's map, unchanged.
- 2,642 textures that no pack maps keep maps from earlier passes (filler material taken from the lower pack).

### 2. Tuning for Eclipse
Eclipse mixes a block's colour with its reflection, weighted by reflectance, and gives metal no base colour at all. Neon's raw values therefore made blocks dark indoors. So:
- Non-metal reflectance 100-229 is compressed to 20-90 (8-35%).
- Rough metal (LabPBR marks about 4,700 textures this way) becomes a reflective non-metal.
- Smoothness on wood, log, plank, stone, dirt and similar names is capped at 60.
- Subsurface pixels (plants) are left as LabPBR made them.

### 3. Glow
- Glow is a union: emissive pixels from LabPBR (any art) and from Kura (default art only) are merged into the chosen map.
- Kura's glow is carried onto 69 Modernity textures that had no glow from any Modernity-side pack, matched by colour. Examples: AE2 energy cells and wireless parts, Remote IO, some end-game casings.
- Hand-made maps: running-coil glow layers (`MACHINE_COIL_*_FOREGROUND`, 28 maps), vending machine displays (9) and Algae Casing brass trim (2).

### 4. Bump maps
- LabPBR's and Kura's bump maps are used as they are.
- 5,078 textures that had a material map but no bump map (mostly Neon-only default-art blocks) get one generated from the texture's brightness.
- Earlier passes replaced 721 flat bump maps and 25 broken Kura ones the same way, and swapped 8 Kura bump maps that sat on Modernity art for LabPBR's.

### 5. Animation
Angelica animates a map only when the map has its own `.mcmeta`. Every animated map is re-laid to the texture's frame count and carries a copy of the texture's effective `.mcmeta`, with `width` and `height` removed (Angelica misreads them). This removed about 2,567 "Unable to parse metadata" load errors.

### 6. Textures
13 default textures are restored where only default-art maps exist for them.

## Rebuilding

The generator scripts are in `claude-archive/pbr-tools` in the instance. After any resource pack or mod update, run them in this order: `gloss_rebuild.py`, `kura_glow.py`, `trim_fix.py`, `gen_normals.py`. Each takes the `.minecraft` path. Tuning knobs: `F0_LO`, `F0_HI` and `WOOD_SMOOTH_MAX` in `gloss_rebuild.py`. Backups of every earlier state are zipped in `claude-archive`.

## Known limits

- Material class comes from texture names (wood, stone and so on), so a few blocks may be misjudged.
- Generated bump maps are approximations from brightness, not hand-drawn.
- Some file names are lowercase. That works only because Windows ignores case; zipping the pack would need real-case paths.
