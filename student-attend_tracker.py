"""
Student Attendance Tracker
- 2D arrays for multi-day attendance
- File handling (JSON) for permanent storage
- Sorting & filtering (absent/present/percentage)
- Tkinter GUI
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
import os
from datetime import datetime, date
import csv

#DATA STRUCTURE LAYER

class AttendanceTracker:
    """
    Core data structure using 2D arrays.
    attendance_matrix[student_index][day_index] = 0 (Absent) or 1 (Present)
    """
    def __init__(self):
        self.students = []          # list of {"roll": int, "name": str}
        self.days = []              # list of date strings "YYYY-MM-DD"
        # 2D array: rows=students, cols=days
        self.attendance_matrix = []  # list of lists
        self.data_file = "attendance_data.json"
        self.load_data()
    def load_data(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r") as f:
                    data = json.load(f)
                self.students = data.get("students", [])
                self.days = data.get("days", [])
                self.attendance_matrix = data.get("attendance_matrix", [])
                self._sync_matrix()
            except (json.JSONDecodeError, KeyError):
                self._reset()
        else:
            self._reset()
    def save_data(self):
        with open(self.data_file, "w") as f:
            json.dump({
                "students": self.students,
                "days": self.days,
                "attendance_matrix": self.attendance_matrix
            }, f, indent=2)
    def _reset(self):
        self.students = []
        self.days = []
        self.attendance_matrix = []
    def _sync_matrix(self):
        """Keep 2D array consistent with student/day lists."""
        num_s = len(self.students)
        num_d = len(self.days)
        #rows
        while len(self.attendance_matrix) < num_s:
            self.attendance_matrix.append([0] * num_d)
        self.attendance_matrix = self.attendance_matrix[:num_s]
        #columns
        for i in range(num_s):
            while len(self.attendance_matrix[i]) < num_d:
                self.attendance_matrix[i].append(0)
            self.attendance_matrix[i] = self.attendance_matrix[i][:num_d]
#srudent 
    def add_student(self, name):
        if not name.strip():
            raise ValueError("Name cannot be empty.")
        roll = (max(s["roll"] for s in self.students) + 1) if self.students else 1
        self.students.append({"roll": roll, "name": name.strip()})
        # Add a row of zeros to 2D array
        self.attendance_matrix.append([0] * len(self.days))
        self.save_data()
        return roll
    def remove_student(self, roll):
        idx = self._student_index(roll)
        if idx is None:
            raise ValueError(f"Roll {roll} not found.")
        self.students.pop(idx)
        self.attendance_matrix.pop(idx)
        self.save_data()

    def _student_index(self, roll):
        for i, s in enumerate(self.students):
            if s["roll"] == roll:
                return i
        return None
    #day counting
    def add_day(self, day_str=None):
        if day_str is None:
            day_str = date.today().isoformat()
        if day_str in self.days:
            raise ValueError(f"Day {day_str} already exists.")
        self.days.append(day_str)
        # Add a column of zeros to every student row
        for row in self.attendance_matrix:
            row.append(0)
        self.save_data()
        return day_str
    def remove_day(self, day_str):
        if day_str not in self.days:
            raise ValueError(f"Day {day_str} not found.")
        idx = self.days.index(day_str)
        self.days.pop(idx)
        for row in self.attendance_matrix:
            row.pop(idx)
        self.save_data()
#attendance tracking
    def mark(self, roll, day_str, status: int):
        """status: 1=Present, 0=Absent"""
        si = self._student_index(roll)
        if si is None:
            raise ValueError(f"Roll {roll} not found.")
        if day_str not in self.days:
            raise ValueError(f"Day {day_str} not found.")
        di = self.days.index(day_str)
        self.attendance_matrix[si][di] = status
        self.save_data()
    def get_status(self, roll, day_str):
        si = self._student_index(roll)
        di = self.days.index(day_str)
        return self.attendance_matrix[si][di]
    def student_percentage(self, student_index):
        """Return attendance % for a student across all days."""
        if not self.days:
            return 0.0
        row = self.attendance_matrix[student_index]
        return (sum(row) / len(row)) * 100
    def get_filtered_students(self, filter_type="all", day_str=None):
        """
        Returns list of (student, percentage, day_status) dicts.
        filter_type: 'all', 'present', 'absent', 'low' (<75%)
        day_str: if given, filter present/absent for that specific day
        """
        result = []
        for i, s in enumerate(self.students):
            pct = self.student_percentage(i)
            day_status = None
            if day_str and day_str in self.days:
                di = self.days.index(day_str)
                day_status = self.attendance_matrix[i][di]
            include = False
            if filter_type == "all":
                include = True
            elif filter_type == "present" and day_str:
                include = day_status == 1
            elif filter_type == "absent" and day_str:
                include = day_status == 0
            elif filter_type == "low":
                include = pct < 75
            else:
                include = True
            if include:
                result.append({
                    "roll": s["roll"],
                    "name": s["name"],
                    "percentage": pct,
                    "day_status": day_status,
                    "index": i
                })
        return result
    def get_sorted_students(self, by="roll", reverse=False):
        """Sort by 'roll', 'name', or 'percentage'."""
        result = []
        for i, s in enumerate(self.students):
            result.append({
                "roll": s["roll"],
                "name": s["name"],
                "percentage": self.student_percentage(i),
                "index": i
            })
        key_map = {
            "roll": lambda x: x["roll"],
            "name": lambda x: x["name"].lower(),
            "percentage": lambda x: x["percentage"]
        }
        result.sort(key=key_map.get(by, key_map["roll"]), reverse=reverse)
        return result
    def export_csv(self, filepath):
        with open(filepath, "w", newline="") as f:
            writer = csv.writer(f)
            header = ["Roll", "Name"] + self.days + ["Percentage"]
            writer.writerow(header)
            for i, s in enumerate(self.students):
                row_data = [s["roll"], s["name"]]
                row_data += self.attendance_matrix[i]
                row_data.append(f"{self.student_percentage(i):.1f}%")
                writer.writerow(row_data)

    def day_summary(self, day_str):
        if day_str not in self.days:
            return None
        di = self.days.index(day_str)
        total = len(self.students)
        present = sum(self.attendance_matrix[i][di] for i in range(total))
        return {"total": total, "present": present, "absent": total - present}
#GUI LAYER — Tkinter
BG       = "#0F1117"
PANEL    = "#1A1D27"
CARD     = "#22263A"
ACCENT   = "#4F8EF7"
GREEN    = "#3ECF6A"
RED      = "#F75A5A"
AMBER    = "#F5A623"
MUTED    = "#5A5F7A"
TEXT     = "#E8EAF6"
SUBTEXT  = "#8B90B0"
BORDER   = "#2E3350"
FONT_H   = ("Courier New", 13, "bold")
FONT_B   = ("Courier New", 11)
FONT_SM  = ("Courier New", 9)

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.tracker = AttendanceTracker()
        self.title("Student Attendance Tracker")
        self.configure(bg=BG)
        self.geometry("1180x720")
        self.minsize(900, 600)
        self.resizable(True, True)

        self.selected_day = tk.StringVar()
        self.filter_var = tk.StringVar(value="all")
        self.sort_var = tk.StringVar(value="roll")
        self.sort_rev = tk.BooleanVar(value=False)

        self._build_ui()
        self._refresh_days()
        self._refresh_table()
    def _build_ui(self):
        #top header
        hdr = tk.Frame(self, bg=PANEL, height=56)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="◈  ATTENDANCE TRACKER", font=("Courier New", 15, "bold"),
                 bg=PANEL, fg=ACCENT).pack(side="left", padx=20, pady=12)
        tk.Label(hdr, text="2D Array · File Persistence · Sort & Filter",
                 font=FONT_SM, bg=PANEL, fg=MUTED).pack(side="left", padx=4)
        #export button in header
        tk.Button(hdr, text="⬇ Export CSV", font=FONT_SM, bg=CARD, fg=GREEN,
                  relief="flat", activebackground=BORDER, activeforeground=GREEN,
                  cursor="hand2", command=self._export_csv, bd=0, padx=10, pady=6
                  ).pack(side="right", padx=16, pady=10)
        #main body
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True)
        #left sidebar
        sidebar = tk.Frame(body, bg=PANEL, width=240)
        sidebar.pack(fill="y", side="left")
        sidebar.pack_propagate(False)
        self._build_sidebar(sidebar)

        content = tk.Frame(body, bg=BG)
        content.pack(fill="both", expand=True, side="left")
        self._build_content(content)
    def _build_sidebar(self, parent):
#students
        self._section_label(parent, "STUDENTS")

        sf = tk.Frame(parent, bg=PANEL)
        sf.pack(fill="x", padx=12, pady=(0, 6))
        self.name_entry = tk.Entry(sf, font=FONT_SM, bg=CARD, fg=TEXT,
                                   insertbackground=TEXT, relief="flat",
                                   highlightthickness=1, highlightcolor=ACCENT,
                                   highlightbackground=BORDER)
        self.name_entry.insert(0, "Student name…")
        self.name_entry.bind("<FocusIn>", lambda e: self._clear_placeholder(self.name_entry, "Student name…"))
        self.name_entry.bind("<FocusOut>", lambda e: self._add_placeholder(self.name_entry, "Student name…"))
        self.name_entry.bind("<Return>", lambda e: self._add_student())
        self.name_entry.pack(fill="x", ipady=6, padx=2, pady=2)
        self._sidebar_btn(parent, "+ Add Student", self._add_student, GREEN)
        self._section_label(parent, "")
        self._sidebar_btn(parent, "− Remove Student", self._remove_student, RED)
        self._section_label(parent, "DAYS")
        df = tk.Frame(parent, bg=PANEL)
        df.pack(fill="x", padx=12, pady=(0, 6))
        self.day_entry = tk.Entry(df, font=FONT_SM, bg=CARD, fg=TEXT,
                                  insertbackground=TEXT, relief="flat",
                                  highlightthickness=1, highlightcolor=ACCENT,
                                  highlightbackground=BORDER)
        today = date.today().isoformat()
        self.day_entry.insert(0, today)
        self.day_entry.pack(fill="x", ipady=6, padx=2, pady=2)
        self._sidebar_btn(parent, "+ Add Day", self._add_day, ACCENT)
        self._sidebar_btn(parent, "− Remove Day", self._remove_day, RED)
        self._section_label(parent, "ACTIVE DAY")
        self.day_combo = ttk.Combobox(parent, textvariable=self.selected_day,
                                       font=FONT_SM, state="readonly")
        self.day_combo.pack(fill="x", padx=12, pady=(0, 8))
        self.day_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_table())
        self._section_label(parent, "FILTER")
        filters = [("All", "all"), ("Present", "present"),
                   ("Absent", "absent"), ("< 75%", "low")]
        for txt, val in filters:
            tk.Radiobutton(parent, text=txt, variable=self.filter_var, value=val,
                           font=FONT_SM, bg=PANEL, fg=TEXT, selectcolor=CARD,
                           activebackground=PANEL, activeforeground=ACCENT,
                           command=self._refresh_table).pack(anchor="w", padx=18)
        self._section_label(parent, "SORT BY")
        sorts = [("Roll No.", "roll"), ("Name", "name"), ("Attendance %", "percentage")]
        for txt, val in sorts:
            tk.Radiobutton(parent, text=txt, variable=self.sort_var, value=val,
                           font=FONT_SM, bg=PANEL, fg=TEXT, selectcolor=CARD,
                           activebackground=PANEL, activeforeground=ACCENT,
                           command=self._refresh_table).pack(anchor="w", padx=18)
        tk.Checkbutton(parent, text="Reverse", variable=self.sort_rev,
                       font=FONT_SM, bg=PANEL, fg=SUBTEXT, selectcolor=CARD,
                       activebackground=PANEL, activeforeground=TEXT,
                       command=self._refresh_table).pack(anchor="w", padx=18, pady=(2, 8))
        #summary 
        self.summary_lbl = tk.Label(parent, text="", font=FONT_SM,
                                    bg=PANEL, fg=SUBTEXT, wraplength=200, justify="left")
        self.summary_lbl.pack(fill="x", padx=12, pady=8)
    def _build_content(self, parent):
        #active day attendance controls
        ctrl = tk.Frame(parent, bg=CARD, height=50)
        ctrl.pack(fill="x", padx=14, pady=(12, 0))
        ctrl.pack_propagate(False)
        tk.Label(ctrl, text="MARK ATTENDANCE  ▶", font=FONT_SM,
                 bg=CARD, fg=SUBTEXT).pack(side="left", padx=14)
        self._ctrl_btn(ctrl, "✓ Present", self._mark_present, GREEN)
        self._ctrl_btn(ctrl, "✗ Absent",  self._mark_absent,  RED)
        self._ctrl_btn(ctrl, "↺ Toggle",  self._toggle,       AMBER)
        self._ctrl_btn(ctrl, "All Present", self._all_present, GREEN)
        self._ctrl_btn(ctrl, "All Absent",  self._all_absent,  RED)
        sf = tk.Frame(parent, bg=BG)
        sf.pack(fill="x", padx=14, pady=6)
        tk.Label(sf, text="🔍", font=FONT_SM, bg=BG, fg=MUTED).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self._refresh_table())
        se = tk.Entry(sf, textvariable=self.search_var, font=FONT_SM,
                      bg=CARD, fg=TEXT, insertbackground=TEXT, relief="flat",
                      highlightthickness=1, highlightcolor=ACCENT,
                      highlightbackground=BORDER)
        se.pack(side="left", fill="x", expand=True, ipady=5, padx=6)
        #table
        tbl_frame = tk.Frame(parent, bg=BG)
        tbl_frame.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Att.Treeview",
                        background=CARD, foreground=TEXT,
                        fieldbackground=CARD, rowheight=30,
                        font=FONT_SM, borderwidth=0)
        style.configure("Att.Treeview.Heading",
                        background=PANEL, foreground=ACCENT,
                        font=("Courier New", 10, "bold"), relief="flat")
        style.map("Att.Treeview",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", BG)])
        cols = ("roll", "name", "today", "percentage", "present_days", "absent_days")
        self.tree = ttk.Treeview(tbl_frame, columns=cols, show="headings",
                                 style="Att.Treeview", selectmode="extended")
        headers = {"roll": ("Roll", 60), "name": ("Name", 180),
                   "today": ("Today", 90), "percentage": ("Overall %", 100),
                   "present_days": ("Present Days", 100), "absent_days": ("Absent Days", 100)}
        for col, (txt, w) in headers.items():
            self.tree.heading(col, text=txt,
                              command=lambda c=col: self._sort_by_col(c))
            self.tree.column(col, width=w, anchor="center")
        self.tree.tag_configure("present", foreground=GREEN)
        self.tree.tag_configure("absent",  foreground=RED)
        self.tree.tag_configure("low",     foreground=AMBER)
        sb = ttk.Scrollbar(tbl_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        #wstatus
        self.status_bar = tk.Label(parent, text="", font=FONT_SM,
                                   bg=PANEL, fg=SUBTEXT, anchor="w", padx=10)
        self.status_bar.pack(fill="x", side="bottom")
        self.grid_frame = tk.Frame(parent, bg=BG)
        self.grid_frame.pack(fill="x", padx=14, pady=(0, 6))
        self._build_day_grid()
    def _section_label(self, parent, txt):
        tk.Label(parent, text=txt, font=("Courier New", 8, "bold"),
                 bg=PANEL, fg=MUTED).pack(anchor="w", padx=12, pady=(10, 2))
    def _sidebar_btn(self, parent, txt, cmd, color):
        tk.Button(parent, text=txt, font=FONT_SM, bg=CARD, fg=color,
                  relief="flat", activebackground=BORDER, activeforeground=color,
                  cursor="hand2", command=cmd, bd=0, padx=8, pady=5
                  ).pack(fill="x", padx=12, pady=2)
    def _ctrl_btn(self, parent, txt, cmd, color):
        tk.Button(parent, text=txt, font=FONT_SM, bg=BG, fg=color,
                  relief="flat", activebackground=CARD, activeforeground=color,
                  cursor="hand2", command=cmd, bd=0, padx=10, pady=6
                  ).pack(side="left", padx=3)
    def _clear_placeholder(self, entry, ph):
        if entry.get() == ph:
            entry.delete(0, tk.END)
            entry.config(fg=TEXT)
    def _add_placeholder(self, entry, ph):
        if not entry.get():
            entry.insert(0, ph)
            entry.config(fg=MUTED)
    def _build_day_grid(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        if not self.tracker.days or not self.tracker.students:
            return
        days = self.tracker.days[-14:]  # show last 14 days
        tk.Label(self.grid_frame, text="RECENT 14 DAYS HEATMAP",
                 font=("Courier New", 8, "bold"), bg=BG, fg=MUTED
                 ).grid(row=0, column=0, columnspan=len(days)+1, sticky="w", pady=(4, 2))
        for j, d in enumerate(days):
            tk.Label(self.grid_frame, text=d[-5:], font=("Courier New", 7),
                     bg=BG, fg=SUBTEXT).grid(row=1, column=j+1, padx=1)
        sorted_s = self.tracker.get_sorted_students(by="roll")[:8]  # show first 8
        for r, sd in enumerate(sorted_s):
            tk.Label(self.grid_frame, text=f"S{sd['roll']}", font=("Courier New", 7),
                     bg=BG, fg=SUBTEXT, width=4).grid(row=r+2, column=0, padx=2)
            si = sd["index"]
            for j, d in enumerate(days):
                if d in self.tracker.days:
                    di = self.tracker.days.index(d)
                    val = self.tracker.attendance_matrix[si][di]
                    color = GREEN if val else RED
                    cell = tk.Label(self.grid_frame, text="■", font=("Courier New", 8),
                                    bg=BG, fg=color)
                    cell.grid(row=r+2, column=j+1, padx=1)
    def _refresh_days(self):
        days = self.tracker.days
        self.day_combo["values"] = days
        if days and self.selected_day.get() not in days:
            self.selected_day.set(days[-1])
    def _refresh_table(self):
        self.tree.delete(*self.tree.get_children())
        day = self.selected_day.get()
        ftype = self.filter_var.get()
        stype = self.sort_var.get()
        rev = self.sort_rev.get()
        search = self.search_var.get().lower()

        students = self.tracker.get_filtered_students(ftype, day)
        #search
        if search:
            students = [s for s in students
                        if search in s["name"].lower() or search in str(s["roll"])]
        #sort
        key_map = {"roll": "roll", "name": "name", "percentage": "percentage"}
        sk = key_map.get(stype, "roll")
        students.sort(key=lambda x: x[sk] if sk != "name" else x[sk].lower(),
                      reverse=rev)
        present_count = 0
        for sd in students:
            si = sd["index"]
            row = self.tracker.attendance_matrix[si]
            total_p = sum(row)
            total_a = len(row) - total_p
            pct = sd["percentage"]
            #Today status
            if day and day in self.tracker.days:
                di = self.tracker.days.index(day)
                today_val = self.tracker.attendance_matrix[si][di]
                today_str = "✓ Present" if today_val else "✗ Absent"
                if today_val:
                    present_count += 1
            else:
                today_str = "—"
            tag = "present" if pct >= 75 else "low"
            if day and day in self.tracker.days:
                di2 = self.tracker.days.index(day)
                if self.tracker.attendance_matrix[si][di2] == 0:
                    tag = "absent"
            pct_str = f"{pct:.1f}%"
            self.tree.insert("", "end",
                             values=(sd["roll"], sd["name"], today_str,
                                     pct_str, total_p, total_a),
                             tags=(tag,))
        #Status bar
        total = len(students)
        absent = total - present_count if day else 0
        self.status_bar.config(
            text=f"  Showing {total} students  |  "
                 f"Present: {present_count}  |  Absent: {absent}  |  "
                 f"Day: {day or 'None'}  |  Filter: {ftype.upper()}"
        )
        if self.tracker.days and self.tracker.students:
            low = sum(1 for i in range(len(self.tracker.students))
                      if self.tracker.student_percentage(i) < 75)
            self.summary_lbl.config(
                text=f"Total students: {len(self.tracker.students)}\n"
                     f"Total days: {len(self.tracker.days)}\n"
                     f"Below 75%: {low}"
            )
        self._build_day_grid()
    def _add_student(self):
        name = self.name_entry.get().strip()
        if name == "Student name…" or not name:
            messagebox.showwarning("Input", "Enter a student name.")
            return
        roll = self.tracker.add_student(name)
        self.name_entry.delete(0, tk.END)
        self._status(f"Added Student {roll}: {name}")
        self._refresh_table()

    def _remove_student(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Select a student row first.")
            return
        roll = int(self.tree.item(sel[0])["values"][0])
        if messagebox.askyesno("Confirm", f"Remove student {roll}?"):
            self.tracker.remove_student(roll)
            self._refresh_table()

    def _add_day(self):
        day = self.day_entry.get().strip()
        try:
            datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Format", "Use YYYY-MM-DD format.")
            return
        try:
            self.tracker.add_day(day)
            self._refresh_days()
            self.selected_day.set(day)
            self._refresh_table()
            self._status(f"Day {day} added.")
        except ValueError as e:
            messagebox.showwarning("Day", str(e))

    def _remove_day(self):
        day = self.selected_day.get()
        if not day:
            messagebox.showwarning("Day", "No day selected.")
            return
        if messagebox.askyesno("Confirm", f"Remove day {day}? All records for this day will be lost."):
            self.tracker.remove_day(day)
            self._refresh_days()
            self._refresh_table()

    def _get_selected_rolls(self):
        sel = self.tree.selection()
        if not sel:
            return []
        return [int(self.tree.item(s)["values"][0]) for s in sel]

    def _mark_present(self):
        self._mark_selected(1)

    def _mark_absent(self):
        self._mark_selected(0)

    def _toggle(self):
        day = self.selected_day.get()
        if not day:
            messagebox.showwarning("Day", "Add and select a day first.")
            return
        for roll in self._get_selected_rolls():
            cur = self.tracker.get_status(roll, day)
            self.tracker.mark(roll, day, 1 - cur)
        self._refresh_table()

    def _mark_selected(self, status):
        day = self.selected_day.get()
        if not day:
            messagebox.showwarning("Day", "Add and select a day first.")
            return
        rolls = self._get_selected_rolls()
        if not rolls:
            messagebox.showwarning("Select", "Select at least one student row.")
            return
        for roll in rolls:
            self.tracker.mark(roll, day, status)
        word = "Present" if status else "Absent"
        self._status(f"Marked {len(rolls)} student(s) as {word} on {day}.")
        self._refresh_table()

    def _all_present(self):
        self._mark_all(1)

    def _all_absent(self):
        self._mark_all(0)

    def _mark_all(self, status):
        day = self.selected_day.get()
        if not day:
            messagebox.showwarning("Day", "Add and select a day first.")
            return
        for s in self.tracker.students:
            self.tracker.mark(s["roll"], day, status)
        word = "Present" if status else "Absent"
        self._status(f"All students marked {word} on {day}.")
        self._refresh_table()

    def _sort_by_col(self, col):
        col_map = {"roll": "roll", "name": "name", "percentage": "percentage",
                   "today": "roll", "present_days": "percentage", "absent_days": "percentage"}
        self.sort_var.set(col_map.get(col, "roll"))
        self._refresh_table()

    def _export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            initialfile=f"attendance_{date.today().isoformat()}.csv"
        )
        if path:
            self.tracker.export_csv(path)
            self._status(f"Exported to {os.path.basename(path)}")
            messagebox.showinfo("Export", f"Saved to:\n{path}")

    def _status(self, msg):
        self.status_bar.config(text=f"  ✔  {msg}")

if __name__ == "__main__":
    app = App()
    app.mainloop()
