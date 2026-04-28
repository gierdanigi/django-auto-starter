#!/usr/bin/env python3
"""
Django Auto Starter — GUI
tkinter 기반 / 다크 터미널 테마
"""

import tkinter as tk
from tkinter import filedialog, font as tkfont
import subprocess
import threading
import os
import sys
import queue
from datetime import datetime


# ── 색상 팔레트 ────────────────────────────────────────────
BG          = "#0e1116"
BG2         = "#161b22"
BG3         = "#21262d"
BORDER      = "#30363d"
FG          = "#e6edf3"
FG_DIM      = "#7d8590"
GREEN       = "#3fb950"
GREEN_DIM   = "#1a4026"
CYAN        = "#39d0d4"
YELLOW      = "#d29922"
RED         = "#f85149"
ACCENT      = "#58a6ff"
ACCENT_DIM  = "#1a2a3f"


class DjangoStarterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Django Auto Starter")
        self.geometry("780x640")
        self.resizable(True, True)
        self.minsize(640, 520)
        self.configure(bg=BG)

        self._log_queue = queue.Queue()
        self._running   = False

        self._setup_fonts()
        self._build_ui()
        self._poll_log()

    # ── 폰트 ──────────────────────────────────────────────
    def _setup_fonts(self):
        mono_families = ["JetBrains Mono", "Fira Code", "Cascadia Code",
                         "Consolas", "Courier New", "Courier"]
        available = tkfont.families()
        mono = next((f for f in mono_families if f in available), "Courier")

        self.f_title  = tkfont.Font(family=mono, size=13, weight="bold")
        self.f_label  = tkfont.Font(family=mono, size=10)
        self.f_input  = tkfont.Font(family=mono, size=10)
        self.f_log    = tkfont.Font(family=mono, size=9)
        self.f_btn    = tkfont.Font(family=mono, size=10, weight="bold")
        self.f_small  = tkfont.Font(family=mono, size=8)

    # ── UI 구성 ────────────────────────────────────────────
    def _build_ui(self):
        # ── 타이틀 바 ──
        title_bar = tk.Frame(self, bg=BG2, height=52)
        title_bar.pack(fill="x")
        title_bar.pack_propagate(False)

        tk.Label(title_bar, text="🚀  Django Auto Starter",
                 font=self.f_title, bg=BG2, fg=FG,
                 padx=20).pack(side="left", pady=14)

        tk.Label(title_bar, text="pipenv + DRF",
                 font=self.f_small, bg=BG2, fg=FG_DIM,
                 padx=14).pack(side="right", pady=14)

        # ── 구분선 ──
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # ── 메인 영역 (좌우 패딩) ──
        body = tk.Frame(self, bg=BG, padx=24, pady=18)
        body.pack(fill="both", expand=True)

        # ── 입력 패널 ──
        self._build_inputs(body)

        # ── 구분선 ──
        tk.Frame(body, bg=BORDER, height=1).pack(fill="x", pady=(18, 0))

        # ── 하단 버튼 바 (로그보다 먼저 pack해야 공간 확보됨) ──
        btn_bar = tk.Frame(body, bg=BG, pady=10)
        btn_bar.pack(side="bottom", fill="x")

        self._btn_clear = self._make_btn(
            btn_bar, "✕  Clear Log", self._clear_log,
            bg=BG3, fg=FG_DIM, hover_bg=BORDER,
        )
        self._btn_clear.pack(side="left")

        self._btn_start = self._make_btn(
            btn_bar, "▶  Start", self._on_start,
            bg=GREEN_DIM, fg=GREEN, hover_bg="#264d30",
        )
        self._btn_start.pack(side="right")

        # ── 로그 패널 헤더 ──
        log_header = tk.Frame(body, bg=BG)
        log_header.pack(fill="x", pady=(10, 6))

        tk.Label(log_header, text="▸  Setup Log",
                 font=self.f_label, bg=BG, fg=CYAN).pack(side="left")

        self._lbl_status = tk.Label(log_header, text="● idle",
                                    font=self.f_small, bg=BG, fg=FG_DIM)
        self._lbl_status.pack(side="right")

        # ── 로그 텍스트 ──
        log_frame = tk.Frame(body, bg=BORDER, bd=0)
        log_frame.pack(fill="both", expand=True)

        inner = tk.Frame(log_frame, bg=BG3, padx=1, pady=1)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        self._log = tk.Text(
            inner,
            bg=BG3, fg=FG, insertbackground=ACCENT,
            font=self.f_log,
            bd=0, relief="flat",
            wrap="word",
            state="disabled",
            padx=10, pady=8,
            spacing1=2, spacing3=2,
        )
        scrollbar = tk.Scrollbar(inner, command=self._log.yview,
                                 bg=BG3, troughcolor=BG3,
                                 activebackground=BORDER, bd=0,
                                 highlightthickness=0, relief="flat",
                                 width=10)
        self._log.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self._log.pack(side="left", fill="both", expand=True)

        # 색상 태그
        self._log.tag_config("step",    foreground=CYAN,   font=self.f_btn)
        self._log.tag_config("ok",      foreground=GREEN)
        self._log.tag_config("warn",    foreground=YELLOW)
        self._log.tag_config("err",     foreground=RED)
        self._log.tag_config("cmd",     foreground=FG_DIM)
        self._log.tag_config("stdout",  foreground=FG)
        self._log.tag_config("done",    foreground=GREEN,  font=self.f_btn)
        self._log.tag_config("time",    foreground=FG_DIM)
        self._log.tag_config("info",    foreground=ACCENT)

        # 시작 메시지
        self._append("info", "Django Auto Starter 준비 완료. 설정 후 [▶  Start] 를 누르세요.\n")

        # ── 하단 버튼 바 ──
        btn_bar = tk.Frame(body, bg=BG, pady=(10))
        btn_bar.pack(fill="x")

        self._btn_clear = self._make_btn(
            btn_bar, "✕  Clear Log", self._clear_log,
            bg=BG3, fg=FG_DIM, hover_bg=BORDER,
        )
        self._btn_clear.pack(side="left")

        self._btn_start = self._make_btn(
            btn_bar, "▶  Start", self._on_start,
            bg=GREEN_DIM, fg=GREEN, hover_bg="#264d30",
        )
        self._btn_start.pack(side="right")

    def _build_inputs(self, parent):
        grid = tk.Frame(parent, bg=BG)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)

        rows = [
            ("프로젝트 경로", "path"),
            ("프로젝트 이름", "project"),
            ("앱 이름 (선택)", "app"),
        ]
        self._vars = {}

        for i, (label_text, key) in enumerate(rows):
            # 라벨
            tk.Label(grid, text=label_text,
                     font=self.f_label, bg=BG, fg=FG_DIM,
                     anchor="w", width=16
                     ).grid(row=i, column=0, sticky="w", pady=5, padx=(0, 12))

            var = tk.StringVar()
            self._vars[key] = var

            # 기본값
            if key == "path":
                var.set(os.path.expanduser("~/projects"))

            # 입력창 컨테이너
            entry_frame = tk.Frame(grid, bg=BORDER)
            entry_frame.grid(row=i, column=1, sticky="ew", pady=5)

            entry = tk.Entry(
                entry_frame,
                textvariable=var,
                font=self.f_input,
                bg=BG2, fg=FG,
                insertbackground=ACCENT,
                relief="flat", bd=0,
                highlightthickness=1,
                highlightbackground=BORDER,
                highlightcolor=ACCENT,
            )
            entry.pack(fill="x", ipady=7, ipadx=10,
                       padx=1, pady=1,
                       side="left", expand=True)

            # 경로 선택 버튼
            if key == "path":
                browse_btn = tk.Button(
                    entry_frame,
                    text="📁",
                    font=self.f_small,
                    bg=BG3, fg=FG_DIM,
                    activebackground=BORDER,
                    activeforeground=FG,
                    relief="flat", bd=0,
                    cursor="hand2",
                    padx=8,
                    command=self._browse_path,
                )
                browse_btn.pack(side="right", fill="y", padx=(0, 1), pady=1)

    # ── 경로 찾기 ──────────────────────────────────────────
    def _browse_path(self):
        chosen = filedialog.askdirectory(
            title="프로젝트를 만들 상위 폴더 선택",
            initialdir=os.path.expanduser("~"),
        )
        if chosen:
            self._vars["path"].set(chosen)

    # ── 버튼 헬퍼 ──────────────────────────────────────────
    def _make_btn(self, parent, text, cmd, bg, fg, hover_bg):
        btn = tk.Button(
            parent,
            text=text,
            font=self.f_btn,
            bg=bg, fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            relief="flat", bd=0,
            cursor="hand2",
            padx=18, pady=8,
            command=cmd,
        )
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.config(bg=bg))
        return btn

    # ── 로그 출력 ──────────────────────────────────────────
    def _append(self, tag, text):
        self._log.configure(state="normal")
        if tag == "step":
            ts = datetime.now().strftime("%H:%M:%S")
            self._log.insert("end", f"\n[{ts}] ", "time")
        self._log.insert("end", text, tag)
        self._log.configure(state="disabled")
        self._log.see("end")

    def _clear_log(self):
        self._log.configure(state="normal")
        self._log.delete("1.0", "end")
        self._log.configure(state="disabled")

    def _poll_log(self):
        """메인 스레드에서 큐를 소비해 UI 업데이트"""
        try:
            while True:
                tag, text = self._log_queue.get_nowait()
                self._append(tag, text)
        except queue.Empty:
            pass
        self.after(50, self._poll_log)

    def _log_q(self, tag, text):
        self._log_queue.put((tag, text))

    # ── 상태 업데이트 ──────────────────────────────────────
    def _set_status(self, text, color):
        self._lbl_status.config(text=text, fg=color)

    # ── 시작 버튼 ─────────────────────────────────────────
    def _on_start(self):
        if self._running:
            return

        base_path    = self._vars["path"].get().strip()
        project_name = self._vars["project"].get().strip()
        app_name     = self._vars["app"].get().strip()

        # ── 검증 ──
        if not base_path:
            self._append("err", "❌  경로를 입력해 주세요.\n")
            return
        if not project_name:
            self._append("err", "❌  프로젝트 이름을 입력해 주세요.\n")
            return

        self._running = True
        self._btn_start.config(state="disabled", text="⏳  Running...")
        self._set_status("● running", YELLOW)

        thread = threading.Thread(
            target=self._run_setup,
            args=(base_path, project_name, app_name),
            daemon=True,
        )
        thread.start()

    # ── 세팅 실행 (백그라운드 스레드) ─────────────────────
    def _run_setup(self, base_path, project_name, app_name):
        project_dir = os.path.join(os.path.expanduser(base_path), project_name)

        def step(msg):
            self._log_q("step", f"STEP  {msg}\n")

        def ok(msg):
            self._log_q("ok",   f"  ✔  {msg}\n")

        def warn(msg):
            self._log_q("warn", f"  ⚠  {msg}\n")

        def err(msg):
            self._log_q("err",  f"  ✘  {msg}\n")

        def run_cmd(cmd):
            self._log_q("cmd", f"  $ {cmd}\n")
            proc = subprocess.Popen(
                cmd, shell=True, cwd=project_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    self._log_q("stdout", f"    {line}\n")
            proc.wait()
            return proc.returncode

        try:
            # ── 1. 폴더 생성 ──
            step("프로젝트 폴더 생성")
            if os.path.exists(project_dir):
                warn(f"폴더 이미 존재: {project_dir}")
            else:
                os.makedirs(project_dir)
                ok(f"생성됨: {project_dir}")

            # ── 2. pipenv install ──
            step("pipenv install django djangorestframework")
            rc = run_cmd("pipenv install django djangorestframework")
            if rc != 0:
                err(f"pipenv install 실패 (exit {rc})")
                return
            ok("Django + DRF 설치 완료")

            # ── 3. startproject ──
            step(f"django-admin startproject {project_name} .")
            rc = run_cmd(f"pipenv run django-admin startproject {project_name} .")
            if rc != 0:
                err(f"startproject 실패 (exit {rc})")
                return
            ok(f"프로젝트 '{project_name}' 생성 완료")

            # ── 4. startapp ──
            if app_name:
                step(f"python manage.py startapp {app_name}")
                rc = run_cmd(f"pipenv run python manage.py startapp {app_name}")
                if rc != 0:
                    err(f"startapp 실패 (exit {rc})")
                    return
                ok(f"앱 '{app_name}' 생성 완료")

            # ── 완료 ──
            self._log_q("done",
                f"\n🎉  세팅 완료!\n"
                f"    경로: {project_dir}\n"
                f"    cd {project_dir} && pipenv shell\n"
                f"    python manage.py runserver\n\n"
            )
            self.after(0, lambda: self._set_status("● done", GREEN))

        except Exception as e:
            err(f"예외 발생: {e}")
            self.after(0, lambda: self._set_status("● error", RED))

        finally:
            self._running = False
            self.after(0, lambda: self._btn_start.config(
                state="normal", text="▶  Start"
            ))


if __name__ == "__main__":
    app = DjangoStarterApp()
    app.mainloop()