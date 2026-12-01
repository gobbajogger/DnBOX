# FITTAB staging layout — independent review

**GO for staging** at `stage.py` SHA-256 `2164df11f92af7ab38423a5f4b32ea3fe730e1ce8b1954911eafe2eb57dd8325`.

The focused diff against `7219e53f4f7f3e3a732a64b1e6a1f49ae11f2f0c` resolves a real fixture mismatch: the current native recipe generates a **4,864-byte FITTAB embedded and encrypted at flash offset `0x9bc00`**, while the former fixture required a separate 4,096-byte image at `0xfe000`. No blocking finding was identified. The complete [receipt](fit-layout-review.json) records source/input hashes, executed command arrays, outputs and negative controls.

This is Python packaging and source verification only. **No native guest, compiler, device, audio or performance test ran.** The earlier [fixture-review-receipt.json](fixture-review-receipt.json) is preserved unchanged at SHA-256 `1d199362a17d4bc2cd58d2009c60e43485465bc6b031ea54d2f569ce48fe40f7`; its historical stage hash is not relabeled as the new implementation.

## Scope and implementation check

Only `docs/engineering-delivery/synth-one-realtime-handoff/fixture/stage.py` changed in the reviewed diff. The revised code:

- Keeps the existing exact 8,192-byte XDATA copy.
- For a generated FITTAB whose length is `APP_FITTAB_SIZE`, reads the package's actual SFC key, decodes a temporary copy of its embedded table and requires byte equality with the generated image.
- Leaves the protected package bytes untouched in this embedded mode; it does not copy the plaintext table into the legacy external sector.
- Retains the previous exact 4,096-byte external-sector copy for the legacy branch, and rejects other lengths.
- Records the table SHA-256, layout mode and absolute flash offset in the stage manifest.

The current format constants define the table as `[0x9bc00, 0x9cf00)`, exactly 4,864 bytes, within the protected `[0, 0x9d000)` image and immediately before the slot-map record. The slice decoder's base `0x4000 - fittab_offset` preserves the original app-relative SFC address. Both its starting offset and length respect the transform's block alignment. The existing later project/object, XDATA, factory-pack and sample writes do not overlap this region.

## Actual Elite and Pro checks

Both native output sets identify production source `a75116c5f96cbd975feb18aff89a18f3b29e4041`; the review identifies their exact bytes independently of the newer fixture/documentation commit.

| Native input | Package SHA-256 | Result |
| --- | --- | --- |
| Elite | `f3ec2721e1cf50929b837e319fe730224ebed38640970cca17dbc50b53f6d873` | PASS |
| Pro | `9fc3b071b0178ebfa39bf1d0dc85cfbcfa68bdb597c084a1a8640412eb2f7b0e` | PASS |

Each generated FITTAB is 4,864 bytes with SHA-256 `ec0b197148b9366475bc4ba80647112b937422197ee6bcc11e4b74bc862c77e6`.

For each model, the actual `stage.py` CLI ran successfully with `--fdata-only`, the exact native build directory, the published model-matched controller template, the pinned factory pack and a nonuniform synthetic 1 MiB input seed. This mode exercises the full Python packaging path without executing the C project builder. Checks established:

1. Independently decrypting the whole app-relative prefix and then slicing FITTAB produced the exact generated table. This verification does not reuse the new decoder's isolated-slice/negative-base calculation.
2. All `0x9d000` protected bytes in the resulting seed exactly matched the controller-composed native package.
3. The original `[0xfe000, 0xff000)` seed bytes remained unchanged.
4. The staged package exactly matched controller composition, and the seed hash matched its manifest.
5. Manifest mode was `protected_app`, offset was `0x9bc00`, and its table hash matched the generated image.

The temporary staging outputs were removed after their checksums and results were recorded. Exact native inputs and reviewed source were not modified.

## Negative controls and legacy behavior

For **each** model, the full staging CLI was rerun against an isolated input directory with only the FITTAB changed:

- Flipping one bit in the last table byte was rejected with `Native package and in-app FITTAB disagree`.
- Removing one table byte, leaving 4,863 bytes, was rejected with `Unsupported native FITTAB layout`.

All four negative runs failed before creating their requested output directory. The copied mutation inputs were private temporary files; native output files remained unchanged.

The exact reviewed legacy branch was also executed with a synthetic 4,096-byte table and a nonuniform 1 MiB NOR buffer. It copied exactly those 4,096 bytes into `[0xfe000, 0xff000)`, preserved every other byte and selected `external_sector` with offset `0xfe000`. This confirms the branch's copy behavior; it is not a recovered legacy native-build replay.

## Reproduce the real packaging checks

From the firmware repository root, choose a new output path and supply existing build artifacts and the pinned external inputs:

```sh
MODEL=elite                         # use pro for the second model
NATIVE_BUILD=/path/to/exact/model-build-root
CONTROLLER_TEMPLATE=/path/to/published-model-package.fwsc
S1_PACK=/path/to/s1-906.pack
OUTPUT=/path/to/new-review-stage

python3 -B docs/engineering-delivery/synth-one-realtime-handoff/fixture/stage.py \
  "$PWD" "$MODEL" "$OUTPUT" \
  --build "$NATIVE_BUILD" --fdata-only \
  --controller-template "$CONTROLLER_TEMPLATE" \
  --split-pack "$S1_PACK"
```

`NATIVE_BUILD` contains the matching `x0x-smk37-elite.fwsc` or `x0x-smk37.fwsc` plus its `smk37-elite/` or `smk37/` artifact directory. The receipt includes exact identities for the package, ELF, XDATA, FITTAB, controller template and factory pack used here. Its recorded test commands additionally supplied a synthetic seed to make preservation of the old external sector observable. Recreate mutation tests in an isolated model-build directory; never modify the original artifacts.

The fixture's existing Python assertions must remain enabled. Input mode is selected from the generated FITTAB length; the native source/recipe and matching artifact identities remain separate provenance requirements. This review authorizes the corrected staging interpretation and does not imply any zero-dropout or native correctness result.
