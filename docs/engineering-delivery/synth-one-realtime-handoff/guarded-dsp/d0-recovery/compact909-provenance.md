# Compact 909 descriptor recovery

`compact909-recover.py` was reconstructed from the literal generator command retained in the November 29 work history. Its output, `d9-spec.patch`, matches the original standalone donor patch SHA-256 exactly. It contains a compact representation for the 909 control metadata. The compact representation is selected only when `DNBOX_DIAG_D9_COMPACT_SPEC=1` is set.

The original 90d19-derived input, its patched source, the native test executable and raw proof, and the combined firmware source did not survive the workspace reset. Only the standalone donor patch has been recovered here.

| Artifact | SHA-256 | Status |
|---|---|---|
| Original 90d19-derived `drum909.c` | `9e2f8ce7f2d75445e5f0433702db0982f03762d71116c4c1975c713687a4aa3e` | Recorded, bytes unavailable |
| Original patched 90d19-derived source | `c3285412b5892375889794702436b570137caa2f2619e437eac8a0e5cbf289d4` | Recorded, bytes unavailable |
| Original standalone donor patch | `d0e92f192cac618ffc2c7b8aca62ef6b915f5eba0425a1d4e3c68cb48b5e0483` | Recovered and verified |
| Fresh input at `d0e2d3bca54c8302777eeeaf17a6d7ac9f369607` | `d235710770532422f32e27a409744b478a26d9f742bf36522b3bbc7905bfff62` | Retrieved and checked |
| Donor patch applied to fresh `d0e2d3b` input | `10d548a1039bdbfbcfe7a83a95c5155067f676a6fcfd23aa5ae9e89da96b0a36` | Generated and checked in a disposable source tree |

By default, the generator requires the original input SHA, candidate source SHA, and patch SHA. The alternate-source option permits the separately pinned `d0e2d3b` input and checks the code anchors and expected patch SHA. It produces the original patch bytes for the fresh `d0e2d3b` input. Whole-source identity and all build and runtime results remain specific to their respective inputs.

```sh
python3 compact909-recover.py path/to/original/drum909.c /tmp/compact909.patch
python3 compact909-recover.py --allow-alternate-source path/to/d0e2d3b/drum909.c /tmp/compact909.patch
```

## Recovery checks

- The default command refused the fresh `d0e2d3b` file before writing a patch. With the alternate-source option, `git apply --check` passed and applying produced the source hash shown above.
- With the flag undefined or zero, the generated control block preprocesses identically. It retains the legacy selector, metadata, and arithmetic after normalization of the equivalent `d9_curve` getter and moved file-scope declaration. With the flag at one, preprocessing selects the compact tables. Bytes outside the control block match the input.
- These checks establish the recovered patch and source routing. Flag-off binary identity and native output were not re-established on the new input. No firmware build or emulator replay ran during recovery.

The original scoped unit record reports 342 bytes saved and host and native comparisons with exact outputs across 97 pot slots, 12,416 control coordinates, and 98,777 rendered frames. The original result remains tied to that original source and executable.
