# GTNH-PBR-Merge

Tools that build one PBR override resource pack ("GTNH-PBR-Fixes") so that four PBR pack families work together on GT New Horizons 2.9.x with Modernity textures. The target is the Eclipse KuraEdit shader (OBS07 Chroma Patch) under Angelica, and Photonics NH reads the same maps.

**Install:** download `GTNH-PBR-Fixes-<version>.zip` from [Releases](https://github.com/Gorpokki/GTNH-PBR-Merge/releases), drop it into `.minecraft/resourcepacks/`, and enable it at the top of the list. It is an overlay: keep the source packs below installed and enabled under it. No Python needed; `tools/` is only for rebuilding.

Status: alpha. Built and checked on one GTNH instance, first on 2.9.2 (zero PBR load errors in the game log), then rebuilt for 2.9.3 with the Modernity-GTNH weekly of 2026-12-14.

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

The tools and the pack are licensed under GPL-3.0 (see `LICENSE`). The pack is built from:

| Source | License | Notice |
|---|---|---|
| Neon Horizons (S4mpsa) | GPL-3.0 | `LICENSE` |
| Kura's packs (KuramA-777) | GPL-3.0 (license file shipped in the packs) | `LICENSE` |
| Modernity-GTNH-LabPBR (ImgoodWK) | MIT | `LICENSES/Modernity-GTNH-LabPBR-MIT.txt` |
| Chisel (19 parquet textures in the pack) | GPL-2.0 or later | `LICENSES/Chisel-LICENSE.txt` |

The pack contains no other texture files. Its generated bump maps, colour-matched glow and trim maps are new maps computed from the brightness and colours of the textures you see in game (Modernity and mod textures); they do not reproduce those textures. Animation `.mcmeta` files copy each texture's frame timing so the maps animate in step.

## Credits

This pack is built from these projects. Thanks to their authors:

- [Neon Horizons](https://github.com/S4mpsa/NeonHorizons) by S4mpsa (GPL-3.0)
- [GTNH 2.9.X Shader Edits and PBR Packs](https://github.com/KuramA-777/GTNH-2.9.X-Shader-Edits-and-PBR-Packs) by KuramA-777
- [Modernity-GTNH-LabPBR](https://github.com/ImgoodWK/Modernity-GTNH-LabPBR) by ImgoodWK (MIT)
- [Modernity-GTNH](https://github.com/ModernityGTNH/Modernity-GTNH) by the ModernityGTNH team
- [Photonics NH](https://github.com/Summxx/PhotonicsNH) by Summxx (LGPL-3.0)
