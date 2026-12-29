from collections import Counter
import os
import platform
import queue
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import cv2
from PIL import Image, ImageTk

from detection.analyzer import SeniorCitizenAnalyzer
from detection.logger import VisitorLogger
from detection.tracker import CentroidTracker


class SeniorCitizenApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Senior Citizen Identification (Multi-Person Tracker)")
        self.root.geometry("1140x680")
        self.root.configure(bg="#2b2b2b")

        self.analyzer = SeniorCitizenAnalyzer()
        self.logger = VisitorLogger(log_dir="logs")

        self.stop_event = threading.Event()
        self.worker_thread = None
        self.frame_queue = queue.Queue(maxsize=2)
        self.event_queue = queue.Queue()

        self.current_photo = None
        self.total_count = 0
        self.senior_count = 0
        self.male_count = 0
        self.female_count = 0

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(25, self._poll_queues)

    def _build_ui(self):
        tk.Label(
            self.root,
            text="Senior Citizen Identification & Visitor Logger",
            font=("Helvetica", 18, "bold"),
            fg="white",
            bg="#2b2b2b",
        ).pack(pady=(14, 6))

        btn_bar = tk.Frame(self.root, bg="#2b2b2b")
        btn_bar.pack(pady=4)

        self.webcam_btn = tk.Button(
            btn_bar, text="Start Webcam", width=15, command=self.start_webcam
        )
        self.webcam_btn.pack(side="left", padx=6)

        self.video_btn = tk.Button(
            btn_bar, text="Upload Video", width=15, command=self.start_video
        )
        self.video_btn.pack(side="left", padx=6)

        self.stop_btn = tk.Button(
            btn_bar, text="Stop", width=12, state="disabled", command=self.stop_stream
        )
        self.stop_btn.pack(side="left", padx=6)

        tk.Button(
            btn_bar, text="Open Logs Folder", width=16, command=self.open_logs_folder
        ).pack(side="left", padx=6)

        self.status_label = tk.Label(
            self.root,
            text="Ready. Start webcam or upload a video (.mp4, .mov, .avi, .mkv).",
            font=("Helvetica", 11),
            fg="#bbbbbb",
            bg="#2b2b2b",
        )
        self.status_label.pack(pady=(4, 8))

        kpi_frame = tk.Frame(self.root, bg="#2b2b2b")
        kpi_frame.pack(pady=(0, 10))

        self.kpi_total = self._make_kpi(kpi_frame, "Total Logged", "0", "#4da6ff")
        self.kpi_senior = self._make_kpi(kpi_frame, "Seniors (>60)", "0", "#ff7043")
        self.kpi_male = self._make_kpi(kpi_frame, "Male", "0", "#81c784")
        self.kpi_female = self._make_kpi(kpi_frame, "Female", "0", "#ce93d8")

        main = tk.Frame(self.root, bg="#2b2b2b")
        main.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        left = tk.Frame(main, bg="#1e1e1e", width=670, height=450)
        left.pack(side="left", fill="both", expand=True, padx=(0, 14))
        left.pack_propagate(False)

        self.video_label = tk.Label(
            left,
            text="Camera / Video feed will appear here",
            font=("Helvetica", 12),
            fg="#888888",
            bg="#1e1e1e",
        )
        self.video_label.pack(fill="both", expand=True)

        right = tk.Frame(main, bg="#2b2b2b", width=410)
        right.pack(side="right", fill="y")

        tk.Label(
            right,
            text="Logged Visitors (Auto-Saved to CSV & Excel)",
            font=("Helvetica", 12, "bold"),
            fg="white",
            bg="#2b2b2b",
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        table_frame = tk.Frame(right, bg="#2b2b2b")
        table_frame.pack(fill="both", expand=True)

        cols = ("id", "age", "gender", "senior", "time")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=18)
        self.tree.heading("id", text="ID")
        self.tree.heading("age", text="Age")
        self.tree.heading("gender", text="Gender")
        self.tree.heading("senior", text="Senior?")
        self.tree.heading("time", text="Visit Time")

        self.tree.column("id", width=42, anchor="center")
        self.tree.column("age", width=48, anchor="center")
        self.tree.column("gender", width=64, anchor="center")
        self.tree.column("senior", width=64, anchor="center")
        self.tree.column("time", width=148, anchor="center")

        self.tree.tag_configure("senior", background="#4a2c20", foreground="#ffab91")

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        tk.Label(
            right,
            text="Files: logs/visitors_log.csv  |  logs/visitors_log.xlsx",
            font=("Helvetica", 9),
            fg="#999999",
            bg="#2b2b2b",
            anchor="w",
        ).pack(fill="x", pady=(6, 0))

    def _make_kpi(self, parent, title, value, color):
        box = tk.Frame(parent, bg="#1e1e1e", padx=16, pady=6)
        box.pack(side="left", padx=8)
        tk.Label(box, text=title, font=("Helvetica", 9), fg="#aaaaaa", bg="#1e1e1e").pack()
        lbl = tk.Label(box, text=value, font=("Helvetica", 16, "bold"), fg=color, bg="#1e1e1e")
        lbl.pack()
        return lbl

    def _set_running_ui(self, running):
        self.webcam_btn.configure(state="disabled" if running else "normal")
        self.video_btn.configure(state="disabled" if running else "normal")
        self.stop_btn.configure(state="normal" if running else "disabled")

    def start_webcam(self):
        self._launch_worker(0, "Webcam")

    def start_video(self):
        path = filedialog.askopenfilename(
            filetypes=[("Video Files", "*.mp4 *.mov *.avi *.mkv *.m4v")]
        )
        if not path:
            return
        self._launch_worker(path, os.path.basename(path))

    def _launch_worker(self, source, source_name):
        self.stop_stream()
        self.stop_event.clear()
        while not self.frame_queue.empty():
            try:
                self.frame_queue.get_nowait()
            except queue.Empty:
                break
        self._set_running_ui(True)
        self.worker_thread = threading.Thread(
            target=self._process_stream,
            args=(source, source_name),
            daemon=True,
        )
        self.worker_thread.start()

    def stop_stream(self):
        self.stop_event.set()
        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=1.5)
        self._set_running_ui(False)

    def _process_stream(self, source, source_name):
        self.event_queue.put(("status", "Loading TinyCLIP model...", "#4da6ff"))
        try:
            self.analyzer.load_model()
        except Exception as exc:
            self.event_queue.put(("error", f"Model load failed: {exc}"))
            self.event_queue.put(("done", "Ready."))
            return

        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            self.event_queue.put(
                ("error", f"Could not open {source_name}. Check file or macOS Camera permissions.")
            )
            self.event_queue.put(("done", "Ready."))
            return

        tracker = CentroidTracker(max_disappeared=75, max_distance=180)
        track_data = {}
        frame_idx = 0

        self.event_queue.put(("status", f"Running on {source_name}...", "#4caf50"))

        try:
            while not self.stop_event.is_set():
                ok, frame = cap.read()
                if not ok:
                    break

                frame_idx += 1
                rects = self.analyzer.detect_faces(frame)
                active_tracks = tracker.update(rects)

                for tid, rect in active_tracks:
                    x, y, w, h = rect
                    info = track_data.setdefault(
                        tid,
                        {
                            "samples": [],
                            "last_checked": -99,
                            "logged": False,
                            "age": None,
                            "gender": None,
                            "senior": False,
                            "visitor_id": None,
                        },
                    )

                    if not info["logged"] and (frame_idx - info["last_checked"] >= 4):
                        est_age, gender = self.analyzer.classify_face(frame, rect)
                        info["samples"].append((est_age, gender))
                        info["last_checked"] = frame_idx

                        if len(info["samples"]) >= 5:
                            avg_age = int(round(sum(a for a, _ in info["samples"]) / len(info["samples"])))
                            maj_gender = Counter(g for _, g in info["samples"]).most_common(1)[0][0]
                            is_senior = avg_age > 60
                            record = self.logger.log_visit(
                                avg_age, maj_gender, is_senior, source_name
                            )
                            info["age"] = avg_age
                            info["gender"] = maj_gender
                            info["senior"] = is_senior
                            info["logged"] = True
                            info["visitor_id"] = record["Person ID"]
                            self.event_queue.put(("log", record))

                    if info["logged"]:
                        tag = "SENIOR" if info["senior"] else "ADULT"
                        color = (60, 100, 255) if info["senior"] else (80, 220, 100)
                        label = f"ID {info['visitor_id']} | {info['age']}{info['gender'][0]} | {tag}"
                    else:
                        color = (0, 215, 255)
                        label = f"Track {tid} | Analyzing..."

                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(
                        frame,
                        label,
                        (x, max(20, y - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        color,
                        2,
                        cv2.LINE_AA,
                    )

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                if self.frame_queue.full():
                    try:
                        self.frame_queue.get_nowait()
                    except queue.Empty:
                        pass
                self.frame_queue.put(rgb)

                if source != 0:
                    time.sleep(0.01)
        finally:
            cap.release()
            self.event_queue.put(("done", f"Finished: {source_name}. Logs saved in logs/"))

    def _poll_queues(self):
        try:
            rgb = self.frame_queue.get_nowait()
            img = Image.fromarray(rgb)
            img.thumbnail((660, 440))
            self.current_photo = ImageTk.PhotoImage(image=img)
            self.video_label.configure(image=self.current_photo, text="")
        except queue.Empty:
            pass

        while True:
            try:
                kind, *payload = self.event_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "status":
                text, color = payload
                self.status_label.configure(text=text, fg=color)
            elif kind == "log":
                rec = payload[0]
                is_senior = rec["Senior Citizen"] == "Yes"
                tags = ("senior",) if is_senior else ()
                self.tree.insert(
                    "",
                    0,
                    values=(
                        rec["Person ID"],
                        rec["Age"],
                        rec["Gender"],
                        rec["Senior Citizen"],
                        rec["Visit Time"],
                    ),
                    tags=tags,
                )
                self.total_count += 1
                if is_senior:
                    self.senior_count += 1
                if rec["Gender"] == "Male":
                    self.male_count += 1
                else:
                    self.female_count += 1
                self.kpi_total.configure(text=str(self.total_count))
                self.kpi_senior.configure(text=str(self.senior_count))
                self.kpi_male.configure(text=str(self.male_count))
                self.kpi_female.configure(text=str(self.female_count))
            elif kind == "error":
                messagebox.showerror("Error", payload[0])
            elif kind == "done":
                self.status_label.configure(text=payload[0], fg="#bbbbbb")
                self._set_running_ui(False)

        self.root.after(25, self._poll_queues)

    def open_logs_folder(self):
        path = os.path.abspath("logs")
        os.makedirs(path, exist_ok=True)
        system = platform.system()
        if system == "Darwin":
            subprocess.Popen(["open", path])
        elif system == "Windows":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", path])

    def on_close(self):
        self.stop_stream()
        self.root.destroy()
