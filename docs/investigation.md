# Why the map looked like water

The game identified hills and grassland correctly on click, but rendered an ocean. Switching from DXVK/MoltenVK to DXMT and then D3DMetal did not change the symptom. That made a single graphics backend less likely, but could not rule out a shared rendering problem.

## Separating water, texture selection and geometry

The Unity scene contains a separate water surface for each plane. Hiding those renderers in a test copy exposed sandy ground. Colouring the shore layers magenta and land layers green, cyan or orange showed magenta over nearly the entire visible map. The original diffuse arrays had 62 distinct layers at each of three resolutions.

Raising the land height maps to a constant 224 out of 255 exposed narrow green and cyan spikes near hex centres. Switching height storage from R8 to RGBA32 and supplying explicit terrain mixer masks did not remove them. Lowering World Quality made their bases wider, consistent with fewer triangles per hex.

## Evidence before GPU submission

Two older geometry caches from the original installation contained the following serialized vertex positions. We classified centres by comparing the X/Z coordinates to the nearest point on the hex grid (distance under 0.001 world units).

| Cache | Non-centre vertices | At the minimum elevation of −0.2 |
| --- | ---: | ---: |
| A | 1,107,760 | 1,107,760 |
| B | 1,089,600 | 1,089,600 |

The water surface was at local Y = −0.05. The geometry had already collapsed below it before rendering. An underlying plane at −0.2 may also explain the flickering white bands when water was hidden, but that was not separately verified.

## Runtime comparison

On the constant-height test map, replaying the height calculation on detached vertices reproduced the problem. A second probe compared direct texture access, bilinear filtering, the height accessor, and the combined height/mixer/distance result at corresponding coordinates.

| Test position | Direct height accessor | Combined height |
| --- | ---: | ---: |
| Centre | 0.8784314 | 0.8784314 |
| Adjacent vertex | 0.8784314 | 0 |
| Offset along X only | 0.8784314 | 0 |
| Offset along Z only | 0.8784314 | 0 |

The six centre measurements matched and all 18 off-centre measurements failed. These were repeated observations on three cells, not 24 independent worlds.

The [C10 workaround](technical-analysis.md) restored the original game assets and changed calculation order. In a new world, all 64 tested off-centre vertices near selected land centres matched their direct height samples and were above the floor. Visual testing also confirmed varied terrain in a separate Heroic installation without the logging probe. This does not establish the underlying runtime defect or guarantee every map, save, or hardware configuration.
