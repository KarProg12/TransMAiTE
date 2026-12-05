import ctypes
from tkinter import filedialog
import tkinter as tk
from converter import Converter as CNV

# Ostre czcionki na ekranach High-DPI (Windows) - wbudowane w Pythona
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


def draw_rounded_rect(canvas, x1, y1, x2, y2, r=14, **kwargs):
    """Rysuje gladki, zaokraglony prostokat na wbudowanym Canvas."""
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class RoundedButton(tk.Canvas):
    """Nowoczesny, zaokraglony przycisk w czystym tkinter."""
    def __init__(self, parent, text, command, bg_parent, fill="#46B868", hover="#5CC97D",
                 pressed="#156B2E", fg="#0B140E", font=("Segoe UI", 10, "bold"),
                 height=36, radius=12, width=110):
        super().__init__(parent, height=height, width=width, bg=bg_parent, highlightthickness=0, cursor="hand2")
        self.command = command
        self.fill_color = fill
        self.hover_color = hover
        self.pressed_color = pressed
        self.fg_color = fg
        self.font = font
        self.radius = radius
        self.text_str = text

        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", lambda e: self._set_color(self.hover_color))
        self.bind("<Leave>", lambda e: self._set_color(self.fill_color))
        self.bind("<ButtonPress-1>", lambda e: self._set_color(self.pressed_color))
        self.bind("<ButtonRelease-1>", self._on_release)

    def _redraw(self, event=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4:
            return
        self.rect = draw_rounded_rect(self, 1, 1, w - 1, h - 1, r=self.radius, fill=self.fill_color, outline="")
        self.create_text(w // 2, h // 2, text=self.text_str, fill=self.fg_color, font=self.font)

    def _set_color(self, color):
        if hasattr(self, "rect"):
            self.itemconfig(self.rect, fill=color)

    def _on_release(self, event):
        self._set_color(self.hover_color)
        if self.command:
            self.command()


class TransMAiTE:
    def __init__(self):
        # Paleta dopasowana do ikony, spokojna i przyjazna dla oczu
        self.BG_DARK = "#181E1A"        # Ciemne tlo z nuta zieleni
        self.CARD_DARK = "#222A25"      # Karta sekcji
        self.BORDER_DARK = "#36453C"    # Subtelna ramka karty
        self.INPUT_BG = "#121714"       # Tlo pola tekstowego
        self.GREEN_DARK = "#156B2E"     # Ciemna zielen (gorny pasek + klikniecie)
        self.GREEN_MAIN = "#46B868"     # Stonowana, czytelna zielen przyciskow
        self.GREEN_LIGHT = "#1E2D24"    # Pasek statusu
        self.TEXT_LIGHT = "#F2F5F3"     # Miekka biel - wysoki kontrast

        self.root_win = tk.Tk()
        self.root_win.title("TransMAiTE")
        self.root_win.geometry("775x648")
        self.root_win.configure(bg=self.BG_DARK)

        # Gorny pasek
        top = tk.Frame(self.root_win, bg=self.GREEN_DARK, height=46)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="   TransMAiTE", bg=self.GREEN_DARK, fg="white", font=("Segoe UI", 15, "bold")).pack(side="left", fill="y")

        # Lista wybranych plikow .sdlxliff
        self.selected_files = []

        # Sciezki
        self.paths = {}
        for path_key in ["export_files_display", "export_folder", "import_json", "txt_to_import"]:
            self.paths[path_key] = tk.StringVar()

        self.status = tk.StringVar(value="Ready. Start with Step 1 to prepare your files.")

        self.build_ui()
        self.converter = CNV()

    def show_dialog(self, title, message, is_error=False):
        """Zaokraglone, czytelne okno komunikatu."""
        dialog = tk.Toplevel(self.root_win)
        dialog.title(title)
        dialog.configure(bg=self.BG_DARK)
        dialog.resizable(False, False)
        dialog.transient(self.root_win)
        dialog.grab_set()

        card = self.create_rounded_card(dialog, pady=(14, 14), padx=14)
        header_bg = "#D9534F" if is_error else self.GREEN_MAIN
        header_fg = "white" if is_error else "#0B140E"

        pill = tk.Canvas(card, height=34, bg=self.CARD_DARK, highlightthickness=0)
        pill.pack(fill="x", pady=(0, 12))
        pill.bind("<Configure>", lambda e: (
            pill.delete("all"),
            draw_rounded_rect(pill, 0, 0, e.width, e.height, r=10, fill=header_bg, outline=""),
            pill.create_text(14, e.height // 2, text=title, fill=header_fg, font=("Segoe UI", 11, "bold"), anchor="w")
        ))

        tk.Label(card, text=message, bg=self.CARD_DARK, fg=self.TEXT_LIGHT, font=("Segoe UI", 11), wraplength=420, justify="left").pack(anchor="w", pady=(0, 16))
        RoundedButton(card, "OK", dialog.destroy, bg_parent=self.CARD_DARK, height=38, radius=12, font=("Segoe UI", 11, "bold")).pack(fill="x")

        dialog.update_idletasks()
        x = self.root_win.winfo_x() + (self.root_win.winfo_width() - dialog.winfo_width()) // 2
        y = self.root_win.winfo_y() + (self.root_win.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
        self.root_win.wait_window(dialog)

    def create_rounded_card(self, parent, padx=16, pady=(14, 4)):
        """Tworzy zaokraglona karte sekcji z delikatna ramka."""
        wrapper = tk.Canvas(parent, bg=self.BG_DARK, highlightthickness=0)
        wrapper.pack(fill="x", padx=padx, pady=pady)

        body = tk.Frame(wrapper, bg=self.CARD_DARK)
        win_id = wrapper.create_window(14, 14, window=body, anchor="nw")

        def _resize(event=None):
            w = wrapper.winfo_width()
            body.update_idletasks()
            h = body.winfo_reqheight() + 28
            wrapper.configure(height=h)
            wrapper.delete("bg_card")
            draw_rounded_rect(wrapper, 1, 1, w - 1, h - 1, r=16, fill=self.CARD_DARK, outline=self.BORDER_DARK, width=1, tags="bg_card")
            wrapper.tag_lower("bg_card")
            wrapper.itemconfigure(win_id, width=w - 28)

        wrapper.bind("<Configure>", _resize)
        body.bind("<Configure>", _resize)
        return body

    def section(self, step_title, bullets, pill_height=76):
        card = self.create_rounded_card(self.root_win)

        # Zaokraglony pasek naglowka wewnatrz karty
        pill = tk.Canvas(card, height=pill_height, bg=self.CARD_DARK, highlightthickness=0)
        pill.pack(fill="x", pady=(0, 10))

        def _draw_pill(event):
            pill.delete("all")
            draw_rounded_rect(pill, 0, 0, event.width, event.height, r=12, fill=self.GREEN_MAIN, outline="")
            pill.create_text(14, 18, text=step_title, fill="#0B140E", font=("Segoe UI", 11, "bold"), anchor="w")
            pill.create_text(14, 52, text=bullets.lstrip("\n"), fill="#0B140E", font=("Segoe UI", 9, "bold"),
                             anchor="w")

        pill.bind("<Configure>", _draw_pill)

        grid_frame = tk.Frame(card, bg=self.CARD_DARK)
        grid_frame.pack(fill="x")
        return grid_frame

    def row(self, frame, row_number, label, path_variable, choice_type):
        tk.Label(frame, text=label, bg=self.CARD_DARK, fg=self.TEXT_LIGHT, font=("Segoe UI", 10, "bold")).grid(row=row_number, column=0, sticky="w", pady=6)

        # Zaokraglone pole tekstowe
        entry_box = tk.Canvas(frame, height=34, bg=self.CARD_DARK, highlightthickness=0)
        entry_box.grid(row=row_number, column=1, sticky="ew", padx=10, pady=6)

        entry = tk.Entry(
            entry_box,
            textvariable=path_variable,
            bg=self.INPUT_BG,
            fg="white",
            insertbackground="white",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10)
        )
        entry_win = entry_box.create_window(10, 17, window=entry, anchor="w")

        def _resize_entry(event):
            entry_box.delete("box")
            draw_rounded_rect(entry_box, 1, 1, event.width - 1, event.height - 1, r=10, fill=self.INPUT_BG, outline=self.BORDER_DARK, width=1, tags="box")
            entry_box.tag_lower("box")
            entry_box.itemconfigure(entry_win, width=max(20, event.width - 20))

        entry_box.bind("<Configure>", _resize_entry)

        # Zaokraglony przycisk Browse...
        btn = RoundedButton(
            frame,
            text="Browse...",
            command=lambda: self.choose_path(path_variable, choice_type),
            bg_parent=self.CARD_DARK,
            height=34,
            width=105,
            radius=10,
            font=("Segoe UI", 10, "bold")
        )
        btn.grid(row=row_number, column=2, pady=6)
        frame.grid_columnconfigure(1, weight=1)

    def choose_path(self, path_variable, choice_type):
        if choice_type == "files":
            files = filedialog.askopenfilenames(
                title="Select Trados (.sdlxliff) file(s) to translate",
                filetypes=[("SDLXLIFF files", "*.sdlxliff"), ("All files", "*.*")]
            )
            if files:
                self.selected_files = [f.replace("\\", "/") for f in files]
                first_file = self.selected_files[0]
                folder = first_file.rsplit("/", 1)[0]

                if len(self.selected_files) == 1:
                    path_variable.set(first_file)
                    name = first_file.rsplit("/", 1)[-1].rsplit(".", 1)[0]
                    project_folder = folder + "/" + name
                else:
                    path_variable.set(f"[{len(self.selected_files)} files selected] in {folder}")
                    project_folder = folder + "/_TransMAiTE_batch"

                self.paths["export_folder"].set(project_folder)
                self.paths["import_json"].set(project_folder + "/export.json")
                self.paths["txt_to_import"].set(project_folder + "/target.txt")

        elif choice_type == "json":
            chosen = filedialog.askopenfilename(
                title="Select the project data file (export.json)",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            if chosen:
                path_variable.set(chosen.replace("\\", "/"))

        elif choice_type == "txt":
            chosen = filedialog.askopenfilename(
                title="Select the file with your translations (target.txt)",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if chosen:
                path_variable.set(chosen.replace("\\", "/"))

        elif choice_type == "folder":
            chosen = filedialog.askdirectory(
                title="Choose where to save the extracted text files"
            )
            if chosen:
                chosen = chosen.replace("\\", "/")
                path_variable.set(chosen)
                if path_variable is self.paths["export_folder"]:
                    self.paths["import_json"].set(chosen + "/export.json")
                    self.paths["txt_to_import"].set(chosen + "/target.txt")

    def on_export_click(self):
        out_folder = self.paths["export_folder"].get()
        if not self.selected_files or not out_folder:
            self.show_dialog("Missing files", "Please select your Trados file(s) and an output folder first.", is_error=True)
            return
        try:
            count = self.converter.export(self.selected_files, out_folder)
            message = f"Success! Extracted {count} sentences to translate. Check 'source.txt' in your output folder."
            self.status.set(message)
            self.show_dialog("Export Complete", message)
        except Exception as error:
            self.status.set("ERROR: " + str(error))
            self.show_dialog("Error", str(error), is_error=True)

    def on_import_click(self):
        txt_file = self.paths["txt_to_import"].get()
        json_file = self.paths["import_json"].get()
        if not txt_file or not json_file:
            self.show_dialog("Missing files", "Please select both 'export.json' and your translated 'target.txt' file.", is_error=True)
            return
        try:
            count = self.converter.import_many(txt_file, json_file)
            if count == 0:
                message = "Nothing imported: 'target.txt' is empty or has a different number of lines than 'source.txt'."
                self.status.set(message)
                self.show_dialog("Nothing Imported", message, is_error=True)
            else:
                message = f"Success! Saved {count} translated sentences back into your Trados file(s)."
                self.status.set(message)
                self.show_dialog("Import Complete", message)
        except Exception as error:
            self.status.set("ERROR: " + str(error))
            self.show_dialog("Error", str(error), is_error=True)

    def build_ui(self):
        # Sekcja Export (Krok 1)
        export_frame = self.section(
            "STEP 1: Prepare text for translation",
            "\n1. Select your Trados file(s) and output folder\n2. Click Export to create 'source.txt' (to translate) & 'target.txt' (paste translation here)"
        )
        self.row(export_frame, 0, "Trados file(s):", self.paths["export_files_display"], "files")
        self.row(export_frame, 1, "Save folder:", self.paths["export_folder"], "folder")
        RoundedButton(
            export_frame,
            text="1. Extract Text to Translate (Export)",
            command=self.on_export_click,
            bg_parent=self.CARD_DARK,
            height=40,
            radius=12,
            font=("Segoe UI", 11, "bold")
        ).grid(row=2, column=0, columnspan=3, sticky="ew", pady=(10, 0))

        # Sekcja Import (Krok 2)
        import_frame = self.section(
            "STEP 2: Put translated text back into Trados .sdlxliff file",
            "1. Translate 'source.txt' -> paste into 'target.txt' (keep same line count)\n2. Click Import below"
        )
        self.row(import_frame, 0, "Project file (JSON):", self.paths["import_json"], "json")
        self.row(import_frame, 1, "Translated file (TXT):", self.paths["txt_to_import"], "txt")
        RoundedButton(
            import_frame,
            text="2. Save Translations into Trados (Import)",
            command=self.on_import_click,
            bg_parent=self.CARD_DARK,
            height=40,
            radius=12,
            font=("Segoe UI", 11, "bold")
        ).grid(row=2, column=0, columnspan=3, sticky="ew", pady=(10, 0))

        # Status na dole
        status_bar = tk.Frame(self.root_win, bg=self.GREEN_LIGHT, height=38)
        status_bar.pack(fill="x", side="bottom")
        tk.Label(status_bar, textvariable=self.status, bg=self.GREEN_LIGHT, fg=self.TEXT_LIGHT,
                 font=("Segoe UI", 10)).pack(anchor="w", padx=16, pady=7)

    def run(self):
        self.root_win.mainloop()


if __name__ == "__main__":
    plugin = TransMAiTE()
    plugin.run()
