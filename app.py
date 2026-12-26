import threading
from tkinter import filedialog, messagebox
import customtkinter as ctk

from database import init_db, get_connection
from file_manager import save_and_extract
from rag_engine import ask_study_bot, generate_timetable, generate_mcqs

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class StudyCompanionApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AI Study Companion Desktop")
        self.geometry("980x680")

        init_db()

        # Timer state
        self.timer_running = False
        self.elapsed_seconds = 0
        self.timer_after_id = None

        # Tabview for clean navigation
        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)

        self.chat_tab = self.tabs.add("Study Chat")
        self.timetable_tab = self.tabs.add("Syllabus & Timetable")
        self.mcq_tab = self.tabs.add("Daily MCQs")
        self.reports_tab = self.tabs.add("Timer & Reports")

        self.build_chat_tab()
        self.build_timetable_tab()
        self.build_mcq_tab()
        self.build_reports_tab()

    # -------------------- TAB 1: STUDY CHAT --------------------
    def build_chat_tab(self):
        sidebar = ctk.CTkFrame(self.chat_tab, width=230, corner_radius=8)
        sidebar.pack(side="left", fill="y", padx=(0, 10), pady=5)

        ctk.CTkLabel(
            sidebar,
            text="Study Companion",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(15, 10), padx=15)

        self.subject_entry = ctk.CTkEntry(
            sidebar, placeholder_text="Subject (e.g. Maths)"
        )
        self.subject_entry.pack(pady=6, padx=15, fill="x")

        ctk.CTkButton(
            sidebar, text="Upload PDF / DOC / Image", command=self.upload_file
        ).pack(pady=6, padx=15, fill="x")

        self.online_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            sidebar, text="Online Cross-Check", variable=self.online_var
        ).pack(pady=10, padx=15, anchor="w")

        ctk.CTkLabel(sidebar, text="Uploaded Files:", anchor="w").pack(
            pady=(10, 4), padx=15, fill="x"
        )

        self.files_box = ctk.CTkTextbox(sidebar, height=300)
        self.files_box.pack(pady=4, padx=15, fill="both", expand=True)
        self.refresh_file_list()

        # Main Chat Area
        main_frame = ctk.CTkFrame(self.chat_tab)
        main_frame.pack(side="right", fill="both", expand=True, pady=5)

        self.chat_box = ctk.CTkTextbox(
            main_frame, wrap="word", font=ctk.CTkFont(size=14)
        )
        self.chat_box.pack(fill="both", expand=True, padx=10, pady=(10, 5))
        self.append_chat(
            "Bot",
            "Hello! Upload your PDF, DOC, or image notes on the left and ask any doubt here.",
        )

        input_frame = ctk.CTkFrame(main_frame)
        input_frame.pack(fill="x", padx=10, pady=10)

        self.input_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Ask your doubt or request a summary...",
        )
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.input_entry.bind("<Return>", lambda event: self.send_message())

        self.send_btn = ctk.CTkButton(
            input_frame, text="Send", width=90, command=self.send_message
        )
        self.send_btn.pack(side="right")

    def append_chat(self, sender, message):
        self.chat_box.insert("end", f"{sender}:\n{message}\n\n")
        self.chat_box.see("end")

    def refresh_file_list(self):
        self.files_box.delete("1.0", "end")
        conn = get_connection()
        rows = conn.execute(
            "SELECT filename, subject FROM documents ORDER BY id DESC"
        ).fetchall()
        conn.close()
        if not rows:
            self.files_box.insert("end", "No files uploaded yet.\n")
            return
        for row in rows:
            self.files_box.insert(
                "end", f"• {row['filename']} ({row['subject']})\n"
            )

    def upload_file(self):
        path = filedialog.askopenfilename(
            title="Select Study Material",
            filetypes=[
                ("Study Files", "*.pdf *.docx *.doc *.png *.jpg *.jpeg *.webp"),
                ("All Files", "*.*"),
            ],
        )
        if not path:
            return
        subject = self.subject_entry.get().strip() or "General"
        try:
            data = save_and_extract(path, subject)
            conn = get_connection()
            conn.execute(
                "INSERT INTO documents "
                "(subject, filename, file_type, file_path, extracted_text) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    data["subject"],
                    data["filename"],
                    data["file_type"],
                    data["file_path"],
                    data["extracted_text"],
                ),
            )
            conn.commit()
            conn.close()
            self.refresh_file_list()
            self.append_chat(
                "System",
                f"Uploaded '{data['filename']}' under {data['subject']}.",
            )
        except Exception as e:
            messagebox.showerror("Upload Error", str(e))

    def send_message(self):
        question = self.input_entry.get().strip()
        if not question:
            return
        self.input_entry.delete(0, "end")
        self.append_chat("You", question)
        self.send_btn.configure(state="disabled", text="...")

        use_online = self.online_var.get()

        def worker():
            try:
                reply = ask_study_bot(question, use_online_check=use_online)
            except Exception as e:
                reply = f"Error: {e}"
            self.after(0, lambda: self._finish_reply(reply))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_reply(self, reply):
        self.append_chat("Bot", reply)
        self.send_btn.configure(state="normal", text="Send")

    # -------------------- TAB 2: SYLLABUS & TIMETABLE --------------------
    def build_timetable_tab(self):
        top_frame = ctk.CTkFrame(self.timetable_tab)
        top_frame.pack(fill="x", padx=10, pady=8)

        self.tt_subject = ctk.CTkEntry(
            top_frame,
            placeholder_text="Subject (e.g. Python & SQL)",
            width=240,
        )
        self.tt_subject.pack(side="left", padx=(10, 8), pady=10)

        self.tt_duration = ctk.CTkOptionMenu(
            top_frame, values=["1 Day", "3 Days", "1 Week", "1 Month"]
        )
        self.tt_duration.set("1 Week")
        self.tt_duration.pack(side="left", padx=8, pady=10)

        self.tt_hours = ctk.CTkEntry(
            top_frame, placeholder_text="Hours/day (e.g. 2)", width=150
        )
        self.tt_hours.insert(0, "2")
        self.tt_hours.pack(side="left", padx=8, pady=10)

        self.tt_gen_btn = ctk.CTkButton(
            top_frame, text="Generate Timetable", command=self.create_timetable
        )
        self.tt_gen_btn.pack(side="right", padx=10, pady=10)

        ctk.CTkLabel(
            self.timetable_tab, text="Paste Syllabus / Topics:"
        ).pack(anchor="w", padx=12, pady=(4, 2))
        self.syllabus_input = ctk.CTkTextbox(
            self.timetable_tab, height=130, wrap="word"
        )
        self.syllabus_input.pack(fill="x", padx=10, pady=(0, 8))

        ctk.CTkLabel(
            self.timetable_tab, text="Generated Study Timetable:"
        ).pack(anchor="w", padx=12, pady=(4, 2))
        self.tt_output = ctk.CTkTextbox(
            self.timetable_tab, wrap="word", font=ctk.CTkFont(size=13)
        )
        self.tt_output.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.load_latest_timetable()

    def load_latest_timetable(self):
        conn = get_connection()
        row = conn.execute(
            "SELECT subject, duration, hours_per_day, plan_text "
            "FROM timetables ORDER BY id DESC LIMIT 1"
        ).fetchone()
        conn.close()
        if row:
            self.tt_output.delete("1.0", "end")
            header = (
                f"Latest Saved Plan — {row['subject']} | "
                f"{row['duration']} | {row['hours_per_day']} hrs/day\n"
            )
            self.tt_output.insert(
                "end", header + "-" * 60 + "\n\n" + row["plan_text"]
            )

    def create_timetable(self):
        subject = self.tt_subject.get().strip() or "General"
        syllabus_text = self.syllabus_input.get("1.0", "end").strip()
        duration = self.tt_duration.get()
        try:
            hours = float(self.tt_hours.get().strip() or "2")
        except ValueError:
            messagebox.showerror(
                "Input Error", "Please enter a valid number for Hours/day."
            )
            return

        if not syllabus_text:
            messagebox.showwarning(
                "Missing Syllabus", "Please paste your syllabus or topics first."
            )
            return

        self.tt_gen_btn.configure(state="disabled", text="Generating...")
        self.tt_output.delete("1.0", "end")
        self.tt_output.insert(
            "end", "Creating your personalized study timetable...\n"
        )

        def worker():
            try:
                plan = generate_timetable(
                    subject, syllabus_text, duration, hours
                )
                conn = get_connection()
                conn.execute(
                    "INSERT INTO timetables "
                    "(subject, duration, hours_per_day, plan_text) "
                    "VALUES (?, ?, ?, ?)",
                    (subject, duration, hours, plan),
                )
                conn.commit()
                conn.close()
            except Exception as e:
                plan = f"Error: {e}"
            self.after(0, lambda: self._finish_timetable(plan))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_timetable(self, plan):
        self.tt_output.delete("1.0", "end")
        self.tt_output.insert("end", plan)
        self.tt_gen_btn.configure(state="normal", text="Generate Timetable")

    # -------------------- TAB 3: DAILY MCQs --------------------
    def build_mcq_tab(self):
        top = ctk.CTkFrame(self.mcq_tab)
        top.pack(fill="x", padx=10, pady=8)

        self.mcq_subject = ctk.CTkEntry(
            top,
            placeholder_text="Subject / Topic (e.g. SQL Joins)",
            width=260,
        )
        self.mcq_subject.pack(side="left", padx=(10, 8), pady=10)

        self.mcq_count = ctk.CTkOptionMenu(top, values=["3", "5", "10"])
        self.mcq_count.set("5")
        self.mcq_count.pack(side="left", padx=8, pady=10)

        self.mcq_btn = ctk.CTkButton(
            top, text="Generate Today's MCQs", command=self.create_mcqs
        )
        self.mcq_btn.pack(side="right", padx=10, pady=10)

        ctk.CTkLabel(
            self.mcq_tab, text="Daily Practice Quiz (Saved to Local DB):"
        ).pack(anchor="w", padx=12, pady=(4, 2))
        self.mcq_output = ctk.CTkTextbox(
            self.mcq_tab, wrap="word", font=ctk.CTkFont(size=13)
        )
        self.mcq_output.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.load_latest_mcqs()

    def load_latest_mcqs(self):
        conn = get_connection()
        row = conn.execute(
            "SELECT subject, question, created_date "
            "FROM mcqs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        conn.close()
        if row:
            self.mcq_output.delete("1.0", "end")
            self.mcq_output.insert(
                "end",
                f"Latest Saved Quiz — {row['subject']} ({row['created_date']})\n"
                + "-" * 60
                + "\n\n"
                + row["question"],
            )

    def create_mcqs(self):
        subject = self.mcq_subject.get().strip() or "General"
        count = int(self.mcq_count.get())
        self.mcq_btn.configure(state="disabled", text="Generating...")
        self.mcq_output.delete("1.0", "end")
        self.mcq_output.insert(
            "end", f"Generating {count} MCQs for {subject}...\n"
        )

        def worker():
            try:
                quiz_text = generate_mcqs(subject, count)
                conn = get_connection()
                conn.execute(
                    "INSERT INTO mcqs (subject, question, options, answer) "
                    "VALUES (?, ?, ?, ?)",
                    (subject, quiz_text, "MCQ Set", "Included"),
                )
                conn.commit()
                conn.close()
            except Exception as e:
                quiz_text = f"Error: {e}"
            self.after(0, lambda: self._finish_mcqs(quiz_text))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_mcqs(self, quiz_text):
        self.mcq_output.delete("1.0", "end")
        self.mcq_output.insert("end", quiz_text)
        self.mcq_btn.configure(state="normal", text="Generate Today's MCQs")

    # -------------------- TAB 4: TIMER & REPORTS --------------------
    def build_reports_tab(self):
        timer_frame = ctk.CTkFrame(self.reports_tab)
        timer_frame.pack(fill="x", padx=10, pady=8)

        self.timer_subject = ctk.CTkEntry(
            timer_frame,
            placeholder_text="Subject (e.g. Python & SQL)",
            width=220,
        )
        self.timer_subject.pack(side="left", padx=(10, 8), pady=12)

        self.timer_label = ctk.CTkLabel(
            timer_frame,
            text="00:00:00",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        self.timer_label.pack(side="left", padx=16, pady=12)

        self.start_pause_btn = ctk.CTkButton(
            timer_frame, text="Start", width=90, command=self.toggle_timer
        )
        self.start_pause_btn.pack(side="left", padx=6, pady=12)

        ctk.CTkButton(
            timer_frame,
            text="Reset",
            width=80,
            fg_color="gray",
            command=self.reset_timer,
        ).pack(side="left", padx=6, pady=12)

        ctk.CTkButton(
            timer_frame,
            text="Save Session",
            width=110,
            command=self.save_study_session,
        ).pack(side="right", padx=10, pady=12)

        ctrl_frame = ctk.CTkFrame(self.reports_tab)
        ctrl_frame.pack(fill="x", padx=10, pady=(4, 8))

        ctk.CTkLabel(ctrl_frame, text="Productivity Report:").pack(
            side="left", padx=(10, 8), pady=8
        )

        self.report_period = ctk.CTkOptionMenu(
            ctrl_frame,
            values=["Today", "Last 7 Days", "Last 30 Days"],
            command=lambda _: self.refresh_report(),
        )
        self.report_period.set("Today")
        self.report_period.pack(side="left", padx=8, pady=8)

        ctk.CTkButton(
            ctrl_frame,
            text="Refresh Report",
            width=120,
            command=self.refresh_report,
        ).pack(side="right", padx=10, pady=8)

        self.report_box = ctk.CTkTextbox(
            self.reports_tab, wrap="word", font=ctk.CTkFont(size=13)
        )
        self.report_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.refresh_report()

    def toggle_timer(self):
        if self.timer_running:
            self.timer_running = False
            self.start_pause_btn.configure(text="Start")
            if self.timer_after_id:
                self.after_cancel(self.timer_after_id)
                self.timer_after_id = None
        else:
            self.timer_running = True
            self.start_pause_btn.configure(text="Pause")
            self._tick_timer()

    def _tick_timer(self):
        if not self.timer_running:
            return
        self.elapsed_seconds += 1
        hrs, rem = divmod(self.elapsed_seconds, 3600)
        mins, secs = divmod(rem, 60)
        self.timer_label.configure(text=f"{hrs:02d}:{mins:02d}:{secs:02d}")
        self.timer_after_id = self.after(1000, self._tick_timer)

    def reset_timer(self):
        self.timer_running = False
        if self.timer_after_id:
            self.after_cancel(self.timer_after_id)
            self.timer_after_id = None
        self.elapsed_seconds = 0
        self.timer_label.configure(text="00:00:00")
        self.start_pause_btn.configure(text="Start")

    def save_study_session(self):
        if self.elapsed_seconds == 0:
            messagebox.showinfo(
                "No Time Logged",
                "Start the timer first before saving a session.",
            )
            return
        minutes = max(1, self.elapsed_seconds // 60)
        subject = self.timer_subject.get().strip() or "General"
        conn = get_connection()
        conn.execute(
            "INSERT INTO study_logs (subject, minutes_spent, notes) "
            "VALUES (?, ?, ?)",
            (subject, minutes, "Logged via Study Timer"),
        )
        conn.commit()
        conn.close()
        self.reset_timer()
        self.refresh_report()
        messagebox.showinfo(
            "Saved", f"Logged {minutes} min(s) for '{subject}'."
        )

    def refresh_report(self):
        period = self.report_period.get()
        if period == "Today":
            date_filter = "log_date = DATE('now')"
        elif period == "Last 7 Days":
            date_filter = "log_date >= DATE('now', '-6 days')"
        else:
            date_filter = "log_date >= DATE('now', '-29 days')"

        conn = get_connection()
        summary_rows = conn.execute(
            f"SELECT subject, SUM(minutes_spent) AS total_mins "
            f"FROM study_logs "
            f"WHERE {date_filter} "
            f"GROUP BY subject "
            f"ORDER BY total_mins DESC"
        ).fetchall()
        conn.close()

        self.report_box.delete("1.0", "end")
        header = f"Study Productivity Report — {period}\n" + "-" * 50 + "\n\n"
        if not summary_rows:
            self.report_box.insert(
                "end",
                header
                + "No study sessions logged for this period yet.\n"
                + "Start the timer above and click 'Save Session' to track your progress!",
            )
            return

        total_all = sum(r["total_mins"] for r in summary_rows)
        lines = [
            header,
            f"Total Study Time: {total_all} mins ({total_all / 60:.1f} hrs)\n\n"
            "By Subject:\n",
        ]
        for row in summary_rows:
            mins = row["total_mins"]
            lines.append(
                f"  • {row['subject']}: {mins} mins ({mins / 60:.1f} hrs)\n"
            )
        self.report_box.insert("end", "".join(lines))


if __name__ == "__main__":
    app = StudyCompanionApp()
    app.mainloop()