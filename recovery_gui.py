#!/usr/bin/env python3
"""Tkinter GUI for the lost-data retrieval lab workflow."""

from __future__ import annotations

import argparse
import threading
import traceback
from pathlib import Path
from tkinter import END, filedialog, messagebox, scrolledtext, ttk
import tkinter as tk

import main as lab


class RecoveryLabGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Lost Data Retrieval Lab GUI")
        self.root.geometry("860x640")
        self._apply_dark_theme()

        self.lab_root = tk.StringVar(value="recovery_lab")
        self.filesystem = tk.StringVar(value="ntfs")
        self.delete_count = tk.IntVar(value=3)
        self.recovered_path = tk.StringVar(value="")
        self.manifest_path = tk.StringVar(value="")
        self.output_path = tk.StringVar(value="")

        self._build_ui()
        self._sync_verify_defaults()

    def _apply_dark_theme(self) -> None:
        """Apply a dark palette to ttk widgets and the root window."""
        self.colors = {
            "bg": "#1E1E1E",
            "panel": "#252526",
            "field": "#2D2D30",
            "fg": "#F3F3F3",
            "button": "#3A3D41",
            "accent": "#0E639C",
            "select": "#264F78",
            "disabled": "#8A8A8A",
        }

        self.root.configure(bg=self.colors["bg"])

        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", background=self.colors["bg"], foreground=self.colors["fg"])
        style.configure("TFrame", background=self.colors["bg"])
        style.configure("TLabelframe", background=self.colors["panel"], foreground=self.colors["fg"])
        style.configure("TLabelframe.Label", background=self.colors["panel"], foreground=self.colors["fg"])
        style.configure("TLabel", background=self.colors["bg"], foreground=self.colors["fg"])

        style.configure(
            "TEntry",
            fieldbackground=self.colors["field"],
            foreground=self.colors["fg"],
            insertcolor=self.colors["fg"],
        )

        style.configure(
            "TCombobox",
            fieldbackground=self.colors["field"],
            background=self.colors["panel"],
            foreground=self.colors["fg"],
            arrowcolor=self.colors["fg"],
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", self.colors["field"])],
            foreground=[("readonly", self.colors["fg"])],
            selectbackground=[("readonly", self.colors["select"])],
            selectforeground=[("readonly", self.colors["fg"])],
        )

        style.configure(
            "TSpinbox",
            fieldbackground=self.colors["field"],
            foreground=self.colors["fg"],
            background=self.colors["panel"],
            arrowcolor=self.colors["fg"],
        )

        style.configure("TButton", background=self.colors["button"], foreground=self.colors["fg"], borderwidth=1)
        style.map(
            "TButton",
            background=[("active", self.colors["accent"]), ("pressed", self.colors["select"])],
            foreground=[("disabled", self.colors["disabled"]), ("active", self.colors["fg"])],
        )

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=10)
        container.pack(fill="both", expand=True)

        top = ttk.LabelFrame(container, text="Lab Settings", padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Lab root").grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.lab_root, width=70).grid(row=0, column=1, sticky="w")
        ttk.Button(top, text="Browse", command=self._choose_lab_root).grid(row=0, column=2, padx=6)

        ttk.Label(top, text="Filesystem").grid(row=1, column=0, sticky="w", pady=(8, 0))
        fs_combo = ttk.Combobox(top, textvariable=self.filesystem, values=["ntfs", "fat32"], state="readonly", width=12)
        fs_combo.grid(row=1, column=1, sticky="w", pady=(8, 0))
        fs_combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_verify_defaults())

        ttk.Label(top, text="Delete count").grid(row=1, column=1, sticky="w", padx=(170, 0), pady=(8, 0))
        ttk.Spinbox(top, from_=1, to=100, textvariable=self.delete_count, width=8).grid(row=1, column=1, sticky="w", padx=(255, 0), pady=(8, 0))

        actions = ttk.LabelFrame(container, text="Actions", padding=10)
        actions.pack(fill="x", pady=(10, 0))

        ttk.Button(actions, text="1) Init (create seed files)", command=self.on_init).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="2) Prepare scenario", command=self.on_prepare).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="3) Delete files", command=self.on_delete).pack(side="left", padx=(0, 8))

        verify = ttk.LabelFrame(container, text="Verify Recovery", padding=10)
        verify.pack(fill="x", pady=(10, 0))

        ttk.Label(verify, text="Recovered path").grid(row=0, column=0, sticky="w")
        ttk.Entry(verify, textvariable=self.recovered_path, width=68).grid(row=0, column=1, sticky="w")
        ttk.Button(verify, text="Browse", command=self._choose_recovered_path).grid(row=0, column=2, padx=6)

        ttk.Label(verify, text="Manifest CSV").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(verify, textvariable=self.manifest_path, width=68).grid(row=1, column=1, sticky="w", pady=(8, 0))
        ttk.Button(verify, text="Browse", command=self._choose_manifest_path).grid(row=1, column=2, padx=6, pady=(8, 0))

        ttk.Label(verify, text="Output CSV").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(verify, textvariable=self.output_path, width=68).grid(row=2, column=1, sticky="w", pady=(8, 0))
        ttk.Button(verify, text="Browse", command=self._choose_output_path).grid(row=2, column=2, padx=6, pady=(8, 0))

        ttk.Button(verify, text="4) Verify recovered files", command=self.on_verify).grid(row=3, column=1, sticky="w", pady=(10, 0))

        logs = ttk.LabelFrame(container, text="Logs", padding=10)
        logs.pack(fill="both", expand=True, pady=(10, 0))

        self.log_box = scrolledtext.ScrolledText(
            logs,
            wrap=tk.WORD,
            height=16,
            bg=self.colors["bg"],
            fg=self.colors["fg"],
            insertbackground=self.colors["fg"],
            selectbackground=self.colors["select"],
            selectforeground=self.colors["fg"],
            relief="flat",
            borderwidth=1,
        )
        self.log_box.pack(fill="both", expand=True)

        bottom = ttk.Frame(container)
        bottom.pack(fill="x", pady=(8, 0))
        ttk.Button(bottom, text="Refresh verify defaults", command=self._sync_verify_defaults).pack(side="left")
        ttk.Button(bottom, text="Clear logs", command=self._clear_logs).pack(side="right")

    def _log(self, message: str) -> None:
        self.log_box.insert(END, message.rstrip() + "\n")
        self.log_box.see(END)

    def _clear_logs(self) -> None:
        self.log_box.delete("1.0", END)

    def _choose_lab_root(self) -> None:
        chosen = filedialog.askdirectory(title="Select lab root folder")
        if chosen:
            self.lab_root.set(chosen)
            self._sync_verify_defaults()

    def _choose_recovered_path(self) -> None:
        chosen = filedialog.askdirectory(title="Select recovered files folder")
        if chosen:
            self.recovered_path.set(chosen)

    def _choose_manifest_path(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Select manifest CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if chosen:
            self.manifest_path.set(chosen)

    def _choose_output_path(self) -> None:
        chosen = filedialog.asksaveasfilename(
            title="Save verification CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if chosen:
            self.output_path.set(chosen)

    def _sync_verify_defaults(self) -> None:
        root = Path(self.lab_root.get() or "recovery_lab")
        fs = self.filesystem.get().lower()
        self.manifest_path.set(str(root / f"scenario_{fs}" / "manifest_before_delete.csv"))
        self.output_path.set(str(root / "artifacts" / f"recovery_results_{fs}.csv"))

    def _run_action(self, label: str, action) -> None:
        def worker() -> None:
            self._log(f"--- {label} started ---")
            try:
                action()
            except Exception:
                self._log("[ERROR] Action failed.")
                self._log(traceback.format_exc())
            else:
                self._log(f"[OK] {label} completed.")
            finally:
                self._log(f"--- {label} finished ---\n")

        threading.Thread(target=worker, daemon=True).start()

    def on_init(self) -> None:
        def action() -> None:
            args = argparse.Namespace(lab_root=self.lab_root.get(), force=True)
            lab.cmd_init(args)

        self._run_action("Init", action)

    def on_prepare(self) -> None:
        def action() -> None:
            args = argparse.Namespace(
                lab_root=self.lab_root.get(),
                filesystem=self.filesystem.get(),
                force=True,
            )
            lab.cmd_prepare(args)
            self._sync_verify_defaults()

        self._run_action("Prepare", action)

    def on_delete(self) -> None:
        fs = self.filesystem.get().lower()
        if not messagebox.askyesno("Confirm delete", f"Delete random files from scenario_{fs}?"):
            return

        def action() -> None:
            args = argparse.Namespace(
                lab_root=self.lab_root.get(),
                filesystem=self.filesystem.get(),
                count=self.delete_count.get(),
            )
            lab.cmd_delete(args)

        self._run_action("Delete", action)

    def on_verify(self) -> None:
        if not self.recovered_path.get().strip():
            messagebox.showerror("Missing path", "Please choose the recovered files folder first.")
            return

        def action() -> None:
            args = argparse.Namespace(
                recovered_path=self.recovered_path.get(),
                manifest=self.manifest_path.get(),
                output=self.output_path.get(),
            )
            lab.cmd_verify(args)

        self._run_action("Verify", action)


def run_app() -> None:
    root = tk.Tk()
    app = RecoveryLabGUI(root)
    app._log("Use buttons in order: Init -> Prepare -> Delete -> Verify.")
    root.mainloop()


if __name__ == "__main__":
    run_app()

