"""Add passive host reads to the pinned runner; reuse its compiled model libraries read-only."""
import argparse
from pathlib import Path
import difflib
import hashlib
import json
import os
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path, help='public emulator checkout at d4afcda31 plus documented DMA patches')
parser.add_argument('target', type=Path, help='its completed Cargo release directory with deps/')
parser.add_argument('output', type=Path, help='private output directory outside the repository')
parser.add_argument('--rustc', default='rustc', help='the same Rust compiler used for the release libraries')
parser.add_argument('--native-lib-dir', action='append', default=[], help='additional native linker directory')
args = parser.parse_args()
here = args.output.resolve()
here.mkdir(parents=True, exist_ok=True)
source = args.source.resolve()
target = args.target.resolve()
output = here / 'observer-src'
output.mkdir(exist_ok=True)
for path in (source / 'crates/fm1-live/src').glob('*.rs'):
    shutil.copyfile(path, output / path.name)
shutil.copyfile(source / 'crates/fm1-emu/src/buildinfo.rs', output / 'buildinfo.rs')
original = (output / 'main.rs').read_text()
text = original.replace('#[path = "../../fm1-emu/src/buildinfo.rs"]', '#[path = "buildinfo.rs"]')
anchor = '    while m.soc.periph.ms() + 40 < ms {\n'
assert text.count(anchor) == 1
setup = '''    // Passive host-only snapshots after the runner's unchanged execution slices.
    let mut callback_last = 0u32;
    let mut callback_sample = match (
        std::env::var("DNBOX_IDLE_DBG_ADDRESS"), std::env::var("DNBOX_IDLE_CSV")
    ) {
        (Ok(address), Ok(path)) => {
            use std::io::Write;
            let address = u32::from_str_radix(address.trim_start_matches("0x"), 16).unwrap();
            assert!(address >= RAM_BASE && address + 52 <= RAM_BASE + RAM_SIZE as u32);
            let mut writer = std::io::BufWriter::new(std::fs::File::create(path).unwrap());
            writeln!(writer, "tick,halves,last_us,cpu_q8,max_us,late,ui_frames").unwrap();
            Some((address - RAM_BASE, writer))
        },
        (Err(_), Err(_)) => None,
        _ => panic!("DNBOX_IDLE_DBG_ADDRESS and DNBOX_IDLE_CSV must be supplied together"),
    };
'''
text = text.replace(anchor, setup + anchor)
anchor = '        usb_headless(&mut m, &mut usb_sends);\n'
assert text.count(anchor) == 1
observe = '''        if let Some((offset, writer)) = callback_sample.as_mut() {
            use std::io::Write;
            let off = *offset;
            let ram = &m.soc.ram;
            let halves = ram.read32(off + 4);
            if ram.read32(off) == 0x44424731 && ram.read32(off + 16) == 0 && halves != callback_last {
                writeln!(writer, "{},{},{},{},{},{},{}", m.soc.periph.cycles, halves,
                    ram.read32(off + 32), ram.read32(off + 36), ram.read32(off + 8),
                    ram.read32(off + 20), ram.read32(off + 28)).unwrap();
                callback_last = halves;
            }
        }
'''
text = text.replace(anchor, observe + anchor)
(output / 'main.rs').write_text(text)
(here / 'observer.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), text.splitlines(True), fromfile='a/main.rs', tofile='b/main.rs')))
command = [args.rustc, '--edition=2021', '--crate-name', 'fm1_live',
           str(output / 'main.rs'), '-C', 'opt-level=3', '-C', 'lto=fat',
           '-L', f'dependency={target}/deps',
           '-o', str(here / 'fm1-live-idle')]
for path in args.native_lib_dir:
    command += ['-L', f'native={Path(path).resolve()}']
for path in sorted((target / 'build').glob('*/out')):
    command += ['-L', f'native={path}']
libraries = {}
for name in ('fm1_core', 'fm1_soc', 'fm1_map', 'minifb', 'cpal', 'midir'):
    paths = list((target / 'deps').glob(f'lib{name}-*.rlib'))
    assert len(paths) == 1, (name, paths)
    path = paths[0]
    command += ['--extern', f'{name}={path}']
    libraries[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
environment = dict(os.environ, FM1_GIT='d4afcda31-idle-observer', FM1_GIT_DATE='2026-11-22',
                   CARGO_MANIFEST_DIR=str(output), CARGO_PKG_VERSION='0.5.1')
subprocess.run(command, env=environment, cwd=here, check=True)
stock = target / 'fm1-live'
shutil.copyfile(stock, here / 'fm1-live-stock')
(here / 'fm1-live-stock').chmod(0o755)
manifest = {
    'source_base': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip(),
    'stock_sha256': hashlib.sha256(stock.read_bytes()).hexdigest(),
    'observer_sha256': hashlib.sha256((here / 'fm1-live-idle').read_bytes()).hexdigest(),
    'observer_patch_sha256': hashlib.sha256((here / 'observer.patch').read_bytes()).hexdigest(),
    'read_only_library_sha256': libraries,
    'command': command,
}
(here / 'observer-build.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps({key: value for key, value in manifest.items() if key.endswith('sha256') and not isinstance(value, dict)}, indent=2))
