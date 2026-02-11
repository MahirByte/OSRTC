# Operating System RealTime Corruptor

A desktop GUI utility that loads an ISO image and generates a *corrupted copy* using a configurable **Vector Corruption Engine**.

## Features
- GUI flow: pick input ISO, choose output path, adjust settings, click corrupt.
- Intensity slider (`1-100`) for corruption strength.
- Vector toggles:
  - **Stretch vector**
  - **Glitch vector**
  - **XOR noise vector**
- Seeded randomization for reproducible corruption patterns.
- Progress bar + status updates.
- Safety guard: original file is never modified.

## VirtualBox controls (optional)
You can optionally configure a VirtualBox VM name so OSRTC will:
1. Generate the corrupted output ISO.
2. Mount that output ISO to the selected VM DVD drive using `VBoxManage storageattach`.
3. Start the VM (optionally headless).

This is intended for isolated disposable test VMs only.

## Run
```bash
python3 operating_system_realtime_corruptor.py
```

## Notes
- This mutates raw bytes and will usually make the output ISO unbootable.
- Use only on copies of files you are willing to break.
