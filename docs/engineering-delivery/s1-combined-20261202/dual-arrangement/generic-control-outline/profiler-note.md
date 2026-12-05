The TPROF window is not a timing or input qualification run. In the
pinned runner the 20,000-iteration instruction-stepping branch uses
`continue` before the regular `usb_headless` service. MIDI messages
scheduled inside that window can arrive together when it closes. In a
discarded Pro #827 shot, the 4390–4445 ms profile enclosed the six
4400–4415 ms injections, all six were logged at 4445 ms, and there were
no generic voice PCs. This is not a representative live-voice profile.
The corrected 4435–4500 ms window starts after all six MIDI injections.
The sustained #900 profile (5140–5425 ms) also starts after the six inputs.
Use a shot ending more than 40 ms after the end of the profile.
