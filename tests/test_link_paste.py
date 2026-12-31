import tkinter as tk
import unittest
from tkinter import ttk
from types import SimpleNamespace
from unittest.mock import Mock, patch

import desktop_ui


class LinkPasteTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.url = "https://example.test/abc?token=test%2B1&x=2"
        self.entry = ttk.Entry(self.root)
        self.entry.clipboard_get = Mock(return_value="  " + self.url + "\r\n")
        self.paste = desktop_ui.bind_link_paste(self.entry)

    def test_button_and_virtual_event(self):
        self.paste()
        self.assertEqual(self.entry.get(), self.url)
        self.entry.selection_range(0, "end")
        self.entry.event_generate("<<Paste>>")
        self.assertEqual(self.entry.get(), self.url)
        self.assertEqual(self.entry.clipboard_get.call_count, 2)

    def test_windows_shortcut_uses_virtual_key(self):
        field = Mock()
        field.tk.call.return_value = "win32"
        with patch.object(desktop_ui.tk, "Menu"):
            desktop_ui.bind_link_paste(field)
        bindings = dict(c.args for c in field.bind.call_args_list)
        shortcut = bindings["<Control-KeyPress>"]
        field.selection_present.return_value = False
        field.clipboard_get.return_value = self.url
        for key in ("v", "Cyrillic_em"):
            self.assertEqual(shortcut(SimpleNamespace(keycode=86, keysym=key)), "break")
        self.assertIsNone(shortcut(SimpleNamespace(keycode=67, keysym="c")))
        self.assertEqual(field.insert.call_count, 2)
        self.assertIs(bindings["<Shift-Insert>"], bindings["<<Paste>>"])

    @patch("desktop_ui.messagebox.showinfo")
    def test_empty_or_multiple_urls_preserve_entry(self, info):
        self.entry.insert(0, "keep")
        self.entry.selection_range(0, "end")
        self.entry.clipboard_get.side_effect = [tk.TclError(), " ", self.url + "\n" + self.url]
        for _ in range(3):
            self.paste()
            self.assertEqual(self.entry.get(), "keep")
        self.assertEqual(info.call_count, 3)

    def test_profile_menu_replaces_selection_preserving_lines(self):
        field = tk.Text(self.root)
        field.clipboard_get = Mock(return_value="first\r\nsecond")
        desktop_ui.bind_link_paste(field)
        field.insert("1.0", "a OLD b")
        field.tag_add("sel", "1.2", "1.5")
        menu = next(w for w in field.winfo_children() if isinstance(w, tk.Menu))
        menu.invoke(0)
        self.assertEqual(field.get("1.0", "end-1c"), "a first\nsecond b")
