"""
gui.py - Tkinter GUI for the Microscope Specimen Size Calculator
=================================================================
Phase C: Full graphical interface replacing the CLI.

Features:
  - Username input field
  - Image upload with live preview
  - Dropdown (Combobox) for microscope type selection
  - Dropdown for output unit selection
  - Calculate button with validation
  - Step-by-step result display
  - Database history viewer with delete capability

Run:  python gui.py

Dependencies: Pillow (pip install Pillow)
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os

from calculator import (
    MICROSCOPE_TYPES,
    UNIT_CONVERSIONS,
    validate_username,
    validate_measured_size,
    calculate_real_size,
    convert_units,
    calculation_breakdown,
)
from database import (
    init_db,
    save_record,
    get_all_records,
    get_records_by_username,
    delete_record,
    delete_all_records,
)


# ---------------------------------------------------------------------------
# Colour Palette & Styling Constants
# ---------------------------------------------------------------------------

COLOURS = {
    "bg":           "#1a1b2e",      # deep navy background
    "surface":      "#232540",      # card / panel background
    "surface_alt":  "#2a2d4a",      # alternate surface
    "primary":      "#6c63ff",      # purple accent
    "primary_hover":"#5a52e0",      # darker purple on hover
    "success":      "#00c9a7",      # teal green
    "danger":       "#ff6b6b",      # soft red
    "text":         "#e8e8f0",      # light text
    "text_dim":     "#8888aa",      # muted text
    "border":       "#3a3d5c",      # subtle border
    "input_bg":     "#2e3150",      # input field bg
    "tree_bg":      "#1e2038",      # treeview bg
    "tree_sel":     "#3d3f6e",      # treeview selected row
}

FONT_FAMILY = "Segoe UI"
FONT        = (FONT_FAMILY, 10)
FONT_BOLD   = (FONT_FAMILY, 10, "bold")
FONT_TITLE  = (FONT_FAMILY, 16, "bold")
FONT_HEADER = (FONT_FAMILY, 12, "bold")
FONT_MONO   = ("Consolas", 10)

IMAGE_PREVIEW_SIZE = (220, 180)


# ---------------------------------------------------------------------------
# Custom Themed Widgets
# ---------------------------------------------------------------------------

class StyledButton(tk.Frame):
    """A custom flat button using Frame + Label for reliable cross-platform rendering."""

    def __init__(self, parent, text, command, bg=None, fg=None,
                 hover_bg=None, width=180, height=38, **kwargs):
        super().__init__(parent, bg=COLOURS["surface"], **kwargs)
        self._bg = bg or COLOURS["primary"]
        self._fg = fg or "#ffffff"
        self._hover_bg = hover_bg or COLOURS["primary_hover"]
        self._command = command

        self._label = tk.Label(
            self, text=text, font=FONT_BOLD,
            fg=self._fg, bg=self._bg,
            width=width // 9, height=1,
            cursor="hand2", padx=8, pady=4,
        )
        self._label.pack(fill="both", expand=True)

        # Bind hover and click events to the label
        self._label.bind("<Enter>", lambda e: self._label.configure(bg=self._hover_bg))
        self._label.bind("<Leave>", lambda e: self._label.configure(bg=self._bg))
        self._label.bind("<ButtonRelease-1>", lambda e: self._command())


# ---------------------------------------------------------------------------
# Main Application Window
# ---------------------------------------------------------------------------

class MicroscopeApp(tk.Tk):
    """Root window for the Microscope Specimen Size Calculator."""

    def __init__(self):
        super().__init__()
        self.title("Microscope Specimen Size Calculator")
        self.configure(bg=COLOURS["bg"])
        self.minsize(1000, 700)
        self.geometry("1080x750")

        # State
        self._image_path: str | None = None
        self._photo_image: ImageTk.PhotoImage | None = None  # prevent GC

        # Initialise database
        init_db()

        # Configure ttk styles
        self._setup_styles()

        # Build UI
        self._build_header()
        self._build_body()

        # Load history on startup
        self.refresh_history()

    # ------------------------------------------------------------------
    # ttk Style Setup
    # ------------------------------------------------------------------

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        # Combobox
        style.configure("Custom.TCombobox",
                         fieldbackground=COLOURS["input_bg"],
                         background=COLOURS["primary"],
                         foreground=COLOURS["text"],
                         selectbackground=COLOURS["primary"],
                         selectforeground="#fff",
                         borderwidth=0,
                         padding=6)
        style.map("Custom.TCombobox",
                  fieldbackground=[("readonly", COLOURS["input_bg"])],
                  selectbackground=[("readonly", COLOURS["primary"])],
                  selectforeground=[("readonly", "#ffffff")])

        # Treeview
        style.configure("History.Treeview",
                         background=COLOURS["tree_bg"],
                         foreground=COLOURS["text"],
                         fieldbackground=COLOURS["tree_bg"],
                         borderwidth=0,
                         rowheight=28,
                         font=FONT)
        style.configure("History.Treeview.Heading",
                         background=COLOURS["surface_alt"],
                         foreground=COLOURS["text"],
                         borderwidth=0,
                         font=FONT_BOLD)
        style.map("History.Treeview",
                  background=[("selected", COLOURS["tree_sel"])],
                  foreground=[("selected", "#ffffff")])

        # Scrollbar
        style.configure("Vertical.TScrollbar",
                         background=COLOURS["surface_alt"],
                         troughcolor=COLOURS["tree_bg"],
                         borderwidth=0)

    # ------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------

    def _build_header(self):
        header = tk.Frame(self, bg=COLOURS["surface"], height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Microscope Specimen Size Calculator",
                 font=FONT_TITLE, fg=COLOURS["primary"],
                 bg=COLOURS["surface"]).pack(side="left", padx=20, pady=12)

        tk.Label(header, text="Phase C - GUI",
                 font=FONT, fg=COLOURS["text_dim"],
                 bg=COLOURS["surface"]).pack(side="right", padx=20)

    # ------------------------------------------------------------------
    # Body (two-column + bottom history)
    # ------------------------------------------------------------------

    def _build_body(self):
        body = tk.Frame(self, bg=COLOURS["bg"])
        body.pack(fill="both", expand=True, padx=16, pady=12)

        # Top row: input panel (left) + result panel (right)
        top = tk.Frame(body, bg=COLOURS["bg"])
        top.pack(fill="both", expand=False)

        self._build_input_panel(top)
        self._build_result_panel(top)

        # Bottom: history table
        self._build_history_panel(body)

    # ------------------------------------------------------------------
    # Input Panel (left)
    # ------------------------------------------------------------------

    def _build_input_panel(self, parent):
        card = tk.Frame(parent, bg=COLOURS["surface"], padx=20, pady=16)
        card.pack(side="left", fill="both", expand=True, padx=(0, 8))

        tk.Label(card, text="Calculation Input", font=FONT_HEADER,
                 fg=COLOURS["text"], bg=COLOURS["surface"]).pack(anchor="w")
        tk.Frame(card, bg=COLOURS["primary"], height=2).pack(fill="x", pady=(4, 14))

        # --- Username ---
        self._add_label(card, "Username")
        self.username_var = tk.StringVar()
        self._add_entry(card, self.username_var, "Enter your name...")

        # --- Measured Size ---
        self._add_label(card, "Measured Specimen Size (mm)")
        self.measured_var = tk.StringVar()
        self._add_entry(card, self.measured_var, "e.g. 25.0")

        # --- Image Upload ---
        self._add_label(card, "Specimen Image")
        img_frame = tk.Frame(card, bg=COLOURS["surface"])
        img_frame.pack(fill="x", pady=(0, 10))

        self.image_preview = tk.Label(
            img_frame, text="No image selected",
            font=FONT, fg=COLOURS["text_dim"], bg=COLOURS["input_bg"],
            width=30, height=10, relief="flat", anchor="center",
        )
        self.image_preview.pack(side="left", padx=(0, 10))

        btn_frame = tk.Frame(img_frame, bg=COLOURS["surface"])
        btn_frame.pack(side="left", fill="y")

        StyledButton(btn_frame, "Upload Image", self._upload_image,
                     width=140, height=34).pack(pady=(0, 6))

        self.image_name_label = tk.Label(
            btn_frame, text="No file chosen", font=(FONT_FAMILY, 9),
            fg=COLOURS["text_dim"], bg=COLOURS["surface"], wraplength=140,
        )
        self.image_name_label.pack()

        # --- Microscope Type ---
        self._add_label(card, "Microscope Type")
        self.microscope_var = tk.StringVar()
        microscope_names = list(MICROSCOPE_TYPES.keys())
        combo_micro = ttk.Combobox(
            card, textvariable=self.microscope_var,
            values=microscope_names, state="readonly",
            style="Custom.TCombobox", font=FONT,
        )
        combo_micro.pack(fill="x", pady=(0, 10), ipady=4)
        combo_micro.current(0)

        # --- Output Unit ---
        self._add_label(card, "Output Unit")
        self.unit_var = tk.StringVar()
        unit_labels = [f"{k} - {v['label']}" for k, v in UNIT_CONVERSIONS.items()]
        combo_unit = ttk.Combobox(
            card, textvariable=self.unit_var,
            values=unit_labels, state="readonly",
            style="Custom.TCombobox", font=FONT,
        )
        combo_unit.pack(fill="x", pady=(0, 14), ipady=4)
        combo_unit.current(0)

        # --- Calculate Button ---
        StyledButton(card, "Calculate", self._on_calculate,
                     bg=COLOURS["success"], hover_bg="#00b397",
                     width=200, height=42).pack(pady=(4, 0))

    # ------------------------------------------------------------------
    # Result Panel (right)
    # ------------------------------------------------------------------

    def _build_result_panel(self, parent):
        card = tk.Frame(parent, bg=COLOURS["surface"], padx=20, pady=16)
        card.pack(side="right", fill="both", expand=True, padx=(8, 0))

        tk.Label(card, text="Calculation Result", font=FONT_HEADER,
                 fg=COLOURS["text"], bg=COLOURS["surface"]).pack(anchor="w")
        tk.Frame(card, bg=COLOURS["success"], height=2).pack(fill="x", pady=(4, 14))

        self.result_text = tk.Text(
            card, font=FONT_MONO, fg=COLOURS["text"], bg=COLOURS["tree_bg"],
            relief="flat", wrap="word", height=18, padx=12, pady=10,
            insertbackground=COLOURS["text"],
        )
        self.result_text.pack(fill="both", expand=True)
        self.result_text.insert("1.0", "Results will appear here after calculation...")
        self.result_text.configure(state="disabled")

    # ------------------------------------------------------------------
    # History Panel (bottom)
    # ------------------------------------------------------------------

    def _build_history_panel(self, parent):
        card = tk.Frame(parent, bg=COLOURS["surface"], padx=20, pady=16)
        card.pack(fill="both", expand=True, pady=(12, 0))

        # Header row with title + action buttons
        header_row = tk.Frame(card, bg=COLOURS["surface"])
        header_row.pack(fill="x")

        tk.Label(header_row, text="Calculation History", font=FONT_HEADER,
                 fg=COLOURS["text"], bg=COLOURS["surface"]).pack(side="left")

        # Filter entry
        tk.Label(header_row, text="Filter user:", font=FONT,
                 fg=COLOURS["text_dim"], bg=COLOURS["surface"]).pack(side="left", padx=(30, 4))
        self.filter_var = tk.StringVar()
        filter_entry = tk.Entry(
            header_row, textvariable=self.filter_var, font=FONT,
            bg=COLOURS["input_bg"], fg=COLOURS["text"],
            insertbackground=COLOURS["text"], relief="flat", width=16,
        )
        filter_entry.pack(side="left", ipady=3, padx=(0, 6))
        filter_entry.bind("<Return>", lambda e: self.refresh_history())

        StyledButton(header_row, "Filter", self.refresh_history,
                     width=70, height=30).pack(side="left", padx=(0, 4))
        StyledButton(header_row, "Show All", self._show_all,
                     width=80, height=30).pack(side="left", padx=(0, 16))
        StyledButton(header_row, "Delete Selected", self._delete_selected,
                     bg=COLOURS["danger"], hover_bg="#e05555",
                     width=130, height=30).pack(side="right", padx=(4, 0))
        StyledButton(header_row, "Delete All", self._delete_all,
                     bg=COLOURS["danger"], hover_bg="#e05555",
                     width=100, height=30).pack(side="right")

        tk.Frame(card, bg=COLOURS["primary"], height=2).pack(fill="x", pady=(10, 10))

        # Treeview
        columns = ("id", "username", "measured", "microscope", "result", "timestamp")
        self.tree = ttk.Treeview(
            card, columns=columns, show="headings",
            style="History.Treeview", height=8,
        )

        col_config = {
            "id":         ("ID",        50,  "center"),
            "username":   ("Username", 110,  "w"),
            "measured":   ("Measured",  90,  "center"),
            "microscope": ("Microscope",240, "w"),
            "result":     ("Result",   130,  "center"),
            "timestamp":  ("Timestamp",150,  "center"),
        }
        for col, (heading, width, anchor) in col_config.items():
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor=anchor, minwidth=width)

        scrollbar = ttk.Scrollbar(card, orient="vertical",
                                   command=self.tree.yview,
                                   style="Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # ------------------------------------------------------------------
    # Helper Widget Builders
    # ------------------------------------------------------------------

    def _add_label(self, parent, text):
        tk.Label(parent, text=text, font=FONT_BOLD,
                 fg=COLOURS["text_dim"], bg=COLOURS["surface"]).pack(
            anchor="w", pady=(0, 2))

    def _add_entry(self, parent, var, placeholder=""):
        entry = tk.Entry(
            parent, textvariable=var, font=FONT,
            bg=COLOURS["input_bg"], fg=COLOURS["text"],
            insertbackground=COLOURS["text"], relief="flat",
        )
        entry.pack(fill="x", ipady=6, pady=(0, 10))
        # Placeholder behaviour
        if placeholder:
            var.set(placeholder)
            entry.configure(fg=COLOURS["text_dim"])

            def on_focus_in(e):
                if var.get() == placeholder:
                    var.set("")
                    entry.configure(fg=COLOURS["text"])

            def on_focus_out(e):
                if not var.get().strip():
                    var.set(placeholder)
                    entry.configure(fg=COLOURS["text_dim"])

            entry.bind("<FocusIn>", on_focus_in)
            entry.bind("<FocusOut>", on_focus_out)

    # ------------------------------------------------------------------
    # Image Upload
    # ------------------------------------------------------------------

    def _upload_image(self):
        filetypes = [
            ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp *.tiff *.webp"),
            ("All files",   "*.*"),
        ]
        path = filedialog.askopenfilename(
            title="Select Specimen Image", filetypes=filetypes
        )
        if not path:
            return

        self._image_path = path
        self.image_name_label.configure(text=os.path.basename(path),
                                        fg=COLOURS["success"])
        # Show preview
        try:
            img = Image.open(path)
            img.thumbnail(IMAGE_PREVIEW_SIZE, Image.LANCZOS)
            self._photo_image = ImageTk.PhotoImage(img)
            self.image_preview.configure(
                image=self._photo_image, text="", width=0, height=0
            )
        except Exception as e:
            self.image_preview.configure(text=f"Preview error:\n{e}")

    # ------------------------------------------------------------------
    # Calculate
    # ------------------------------------------------------------------

    def _on_calculate(self):
        # --- Validation ---
        # Username
        username_raw = self.username_var.get()
        if username_raw in ("", "Enter your name..."):
            messagebox.showwarning("Validation", "Please enter your username.")
            return
        try:
            username = validate_username(username_raw)
        except ValueError as e:
            messagebox.showwarning("Validation", str(e))
            return

        # Measured size
        measured_raw = self.measured_var.get()
        if measured_raw in ("", "e.g. 25.0"):
            messagebox.showwarning("Validation",
                                    "Please enter the measured specimen size.")
            return
        try:
            measured_mm = validate_measured_size(measured_raw)
        except ValueError as e:
            messagebox.showwarning("Validation", str(e))
            return

        # Image
        if not self._image_path:
            messagebox.showwarning("Validation",
                                    "Please upload a specimen image.")
            return

        # Microscope
        microscope_name = self.microscope_var.get()
        if microscope_name not in MICROSCOPE_TYPES:
            messagebox.showwarning("Validation",
                                    "Please select a microscope type.")
            return
        magnification = MICROSCOPE_TYPES[microscope_name]

        # Unit
        unit_selection = self.unit_var.get()
        unit_key = unit_selection.split(" - ")[0]
        if unit_key not in UNIT_CONVERSIONS:
            messagebox.showwarning("Validation",
                                    "Please select an output unit.")
            return

        # --- Calculate ---
        real_mm = calculate_real_size(measured_mm, magnification)
        converted = convert_units(real_mm, unit_key)

        # --- Display result ---
        report = calculation_breakdown(
            username=username,
            measured_mm=measured_mm,
            microscope_name=microscope_name,
            magnification=magnification,
            unit_key=unit_key,
        )
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", report)
        self.result_text.configure(state="disabled")

        # --- Save to database ---
        row_id = save_record(
            username=username,
            measured_mm=measured_mm,
            microscope=microscope_name,
            magnification=magnification,
            real_size_mm=real_mm,
            output_unit=unit_key,
            converted=converted,
        )
        messagebox.showinfo("Saved",
                            f"Calculation saved to database (ID: {row_id}).")
        self.refresh_history()

    # ------------------------------------------------------------------
    # History Actions
    # ------------------------------------------------------------------

    def refresh_history(self):
        """Reload the treeview with current DB records."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        filter_user = self.filter_var.get().strip()
        if filter_user:
            records = get_records_by_username(filter_user)
        else:
            records = get_all_records()

        for r in records:
            result_str = f"{r['converted']:.6g} {r['output_unit']}"
            self.tree.insert("", "end", values=(
                r["id"], r["username"], f"{r['measured_mm']:.4f}",
                r["microscope"], result_str, r["timestamp"],
            ))

    def _show_all(self):
        self.filter_var.set("")
        self.refresh_history()

    def _delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Delete", "No record selected.")
            return
        record_id = self.tree.item(selected[0])["values"][0]
        if messagebox.askyesno("Confirm Delete",
                                f"Delete record #{record_id}?"):
            delete_record(int(record_id))
            self.refresh_history()

    def _delete_all(self):
        if messagebox.askyesno("Confirm Delete",
                                "Delete ALL records? This cannot be undone."):
            delete_all_records()
            self.refresh_history()


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = MicroscopeApp()
    app.mainloop()
