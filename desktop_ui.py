"""Theme and sidebar for the desktop app."""

import tkinter as tk
from tkinter import font, messagebox, ttk

from localization import tr

PAGE = "#F2F5FA"
SURFACE = "#FFFFFF"
INK = "#14263F"
MUTED = "#496078"
BORDER = "#CFD9E7"
ACCENT = "#2456C5"
SIDEBAR = "#10213A"


def bind_link_paste(field: ttk.Entry | tk.Text):
    """Share paste handling between shortcuts, the context menu and a button."""
    def paste(_event=None):
        try:
            value = field.clipboard_get().replace("\r\n", "\n").replace("\r", "\n")
        except tk.TclError:
            value = ""
        if not value.strip():
            messagebox.showinfo(tr("Вставить из буфера"), tr("В буфере обмена нет текста."), parent=field)
            return "break"
        field.focus_set()
        if isinstance(field, tk.Text):
            selection = field.tag_ranges("sel")
            if selection:
                field.mark_set("insert", selection[0])
                field.delete(*selection)
            field.insert("insert", value)
            field.see("insert")
        else:
            value = value.strip()
            if "\n" in value:
                messagebox.showinfo(tr("Проверь ссылку"), tr("Вставляй по одной ссылке подписки."), parent=field)
                return "break"
            if field.selection_present():
                start = field.index("sel.first")
                field.delete(start, "sel.last")
                field.icursor(start)
            field.insert("insert", value)
            field.xview("insert")
        return "break"

    def shortcut(event):
        # Windows sends VK_V even when the active keyboard layout produces М.
        if event.keycode == 0x56:
            return paste()

    menu = tk.Menu(field, tearoff=False)
    menu.add_command(label=tr("Вставить из буфера"), command=paste, accelerator="Ctrl+V")
    field.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
    field.bind("<<Paste>>", paste)
    field.bind("<Shift-Insert>", paste)
    if field.tk.call("tk", "windowingsystem") == "win32":
        field.bind("<Control-KeyPress>", shortcut)
    return paste


def configure(root):
    root.configure(background=PAGE)
    root.option_add("*Toplevel.background", SURFACE)
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        font.nametofont(name).configure(family="Segoe UI", size=10)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), background=SURFACE, foreground=INK)
    style.configure("TFrame", background=SURFACE)
    style.configure("Page.TFrame", background=PAGE)
    style.configure("TLabel", background=SURFACE, foreground=INK)
    style.configure("Region.TLabel", foreground="#79500D", background="#FFF4DB", padding=(8, 5))
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"), background=PAGE)
    style.configure("Caption.TLabel", foreground=MUTED, font=("Segoe UI", 10, "bold"))
    style.configure("Metric.TLabel", foreground=INK, font=("Segoe UI", 13, "bold"))
    style.configure("TButton", padding=(10, 5), background="#E7EDF7", bordercolor=BORDER,
                    lightcolor="#E7EDF7", darkcolor="#E7EDF7", focuscolor=ACCENT)
    style.map("TButton", background=[("pressed", "#D1DEF4"), ("active", "#DCE7F8")],
              foreground=[("disabled", "#748499")])
    style.configure("Accent.TButton", background=ACCENT, foreground="#FFFFFF",
                    bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT, focuscolor="#D5E4FF")
    style.map("Accent.TButton", background=[("disabled", "#D9E1EC"), ("pressed", "#153F9B"), ("active", "#1C49AF")],
              foreground=[("disabled", MUTED), ("!disabled", "#FFFFFF")])
    style.configure("TLabelframe", background=SURFACE, bordercolor=BORDER, relief="solid")
    style.configure("TLabelframe.Label", background=SURFACE, foreground=INK, font=("Segoe UI", 10, "bold"))
    for name in ("TEntry", "TCombobox", "TSpinbox"):
        style.configure(name, padding=(7, 4), fieldbackground=SURFACE, bordercolor=BORDER,
                        lightcolor=BORDER, darkcolor=BORDER, insertcolor=INK, arrowcolor=INK)
        style.map(name, fieldbackground=[("readonly", SURFACE)], bordercolor=[("focus", ACCENT)])
    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, rowheight=27, bordercolor=BORDER)
    style.configure("Treeview.Heading", padding=(7, 5), background="#EAF0F8", foreground=INK,
                    font=("Segoe UI", 10, "bold"), relief="flat")
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#FFFFFF")])
    style.layout("Pages.TNotebook.Tab", [])
    style.configure("Pages.TNotebook", background=PAGE, borderwidth=0, padding=0)
    for widget in ("Text", "Listbox"):
        for key, value in {
            "background": SURFACE, "foreground": INK, "selectBackground": ACCENT,
            "selectForeground": "#FFFFFF", "highlightBackground": BORDER, "highlightColor": ACCENT,
            "highlightThickness": 1, "borderWidth": 0, "relief": "flat",
        }.items():
            root.option_add(f"*{widget}.{key}", value)
    root.option_add("*Text.insertBackground", INK)
    root.option_add("*Text.padX", 7)
    root.option_add("*Text.padY", 5)


class Navigation:
    def __init__(self, parent, notebook):
        self.notebook = notebook
        self.buttons = {}
        self.frame = tk.Frame(parent, background=SIDEBAR, width=170)
        self.frame.pack(side="left", fill="y")
        self.frame.pack_propagate(False)
        tk.Label(self.frame, text="FLINT", bg=SIDEBAR, fg="#9EC5FF",
                 font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x", padx=14, pady=(17, 0))
        tk.Label(self.frame, text="Proxy Manager", bg=SIDEBAR, fg="#FFFFFF",
                 font=("Segoe UI", 13, "bold"), anchor="w").pack(fill="x", padx=14, pady=(0, 16))
        for page in notebook.tabs():
            button = tk.Button(
                self.frame, text=notebook.tab(page, "text"), command=lambda p=page: notebook.select(p),
                anchor="w", padx=10, pady=5, background=SIDEBAR, foreground="#D9E5F5",
                activebackground="#253E62", activeforeground="white", relief="flat",
                borderwidth=0, highlightthickness=1, highlightbackground=SIDEBAR, highlightcolor="#9EC5FF",
                takefocus=True,
            )
            button.pack(fill="x", padx=7, pady=1)
            button.bind("<Return>", lambda event: event.widget.invoke())
            self.buttons[page] = button
        notebook.bind("<<NotebookTabChanged>>", self.update, add=True)
        self.update()

    def update(self, _event=None):
        selected = self.notebook.select()
        for page, button in self.buttons.items():
            button.configure(background="#254879" if page == selected else SIDEBAR,
                             foreground="white" if page == selected else "#D9E5F5")
