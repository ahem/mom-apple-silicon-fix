# What the patch changes

Target: `WorldCode.MeshCell.GetHeightAndMixerFor` in the Windows Unity Mono assembly `MoM_Data/Managed/Assembly-CSharp.dll`. The [supported hashes](../README.md#compatibility) are for the entire file, not just the method.

This method returns a vector containing height, mixer weight and distance. In the affected environment, the first component can be zero for off-centre samples even when the separate height accessor returns the expected value. A height of zero becomes −1 after subtracting 0.5 and multiplying by 2. The later terrain calculation clamps low results to −0.2.

## Binary layout of the tested build

- Assembly size: 2,804,224 bytes. MethodDef row: 5229.
- File offset of the method header: 375228. IL begins at 375240 and spans 172 bytes.
- The original computes distance after fetching height. The workaround computes distance first and saves it in local 5. The former value of that local, the constant 1.3, is loaded directly at its use site.
- The constructor still receives height, mixer and distance in the same order. No new instructions, local slots or assembly references are added.

The table gives half-open byte ranges relative to the IL start. Concatenating the original ranges in the listed order yields the corrected body.

| Original bytes | Purpose |
| --- | --- |
| [0,81) | Coordinate setup |
| [159,166) | Calculate magnitude |
| [86,88) | Store in local 5 |
| [88,97) | Begin UV scaling |
| [81,86) | Load 1.3 directly |
| [99,159) | Finish UV calculation and fetch mixer and height |
| [97,99) | Reload distance from local 5 |
| [166,172) | Construct and return the vector |

Exactly 78 byte positions differ. This is a version-specific instruction permutation, not a general IL rewriter. A different build requires new inspection and independent validation; never just replace the hash constants.

## Limits of the evidence

C10 is the name of the successful diagnostic experiment. The order change worked on the tested Apple Silicon system. The observations do not establish whether Mono, its JIT, Rosetta, or another component caused the discrepancy. No native instruction trace identified a specific register or compiler defect.
