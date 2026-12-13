# GTNH-PBR-Merge

Tools that build one PBR override resource pack ("GTNH-PBR-Fixes") so that four PBR pack families work together on GT New Horizons 2.9.x with Modernity textures. The target is the Eclipse KuraEdit shader (OBS07 Chroma Patch) under Angelica, and Photonics NH reads the same maps.

**This repository contains no textures or maps.** The tools read the packs you installed yourself and write the merged pack into your own `resourcepacks` folder. That keeps every source pack's license intact; see [Licensing](#licensing).

Status: alpha. The tools were developed and checked on one GTNH 2.9.2 instance.

## What you need

- Python 3.10+ with `numpy` and `Pillow`
- GTNH 2.9.x with Angelica and the Eclipse KuraEdit [OBS07 Chroma Patch] shader
- These packs in `resourcepacks` and enabled:
  - [Modernity-GTNH](https://github.com/ModernityGTNH/Modernity-GTNH) (32x, plus the add-ons you use)
  - [Modernity-GTNH-LabPBR](https://github.com/ImgoodWK/Modernity-GTNH-LabPBR) Full 1.0.0
  - [Neon Horizons](https://github.com/S4mpsa/NeonHorizons) v1.2: Neon.Modernity and Neon.Horizons
  - [Kura's packs](https://github.com/KuramA-777/GTNH-2.9.X-Shader-Edits-and-PBR-Packs): KuraNeon, KuraReflections, KuraBetterCoils, KuraNeonExtras
- An empty folder `resourcepacks/GTNH-PBR-Fixes` with a `pack.mcmeta`, enabled at the top of the list

## Terms

- **Texture**: the block picture (`block.png`).
- **Bump map** (normal map, `block_n.png`): surface direction per pixel. Blue holds ambient occlusion and alpha holds height.
- **Material map** (specular map, `block_s.png`), one setting per channel: red is smoothness, green is reflectance (230 and up means metal), blue is porosity or subsurface, alpha is glow (emission, 1-254).

## Design

The look is glossy and reflective (Neon style), with glow from every pack. Wood and stone stay matte. On mixed blocks only the metal part shines.

Each texture gets maps drawn for the art it actually shows. Modernity retextures most GregTech blocks but only about 38% of all mods' block textures, so the choice is made per texture:

- **Modernity art**: the Neon.Modernity material map, with smoothness matched to Neon.Horizons' gloss level. If none exists, the LabPBR map converted to Neon values.
- **Default art**: the Neon.Horizons map. If none exists, converted LabPBR, then Kura.
- **Kura's own art** (coils, extras): Kura's maps.

Tuning for Eclipse: Eclipse mixes a block's colour with its reflection, weighted by reflectance, and gives metal no base colour. So non-metal reflectance is compressed to 8-35%, rough metal becomes a reflective non-metal, and wood/stone smoothness is capped.

Glow is a union of every pack's emissive pixels. Kura's glow is carried onto Modernity textures by colour matching. Running coils, vending machine displays and the Algae Casing trim get hand-made maps. Textures without any bump map get one generated from their brightness. Every animated map gets its own `.mcmeta`, because Angelica animates a map only when it has one.

## Running

Each tool takes the path to `.minecraft`, except where noted. Run these from this folder with Python's `-I` flag:

| Step | Command | Does |
|---|---|---|
| 1 | `python -I tools/gloss_rebuild.py <.minecraft>` | material maps per texture, Eclipse tuning, glow union, animation |
| 2 | `python -I tools/kura_glow.py <.minecraft>` | Kura glow onto Modernity textures |
| 3 | `python -I tools/trim_fix.py <.minecraft>` | Algae Casing: brass trim glossy, wood matte |
| 4 | `python -I tools/coil_glow.py <KuraBetterCoils zip> <fix pack folder>` | glow layer for running coils |
| 5 | `python -I tools/vend_maps.py <vending machine mod jar> <fix pack folder>` | vending machine display glow |
| 6 | `python -I tools/gen_normals.py <.minecraft>` | bump maps where no pack has one |

Animated bump maps: start the game once, then pass the "Unable to parse metadata" names from the log (see `logcheck.py`) to `anim_fix.py` and `mcmeta_fix.py`. `regen_maps.py` and `fix_bad_normals.py` replace flat or broken bump maps. `sanity_all.py` and `pbr_audit.py` are checks.

Tuning knobs: `F0_LO`, `F0_HI` and `WOOD_SMOOTH_MAX` in `gloss_rebuild.py`; `MAX_DIST` in `kura_glow.py`.

Press F3+T in game to reload after a run.

## Licensing

The tools in this repository are licensed under GPL-3.0 (see `LICENSE`).

The pack they build is made from other people's work. It stays on your machine, and each source keeps its own license:

| Source | License |
|---|---|
| Neon Horizons (S4mpsa) | GPL-3.0 |
| Kura's packs (KuramA-777) | GPL-3.0 (license file shipped in the packs) |
| Modernity-GTNH-LabPBR (ImgoodWK) | MIT |
| Modernity-GTNH | mixed; its textures are mostly GPL-2.0 |
| Mod textures | their mods' licenses |

The generated bump maps, glow transfer and trim maps are computed from Modernity and mod textures. That is why this repository ships tools instead of the built pack.

## Credits

Neon Horizons by S4mpsa. GTNH shader edits and PBR packs by KuramA-777. Modernity-GTNH-LabPBR by ImgoodWK. Modernity-GTNH by the ModernityGTNH team. Eclipse by Merlin1809. Chroma Patch and Photonics NH by OBS07 (Summxx).
