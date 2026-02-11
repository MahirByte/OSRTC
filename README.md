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

## Run
```bash
python3 operating_system_realtime_corruptor.py
```

## Notes
- This mutates raw bytes and will usually make the output ISO unbootable.
- Use only on copies of files you are willing to break.
