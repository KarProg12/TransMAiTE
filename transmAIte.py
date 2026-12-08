import ctypes
import math
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog

# Ostre renderowanie czcionek na ekranach High-DPI (Windows)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


def _hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


def draw_rounded_rect(canvas, x1, y1, x2, y2, r=6, fill="", outline="", width=1, tags=""):
    """Rysuje delikatnie zaokraglony prostokat w stylu Windows 11."""
    w = x2 - x1
    h = y2 - y1
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=width, tags=tags)

    d = r * 2
    if fill:
        canvas.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline="", tags=tags)
        canvas.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline="", tags=tags)
        canvas.create_arc(x1, y1, x1 + d, y1 + d, start=90, extent=90, fill=fill, outline="", tags=tags)
        canvas.create_arc(x2 - d, y1, x2, y1 + d, start=0, extent=90, fill=fill, outline="", tags=tags)
        canvas.create_arc(x1, y2 - d, x1 + d, y2, start=180, extent=90, fill=fill, outline="", tags=tags)
        canvas.create_arc(x2 - d, y2 - d, x2, y2, start=270, extent=90, fill=fill, outline="", tags=tags)

    if outline:
        canvas.create_arc(x1, y1, x1 + d, y1 + d, start=90, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_arc(x2 - d, y1, x2, y1 + d, start=0, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_arc(x1, y2 - d, x1 + d, y2, start=180, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_arc(x2 - d, y2 - d, x2, y2, start=270, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_line(x1 + r, y1, x2 - r, y1, fill=outline, width=width, tags=tags)
        canvas.create_line(x1 + r, y2, x2 - r, y2, fill=outline, width=width, tags=tags)
        canvas.create_line(x1, y1 + r, x1, y2 - r, fill=outline, width=width, tags=tags)
        canvas.create_line(x2, y1 + r, x2, y2 - r, fill=outline, width=width, tags=tags)


def draw_rounded_gradient(canvas, x1, y1, x2, y2, color_start, color_end, bg_color, r=6, tags=""):
    """Rysuje plynny poziomy gradient z subtelnym zaokragleniem naroznikow."""
    w = int(x2 - x1)
    h = int(y2 - y1)
    if w <= 2 or h <= 2:
        return

    r1, g1, b1 = _hex_to_rgb(color_start)
    r2, g2, b2 = _hex_to_rgb(color_end)

    step = 2
    for x in range(0, w, step):
        ratio = x / max(1, w - 1)
        nr = int(r1 + (r2 - r1) * ratio)
        ng = int(g1 + (g2 - g1) * ratio)
        nb = int(b1 + (b2 - b1) * ratio)
        color = f"#{nr:02x}{ng:02x}{nb:02x}"
        canvas.create_rectangle(x1 + x, y1, min(x2, x1 + x + step), y2, fill=color, outline="", tags=tags)

    for dx in range(r):
        dy = r - int(math.sqrt(max(0, r * r - (r - dx) * (r - dx))))
        if dy > 0:
            canvas.create_line(x1 + dx, y1, x1 + dx, y1 + dy, fill=bg_color, tags=tags)
            canvas.create_line(x1 + dx, y2 - dy, x1 + dx, y2, fill=bg_color, tags=tags)
            canvas.create_line(x2 - dx - 1, y1, x2 - dx - 1, y1 + dy, fill=bg_color, tags=tags)
            canvas.create_line(x2 - dx - 1, y2 - dy, x2 - dx - 1, y2, fill=bg_color, tags=tags)


def draw_gradient_input_box(canvas, w, h, color_start, color_end, inner_bg, outer_bg, r=6, border_w=2, tags="box"):
    """Rysuje pole tekstowe z obramowaniem w postaci gradientu i rogami w stylu Windows 11."""
    if w <= 6 or h <= 6:
        return
    draw_rounded_gradient(canvas, 0, 0, w, h, color_start, color_end, outer_bg, r=r, tags=tags)
    draw_rounded_rect(
        canvas, border_w, border_w, w - border_w, h - border_w,
        r=max(2, r - border_w), fill=inner_bg, outline="", tags=tags
    )

class RoundedButton(tk.Canvas):
    """Lekki przycisk w stylu Windows 11 z obsluga jednolitego koloru oraz gradientu."""

    def __init__(self, parent, text, command, bg_parent, fill="#46B868", hover="#5CC97D",
                 pressed="#156B2E", end_fill=None, end_hover=None, end_pressed=None,
                 fg="#0B140E", font=("Segoe UI", 10, "bold"), height=36, radius=6, width=115):
        super().__init__(parent, height=height, width=width, bg=bg_parent, highlightthickness=0, cursor="hand2")
        self.command = command
        self.bg_parent = bg_parent
        self.fill_pair = (fill, end_fill or fill)
        self.hover_pair = (hover, end_hover or hover)
        self.pressed_pair = (pressed, end_pressed or pressed)
        self.current_pair = self.fill_pair
        self.fg_color = fg
        self.font = font
        self.radius = radius
        self.text_str = text
        self.enabled = True

        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _redraw(self, _event=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4:
            return

        c_start, c_end = self.current_pair if self.enabled else ("#36453C", "#36453C")
        if c_start == c_end:
            draw_rounded_rect(self, 1, 1, w - 1, h - 1, r=self.radius, fill=c_start, outline="")
        else:
            draw_rounded_gradient(
                self, 1, 1, w - 1, h - 1,
                color_start=c_start, color_end=c_end,
                bg_color=self.bg_parent, r=self.radius
            )
        self.create_text(w // 2, h // 2, text=self.text_str, fill=self.fg_color, font=self.font)

    def _set_pair(self, pair):
        if self.enabled and self.current_pair != pair:
            self.current_pair = pair
            self._redraw()

    def _on_enter(self, _event):
        self._set_pair(self.hover_pair)

    def _on_leave(self, _event):
        self._set_pair(self.fill_pair)

    def _on_press(self, _event):
        self._set_pair(self.pressed_pair)

    def _on_release(self, _event):
        if not self.enabled:
            return
        self._set_pair(self.hover_pair)
        if self.command:
            self.command()

    def set_enabled(self, state: bool):
        self.enabled = state
        self.configure(cursor="hand2" if state else "watch")
        self._redraw()


class TransMAiTE:
    # Paleta kolorow dopasowana do ikony oraz wysokiego kontrastu dla czarnego tekstu
    BG_DARK = "#181E1A"          # Glebokie tlo okna
    CARD_DARK = "#222A25"        # Tlo kart sekcji
    BORDER_DARK = "#36453C"      # Ramka kart
    INPUT_BG = "#121714"         # Tlo pol wpisywania
    TEXT_LIGHT = "#F2F5F3"       # Zlamana biel dla etykiet
    TEXT_DARK = "#0B140E"        # Gleboka czern dla napisow na belkach i przyciskach

    # Akcenty Zielen
    GREEN_DARK = "#156B2E"
    GREEN_MAIN = "#038c43"
    GREEN_HOVER = "#5CC97D"
    GREEN_LIGHT = "#1E2D24"
    GREEN_MUTED = "#2B5E3C"      # Stonowana zielen do obramowania nieaktywnych pol

    # Akcenty Przygaszony Blekit
    BLUE_MAIN = "#4E89B8"
    BLUE_HOVER = "#639CC9"
    BLUE_PRESSED = "#36658C"
    BLUE_MUTED = "#2E4E69"       # Stonowany blekit do obramowania nieaktywnych pol

    def __init__(self):
        self.root_win = tk.Tk()
        self.root_win.title("TransMAiTE")
        self.root_win.geometry("780x606")
        self.root_win.minsize(720, 575)
        self.root_win.configure(bg=self.BG_DARK)

        self._icon_img = None
        self.selected_files = []
        self._converter = None

        self.paths = {
            key: tk.StringVar()
            for key in ("export_files_display", "export_folder", "import_json", "txt_to_import")
        }
        self.status = tk.StringVar(value="Ready. Start with Step 1 to select your Trados file(s).")

        self.build_ui()
        self._set_dark_titlebar(self.root_win)
        self._load_icon()

    def _set_dark_titlebar(self, window):
        """Ustawia ciemny pasek tytulowy Windows 10/11 dla dowolnego okna."""
        try:
            window.update()
            hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 20, ctypes.byref(ctypes.c_int(1)), 4
            )
        except Exception:
            pass

    def _load_icon(self):
        """Laduje ikone aplikacji z pliku .png lub .ico (zarowno w skrypcie, jak i w PyInstaller)."""
        base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))

        png_names = "TransMAiTE_icon.png"
        ico_names = "TransMAiTE_icon.ico"

        # 1. Priorytetowo probujemy zaladowac PNG za pomoca iconphoto (najbardziej niezawodne)
        for name in png_names:
            png_path = os.path.join(base_path, name)
            if os.path.isfile(png_path):
                try:
                    self._icon_img = tk.PhotoImage(file=png_path)
                    self.root_win.iconphoto(True, self._icon_img)
                    return
                except tk.TclError as err:
                    print(f"Could not load PNG icon '{png_path}': {err}")

        # 2. Zapasowo szukamy plikow .ico
        icon_paths = [os.path.join(base_path, name) for name in ico_names]
        try:
            icon_paths.extend(
                os.path.join(base_path, name)
                for name in os.listdir(base_path)
                if name.lower().endswith(".ico")
            )
        except OSError:
            pass

        checked_paths = set()
        for ico_path in icon_paths:
            normalized_path = os.path.normcase(os.path.abspath(ico_path))
            if normalized_path in checked_paths:
                continue
            checked_paths.add(normalized_path)

            if not os.path.isfile(ico_path):
                continue

            try:
                self.root_win.iconbitmap(ico_path)
                return
            except tk.TclError as err:
                print(f"Could not load ICO icon '{ico_path}': {err}")

        print(
            "TransMAiTE icon was not found. Put the .png or .ico file next to "
            "transmAIte.py (or include it in the PyInstaller bundle)."
        )

    def _get_converter(self):
        """Leniwy import klasy Converter dopiero w momencie pierwszego uzycia."""
        if self._converter is None:
            from converter import Converter as CNV
            self._converter = CNV()
        return self._converter

    def show_dialog(self, title, message, accent=None, is_error=False, open_folder=None):
        """Okno komunikatu z rogami w stylu Windows 11 i dopasowanymi kolorami."""
        dialog = tk.Toplevel(self.root_win)
        dialog.title(title)
        dialog.configure(bg=self.BG_DARK)
        dialog.resizable(False, False)
        dialog.transient(self.root_win)
        dialog.grab_set()
        self._set_dark_titlebar(dialog)

        error_fill = "#C95A5A"
        error_hover = "#D97070"
        error_pressed = "#9E3E3E"

        card = self.create_rounded_card(dialog, pady=(14, 14), padx=14)
        header_bg = error_fill if is_error else (accent or self.GREEN_MAIN)

        pill = tk.Canvas(card, height=36, bg=self.CARD_DARK, highlightthickness=0)
        pill.pack(fill="x", pady=(0, 12))
        pill.bind("<Configure>", lambda e: (
            pill.delete("all"),
            draw_rounded_rect(pill, 0, 0, e.width, e.height, r=6, fill=header_bg, outline=""),
            pill.create_text(14, e.height // 2, text=title, fill=self.TEXT_DARK, font=("Segoe UI", 11, "bold"), anchor="w")
        ))

        tk.Label(
            card, text=message, bg=self.CARD_DARK, fg=self.TEXT_LIGHT,
            font=("Segoe UI", 11), wraplength=430, justify="left"
        ).pack(anchor="w", pady=(0, 16))

        if is_error:
            btn_fill, btn_hover, btn_pressed = error_fill, error_hover, error_pressed
        elif accent == self.BLUE_MAIN:
            btn_fill, btn_hover, btn_pressed = self.BLUE_MAIN, self.BLUE_HOVER, self.BLUE_PRESSED
        else:
            btn_fill, btn_hover, btn_pressed = self.GREEN_MAIN, self.GREEN_HOVER, self.GREEN_DARK

        btn_row = tk.Frame(card, bg=self.CARD_DARK)
        btn_row.pack(fill="x")

        if open_folder and os.path.isdir(open_folder):
            def _open_and_close():
                os.startfile(os.path.normpath(open_folder))
                dialog.destroy()

            RoundedButton(
                btn_row, "Open Folder", _open_and_close, bg_parent=self.CARD_DARK,
                fill=self.BLUE_MAIN, hover=self.BLUE_HOVER, pressed=self.BLUE_PRESSED,
                height=38, radius=6, font=("Segoe UI", 11, "bold")
            ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        RoundedButton(
            btn_row, "OK", dialog.destroy, bg_parent=self.CARD_DARK,
            fill=btn_fill, hover=btn_hover, pressed=btn_pressed,
            height=38, radius=6, font=("Segoe UI", 11, "bold")
        ).pack(side="left", fill="x", expand=True)

        dialog.update_idletasks()
        x = self.root_win.winfo_x() + (self.root_win.winfo_width() - dialog.winfo_width()) // 2
        y = self.root_win.winfo_y() + (self.root_win.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
        self.root_win.wait_window(dialog)

    def create_rounded_card(self, parent, padx=16, pady=(14, 4)):
        wrapper = tk.Canvas(parent, bg=self.BG_DARK, highlightthickness=0)
        wrapper.pack(fill="x", padx=padx, pady=pady)

        body = tk.Frame(wrapper, bg=self.CARD_DARK)
        win_id = wrapper.create_window(14, 14, window=body, anchor="nw")

        def _resize(_event=None):
            w = wrapper.winfo_width()
            if w < 10:
                return
            body.update_idletasks()
            h = body.winfo_reqheight() + 28
            wrapper.configure(height=h)
            wrapper.delete("bg_card")
            draw_rounded_rect(
                wrapper, 1, 1, w - 1, h - 1, r=8,
                fill=self.CARD_DARK, outline=self.BORDER_DARK, width=1, tags="bg_card"
            )
            wrapper.tag_lower("bg_card")
            wrapper.itemconfigure(win_id, width=w - 28)

        wrapper.bind("<Configure>", _resize)
        body.bind("<Configure>", _resize)
        return body

    def section(self, step_title, bullets, pill_height=80, accent_color=None, end_color=None):
        start_col = accent_color or self.GREEN_MAIN
        end_col = end_color or start_col
        card = self.create_rounded_card(self.root_win)

        pill = tk.Canvas(card, height=pill_height, bg=self.CARD_DARK, highlightthickness=0)
        pill.pack(fill="x", pady=(0, 10))

        clean_bullets = bullets.lstrip("\n")

        def _draw_pill(event):
            pill.delete("all")
            if start_col == end_col:
                draw_rounded_rect(pill, 0, 0, event.width, event.height, r=6, fill=start_col, outline="")
            else:
                draw_rounded_gradient(
                    pill, 0, 0, event.width, event.height,
                    color_start=start_col, color_end=end_col,
                    bg_color=self.CARD_DARK, r=6
                )
            pill.create_text(14, 18, text=step_title, fill=self.TEXT_DARK, font=("Segoe UI", 11, "bold"), anchor="w")
            pill.create_text(14, 52, text=clean_bullets, fill=self.TEXT_DARK, font=("Segoe UI", 9, "bold"), anchor="w")

        pill.bind("<Configure>", _draw_pill)

        grid_frame = tk.Frame(card, bg=self.CARD_DARK)
        grid_frame.pack(fill="x")
        return grid_frame

    def row(self, frame, row_number, label, path_variable, choice_type, browse_blue=False, reverse_fade=False):
        tk.Label(
            frame, text=label, bg=self.CARD_DARK, fg=self.TEXT_LIGHT, font=("Segoe UI", 10, "bold")
        ).grid(row=row_number, column=0, sticky="w", pady=6)

        entry_box = tk.Canvas(frame, height=34, bg=self.CARD_DARK, highlightthickness=0)
        entry_box.grid(row=row_number, column=1, sticky="ew", padx=10, pady=6)

        entry = tk.Entry(
            entry_box, textvariable=path_variable, bg=self.INPUT_BG, fg="white",
            insertbackground="white", relief="flat", bd=0, font=("Segoe UI", 10)
        )
        entry_win = entry_box.create_window(10, 17, window=entry, anchor="w")

        idle_cols = (self.BLUE_MUTED, self.GREEN_MUTED) if reverse_fade else (self.GREEN_MUTED, self.BLUE_MUTED)
        focus_cols = (self.BLUE_MAIN, self.GREEN_MAIN) if reverse_fade else (self.GREEN_MAIN, self.BLUE_MAIN)
        state = {"focused": False}

        def _draw_box():
            w, h = entry_box.winfo_width(), entry_box.winfo_height()
            if w < 10:
                return
            c1, c2 = focus_cols if state["focused"] else idle_cols
            entry_box.delete("box")
            draw_gradient_input_box(
                entry_box, w, h, c1, c2,
                inner_bg=self.INPUT_BG, outer_bg=self.CARD_DARK, r=6, border_w=2, tags="box"
            )
            entry_box.tag_lower("box")
            entry_box.itemconfigure(entry_win, width=max(20, w - 20))

        def _set_focus(val):
            state["focused"] = val
            _draw_box()

        entry_box.bind("<Configure>", lambda _e: _draw_box())
        entry.bind("<FocusIn>", lambda _e: _set_focus(True))
        entry.bind("<FocusOut>", lambda _e: _set_focus(False))

        RoundedButton(
            frame,
            text="Browse...",
            command=lambda: self.choose_path(path_variable, choice_type),
            bg_parent=self.CARD_DARK,
            fill=self.BLUE_MAIN if browse_blue else self.GREEN_MAIN,
            hover=self.BLUE_HOVER if browse_blue else self.GREEN_HOVER,
            pressed=self.BLUE_PRESSED if browse_blue else self.GREEN_DARK,
            height=34,
            width=115,
            radius=6,
            font=("Segoe UI", 10, "bold")
        ).grid(row=row_number, column=2, sticky="e", pady=6)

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
                    project_folder = f"{folder}/{name}"
                else:
                    path_variable.set(f"[{len(self.selected_files)} files selected] in {folder}")
                    project_folder = f"{folder}/_TransMAiTE_batch"

                self.paths["export_folder"].set(project_folder)
                self.paths["import_json"].set(f"{project_folder}/export.json")
                self.paths["txt_to_import"].set(f"{project_folder}/target.txt")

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
            chosen = filedialog.askdirectory(title="Choose where to save the extracted text files")
            if chosen:
                chosen = chosen.replace("\\", "/")
                path_variable.set(chosen)
                if path_variable is self.paths["export_folder"]:
                    self.paths["import_json"].set(f"{chosen}/export.json")
                    self.paths["txt_to_import"].set(f"{chosen}/target.txt")

    def _open_folder_from_var(self, path_var, is_file=False):
        raw_path = path_var.get().strip()
        folder_path = os.path.dirname(raw_path) if is_file else raw_path
        if folder_path and os.path.isdir(folder_path):
            os.startfile(os.path.normpath(folder_path))
        else:
            self.show_dialog("Folder not found", "Please select a valid path or run Step 1 Export first.", is_error=True)

    def _run_in_background(self, button, working_text, task_fn, on_success):
        button.set_enabled(False)
        self.status.set(working_text)

        def _worker():
            try:
                result = task_fn()
                self.root_win.after(0, lambda: self._finish_task(button, lambda: on_success(result)))
            except Exception as err:
                err_msg = str(err)
                self.root_win.after(0, lambda: self._finish_task(
                    button, lambda: self._handle_error(err_msg)
                ))

        threading.Thread(target=_worker, daemon=True).start()

    def _finish_task(self, button, callback):
        button.set_enabled(True)
        callback()

    def _handle_error(self, err_msg):
        self.status.set(f"ERROR: {err_msg}")
        self.show_dialog("Error", err_msg, is_error=True)

    def on_export_click(self):
        out_folder = self.paths["export_folder"].get()
        if not self.selected_files or not out_folder:
            self.show_dialog("Missing files", "Please select your Trados file(s) and an output folder first.", is_error=True)
            return

        files_copy = list(self.selected_files)

        def _task():
            return self._get_converter().export(files_copy, out_folder)

        def _done(count):
            message = (
                f"Done! Extracted {count} sentences.\n\n"
                "• source.txt = original text to translate (copy from here)\n"
                "• target.txt = empty file for your translation (paste here)"
            )
            self.status.set(f"Extracted {count} sentences. Translate 'source.txt' and paste into 'target.txt'.")
            self.show_dialog("Step 1 Complete", message, accent=self.GREEN_MAIN, open_folder=out_folder)

        self._run_in_background(self.export_btn, "Extracting sentences from Trados files...", _task, _done)

    def on_import_click(self):
        txt_file = self.paths["txt_to_import"].get()
        json_file = self.paths["import_json"].get()
        if not txt_file or not json_file:
            self.show_dialog("Missing files", "Please select both 'export.json' and your translated 'target.txt' file.", is_error=True)
            return

        def _task():
            return self._get_converter().import_many(txt_file, json_file)

        def _done(count):
            if count == 0:
                message = "Nothing imported: 'target.txt' is empty or has a different number of lines than 'source.txt'."
                self.status.set(message)
                self.show_dialog("Nothing Imported", message, is_error=True)
            else:
                message = f"Success! Saved {count} translated sentences back into your Trados file(s)."
                self.status.set(message)
                self.show_dialog("Import Complete", message, accent=self.BLUE_MAIN, open_folder=os.path.dirname(txt_file))

        self._run_in_background(self.import_btn, "Saving translations back into Trados files...", _task, _done)

    def build_ui(self):
        # Sekcja Export (Krok 1: zielony -> blekit, przyciski Browse blekitne)
        export_frame = self.section(
            "STEP 1: Prepare text for translation",
            "1. Select your Trados file(s) and output folder\n"
            "2. Click Export to create 'source.txt' (to translate) & 'target.txt' (paste translation here)",
            pill_height=80,
            accent_color=self.GREEN_MAIN,
            end_color=self.BLUE_MAIN
        )
        self.row(export_frame, 0, "Trados file(s):", self.paths["export_files_display"], "files", browse_blue=True)
        self.row(export_frame, 1, "Save folder:", self.paths["export_folder"], "folder", browse_blue=True)

        self.export_btn = RoundedButton(
            export_frame,
            text="1. Export",
            command=self.on_export_click,
            bg_parent=self.CARD_DARK,
            fill=self.GREEN_MAIN,
            hover=self.GREEN_HOVER,
            pressed=self.GREEN_DARK,
            end_fill=self.BLUE_MAIN,
            end_hover=self.BLUE_HOVER,
            end_pressed=self.BLUE_PRESSED,
            height=40,
            radius=6,
            font=("Segoe UI", 11, "bold")
        )
        self.export_btn.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(0, 10), pady=(10, 0))

        RoundedButton(
            export_frame,
            text="Open Folder",
            command=lambda: self._open_folder_from_var(self.paths["export_folder"], is_file=False),
            bg_parent=self.CARD_DARK,
            fill=self.BLUE_MAIN,
            hover=self.BLUE_HOVER,
            pressed=self.BLUE_PRESSED,
            height=40,
            width=115,
            radius=6,
            font=("Segoe UI", 10, "bold")
        ).grid(row=2, column=2, sticky="e", pady=(10, 0))

        # Sekcja Import (Krok 2: blekit -> zielony, przyciski Browse zielone)
        import_frame = self.section(
            "STEP 2: Put translated text back into Trados .sdlxliff file",
            "Translate 'source.txt' -> paste into 'target.txt' (keep same line count) -> click Import below",
            pill_height=74,
            accent_color=self.BLUE_MAIN,
            end_color=self.GREEN_MAIN
        )
        self.row(import_frame, 0, "Project file (JSON):", self.paths["import_json"], "json", browse_blue=False, reverse_fade=True)
        self.row(import_frame, 1, "Your translation (TXT):", self.paths["txt_to_import"], "txt", browse_blue=False, reverse_fade=True)

        self.import_btn = RoundedButton(
            import_frame,
            text="2. Import",
            command=self.on_import_click,
            bg_parent=self.CARD_DARK,
            fill=self.BLUE_MAIN,
            hover=self.BLUE_HOVER,
            pressed=self.BLUE_PRESSED,
            end_fill=self.GREEN_MAIN,
            end_hover=self.GREEN_HOVER,
            end_pressed=self.GREEN_DARK,
            height=40,
            radius=6,
            font=("Segoe UI", 11, "bold")
        )
        self.import_btn.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(0, 10), pady=(10, 0))

        RoundedButton(
            import_frame,
            text="Open Folder",
            command=lambda: self._open_folder_from_var(self.paths["txt_to_import"], is_file=True),
            bg_parent=self.CARD_DARK,
            fill=self.GREEN_MAIN,
            hover=self.GREEN_HOVER,
            pressed=self.GREEN_DARK,
            height=40,
            width=115,
            radius=6,
            font=("Segoe UI", 10, "bold")
        ).grid(row=2, column=2, sticky="e", pady=(10, 0))

        # Status na dole
        status_bar = tk.Frame(self.root_win, bg=self.GREEN_LIGHT, height=38)
        status_bar.pack(fill="x", side="bottom")
        tk.Label(
            status_bar, textvariable=self.status, bg=self.GREEN_LIGHT,
            fg=self.TEXT_LIGHT, font=("Segoe UI", 10)
        ).pack(anchor="w", padx=16, pady=7)

    def run(self):
        self.root_win.mainloop()


if __name__ == "__main__":
    plugin = TransMAiTE()
    plugin.run()