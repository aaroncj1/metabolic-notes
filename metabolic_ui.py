#!/usr/bin/env python3
"""
Metabolic Notes UI - a simple Tkinter desktop app.

This app mirrors the CLI workflow with a focused GUI:
- Today note editor
- WHAT anchor editor
- Extracted notes browser
- Weekly review view
- Action tag counts
"""

import os
import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import List, Optional

DEFAULT_WHAT_TEMPLATE = (
    "# WHAT\n\n"
    "## What I am becoming\n\n\n"
    "## What I am building\n\n\n"
    "## What I am learning\n\n"
)

DEFAULT_EXTRACTED_TEMPLATE = (
    "# [Title]\n\n"
    "#To-Argue\n\n"
    "[The sentence or paragraph that survived extraction]\n\n"
    "Context: [when/where/feeling when this thought emerged]\n"
)

TAG_PATTERN = re.compile(r"#To-[A-Za-z0-9_-]+")


def resolve_notes_dir() -> Path:
    notes_dir = os.environ.get("NOTES_DIR")
    if notes_dir:
        return Path(notes_dir).expanduser()
    return Path.home() / "Work" / "notes"


def load_template(name: str, fallback: str) -> str:
    templates_dir = Path(__file__).resolve().parent / "templates"
    template_path = templates_dir / name
    if template_path.exists():
        try:
            return template_path.read_text(encoding="utf-8")
        except OSError:
            return fallback
    return fallback


class MetabolicApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Metabolic Notes")
        self.root.geometry("1100x750")
        self.root.minsize(900, 600)

        self.templates = {
            "what": load_template("WHAT.md", DEFAULT_WHAT_TEMPLATE),
            "extracted": load_template("extracted-note.md", DEFAULT_EXTRACTED_TEMPLATE),
        }

        self.notes_dir = resolve_notes_dir()
        self.daily_dir: Optional[Path] = None
        self.extracted_dir: Optional[Path] = None
        self.what_file: Optional[Path] = None
        self.current_extracted_file: Optional[Path] = None

        self.status_var = tk.StringVar(value="Ready")

        self.setup_notes_dirs()
        self.build_ui()
        self.refresh_all()

    def setup_notes_dirs(self) -> None:
        self.notes_dir = self.notes_dir.expanduser()
        self.daily_dir = self.notes_dir / "daily"
        self.extracted_dir = self.notes_dir / "extracted"
        self.what_file = self.notes_dir / "WHAT.md"

        self.daily_dir.mkdir(parents=True, exist_ok=True)
        self.extracted_dir.mkdir(parents=True, exist_ok=True)
        if not self.what_file.exists():
            self.what_file.write_text(self.templates["what"], encoding="utf-8")
        self.ensure_today_file()

    def ensure_today_file(self) -> None:
        today_path = self.today_file()
        if not today_path.exists():
            today_path.write_text(f"# {date.today():%Y-%m-%d}\n", encoding="utf-8")

    def today_file(self) -> Path:
        if not self.daily_dir:
            raise RuntimeError("Daily directory not initialized.")
        return self.daily_dir / f"{date.today():%Y-%m-%d}.md"

    def build_ui(self) -> None:
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)

        self.build_today_tab()
        self.build_what_tab()
        self.build_extracted_tab()
        self.build_week_tab()
        self.build_tags_tab()
        self.build_settings_tab()

        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill="x", side="bottom")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, anchor="w")
        status_label.pack(fill="x", padx=8, pady=4)

    def build_today_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(frame)
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=8, pady=6)

        ttk.Button(toolbar, text="Save", command=self.save_today).pack(side="left")
        ttk.Button(toolbar, text="Reload", command=self.load_today).pack(side="left", padx=(6, 0))

        self.today_text = tk.Text(frame, wrap="word", undo=True)
        today_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.today_text.yview)
        self.today_text.configure(yscrollcommand=today_scroll.set)
        self.today_text.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=(0, 6))
        today_scroll.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 6))

        quick_frame = ttk.Frame(frame)
        quick_frame.grid(row=2, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 8))
        quick_frame.columnconfigure(1, weight=1)

        ttk.Label(quick_frame, text="Quick add:").grid(row=0, column=0, sticky="w")
        self.quick_add_var = tk.StringVar()
        quick_entry = ttk.Entry(quick_frame, textvariable=self.quick_add_var)
        quick_entry.grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(quick_frame, text="Add", command=self.quick_add).grid(row=0, column=2, padx=(6, 0))

        self.notebook.add(frame, text="Today")

    def build_what_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(frame)
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=8, pady=6)

        ttk.Button(toolbar, text="Save", command=lambda: self.save_what(self.what_text)).pack(side="left")
        ttk.Button(toolbar, text="Reload", command=self.load_what).pack(side="left", padx=(6, 0))

        self.what_text = tk.Text(frame, wrap="word", undo=True)
        what_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.what_text.yview)
        self.what_text.configure(yscrollcommand=what_scroll.set)
        self.what_text.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=(0, 6))
        what_scroll.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 6))

        self.notebook.add(frame, text="WHAT")

    def build_extracted_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(frame)
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=8, pady=6)

        ttk.Button(toolbar, text="New", command=self.new_extracted).pack(side="left")
        ttk.Button(toolbar, text="Save", command=self.save_extracted).pack(side="left", padx=(6, 0))
        ttk.Button(toolbar, text="Reload", command=self.refresh_extracted_list).pack(
            side="left", padx=(6, 0)
        )

        self.extracted_list = tk.Listbox(frame, width=35, exportselection=False)
        list_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.extracted_list.yview)
        self.extracted_list.configure(yscrollcommand=list_scroll.set)
        self.extracted_list.grid(row=1, column=0, sticky="ns", padx=(8, 0), pady=(0, 6))
        list_scroll.grid(row=1, column=0, sticky="nse", padx=(8, 0), pady=(0, 6))

        self.extracted_text = tk.Text(frame, wrap="word", undo=True)
        extracted_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.extracted_text.yview)
        self.extracted_text.configure(yscrollcommand=extracted_scroll.set)
        self.extracted_text.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 6))
        extracted_scroll.grid(row=1, column=2, sticky="ns", padx=(0, 8), pady=(0, 6))

        self.extracted_list.bind("<<ListboxSelect>>", lambda _event: self.load_selected_extracted())

        self.notebook.add(frame, text="Extracted")

    def build_week_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(frame)
        toolbar.grid(row=0, column=0, sticky="ew", padx=8, pady=6)
        ttk.Button(toolbar, text="Refresh", command=self.refresh_week).pack(side="left")
        ttk.Button(toolbar, text="Save WHAT", command=lambda: self.save_what(self.week_what_text)).pack(
            side="left", padx=(6, 0)
        )

        pane = ttk.Panedwindow(frame, orient="horizontal")
        pane.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 6))

        week_frame = ttk.Frame(pane)
        week_frame.columnconfigure(0, weight=1)
        week_frame.rowconfigure(0, weight=1)
        self.week_text = tk.Text(week_frame, wrap="word", state="disabled")
        week_scroll = ttk.Scrollbar(week_frame, orient="vertical", command=self.week_text.yview)
        self.week_text.configure(yscrollcommand=week_scroll.set)
        self.week_text.grid(row=0, column=0, sticky="nsew")
        week_scroll.grid(row=0, column=1, sticky="ns")

        what_frame = ttk.Frame(pane)
        what_frame.columnconfigure(0, weight=1)
        what_frame.rowconfigure(0, weight=1)
        self.week_what_text = tk.Text(what_frame, wrap="word", undo=True)
        week_what_scroll = ttk.Scrollbar(what_frame, orient="vertical", command=self.week_what_text.yview)
        self.week_what_text.configure(yscrollcommand=week_what_scroll.set)
        self.week_what_text.grid(row=0, column=0, sticky="nsew")
        week_what_scroll.grid(row=0, column=1, sticky="ns")

        pane.add(week_frame, weight=1)
        pane.add(what_frame, weight=1)

        self.notebook.add(frame, text="Week Review")

    def build_tags_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(frame)
        toolbar.grid(row=0, column=0, sticky="ew", padx=8, pady=6)
        ttk.Button(toolbar, text="Refresh", command=self.refresh_tags).pack(side="left")

        self.tags_text = tk.Text(frame, wrap="word", state="disabled")
        tags_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tags_text.yview)
        self.tags_text.configure(yscrollcommand=tags_scroll.set)
        self.tags_text.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=(0, 6))
        tags_scroll.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=(0, 6))

        self.notebook.add(frame, text="Tags")

    def build_settings_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Notes directory:").grid(row=0, column=0, sticky="w", padx=8, pady=10)
        self.notes_dir_var = tk.StringVar(value=str(self.notes_dir))
        notes_entry = ttk.Entry(frame, textvariable=self.notes_dir_var)
        notes_entry.grid(row=0, column=1, sticky="ew", padx=8, pady=10)

        ttk.Button(frame, text="Browse", command=self.browse_notes_dir).grid(row=0, column=2, padx=8)
        ttk.Button(frame, text="Apply", command=self.apply_notes_dir).grid(row=0, column=3, padx=8)

        help_text = (
            "Tip: set NOTES_DIR in your shell to make this default.\n"
            "This UI uses the same structure as the CLI."
        )
        ttk.Label(frame, text=help_text, foreground="#555").grid(
            row=1, column=0, columnspan=4, sticky="w", padx=8
        )

        self.notebook.add(frame, text="Settings")

    def set_status(self, message: str) -> None:
        self.status_var.set(message)

    def read_file(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ""
        except OSError as exc:
            messagebox.showerror("Read error", f"Could not read {path}:\n{exc}")
            return ""

    def write_file(self, path: Path, content: str) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Write error", f"Could not write {path}:\n{exc}")
            return
        self.set_status(f"Saved {path}")

    def set_text(self, widget: tk.Text, content: str, readonly: bool = False) -> None:
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        if readonly:
            widget.config(state="disabled")

    def refresh_all(self) -> None:
        self.load_today()
        self.load_what()
        self.refresh_extracted_list()
        self.refresh_week()
        self.refresh_tags()

    def load_today(self) -> None:
        self.ensure_today_file()
        self.set_text(self.today_text, self.read_file(self.today_file()))
        self.set_status("Loaded today's note.")

    def save_today(self) -> None:
        content = self.today_text.get("1.0", "end-1c")
        self.write_file(self.today_file(), content)

    def quick_add(self) -> None:
        text = self.quick_add_var.get().strip()
        if not text:
            messagebox.showinfo("Quick add", "Add some text first.")
            return
        stamp = datetime.now().strftime("%H:%M")
        entry = f"\n---\n{stamp} | {text}"
        try:
            with self.today_file().open("a", encoding="utf-8") as handle:
                handle.write(entry)
        except OSError as exc:
            messagebox.showerror("Quick add", f"Could not append to note:\n{exc}")
            return
        self.today_text.insert("end", entry)
        self.quick_add_var.set("")
        self.set_status("Appended to today's note.")

    def load_what(self) -> None:
        if not self.what_file:
            return
        content = self.read_file(self.what_file)
        self.set_text(self.what_text, content)
        if hasattr(self, "week_what_text"):
            self.set_text(self.week_what_text, content)
        self.set_status("Loaded WHAT.")

    def save_what(self, source_widget: tk.Text) -> None:
        if not self.what_file:
            return
        content = source_widget.get("1.0", "end-1c")
        self.write_file(self.what_file, content)
        self.load_what()

    def refresh_extracted_list(self) -> None:
        if not self.extracted_dir:
            return
        files = sorted(self.extracted_dir.glob("*.md"))
        self.extracted_list.delete(0, "end")
        for item in files:
            self.extracted_list.insert("end", item.name)
        if files:
            self.extracted_list.selection_set(0)
            self.load_selected_extracted()
        else:
            self.current_extracted_file = None
            self.set_text(self.extracted_text, "")
        self.set_status("Extracted list refreshed.")

    def load_selected_extracted(self) -> None:
        if not self.extracted_dir:
            return
        selection = self.extracted_list.curselection()
        if not selection:
            return
        filename = self.extracted_list.get(selection[0])
        self.current_extracted_file = self.extracted_dir / filename
        self.set_text(self.extracted_text, self.read_file(self.current_extracted_file))
        self.set_status(f"Loaded {filename}.")

    def save_extracted(self) -> None:
        if not self.current_extracted_file:
            messagebox.showinfo("Save extracted", "Select an extracted note first.")
            return
        content = self.extracted_text.get("1.0", "end-1c")
        self.write_file(self.current_extracted_file, content)

    def new_extracted(self) -> None:
        if not self.extracted_dir:
            return
        title = simpledialog.askstring("New extracted note", "Title:")
        if not title:
            return
        slug = re.sub(r"[^A-Za-z0-9_-]+", "-", title).strip("-").lower()
        if not slug:
            messagebox.showinfo("New extracted note", "Please use a different title.")
            return
        filename = f"{slug}.md"
        path = self.extracted_dir / filename
        if path.exists():
            overwrite = messagebox.askyesno("New extracted note", f"{filename} exists. Overwrite?")
            if not overwrite:
                return
        content = self.templates["extracted"].replace("[Title]", title)
        self.write_file(path, content)
        self.refresh_extracted_list()
        names = list(self.extracted_list.get(0, "end"))
        if filename in names:
            index = names.index(filename)
            self.extracted_list.selection_clear(0, "end")
            self.extracted_list.selection_set(index)
            self.load_selected_extracted()

    def refresh_week(self) -> None:
        content = self.build_week_review()
        self.set_text(self.week_text, content, readonly=True)
        self.load_what()
        self.set_status("Week review refreshed.")

    def build_week_review(self) -> str:
        if not self.daily_dir:
            return ""
        chunks: List[str] = []
        for offset in range(6, -1, -1):
            day = date.today() - timedelta(days=offset)
            day_file = self.daily_dir / f"{day:%Y-%m-%d}.md"
            if day_file.exists():
                chunks.append(self.read_file(day_file))
                chunks.append("\n---\n")
        if not chunks:
            return "No daily notes found for the last 7 days."
        return "".join(chunks).rstrip() + "\n"

    def refresh_tags(self) -> None:
        if not self.notes_dir:
            return
        counts = Counter()
        for path in self.notes_dir.rglob("*.md"):
            for tag in TAG_PATTERN.findall(self.read_file(path)):
                counts[tag] += 1
        if counts:
            lines = [f"{count:>4}  {tag}" for tag, count in counts.most_common()]
            content = "\n".join(lines) + "\n"
        else:
            content = "No action tags found.\n"
        self.set_text(self.tags_text, content, readonly=True)
        self.set_status("Tags refreshed.")

    def browse_notes_dir(self) -> None:
        selected = filedialog.askdirectory(initialdir=str(self.notes_dir))
        if selected:
            self.notes_dir_var.set(selected)

    def apply_notes_dir(self) -> None:
        new_dir = self.notes_dir_var.get().strip()
        if not new_dir:
            messagebox.showinfo("Notes directory", "Please choose a notes directory.")
            return
        self.notes_dir = Path(new_dir).expanduser()
        self.setup_notes_dirs()
        self.refresh_all()
        self.set_status(f"Notes directory set to {self.notes_dir}")


def main() -> None:
    root = tk.Tk()
    app = MetabolicApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
