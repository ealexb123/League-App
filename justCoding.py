"""Manual League of Legends cooldown timer and buff tracker.

This app intentionally tracks timers from your own clicks instead of reading
game memory or automating the League client.
"""

from __future__ import annotations

import time
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk


APP_BG = "#111827"
PANEL_BG = "#182232"
TEXT = "#f8fafc"
MUTED = "#94a3b8"
ACCENT = "#22c55e"
WARN = "#f59e0b"
READY = "#38bdf8"
DANGER = "#ef4444"


SUMMONER_PRESETS = [
    ("Flash", 300),
    ("Teleport", 360),
    ("Ignite", 180),
    ("Heal", 240),
    ("Exhaust", 210),
    ("Barrier", 180),
    ("Ghost", 210),
    ("Cleanse", 210),
    ("Smite", 90),
]


BUFF_PRESETS = [
    ("Blue Buff", 120),
    ("Red Buff", 120),
    ("Baron Buff", 180),
    ("Elder Buff", 150),
    ("Camp Respawn", 135),
    ("Dragon Respawn", 300),
    ("Baron Respawn", 360),
]


@dataclass
class TimerState:
    """State for one countdown timer."""

    name: str
    duration: float
    kind: str
    remaining_when_paused: float
    started_at: float | None = None
    running: bool = False
    alerted: bool = False

    def start(self) -> None:
        self.remaining_when_paused = self.duration
        self.started_at = time.monotonic()
        self.running = True
        self.alerted = False

    def pause(self) -> None:
        if self.running:
            self.remaining_when_paused = self.remaining()
            self.started_at = None
            self.running = False

    def resume(self) -> None:
        if not self.running and self.remaining_when_paused > 0:
            self.started_at = time.monotonic()
            self.running = True

    def reset(self) -> None:
        self.remaining_when_paused = self.duration
        self.started_at = None
        self.running = False
        self.alerted = False

    def remaining(self) -> float:
        if self.running and self.started_at is not None:
            elapsed = time.monotonic() - self.started_at
            return max(0.0, self.remaining_when_paused - elapsed)
        return max(0.0, self.remaining_when_paused)

    def is_ready(self) -> bool:
        return self.remaining() <= 0


def format_seconds(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{seconds:02d}"


class TimerRow:
    """Visual row connected to one TimerState."""

    def __init__(self, parent: ttk.Frame, timer: TimerState, remove_callback) -> None:
        self.timer = timer
        self.remove_callback = remove_callback

        self.frame = ttk.Frame(parent, style="Timer.TFrame", padding=(10, 8))
        self.frame.columnconfigure(1, weight=1)

        self.name_var = tk.StringVar(value=timer.name)
        self.time_var = tk.StringVar(value=format_seconds(timer.remaining()))
        self.status_var = tk.StringVar(value="Running")
        self.action_var = tk.StringVar(value="Pause")

        self.kind_label = tk.Label(
            self.frame,
            text=timer.kind,
            width=9,
            bg=PANEL_BG,
            fg=MUTED,
            anchor="w",
        )
        self.kind_label.grid(row=0, column=0, sticky="w", padx=(0, 8))

        self.name_label = tk.Label(
            self.frame,
            textvariable=self.name_var,
            bg=PANEL_BG,
            fg=TEXT,
            anchor="w",
            font=("Segoe UI", 10, "bold"),
        )
        self.name_label.grid(row=0, column=1, sticky="ew")

        self.time_label = tk.Label(
            self.frame,
            textvariable=self.time_var,
            width=7,
            bg=PANEL_BG,
            fg=ACCENT,
            anchor="e",
            font=("Consolas", 13, "bold"),
        )
        self.time_label.grid(row=0, column=2, sticky="e", padx=(8, 0))

        self.progress = ttk.Progressbar(
            self.frame,
            mode="determinate",
            maximum=max(1.0, timer.duration),
            value=timer.remaining(),
        )
        self.progress.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 8))

        self.status_label = tk.Label(
            self.frame,
            textvariable=self.status_var,
            bg=PANEL_BG,
            fg=MUTED,
            anchor="w",
        )
        self.status_label.grid(row=2, column=0, sticky="w")

        button_box = ttk.Frame(self.frame, style="Timer.TFrame")
        button_box.grid(row=2, column=1, columnspan=2, sticky="e")

        self.restart_button = ttk.Button(
            button_box,
            text="Restart",
            command=self.restart,
            style="Small.TButton",
        )
        self.restart_button.grid(row=0, column=0, padx=(0, 6))

        self.pause_button = ttk.Button(
            button_box,
            textvariable=self.action_var,
            command=self.toggle_pause,
            style="Small.TButton",
        )
        self.pause_button.grid(row=0, column=1, padx=(0, 6))

        self.reset_button = ttk.Button(
            button_box,
            text="Reset",
            command=self.reset,
            style="Small.TButton",
        )
        self.reset_button.grid(row=0, column=2, padx=(0, 6))

        self.remove_button = ttk.Button(
            button_box,
            text="X",
            command=lambda: self.remove_callback(self),
            style="Danger.TButton",
            width=3,
        )
        self.remove_button.grid(row=0, column=3)

    def restart(self) -> None:
        self.timer.start()
        self.action_var.set("Pause")
        self.update()

    def toggle_pause(self) -> None:
        if self.timer.running:
            self.timer.pause()
            self.action_var.set("Resume")
        else:
            self.timer.resume()
            self.action_var.set("Pause")
        self.update()

    def reset(self) -> None:
        self.timer.reset()
        self.action_var.set("Resume")
        self.update()

    def destroy(self) -> None:
        self.frame.destroy()

    def update(self) -> bool:
        remaining = self.timer.remaining()
        self.time_var.set(format_seconds(remaining))
        self.progress["value"] = remaining

        if self.timer.is_ready():
            self.timer.running = False
            self.timer.started_at = None
            self.status_var.set("Ready")
            self.action_var.set("Resume")
            self.time_label.configure(fg=READY)
            self.status_label.configure(fg=READY)
            return True

        if self.timer.running:
            percent = remaining / max(1.0, self.timer.duration)
            self.status_var.set("Running")
            self.action_var.set("Pause")
            self.status_label.configure(fg=MUTED)
            self.time_label.configure(fg=WARN if percent <= 0.25 else ACCENT)
        else:
            self.status_var.set("Paused")
            self.action_var.set("Resume")
            self.status_label.configure(fg=WARN)
            self.time_label.configure(fg=WARN)

        return False


class LeagueTimerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()

        self.title("League Cooldown and Buff Tracker")
        self.geometry("980x650")
        self.minsize(840, 560)
        self.configure(bg=APP_BG)

        self.timer_rows: list[TimerRow] = []
        self.clock_started_at: float | None = None
        self.clock_paused_at = 0.0

        self._configure_styles()
        self._build_layout()
        self._tick()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(".", font=("Segoe UI", 10))
        style.configure("App.TFrame", background=APP_BG)
        style.configure("Panel.TFrame", background=PANEL_BG)
        style.configure("Timer.TFrame", background=PANEL_BG)
        style.configure("Title.TLabel", background=APP_BG, foreground=TEXT, font=("Segoe UI", 18, "bold"))
        style.configure("PanelTitle.TLabel", background=PANEL_BG, foreground=TEXT, font=("Segoe UI", 12, "bold"))
        style.configure("Hint.TLabel", background=PANEL_BG, foreground=MUTED)
        style.configure("Input.TLabel", background=PANEL_BG, foreground=TEXT)
        style.configure("TEntry", fieldbackground="#0f172a", foreground=TEXT, insertcolor=TEXT)
        style.configure("TCombobox", fieldbackground="#0f172a", foreground=TEXT)
        style.configure("TButton", padding=(10, 7))
        style.configure("Small.TButton", padding=(8, 5))
        style.configure("Accent.TButton", padding=(10, 7))
        style.configure("Danger.TButton", padding=(8, 5), foreground=DANGER)
        style.configure(
            "Horizontal.TProgressbar",
            troughcolor="#0f172a",
            background=ACCENT,
            bordercolor="#0f172a",
            lightcolor=ACCENT,
            darkcolor=ACCENT,
        )

    def _build_layout(self) -> None:
        root = ttk.Frame(self, style="App.TFrame", padding=18)
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, minsize=310)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)

        ttk.Label(root, text="League Timer", style="Title.TLabel").grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(0, 16),
        )

        controls = ttk.Frame(root, style="Panel.TFrame", padding=16)
        controls.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        controls.columnconfigure(0, weight=1)

        active_panel = ttk.Frame(root, style="Panel.TFrame", padding=16)
        active_panel.grid(row=1, column=1, sticky="nsew")
        active_panel.columnconfigure(0, weight=1)
        active_panel.rowconfigure(1, weight=1)

        self._build_controls(controls)
        self._build_active_panel(active_panel)

    def _build_controls(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Game Clock", style="PanelTitle.TLabel").grid(row=0, column=0, sticky="w")

        clock_box = ttk.Frame(parent, style="Panel.TFrame")
        clock_box.grid(row=1, column=0, sticky="ew", pady=(8, 16))
        clock_box.columnconfigure(0, weight=1)

        self.clock_var = tk.StringVar(value="00:00")
        clock_label = tk.Label(
            clock_box,
            textvariable=self.clock_var,
            bg=PANEL_BG,
            fg=READY,
            font=("Consolas", 28, "bold"),
            anchor="w",
        )
        clock_label.grid(row=0, column=0, sticky="ew")

        clock_buttons = ttk.Frame(clock_box, style="Panel.TFrame")
        clock_buttons.grid(row=1, column=0, sticky="ew", pady=(8, 0))

        self.clock_action_var = tk.StringVar(value="Start")
        ttk.Button(clock_buttons, textvariable=self.clock_action_var, command=self.toggle_clock).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 6),
        )
        ttk.Button(clock_buttons, text="Reset", command=self.reset_clock).grid(
            row=0,
            column=1,
            sticky="ew",
        )

        ttk.Label(parent, text="Target Label", style="Input.TLabel").grid(row=2, column=0, sticky="w")
        self.label_var = tk.StringVar(value="Enemy")
        ttk.Entry(parent, textvariable=self.label_var).grid(row=3, column=0, sticky="ew", pady=(4, 14))

        ttk.Label(parent, text="Summoner Spells", style="PanelTitle.TLabel").grid(row=4, column=0, sticky="w")
        self._build_preset_grid(parent, SUMMONER_PRESETS, "Cooldown", start_row=5)

        ttk.Label(parent, text="Buffs and Objectives", style="PanelTitle.TLabel").grid(
            row=8,
            column=0,
            sticky="w",
            pady=(18, 0),
        )
        self._build_preset_grid(parent, BUFF_PRESETS, "Buff", start_row=9)

        ttk.Separator(parent).grid(row=12, column=0, sticky="ew", pady=18)

        ttk.Label(parent, text="Custom Timer", style="PanelTitle.TLabel").grid(row=13, column=0, sticky="w")

        form = ttk.Frame(parent, style="Panel.TFrame")
        form.grid(row=14, column=0, sticky="ew", pady=(8, 0))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Name", style="Input.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.custom_name_var = tk.StringVar(value="Mid Flash")
        ttk.Entry(form, textvariable=self.custom_name_var).grid(row=0, column=1, sticky="ew")

        ttk.Label(form, text="Seconds", style="Input.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.custom_seconds_var = tk.StringVar(value="300")
        ttk.Entry(form, textvariable=self.custom_seconds_var, width=8).grid(
            row=1,
            column=1,
            sticky="ew",
            pady=(8, 0),
        )

        ttk.Label(form, text="Type", style="Input.TLabel").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.custom_kind_var = tk.StringVar(value="Cooldown")
        ttk.Combobox(
            form,
            textvariable=self.custom_kind_var,
            values=("Cooldown", "Buff", "Objective", "Item", "Other"),
            state="readonly",
        ).grid(row=2, column=1, sticky="ew", pady=(8, 0))

        ttk.Button(parent, text="Add Timer", command=self.add_custom_timer, style="Accent.TButton").grid(
            row=15,
            column=0,
            sticky="ew",
            pady=(12, 0),
        )

    def _build_preset_grid(self, parent: ttk.Frame, presets: list[tuple[str, int]], kind: str, start_row: int) -> None:
        grid = ttk.Frame(parent, style="Panel.TFrame")
        grid.grid(row=start_row, column=0, sticky="ew", pady=(8, 0))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        for index, (name, seconds) in enumerate(presets):
            row, column = divmod(index, 2)
            button = ttk.Button(
                grid,
                text=f"{name} ({format_seconds(seconds)})",
                command=lambda n=name, s=seconds, k=kind: self.add_preset_timer(n, s, k),
            )
            button.grid(row=row, column=column, sticky="ew", padx=(0 if column == 0 else 6, 0), pady=(0, 6))

    def _build_active_panel(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Panel.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.columnconfigure(0, weight=1)

        ttk.Label(header, text="Active Timers", style="PanelTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(header, text="Clear Ready", command=self.clear_ready, style="Small.TButton").grid(
            row=0,
            column=1,
            sticky="e",
            padx=(0, 6),
        )
        ttk.Button(header, text="Clear All", command=self.clear_all, style="Danger.TButton").grid(
            row=0,
            column=2,
            sticky="e",
        )

        canvas = tk.Canvas(parent, bg=PANEL_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        self.timer_container = ttk.Frame(canvas, style="Panel.TFrame")
        self.timer_container.columnconfigure(0, weight=1)

        self.timer_window = canvas.create_window((0, 0), window=self.timer_container, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")

        self.timer_canvas = canvas
        self.empty_var = tk.StringVar(value="No timers yet")
        self.empty_label = tk.Label(
            self.timer_container,
            textvariable=self.empty_var,
            bg=PANEL_BG,
            fg=MUTED,
            font=("Segoe UI", 12),
            pady=36,
        )
        self.empty_label.grid(row=0, column=0, sticky="ew")

        self.timer_container.bind("<Configure>", self._sync_scroll_region)
        canvas.bind("<Configure>", self._sync_canvas_width)

    def _sync_scroll_region(self, _event=None) -> None:
        self.timer_canvas.configure(scrollregion=self.timer_canvas.bbox("all"))

    def _sync_canvas_width(self, event) -> None:
        self.timer_canvas.itemconfigure(self.timer_window, width=event.width)

    def toggle_clock(self) -> None:
        if self.clock_started_at is None:
            self.clock_started_at = time.monotonic()
            self.clock_action_var.set("Pause")
        else:
            self.clock_paused_at = self.clock_elapsed()
            self.clock_started_at = None
            self.clock_action_var.set("Start")

    def reset_clock(self) -> None:
        self.clock_started_at = None
        self.clock_paused_at = 0.0
        self.clock_action_var.set("Start")
        self.clock_var.set("00:00")

    def clock_elapsed(self) -> float:
        if self.clock_started_at is None:
            return self.clock_paused_at
        return self.clock_paused_at + (time.monotonic() - self.clock_started_at)

    def add_preset_timer(self, name: str, seconds: int, kind: str) -> None:
        label = self.label_var.get().strip()
        timer_name = f"{label} {name}" if label and kind == "Cooldown" else name
        self.add_timer(timer_name, seconds, kind)

    def add_custom_timer(self) -> None:
        name = self.custom_name_var.get().strip()
        seconds_text = self.custom_seconds_var.get().strip()
        kind = self.custom_kind_var.get().strip() or "Other"

        if not name:
            messagebox.showerror("Missing name", "Give the timer a name.")
            return

        try:
            seconds = float(seconds_text)
        except ValueError:
            messagebox.showerror("Invalid duration", "Seconds must be a number.")
            return

        if seconds <= 0:
            messagebox.showerror("Invalid duration", "Seconds must be greater than zero.")
            return

        self.add_timer(name, seconds, kind)

    def add_timer(self, name: str, seconds: float, kind: str) -> None:
        if self.empty_label.winfo_ismapped():
            self.empty_label.grid_remove()

        timer = TimerState(
            name=name,
            duration=seconds,
            kind=kind,
            remaining_when_paused=seconds,
        )
        timer.start()

        row = TimerRow(self.timer_container, timer, self.remove_timer)
        self.timer_rows.append(row)
        row.frame.grid(row=len(self.timer_rows), column=0, sticky="ew", pady=(0, 10))
        row.update()

    def remove_timer(self, row: TimerRow) -> None:
        if row in self.timer_rows:
            self.timer_rows.remove(row)
        row.destroy()
        self._regrid_timer_rows()

    def clear_ready(self) -> None:
        for row in self.timer_rows[:]:
            if row.timer.is_ready():
                self.remove_timer(row)

    def clear_all(self) -> None:
        for row in self.timer_rows[:]:
            self.remove_timer(row)

    def _regrid_timer_rows(self) -> None:
        for index, row in enumerate(self.timer_rows, start=1):
            row.frame.grid(row=index, column=0, sticky="ew", pady=(0, 10))

        if not self.timer_rows:
            self.empty_label.grid(row=0, column=0, sticky="ew")

        self._sync_scroll_region()

    def _tick(self) -> None:
        self.clock_var.set(format_seconds(self.clock_elapsed()))

        for row in self.timer_rows:
            became_ready = row.update()
            if became_ready and not row.timer.alerted:
                row.timer.alerted = True
                self.bell()

        self.after(250, self._tick)


def main() -> None:
    app = LeagueTimerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
