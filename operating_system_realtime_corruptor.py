#!/usr/bin/env python3
"""Operating System RealTime Corruptor (safe file mutator for test images).

This tool creates a *new* corrupted copy of an ISO (or any binary file)
using deterministic, user-configurable byte mutation strategies.
"""

from __future__ import annotations

import hashlib
import os
import random
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

APP_TITLE = "Operating System RealTime Corruptor"
CHUNK_SIZE = 1024 * 1024  # 1MB


class VectorCorruptionEngine:
    """Applies multiple byte-level mutation vectors to binary data."""

    def __init__(self, intensity: int, seed: int, stretch: bool, glitch: bool, xor_noise: bool):
        self.intensity = max(1, min(100, int(intensity)))
        self.random = random.Random(seed)
        self.stretch = stretch
        self.glitch = glitch
        self.xor_noise = xor_noise

        # Intensity controls density and magnitude of mutations.
        self.sample_step = max(1, 110 - self.intensity)
        self.max_shift = max(1, self.intensity // 7)

    def mutate(self, chunk: bytes) -> bytes:
        buf = bytearray(chunk)
        length = len(buf)
        if length == 0:
            return chunk

        # Choose how many positions to edit based on intensity and chunk size.
        ops = max(1, int((length / self.sample_step) * (self.intensity / 50)))

        for _ in range(ops):
            i = self.random.randrange(0, length)

            if self.xor_noise:
                buf[i] ^= self.random.randrange(0, 256)

            if self.glitch:
                # Randomly invert or set high/low values to create glitch artifacts.
                if self.random.random() < 0.5:
                    buf[i] = 255 - buf[i]
                else:
                    buf[i] = 255 if self.random.random() < 0.5 else 0

            if self.stretch:
                # "Stretch" by borrowing nearby values in small ranges.
                delta = self.random.randint(-self.max_shift, self.max_shift)
                j = max(0, min(length - 1, i + delta))
                # Blend current byte and neighbor.
                buf[i] = (buf[i] // 2 + buf[j] // 2) % 256

        return bytes(buf)


class CorruptorGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("760x520")
        self.root.minsize(700, 500)

        self.input_file = tk.StringVar()
        self.output_file = tk.StringVar()
        self.seed_value = tk.StringVar(value="1337")
        self.intensity = tk.IntVar(value=35)
        self.stretch = tk.BooleanVar(value=True)
        self.glitch = tk.BooleanVar(value=True)
        self.xor_noise = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="Select an ISO image to begin.")
        self.progress = tk.DoubleVar(value=0.0)

        self._build_ui()

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 8}

        header = ttk.Label(
            self.root,
            text="Operating System RealTime Corruptor",
            font=("Segoe UI", 16, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", **pad)

        subtitle = ttk.Label(
            self.root,
            text=(
                "Import an ISO image, tune vector corruption settings, then generate a corrupted copy. "
                "Original file is never modified."
            ),
            wraplength=700,
        )
        subtitle.grid(row=1, column=0, columnspan=3, sticky="w", **pad)

        ttk.Label(self.root, text="Input ISO file:").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(self.root, textvariable=self.input_file, width=72).grid(
            row=3, column=0, columnspan=2, sticky="we", **pad
        )
        ttk.Button(self.root, text="Browse", command=self._pick_input).grid(row=3, column=2, sticky="e", **pad)

        ttk.Label(self.root, text="Output file:").grid(row=4, column=0, sticky="w", **pad)
        ttk.Entry(self.root, textvariable=self.output_file, width=72).grid(
            row=5, column=0, columnspan=2, sticky="we", **pad
        )
        ttk.Button(self.root, text="Save As", command=self._pick_output).grid(row=5, column=2, sticky="e", **pad)

        options = ttk.LabelFrame(self.root, text="Vector Corruption Engine Settings")
        options.grid(row=6, column=0, columnspan=3, sticky="nsew", **pad)

        ttk.Label(options, text="Corruption intensity:").grid(row=0, column=0, sticky="w", padx=10, pady=8)
        intensity_scale = ttk.Scale(
            options, from_=1, to=100, variable=self.intensity, orient="horizontal", length=360
        )
        intensity_scale.grid(row=0, column=1, sticky="we", padx=10, pady=8)
        ttk.Label(options, textvariable=self.intensity).grid(row=0, column=2, sticky="e", padx=10, pady=8)

        ttk.Label(options, text="Random seed:").grid(row=1, column=0, sticky="w", padx=10, pady=8)
        ttk.Entry(options, textvariable=self.seed_value, width=16).grid(row=1, column=1, sticky="w", padx=10, pady=8)

        ttk.Checkbutton(options, text="Stretch vector", variable=self.stretch).grid(
            row=2, column=0, sticky="w", padx=10, pady=6
        )
        ttk.Checkbutton(options, text="Glitch vector", variable=self.glitch).grid(
            row=2, column=1, sticky="w", padx=10, pady=6
        )
        ttk.Checkbutton(options, text="XOR noise vector", variable=self.xor_noise).grid(
            row=2, column=2, sticky="w", padx=10, pady=6
        )

        self.progress_bar = ttk.Progressbar(
            self.root, variable=self.progress, mode="determinate", maximum=100
        )
        self.progress_bar.grid(row=7, column=0, columnspan=3, sticky="we", **pad)

        ttk.Label(self.root, textvariable=self.status, foreground="#304050").grid(
            row=8, column=0, columnspan=3, sticky="w", **pad
        )

        buttons = ttk.Frame(self.root)
        buttons.grid(row=9, column=0, columnspan=3, sticky="e", padx=12, pady=12)
        ttk.Button(buttons, text="Corrupt OS Image", command=self._start_corruption).pack(side="right")

        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=1)
        options.columnconfigure(1, weight=1)

    def _pick_input(self) -> None:
        path = filedialog.askopenfilename(
            title="Select ISO image",
            filetypes=[("ISO files", "*.iso"), ("All files", "*.*")],
        )
        if not path:
            return
        self.input_file.set(path)
        if not self.output_file.get():
            p = Path(path)
            self.output_file.set(str(p.with_name(f"{p.stem}_corrupted{p.suffix}")))

    def _pick_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Save corrupted image as",
            defaultextension=".iso",
            filetypes=[("ISO files", "*.iso"), ("All files", "*.*")],
        )
        if path:
            self.output_file.set(path)

    def _start_corruption(self) -> None:
        src = self.input_file.get().strip()
        dst = self.output_file.get().strip()

        if not src or not os.path.isfile(src):
            messagebox.showerror("Invalid input", "Please select a valid ISO file.")
            return
        if not dst:
            messagebox.showerror("Invalid output", "Please choose an output file path.")
            return
        if os.path.abspath(src) == os.path.abspath(dst):
            messagebox.showerror("Invalid output", "Output must be different from input.")
            return
        if not (self.stretch.get() or self.glitch.get() or self.xor_noise.get()):
            messagebox.showerror("No vectors enabled", "Enable at least one vector mode.")
            return

        try:
            seed = int(self.seed_value.get().strip())
        except ValueError:
            messagebox.showerror("Invalid seed", "Seed must be an integer.")
            return

        worker = threading.Thread(target=self._corrupt_file, args=(src, dst, seed), daemon=True)
        worker.start()

    def _corrupt_file(self, src: str, dst: str, seed: int) -> None:
        self._set_status("Corrupting image...", 0)

        try:
            total_size = os.path.getsize(src)
            written = 0
            hasher = hashlib.sha256()
            engine = VectorCorruptionEngine(
                intensity=self.intensity.get(),
                seed=seed,
                stretch=self.stretch.get(),
                glitch=self.glitch.get(),
                xor_noise=self.xor_noise.get(),
            )

            with open(src, "rb") as fin, open(dst, "wb") as fout:
                while True:
                    chunk = fin.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    mutated = engine.mutate(chunk)
                    fout.write(mutated)
                    hasher.update(mutated)
                    written += len(chunk)
                    pct = (written / total_size) * 100 if total_size else 100
                    self._set_status(f"Corrupting image... {pct:.1f}%", pct)

            digest = hasher.hexdigest()[:16]
            self._set_status("Corruption finished.", 100)
            self.root.after(
                0,
                lambda: messagebox.showinfo(
                    "Done",
                    (
                        "Corrupted output generated successfully.\n\n"
                        f"Output: {dst}\n"
                        f"SHA256 (truncated): {digest}"
                    ),
                ),
            )
        except Exception as exc:  # noqa: BLE001 - show user-friendly runtime errors
            self._set_status("Corruption failed.", 0)
            self.root.after(0, lambda: messagebox.showerror("Error", str(exc)))

    def _set_status(self, text: str, progress: float) -> None:
        self.root.after(0, lambda: self.status.set(text))
        self.root.after(0, lambda: self.progress.set(progress))


def main() -> None:
    root = tk.Tk()
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    CorruptorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
