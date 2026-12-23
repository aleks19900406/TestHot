from __future__ import annotations

import html
import os
import queue
import subprocess
import sys
import threading
import time
import webbrowser
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import BooleanVar, StringVar, Tk, filedialog, messagebox
from tkinter import ttk
from typing import Dict, List, Optional, Tuple, Union


APP_TITLE = "Python Test Runner"
TEST_PATTERN = "test_*.py"


@dataclass(frozen=True)
class TestFile:
    path: Path
    display: str


QueueItem = Union[str, Tuple[str, object]]


class TestRunnerApp:
    def __init__(self, root: Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1100x720")
        self.root.minsize(850, 560)

        self.project_dir = Path(__file__).resolve().parent
        self.report_dir = self.project_dir.parent / "reports" / "ui_runner"
        self.test_files = []  # type: List[TestFile]
        self.test_vars = {}  # type: Dict[str, BooleanVar]
        self.output_queue = queue.Queue()  # type: queue.Queue[QueueItem]
        self.current_process = None  # type: Optional[subprocess.Popen]
        self.latest_report = None  # type: Optional[Path]

        self.search_var = StringVar()
        self.status_var = StringVar(value="Pripravljeno")
        self.command_var = StringVar(value="pytest")
        self.report_var = StringVar(value=str(self.report_dir))

        self._build_ui()
        self.refresh_tests()
        self._poll_queue()

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        top = ttk.Frame(self.root, padding=(12, 10, 12, 8))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text="Iskanje").grid(row=0, column=0, sticky="w")
        search = ttk.Entry(top, textvariable=self.search_var)
        search.grid(row=0, column=1, sticky="ew", padx=(8, 10))
        search.bind("<KeyRelease>", lambda _event: self._render_tests())

        ttk.Button(top, text="Osvezi", command=self.refresh_tests).grid(row=0, column=2, padx=(0, 8))
        ttk.Button(top, text="Izberi vse", command=self.select_all).grid(row=0, column=3, padx=(0, 8))
        ttk.Button(top, text="Odstrani izbor", command=self.clear_selection).grid(row=0, column=4)

        main = ttk.PanedWindow(self.root, orient="horizontal")
        main.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))

        left = ttk.Frame(main)
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)
        main.add(left, weight=3)

        self.tests_frame = ttk.Frame(left)
        canvas = self._scrollable_frame(left, self.tests_frame)
        canvas.grid(row=0, column=0, sticky="nsew")

        right = ttk.Frame(main)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        main.add(right, weight=2)

        controls = ttk.LabelFrame(right, text="Zagon", padding=10)
        controls.grid(row=0, column=0, sticky="ew")
        controls.columnconfigure(1, weight=1)

        ttk.Label(controls, text="Ukaz").grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            controls,
            textvariable=self.command_var,
            values=("pytest", "unittest"),
            state="readonly",
            width=12,
        ).grid(row=0, column=1, sticky="w", padx=(8, 0))

        ttk.Label(controls, text="Report mapa").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(controls, textvariable=self.report_var).grid(row=1, column=1, sticky="ew", padx=(8, 8), pady=(8, 0))
        ttk.Button(controls, text="...", width=4, command=self.choose_report_dir).grid(row=1, column=2, pady=(8, 0))

        buttons = ttk.Frame(controls)
        buttons.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        buttons.columnconfigure(0, weight=1)
        buttons.columnconfigure(1, weight=1)

        self.run_button = ttk.Button(buttons, text="Run selected", command=self.run_selected)
        self.run_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.stop_button = ttk.Button(buttons, text="Stop", command=self.stop_run, state="disabled")
        self.stop_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        ttk.Button(controls, text="Odpri zadnji HTML report", command=self.open_latest_report).grid(
            row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0)
        )

        output_box = ttk.LabelFrame(right, text="Output", padding=6)
        output_box.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        output_box.columnconfigure(0, weight=1)
        output_box.rowconfigure(0, weight=1)

        self.output = ttk.Treeview(output_box, columns=("line",), show="headings")
        self.output.heading("line", text="Zapis")
        self.output.column("line", anchor="w", width=460)
        self.output.grid(row=0, column=0, sticky="nsew")

        output_scroll = ttk.Scrollbar(output_box, orient="vertical", command=self.output.yview)
        output_scroll.grid(row=0, column=1, sticky="ns")
        self.output.configure(yscrollcommand=output_scroll.set)

        bottom = ttk.Frame(self.root, padding=(12, 0, 12, 10))
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.columnconfigure(0, weight=1)
        ttk.Label(bottom, textvariable=self.status_var).grid(row=0, column=0, sticky="w")

    def _scrollable_frame(self, parent: ttk.Frame, inner: ttk.Frame) -> ttk.Frame:
        container = ttk.Frame(parent)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        import tkinter as tk

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def update_scroll_region(_event: object = None) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def resize_inner(event: object) -> None:
            canvas.itemconfigure(window_id, width=getattr(event, "width", 0))

        inner.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", resize_inner)
        return container

    def refresh_tests(self) -> None:
        self.test_files = [
            TestFile(path=path, display=str(path.relative_to(self.project_dir)))
            for path in sorted(self.project_dir.rglob(TEST_PATTERN))
            if ".pytest_cache" not in path.parts and "__pycache__" not in path.parts
        ]
        for test_file in self.test_files:
            self.test_vars.setdefault(test_file.display, BooleanVar(value=False))
        self._render_tests()
        self.status_var.set("Najdenih test datotek: {}".format(len(self.test_files)))

    def _render_tests(self) -> None:
        for child in self.tests_frame.winfo_children():
            child.destroy()

        needle = self.search_var.get().strip().lower()
        visible = [item for item in self.test_files if needle in item.display.lower()]

        if not visible:
            ttk.Label(self.tests_frame, text="Ni zadetkov.").grid(row=0, column=0, sticky="w", padx=8, pady=8)
            return

        for row, test_file in enumerate(visible):
            var = self.test_vars[test_file.display]
            check = ttk.Checkbutton(self.tests_frame, text=test_file.display, variable=var)
            check.grid(row=row, column=0, sticky="ew", padx=8, pady=2)
        self.tests_frame.columnconfigure(0, weight=1)

    def select_all(self) -> None:
        needle = self.search_var.get().strip().lower()
        for test_file in self.test_files:
            if needle in test_file.display.lower():
                self.test_vars[test_file.display].set(True)
        self.status_var.set("Izbrani so vsi vidni testi.")

    def clear_selection(self) -> None:
        for var in self.test_vars.values():
            var.set(False)
        self.status_var.set("Izbor je prazen.")

    def choose_report_dir(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.report_var.get() or str(self.report_dir))
        if selected:
            self.report_var.set(selected)

    def run_selected(self) -> None:
        selected = [item for item in self.test_files if self.test_vars[item.display].get()]
        if not selected:
            messagebox.showwarning(APP_TITLE, "Najprej oznaci vsaj eno test datoteko.")
            return

        report_dir = Path(self.report_var.get()).expanduser()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = report_dir / "test_report_{}.html".format(timestamp)
        command_kind = self.command_var.get()

        if command_kind == "pytest":
            command = [sys.executable, "-m", "pytest"] + [str(item.path) for item in selected]
        else:
            command = [sys.executable, "-m", "unittest"] + [self._path_to_module(item.path) for item in selected]

        self._clear_output()
        self._append_output("Ukaz: " + " ".join(self._quote(part) for part in command))
        self._append_output("Report: " + str(report_path))
        self.run_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status_var.set("Testi tecejo...")

        thread = threading.Thread(target=self._run_command, args=(command, selected, report_path))
        thread.daemon = True
        thread.start()

    def _run_command(self, command: List[str], selected: List[TestFile], report_path: Path) -> None:
        start = time.time()
        lines = []  # type: List[str]
        return_code = None  # type: Optional[int]
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            env = os.environ.copy()
            env["PYTHONPATH"] = os.pathsep.join(
                [str(self.project_dir), str(self.project_dir.parent), env.get("PYTHONPATH", "")]
            )
            self.current_process = subprocess.Popen(
                command,
                cwd=str(self.project_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                env=env,
            )
            assert self.current_process.stdout is not None
            for line in self.current_process.stdout:
                clean = line.rstrip()
                lines.append(clean)
                self.output_queue.put(clean)
            return_code = self.current_process.wait()
        except Exception as exc:
            lines.append("Napaka pri zagonu: {}".format(exc))
            self.output_queue.put(lines[-1])
            return_code = 1
        finally:
            duration = time.time() - start
            self.current_process = None
            self._write_html_report(report_path, selected, command, lines, return_code, duration)
            self.output_queue.put(("finished", {"return_code": return_code, "report_path": report_path}))

    def _write_html_report(
        self,
        report_path: Path,
        selected: List[TestFile],
        command: List[str],
        lines: List[str],
        return_code: Optional[int],
        duration: float,
    ) -> None:
        status = "PASS" if return_code == 0 else "FAIL"
        status_class = "pass" if return_code == 0 else "fail"
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tests_html = "\n".join("<li>{}</li>".format(html.escape(item.display)) for item in selected)
        output_html = "\n".join(html.escape(line) for line in lines)
        command_html = html.escape(" ".join(self._quote(part) for part in command))

        report_path.write_text(
            """<!doctype html>
<html lang="sl">
<head>
  <meta charset="utf-8">
  <title>Test report {now}</title>
  <style>
    body {{ font-family: Segoe UI, Arial, sans-serif; margin: 0; color: #202124; background: #f6f7f9; }}
    header {{ background: #263238; color: white; padding: 22px 30px; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 24px; }}
    section {{ background: white; border: 1px solid #d9dee3; border-radius: 6px; padding: 18px; margin-bottom: 18px; }}
    h1, h2 {{ margin: 0 0 12px; }}
    .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }}
    .metric {{ border: 1px solid #d9dee3; border-radius: 6px; padding: 12px; }}
    .metric strong {{ display: block; font-size: 24px; margin-top: 4px; }}
    .pass {{ color: #087f23; }}
    .fail {{ color: #b00020; }}
    code, pre {{ background: #111827; color: #f9fafb; border-radius: 6px; }}
    code {{ padding: 2px 5px; }}
    pre {{ padding: 16px; overflow: auto; white-space: pre-wrap; }}
    li {{ margin: 4px 0; }}
  </style>
</head>
<body>
  <header>
    <h1>Test report</h1>
    <div>{now}</div>
  </header>
  <main>
    <section class="summary">
      <div class="metric">Status<strong class="{status_class}">{status}</strong></div>
      <div class="metric">Return code<strong>{return_code}</strong></div>
      <div class="metric">Trajanje<strong>{duration:.1f}s</strong></div>
      <div class="metric">Datotek<strong>{file_count}</strong></div>
    </section>
    <section>
      <h2>Ukaz</h2>
      <code>{command_html}</code>
    </section>
    <section>
      <h2>Izbrani testi</h2>
      <ul>{tests_html}</ul>
    </section>
    <section>
      <h2>Output</h2>
      <pre>{output_html}</pre>
    </section>
  </main>
</body>
</html>
""".format(
                now=html.escape(now),
                status_class=status_class,
                status=status,
                return_code=html.escape(str(return_code)),
                duration=duration,
                file_count=len(selected),
                command_html=command_html,
                tests_html=tests_html,
                output_html=output_html,
            ),
            encoding="utf-8",
        )

    def stop_run(self) -> None:
        process = self.current_process
        if process and process.poll() is None:
            process.terminate()
            self.status_var.set("Ustavljam teste...")

    def open_latest_report(self) -> None:
        if not self.latest_report or not self.latest_report.exists():
            messagebox.showinfo(APP_TITLE, "HTML report se ni ustvarjen.")
            return
        webbrowser.open(self.latest_report.resolve().as_uri())

    def _poll_queue(self) -> None:
        try:
            while True:
                item = self.output_queue.get_nowait()
                if isinstance(item, tuple) and item[0] == "finished":
                    data = item[1]
                    assert isinstance(data, dict)
                    self.latest_report = data["report_path"]
                    return_code = data["return_code"]
                    self.run_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
                    self.status_var.set("Koncano. HTML report: {} (return code {})".format(self.latest_report, return_code))
                    self._append_output("HTML report: " + str(self.latest_report))
                else:
                    self._append_output(str(item))
        except queue.Empty:
            pass
        self.root.after(150, self._poll_queue)

    def _append_output(self, line: str) -> None:
        self.output.insert("", "end", values=(line,))
        children = self.output.get_children()
        if children:
            self.output.see(children[-1])

    def _clear_output(self) -> None:
        for item in self.output.get_children():
            self.output.delete(item)

    def _path_to_module(self, path: Path) -> str:
        return ".".join(path.relative_to(self.project_dir).with_suffix("").parts)

    @staticmethod
    def _quote(value: str) -> str:
        return '"{}"'.format(value) if " " in value else value


def main() -> None:
    root = Tk()
    TestRunnerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
