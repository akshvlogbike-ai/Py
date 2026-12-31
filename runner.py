"""Asli Python code chalata hai (exec), output capture karta hai."""
import contextlib
import linecache
import sys
import threading
import traceback

LIMIT = 20000


class Stopped(BaseException):
    pass


class Runner:
    def __init__(self):
        self.thread = None
        self.stop_event = threading.Event()
        self.output = ""

    @property
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def write(self, text):
        self.output = (self.output + text)[-LIMIT:]
        return len(text)

    def flush(self):
        pass

    def start(self, code, stdin=""):
        if self.running:
            return False
        self.output = ""
        self.stop_event.clear()
        self.thread = threading.Thread(
            target=self._run, args=(code, stdin), daemon=True)
        self.thread.start()
        return True

    def stop(self):
        self.stop_event.set()

    def _trace(self, frame, event, arg):
        if self.stop_event.is_set():
            raise Stopped()
        return self._trace

    def _run(self, code, stdin):
        lines = iter(stdin.splitlines())

        def fake_input(prompt=""):
            self.write(str(prompt))
            try:
                value = next(lines)
            except StopIteration:
                raise EOFError("Input box mein aur lines likhiye") from None
            self.write(value + "\n")
            return value

        linecache.cache["<code>"] = (
            len(code), None, code.splitlines(True), "<code>")
        scope = {"__name__": "__main__", "input": fake_input}
        with contextlib.redirect_stdout(self):
            try:
                compiled = compile(code, "<code>", "exec")
                sys.settrace(self._trace)
                exec(compiled, scope)
                sys.settrace(None)
                self.write("\n[Program khatam]")
            except Stopped:
                self.write("\n[Roka gaya]")
            except SystemExit:
                self.write("\n[exit]")
            except BaseException as e:
                sys.settrace(None)
                tb = e.__traceback__.tb_next
                self.write("".join(
                    traceback.format_exception(type(e), e, tb)))
            finally:
                sys.settrace(None)
