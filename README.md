# DnBOX

[![Latest release](https://img.shields.io/github/v/release/gobbajogger/DnBOX?label=release)](https://github.com/gobbajogger/DnBOX/releases/latest)
[![Installer](https://img.shields.io/badge/installer-Pages-0e7a3d)](https://gobbajogger.github.io/DnBOX/install/)
[![Tracking](https://img.shields.io/badge/tracking-%23967-informational)](https://github.com/gobbajogger/DnBOX/issues/967)

DnBOX (formerly X0X37) is firmware that turns an **M-VAVE SMK-37 Elite** or **SMK-37 Pro** into a groovebox you can play with [Loopy Pro](https://loopypro.com/) and as a stand-alone instrument. FM-1 builds exist in source; current public packages are SMK-37 only.

It gives you a **909**, an **808**, two **303s** with an acid line generator, and a **breakbeat player**, all running at once. Each part can use its own pattern length and rate. You can chain patterns, record knob moves, and play everything in stereo through a shared reverb, tape delay and master compressor. Over USB the keyboard is a MIDI device and an audio interface, with no driver needed.

The factory sound is set up for big beat, so it should make noise the moment you press PLAY.

[![X0X running on the FM-1 (watch on YouTube)](https://img.youtube.com/vi/cZLYrZaLDUk/maxresdefault.jpg)](https://www.youtube.com/watch?v=cZLYrZaLDUk)


## Current work

Active development is on `integration/dnbox-consolidated`. The clean starting point is the prerelease tag `dnbox-start-2026-11-17` (also `start-fw-2026-11-17` for the M0 start merge). See [docs/START-POINT.md](docs/START-POINT.md) for the locked DONE list and the LEFT list, [docs/DELIVERY-PLAN.md](docs/DELIVERY-PLAN.md) for the seven moves to the final build, the [changelog](CHANGELOG.md) for releases so far, and [tracking issue #967](https://github.com/gobbajogger/DnBOX/issues/967).

GitHub Actions are off. Run checks locally with `scripts/gate.sh <lane>` (offline by default; `--post` publishes a `dnbox-gate` commit status) and paste the `DNBOX-GATE: PASS <sha>`, `FAIL`, or `INCOMPLETE` line on the pull request. Pull requests go into `integration/dnbox-consolidated`, not `main`.

## Install

Use Chrome or Edge on a computer, with the keyboard on USB:

**[Open the installer](https://gobbajogger.github.io/DnBOX/install/)**

You can also download the current Elite and Pro packages from **[GitHub Releases (latest)](https://github.com/gobbajogger/DnBOX/releases/latest)** (v0.0.25.1).

- Pick the package that matches your model (**Elite** or **Pro**). Starrykey 37 Play uses the SMK-37 Pro package.
- **Back up your sample slots before you install.** The installer can do this for you.
- Do not unplug the USB cable while firmware is being written.

See the [manual](https://gobbajogger.github.io/DnBOX/manual/) (written for the FM-1; [SMK37.md](SMK37.md) has the keyboard map). To load your own break loops, use the [sample importer](https://gobbajogger.github.io/DnBOX/breaks/).

### Hardware test status

**v0.0.25.1 has been software-checked. It has not been signed off as a physical device test.** DnBOX is beta software. It is meant for everyday playing, but a very busy pattern can push the hardware to its limit. When that happens, the firmware trades a little sound quality to keep playing rather than drop out. Installing it is at your own risk.

## Restore and rescue

If an install fails, the keyboard becomes unresponsive, or you want the factory software back:

1. Keep the USB cable plugged in until any write that is already in progress has finished. Do not unplug mid-write.
2. Use the [web installer](https://gobbajogger.github.io/DnBOX/install/) to restore **M-VAVE stock firmware**, or use [M-VAVE M-UPGRADE](https://www.m-vave.com/download).
3. On an FM-1 that keeps crashing, the device starts in a safe mode. The [manual's Troubleshooting](https://gobbajogger.github.io/DnBOX/manual/) section covers the rest.
4. If you still have a sample-slot backup, restore it after the keyboard is running again (the installer or `tools/x0x_slots.py restore`).

An earlier **0.0.26** candidate (`600b3b45`) was withdrawn from the [nightly installer](https://gobbajogger.github.io/DnBOX-nightly/install/) after startup problems. A later 0.0.26 development test build (`94197fc8`) replaced it. The project owner reported testing 0.0.25.1 and 0.0.26 on an SMK-37 Elite. The Pro has not been tested on a device yet. This is not a full hardware qualification of either model. Prefer the published [v0.0.25.1](https://gobbajogger.github.io/DnBOX/install/) package unless you are deliberately testing the nightly candidate.

## FAQ

**Which package should I use?** SMK-37 Elite uses the Elite package. SMK-37 Pro and Starrykey 37 Play use the Pro package. Pick the matching file in the installer or on the [latest release](https://github.com/gobbajogger/DnBOX/releases/latest).

**Do I have to back up first?** Yes, if you have anything in the sample slots you want to keep. The installer can back them up. An install that would otherwise lose loops saves them first and writes them back after, but a backup of your own is still the safe option.

**Has this been tested on a real keyboard?** The current public package, v0.0.25.1, is software-checked only. It is **not** labelled hardware-tested.

**How do I go back to stock firmware?** Use the installer restore option, or M-VAVE M-UPGRADE. See [Restore and rescue](#restore-and-rescue).

**Where is the source and the issue tracker?** This repository, [gobbajogger/DnBOX](https://github.com/gobbajogger/DnBOX). The published installer is on [GitHub Pages](https://gobbajogger.github.io/DnBOX/install/). Work in progress is tracked in [issue #967](https://github.com/gobbajogger/DnBOX/issues/967).

**How do I report a bug or a vulnerability?** Use the bug-report issue form for ordinary problems. See [SECURITY.md](SECURITY.md) for vulnerabilities. Do not attach private backups or credentials.

## What's inside

| Part | What it is | Based on |
|---|---|---|
| 909 | 11 voices: modelled kick, snare, toms, rim and clap, with sampled hats and cymbals | [9W9](https://github.com/athousanddetails/schwung-9W9) (samples from ER-99) |
| 808 | 11 tracks, including the 808's tom/conga, rim/claves and clap/maracas switches | [8W8](https://github.com/athousanddetails/schwung-8W8) |
| 303 A and B | Open303 with Devilfish-style ranges, each with a TB-3PO line generator | [schwung-303](https://github.com/charlesvestal/schwung-303), [schwung-tb3po](https://github.com/charlesvestal/schwung-tb3po) |
| Break | A loop cut into eight slices and rearranged as it plays | [BB Gen](https://github.com/mestela/schwung-breakbeat) |

Each part has its own step length (up to 64 steps) and rate, so parts can drift against each other. Pattern changes wait for the end of the bar, and patterns can be chained.

On the SMK-37, clip mode can act as an Akai APC40 mkII for Loopy Pro (experimental, not hardware-verified). Bluetooth MIDI requires the exact controller matched to the firmware. A bundled package needs no separate file; an unbundled package needs its matching local `ctl.img`. See the [manual](docs/MANUAL.md#bluetooth-midi-smk-37) and [firmware dependency status](docs/FIRMWARE-DEPENDENCIES.md) for qualification and stack status.

DnBOX comes from [Felucca](https://github.com/hugelton/Felucca) by Leo Kuroshita (Hügelton Instruments), then [X0X](https://github.com/charlesvestal/fm1-x0x) by [Charles Vestal](https://github.com/charlesvestal) (groovebox firmware for the M-VAVE FM-1), then the [X0X37 SMK-37 port](https://github.com/genkigenki/fm1-x0x) by [genkigenki](https://github.com/genkigenki). It keeps Felucca's foundations (the hardware layer, USB, the update loader, the web installer and the storage) and replaces the instrument on top.

## Your own breaks

DnBOX doesn't ship with any recorded breaks, only two loops played by its own 909. You can load your own into the sample slots at 44.1 kHz. The SMK-37 has three slots of 80, 120 and 32 KiB (about 3.7, 5.5 and 1.5 seconds, 10.7 seconds in all); the FM-1 has two of 80 KiB (about 3.7 seconds each). Ask for 22.05 kHz to fit twice as much at lower quality.

The [sample importer](https://gobbajogger.github.io/DnBOX/breaks/) does this from Chrome or Edge. From the command line:

```
tools/upload_breaks.py --bars amen.wav think.wav ...   # take one bar of each and upload them
tools/upload_breaks.py --rate 22050 --bars ...          # half the rate: twice the room, duller
tools/upload_breaks.py --dry-run OUTDIR ...            # see what fits, without a device
tools/x0x_slots.py backup my.x0xslots                  # save every slot (read-only)
tools/x0x_slots.py restore my.x0xslots                 # write a backup back (asks first)
```

Recorded breaks belong to whoever made them and aren't covered by this project's licence.

## Building and testing

[BUILDING.md](BUILDING.md) explains the toolchain. In short:

```
tests/run_tests.sh      # maths, sequencer, engines, and the app in a simulator
./build.sh              # build/x0x.fwsc
```

`host/x0x_host` runs the whole app on a computer from a script (`tests/scenarios/*.x0x`). Button presses, keys, knob turns and MIDI go in; audio and screenshots come out.

## Licence and credits

DnBOX comes from [Felucca](https://github.com/hugelton/Felucca) by Leo Kuroshita (Hügelton Instruments), then [X0X](https://github.com/charlesvestal/fm1-x0x) by [Charles Vestal](https://github.com/charlesvestal) (groovebox firmware for the M-VAVE FM-1), then the [X0X37 SMK-37 port](https://github.com/genkigenki/fm1-x0x) by [genkigenki](https://github.com/genkigenki). X0X and the SMK-37 port are GPL-3.0, like Felucca.

DnBOX is GPL-3.0-only, like Felucca, 9W9, 8W8 and schwung-tb3po. Open303 (by Robin Schmidt) is MIT. BB Gen is ported from mestela's schwung-breakbeat; upstream declares MIT, and the inherited port is recorded as GPL-3.0-only with the MIT notice retained. The 909's hi-hat, ride and crash samples come from ER-99 (Matthew Cieplak, GPL-3.0). The fonts are Barlow Semi Condensed and Terminus (SIL OFL 1.1). The BLE-MIDI host (from felucca-bsp) and the Bluetooth controller interface are MPL-2.0. JieLi's Bluetooth files are never part of this firmware tree. Packages include three JieLi SDK files (Apache-2.0); see [LICENSING.md](LICENSING.md), [CREDITS.md](CREDITS.md) and [LICENSE](LICENSE) for the full terms.

Felucca's own assets that aren't under its GPL (the icon set, the panel photo and the Hügelton drum pack) aren't part of this fork.

Felucca and Hügelton Instruments are names of Hügelton Instruments. M-VAVE, FM-1, SMK-37 and MKE-P37 are trademarks of their respective owners. TR-808, TR-909 and TB-303 are trademarks of Roland Corporation. Akai, APC40 and APC40 mkII are trademarks of inMusic Brands, Inc. Loopy Pro is a product of A Tasty Pixel. Novation and Launchpad are trademarks of the Focusrite group. All other names belong to their respective owners. DnBOX uses these names only to describe what the parts emulate and which products it can operate with. DnBOX is not affiliated with or endorsed by any of these owners.

The SMK-37 firmware answers a MIDI Device Inquiry with the Akai and APC40 mkII IDs only for interoperability with host software such as Loopy Pro.

## Support the original creators

DnBOX does not take donations. It builds on other people's work. If you want to support it, support the original creators directly:

- Leo Kuroshita / Hügelton Instruments (Felucca): [GitHub Sponsors](https://github.com/sponsors/hugelton) or [Felucca on itch.io](https://hugelton.itch.io/felucca)
- Charles Vestal (X0X, schwung-303, TB-3PO, Polly): [X0X](https://github.com/charlesvestal/fm1-x0x) or [GitHub](https://github.com/charlesvestal)
- genkigenki (X0X37 SMK-37 port): [SMK37](https://genkigenki.github.io/smk37/) or [the port](https://github.com/genkigenki/fm1-x0x)
- athousanddetails (9W9, 8W8): [GitHub](https://github.com/athousanddetails)
- Matthew Cieplak (ER-99): [ER-99](https://github.com/matthewcieplak/er-99)
- Robin Schmidt (Open303): [Open303](https://github.com/RobinSchmidt/Open303)
- mestela (BB Gen): [schwung-breakbeat](https://github.com/mestela/schwung-breakbeat)
- midilab (jc303): [Support midilab](https://midilab.co/#support)
- Dave Mollen (dm-Rat): [GitHub Sponsors](https://github.com/sponsors/davemollen)
- djphazer (Hemisphere Suite TB-3PO): [GitHub](https://github.com/djphazer)

## Changelog, contributing and security

- [CHANGELOG.md](CHANGELOG.md) — recent firmware changes
- [docs/RELEASES.md](docs/RELEASES.md) — integration-branch tags for finished moves; public packages stay on `v*` tags
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to report issues and propose changes
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — Contributor Covenant 2.1
- [SECURITY.md](SECURITY.md) — how to report a vulnerability
- [CREDITS.md](CREDITS.md) — third-party authors and licences

People working in this repository should also read [BUILDING.md](BUILDING.md).

## Integration branch notes

This branch is `integration/dnbox-consolidated`. It is integration WIP, not a qualified public build. See [docs/START-POINT.md](docs/START-POINT.md) for the start SHAs and the DONE/LEFT lists, and [CONSOLIDATED-STATE.md](CONSOLIDATED-STATE.md) for exact retained inputs and gate status. Historical or public-release text above does not qualify this candidate.

For project work, read [AGENTS.md](AGENTS.md). Build, publication and device commands require their current action authority and applicable evidence; older examples do not assign an integration or publisher role.

The public site is served from the `gh-pages` branch. A missing page is a publication observation to diagnose through the assigned publisher; it is not permission to change repository visibility or settings.
