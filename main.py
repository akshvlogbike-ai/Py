import os

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.behaviors.focus import FocusBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.codeinput import CodeInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from pygments.lexers import PythonLexer

from runner import Runner

BG = (0.08, 0.10, 0.15, 1)
PANEL = (0.16, 0.20, 0.29, 1)
RUN = (0.13, 0.55, 0.36, 1)
STOP = (0.72, 0.24, 0.27, 1)
START = 'naam = input("Naam: ")\nprint("Namaste", naam)\n'


class Key(Button):
    def __init__(self, text, action, color=PANEL, **kw):
        super().__init__(text=text, background_normal="",
                         background_color=color, font_size=sp(15), **kw)
        self.bind(on_release=lambda *_: action())

    def on_touch_down(self, touch):
        # button dabane par keyboard band na ho
        if self.collide_point(*touch.pos):
            FocusBehavior.ignored_touch.append(touch)
        return super().on_touch_down(touch)


class Editor(CodeInput):
    def insert_text(self, substring, from_undo=False):
        if substring == "\n" and not from_undo:
            line = self.text[:self.cursor_index()].split("\n")[-1]
            indent = line[:len(line) - len(line.lstrip(" "))]
            if line.rstrip().endswith(":"):
                indent += "    "
            substring += indent
        return super().insert_text(substring, from_undo=from_undo)


def row(*widgets, height=46):
    box = BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(2))
    for w in widgets:
        box.add_widget(w)
    return box


class PyCoderApp(App):
    def build(self):
        Window.clearcolor = BG
        Window.softinput_mode = "below_target"
        self.runner = Runner()
        self.folder = os.path.join(self.user_data_dir, "scripts")
        os.makedirs(self.folder, exist_ok=True)

        self.name_box = TextInput(text="main", multiline=False,
                                  font_size=sp(15))
        self.editor = Editor(lexer=PythonLexer(), style_name="monokai",
                             font_name="RobotoMono-Regular",
                             font_size=sp(14), background_color=BG,
                             cursor_color=(1, 1, 1, 1))
        self.stdin = TextInput(hint_text="input() ke jawab, har line ek",
                               size_hint_y=None, height=dp(62),
                               font_size=sp(14))
        self.out = TextInput(readonly=True, size_hint_y=0.55,
                             font_name="RobotoMono-Regular",
                             font_size=sp(13), background_color=PANEL,
                             foreground_color=(0.9, 0.95, 1, 1))

        keys = BoxLayout(size_hint_x=None, spacing=dp(2))
        keys.bind(minimum_width=keys.setter("width"))
        for label in ["Tab", ":", "(", ")", "[", "]", "{", "}", '"', "'",
                      "=", "+", "-", "*", "/", "_", "#", "<", ">"]:
            value = "    " if label == "Tab" else label
            keys.add_widget(Key(label, lambda v=value: self.type_text(v),
                                size_hint_x=None, width=dp(46)))
        strip = ScrollView(size_hint_y=None, height=dp(42),
                           do_scroll_y=False)
        strip.add_widget(keys)

        root = BoxLayout(orientation="vertical", spacing=dp(3),
                         padding=dp(4))
        root.add_widget(row(
            self.name_box,
            Key("Save", self.save, size_hint_x=0.35),
            Key("Open", self.open_list, size_hint_x=0.35),
            Key("New", self.new, size_hint_x=0.35)))
        root.add_widget(self.editor)
        root.add_widget(strip)
        root.add_widget(self.stdin)
        root.add_widget(row(Key("Run", self.run_code, RUN),
                            Key("Stop", self.runner.stop, STOP)))
        root.add_widget(self.out)

        self.draft = os.path.join(self.user_data_dir, "draft.py")
        try:
            with open(self.draft, encoding="utf-8") as f:
                self.editor.text = f.read()
        except FileNotFoundError:
            self.editor.text = START
        Clock.schedule_interval(self.refresh, 0.2)
        return root

    def type_text(self, value):
        self.editor.insert_text(value)
        self.editor.focus = True

    def run_code(self):
        if not self.runner.start(self.editor.text, self.stdin.text):
            self.out.text += "\n[Pehla program abhi chal raha hai]"
        self.save_draft()

    def refresh(self, _dt):
        if self.runner.thread and self.out.text != self.runner.output:
            self.out.text = self.runner.output

    def path(self):
        name = os.path.basename(self.name_box.text.strip()) or "main"
        return os.path.join(self.folder, name.removesuffix(".py") + ".py")

    def save(self):
        try:
            with open(self.path(), "w", encoding="utf-8") as f:
                f.write(self.editor.text)
            self.out.text = "Save ho gaya: " + os.path.basename(self.path())
        except OSError as e:
            self.out.text = f"Save nahi hua: {e}"

    def new(self):
        self.save_draft()
        self.name_box.text = "nayi_file"
        self.editor.text = ""

    def open_list(self):
        files = sorted(f for f in os.listdir(self.folder)
                       if f.endswith(".py"))
        if not files:
            self.out.text = "Abhi koi saved file nahi hai"
            return
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                        spacing=dp(2))
        box.bind(minimum_height=box.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(box)
        popup = Popup(title="File kholiye", content=scroll,
                      size_hint=(0.9, 0.7))

        def load(name):
            with open(os.path.join(self.folder, name),
                      encoding="utf-8") as f:
                self.editor.text = f.read()
            self.name_box.text = name[:-3]
            popup.dismiss()

        for name in files:
            box.add_widget(Key(name, lambda n=name: load(n),
                               size_hint_y=None, height=dp(48)))
        popup.open()

    def save_draft(self):
        with open(self.draft, "w", encoding="utf-8") as f:
            f.write(self.editor.text)

    def on_pause(self):
        self.save_draft()
        return True

    def on_stop(self):
        self.runner.stop()
        self.save_draft()


if __name__ == "__main__":
    PyCoderApp().run()
