# Firmware renderer inventory

This source audit complements the existing screen walker. It discovers painting
functions and their callers across firmware application/graphics sources, assigns stable
`repository-path::C-symbol` IDs, and leaves every unobserved production function
explicitly uncovered. Inactive preprocessor branches remain inventoried. IDs do
not depend on line numbers, discovery order, screenshot count, or a candidate's
self-reported completion count.

```sh
python3 -m unittest discover -s tests/ui_inventory -p 'test_*.py' -v
python3 tests/ui_inventory/freeze.py --repo /local/repo --tree <exact-tree-or-commit-sha> --output /new/source-freeze
python3 tests/ui_inventory/source_inventory.py --source . --output /new/source-inventory.json
python3 tests/ui_inventory/run.py --source /new/source-freeze --output /new/output-outside-source
python3 tests/ui_inventory/verify.py --evidence /new/output-outside-source --source-freeze /new/source-freeze --output /new/output-outside-source/verification.json
python3 tests/ui_inventory/extend_edits.py --evidence /new/output-outside-source
python3 tests/ui_inventory/pack_tar.py --source /new/output-outside-source --report-name combined-report.json --output /new/transfer-with-edits
python3 tests/ui_inventory/pack_tar.py --source /new/output-outside-source --output /new/transfer
```

`run.py` instruments a disposable source copy, reuses the actual geometry walker
and its actual SMC regression fixtures, and records the production renderer
functions invoked during the final `ui_frame()` preceding each snapshot. Four
battery levels, HOME live, SMC fill/pickup, waiting/readout and live ADSR routes get additional real frames. Every
snapshot receives its own PNG, including repeated names in the original SMC
fixture. `renders/` contains losslessly compressed copies, checked against the
native decoded RGB bytes; both native PNG and RGB hashes are retained.

The source inventory separately lists functions mentioning battery, playhead,
and pickup semantics. Four selected conditional branches (active ADSR playhead,
SMC peer pickup, SMC peek pickup and physical header pickup) have independent
invocation flags. Remaining semantic branch contracts stay `NOT_RUN`: reaching a
function does not prove its conditional pixels painted. The ordinary frame
names continue to use the existing firmware enum/page/voice identities; they
are state IDs, distinct from the source renderer IDs.

This is a conservative lexical call-closure audit, not a compiler AST proof.
Macro-generated painters, indirect function pointers, graphics primitives in
another subsystem, and semantically distinct branches need further audit.
Calls with the same symbol in different application files conservatively keep
all matching definitions. Unused functions therefore remain visible as gaps.
Every direct painting API invocation outside recognized function grammar is an
explicit source-audit gap rather than silently omitted. Source registration
follows quoted includes from the actual production `firmware/src/x0x.c` root.

The existing host substitutes the physical clip-grid and pad-calibration
painters. This runner separately extracts their exact production bodies and
reuses the established native painter fixtures with explicit RAM states. It
also extracts the real CK state, pure helpers, page renderer and panel renderer
into a test namespace and captures all 17 selected-field compositions as full
240x240 framebuffers. Device input, calibration persistence, MIDI routing and
hardware behavior remain outside that evidence. The original substitutes never
receive production renderer IDs. An inactive slider-lane source file stays
uncovered until registered by the production translation unit. A successful
host process cannot turn uncovered routes into acceptance.
The report measures source coverage separately, retains `F1: UNREVIEWED`,
`R22VisualReview: UNREVIEWED`, `visualApproval: false`, and unimplemented
pixel conformance checks as `NOT_RUN` and exhaustive branch coverage as partial. Independent visual review, complete
R22/shared-glyph conformance, native firmware memory fit and the Local gate must
qualify the final exact revision separately.

Source hashes and code instrumentation offsets are diagnostic provenance;
offsets never form part of a stable ID. `source-closure.json` records the input
files under firmware, host, tests, tools and experiments (including the synth
inputs used by the host build). The build's generated files, local environment
and compiler are not represented as full qualification closure by this report.

`pack_tar.py` produces directly extractable family archives capped at 800,000
bytes. Each frame has a stable state/instance PNG path, uses PNG compression 0
to expose shared backgrounds to the outer xz compressor, and passes a decoded
RGB identity check. Identical frame bytes within one archive use ordinary tar
hardlinks. `index.json` hashes every part; `frame-map.json` in the metadata part
retains the exact original/rendered/compressed/pixel hashes and renderer mapping.

Each frame carries an explicit evidence kind: complete actual UI frame,
complete one-shot boot/OTA display function, native painter composition with
fixture RAM, direct preview composition, or literal source display prefix/
statements with native input and hardware tails unrun. Literal display slices
do not mark their whole production wrapper as observed. The producer returns
nonzero for a renderer, input authentication, parsing or evidence-integrity
failure. A valid measurement can report PASS while source coverage is PARTIAL;
the explicit unobserved-ID list is retained for external lane qualification.
A renderer exit of zero and a scoped `verify.py` PASS cannot certify F1/R22
product acceptance.

`extend_edits.py` runs the existing physical lane-edit/persistence fixture in
its own isolated copy of the prepared source, preserving the primary attempt.
It adds all declared part/lane edit states to `combined-report.json` and retains
the separate invocation, exact fixture hash, instrumented inputs and native PNGs.
Host project writer/reader persistence is tested; no device persistence is used.

The searchable screen index lists each stable state, its archive part, the PNG
path within that part, the scope of the capture and the decoded RGB hash. This
command reads the published archives, checks every regular PNG and archive-local
hardlink against the frame map, and reproduces the index.

```sh
python3 tests/ui_inventory/screen_index.py docs/lanes/fwui/screens /tmp/screen-index.tsv
```

The searchable `docs/lanes/fwui/screens/screen-index.tsv` points to the current
capture for each state. `screen_index.py` verifies the original archive, then
verifies each replacement against the previous RGB digest. The BREAK velocity
archive contains 12 replacements. Its `receipt.json` identifies the production
inputs, the changed pixels and the nine ordinary-frame geometry checks. Replay
the ordinary, live, preview and held-edit captures against the index with
`python3 tests/ui_inventory/break_velocity_frames.py /new/output`.

The separate [host startup and recovery replay](../../docs/lanes/fwui/current/native-routes/README.md)
executes the production LCD driver, calibration, fault and safe-mode functions
and the boot guard at RAM-only endpoints. Its exact archive comparisons, new
frames and geometry negative control can be rerun without the primary walker.

### Production canvas routes

```sh
python3 tests/ui_inventory/production_routes.py --source /new/source-freeze \
  --profile production-tape --output /new/production-routes
```

The production profile compiles the banded, thin-tape UI with the compact
Synth One editor. It captures release edges, encoder turns, real help holds and
SMC MIDI messages through their firmware dispatchers. TB-3PO is available only
on the two bass parts. Pressing it on BREAK leaves HOME in place with the
unavailable notice. Moving from bass TB-3PO to BREAK opens LOOPS. A BREAK GEN
frame created by assigning a view is an injected state.

The same runner captures exact banded Clip Grid and Clip Keys painters with
explicit clip feedback and editor RAM. Its receipt labels those frames
`fixture-ram`. Input-dispatch frames use `host-input`. Select the optional
`alternate-striped`, `alternate-nonfinal-tape`, or `alternate-init-selector`
profile to inspect variants. Running without `--profile` runs all profiles.
Each profile has its own invocation and RGB hashes. The fixture does not count
physical keyboard hardware, MIDI transport, archive slices or alternate-build
entries as production input evidence.

[PR #1039 baseline renderer dispositions](renderer-audit.md) records the
observed delta and source references for every remaining ID.

The registered `ui-startup-loop` test follows accepted flash through the
ordinary application loop. Seven private host runs produce 16 full-frame states
and compare the visible ink in seven notices. The [normal-loop index](../../docs/lanes/fwui/current/native-routes/normal-loop/screen-index.tsv)
links each state to its frame or previously archived splash.


The [firmware screen guide](../../docs/lanes/fwui/screens/README.md) joins these case IDs with the stock selector, optional Synth One matrix, parameter list, live voice and contention states, and both SuperJ6 slots. The five-column TSV keeps the original case IDs. The two former stock placeholder pages remain under `history/`. Run the catalog verifier with `--check` to compare the complete output byte-for-byte against the committed TSV.

### Desktop and mobile LCD presentation

Use the deployed DnBOX-nightly emulator’s `emu/index.html` and `emu/style.css`.
The replay checks both assets against their published SHA-256 values. It places
each distinct native RGB frame on the actual LCD canvas, measures its visible
bounds, and compares the browser-painted pixels with the native capture at
1440×900, 390×844 and 844×390. It runs offline with Python 3, Pillow, PyQt5 and
Qt WebKit. The native fixtures exercise firmware controls and audio separately.

```sh
python3 tests/ui_inventory/viewport_replay.py /path/to/emu \
  docs/lanes/fwui/screens/screen-index.tsv /tmp/fwui-viewport
```

[Published emulator shell](https://gobbajogger.github.io/DnBOX-nightly/emu/)
