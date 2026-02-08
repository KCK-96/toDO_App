import tkinter as tk
from tkinter import ttk, messagebox, font, Toplevel
from datetime import datetime
from tkcalendar import Calendar, DateEntry
import os
import sys
import json

# 画像・アイコンパスの取得（PyInstallerでも対応）
base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
img_path = os.path.join(base_dir, "list_icon.png")
icon_path = os.path.join(base_dir, "todo_icon.ico")
data_path = os.path.join(os.environ.get("APPDATA", base_dir), "todo_data.json")
print("保存予定のパス:", data_path)


class ToDoApp:
    def __init__(self, root):
        self.root = root
        print("★保存パス:", data_path)
        self.root.title("ToDo App")
        self.root.geometry("420x410")
        self.root.iconbitmap(icon_path)
        self.root.configure(bg="#eeeeee")
        self.root.resizable(False, False)

        self.base_font = ("Yu Gothic UI", 12)
        self.button_font = ("Yu Gothic UI", 10)

        default_font = font.Font(family="Yu Gothic UI", size=12)
        self.strike_font = default_font.copy()
        self.strike_font.configure(overstrike=True)

        self.tasks = []
        self.task_id_counter = 0
        self.enter_press_ready = False  # Enter押下判定用
        self.load_tasks()

        print("ロード時タスク数:", len(self.tasks))
        for t in self.tasks:
            print(t)

        title_img = tk.PhotoImage(file=img_path)
        self.title_label = tk.Label(
            root,
            image=title_img,
            text=" Task List",
            compound="left",
            font=("Yu Gothic UI", 18, "bold"),
            bg="#eeeeee",
        )
        self.title_label.image = title_img
        self.title_label.pack(pady=(15, 10))

        self.entry_frame = tk.Frame(root, bg="#eeeeee")
        self.entry_frame.pack(pady=10)

        self.priority = tk.BooleanVar()
        tk.Label(self.entry_frame, text="🚩", bg="#eeeeee", font=self.base_font).grid(
            row=0, column=0, padx=(5, 0)
        )
        self.check_button = tk.Checkbutton(
            self.entry_frame, variable=self.priority, bg="#eeeeee", font=self.base_font
        )
        self.check_button.grid(row=0, column=1, padx=(0, 5))

        self.task_entry = tk.Entry(
            self.entry_frame,
            width=17,
            font=self.base_font,
            highlightthickness=1,
            highlightbackground="gray",
        )
        self.task_entry.insert(0, "タスクを追加")
        self.task_entry.grid(row=0, column=2, padx=5)
        self.task_entry.bind("<Return>", self.handle_enter)

        self.deadline_var = tk.StringVar()
        self.deadline_var.set(datetime.now().strftime("%Y-%m-%d"))

        self.deadline_entry = tk.Entry(
            self.entry_frame,
            width=10,
            textvariable=self.deadline_var,
            font=self.base_font,
            state="readonly"
        )
        self.deadline_entry.grid(row=0, column=3, padx=5)

        tk.Button(
            self.entry_frame,
            text="📅",
            command=self.open_calendar,
            font=self.button_font,
            width=2
        ).grid(row=0, column=4)
        
        tk.Button(
            self.entry_frame,
            text="＋",
            command=self.add_task,
            font=self.button_font,
            bg="#dddddd",
            activebackground="#dddddd",
            borderwidth=2,
            highlightthickness=1,
        ).grid(row=0, column=5, padx=5)

        tree_frame = tk.Frame(root)
        tree_frame.pack(pady=10)

        self.tree = ttk.Treeview(
            tree_frame, columns=("タスク", "期限"), show="headings", height=10
        )
        self.tree.heading("タスク", text="タスク")
        self.tree.heading("期限", text="期限")
        self.tree.column("タスク", anchor="w", width=220)
        self.tree.column("期限", anchor="w", width=150)
        self.tree.grid(row=0, column=0)

        # ★ ダブルクリックで編集画面へ（追加）
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)

        style = ttk.Style()
        style.configure("Treeview", font=self.base_font)
        style.configure("Treeview.Heading", font=(self.base_font[0], 10, "bold"))

        self.tree.tag_configure("important", foreground="red")
        self.tree.tag_configure("past_due", foreground="gray")
        self.tree.tag_configure("overstrike", font=self.strike_font)

        button_frame = tk.Frame(root, bg="#eeeeee")
        button_frame.pack(pady=(0, 5))

        tk.Button(
            button_frame,
            text="✓ 完了",
            command=self.mark_done,
            width=10,
            bg="#dddddd",
            font=self.button_font,
        ).grid(row=0, column=0, padx=10, pady=5)
        tk.Button(
            button_frame,
            text="🖋 編集",
            command=self.edit_task,
            width=10,
            bg="#dddddd",
            font=self.button_font,
        ).grid(row=0, column=1, padx=10, pady=5)
        tk.Button(
            button_frame,
            text="🗑 削除",
            command=self.delete_task,
            width=10,
            bg="#dddddd",
            font=self.button_font,
        ).grid(row=0, column=2, padx=10, pady=5)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.sort_and_display()

    def on_tree_double_click(self, event):
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        self.tree.selection_set(item_id)
        self.tree.focus(item_id)
        self.edit_task()

    def handle_enter(self, event):
        if self.enter_press_ready:
            self.add_task()
            self.enter_press_ready = False
        else:
            self.enter_press_ready = True
            self.root.after(300, self.reset_enter_state)

    def reset_enter_state(self):
        self.enter_press_ready = False

    def open_calendar(self):
        cal_win = Toplevel(self.root)
        cal_win.title("日付選択")
        cal_win.resizable(False, False)

        x = self.root.winfo_x() + 80
        y = self.root.winfo_y() + 80
        cal_win.geometry(f"+{x}+{y}")

        cal = Calendar(
            cal_win,
            selectmode="day",
            date_pattern="yyyy-mm-dd"
        )
        cal.pack(padx=10, pady=10)

        def set_date():
            self.deadline_var.set(cal.get_date())
            cal_win.destroy()

        tk.Button(cal_win, text="決定", command=set_date).pack(pady=5)

    def load_tasks(self):
        if os.path.exists(data_path):
            try:
                with open(data_path, "r", encoding="utf-8") as f:
                    raw_tasks = json.load(f)
                self.tasks = []
                today = datetime.now().date()
                for t in raw_tasks:
                    raw_date = datetime.strptime(t["deadline_raw"], "%Y-%m-%d").date()
                    days_left = (raw_date - today).days
                    deadline_display = (
                        "本日"
                        if days_left == 0
                        else f"{abs(days_left)}日{'後' if days_left > 0 else '前'}"
                    )
                    deadline_text = f"{raw_date.strftime('%m/%d')}（{deadline_display}）"
                    self.tasks.append(
                        {
                            "id": t["id"],
                            "text": t["text"],
                            "deadline": deadline_text,
                            "deadline_raw": t["deadline_raw"],
                            "days_left": days_left,
                            "tags": t.get("tags", []),
                            "done": t.get("done", False),
                        }
                    )
                self.task_id_counter = (
                    max((t["id"] for t in self.tasks), default=-1) + 1
                )
            except Exception:
                self.tasks = []

    def save_tasks(self):
        if self.tasks:
            raw_tasks = [
                {
                    "id": t["id"],
                    "text": t["text"],
                    "deadline_raw": t["deadline_raw"],
                    "tags": t["tags"],
                    "done": t["done"],
                }
                for t in self.tasks
            ]
            with open(data_path, "w", encoding="utf-8") as f:
                json.dump(raw_tasks, f, ensure_ascii=False, indent=2)
        elif os.path.exists(data_path):
            os.remove(data_path)

    def on_close(self):
        self.save_tasks()
        self.root.destroy()

    def add_task(self):
        task = self.task_entry.get().strip()
        if not task or task == "タスクを追加":
            messagebox.showwarning("入力エラー", "タスクを入力してください。")
            return

        deadline_date = datetime.strptime(self.deadline_var.get(),"%Y-%m-%d").date()
        today = datetime.now().date()
        days_left = (deadline_date - today).days
        deadline_display = (
            "本日"
            if days_left == 0
            else f"{abs(days_left)}日{'後' if days_left > 0 else '前'}"
        )
        deadline_text = f"{deadline_date.strftime('%m/%d')}（{deadline_display}）"
        display_task = f"  {task}"

        tags = []
        if self.priority.get():
            tags.append("important")
        if deadline_date < today:
            tags.append("past_due")

        self.tasks.append(
            {
                "id": self.task_id_counter,
                "text": display_task,
                "deadline": deadline_text,
                "deadline_raw": deadline_date.strftime("%Y-%m-%d"),
                "days_left": days_left,
                "tags": tags,
                "done": False,
            }
        )
        self.task_id_counter += 1

        self.task_entry.delete(0, tk.END)
        self.priority.set(False)
        self.sort_and_display()

    def mark_done(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("選択エラー", "完了するタスクを選んでください。")
            return
        for item in selected:
            tree_vals = self.tree.item(item, "values")
            for task in self.tasks:
                if task["text"] == tree_vals[0] and task["deadline"] == tree_vals[1]:
                    task["done"] = True
                    if "overstrike" not in task["tags"]:
                        task["tags"].append("overstrike")
                    break
        self.sort_and_display()

    def delete_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("選択エラー", "削除するタスクを選んでください。")
            return
        for item in selected:
            tree_vals = self.tree.item(item, "values")
            self.tasks = [
                t
                for t in self.tasks
                if not (t["text"] == tree_vals[0] and t["deadline"] == tree_vals[1])
            ]
        self.sort_and_display()

    def edit_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("選択エラー", "編集するタスクを選んでください。")
            return
        tree_vals = self.tree.item(selected[0], "values")
        for task in self.tasks:
            if task["text"] == tree_vals[0] and task["deadline"] == tree_vals[1]:
                self.open_edit_window(task)
                break

    def open_edit_window(self, task):
        edit_win = Toplevel(self.root)
        edit_win.title("タスク編集")
        edit_win.geometry("300x300")
        edit_win.resizable(False, False)
        edit_win.configure(bg="#eeeeee")

    # ① メイン画面の近くに表示
        self.root.update_idletasks()
        x = self.root.winfo_x() + 50
        y = self.root.winfo_y() + 50
        edit_win.geometry(f"+{x}+{y}")

        tk.Label(edit_win, text="タスク:", bg="#eeeeee", font=self.base_font).pack(pady=(10, 2))
        task_entry = tk.Entry(
            edit_win, width=30,
            highlightthickness=1, highlightbackground="gray",
            font=self.base_font
        )
        task_entry.insert(0, task["text"].strip())
        task_entry.pack(pady=(0, 10))

        tk.Label(edit_win, text="期限:", bg="#eeeeee", font=self.base_font).pack(pady=(0, 2))
        date_entry = DateEntry(
            edit_win, width=27,
            date_pattern='yyyy-mm-dd',
            font=self.base_font
        )
        date_entry.set_date(datetime.strptime(task["deadline_raw"], "%Y-%m-%d"))
        date_entry.pack(pady=(0, 10))

        # 重要度
        priority_var = tk.BooleanVar(value="important" in task["tags"])
        tk.Checkbutton(
            edit_win,
            text="重要度 🚩",
            variable=priority_var,
            bg="#eeeeee",
            font=self.base_font
        ).pack(pady=(5, 5))

        # ② 完了 / 未完 チェック
        done_var = tk.BooleanVar(value=task.get("done", False))
        tk.Checkbutton(
            edit_win,
            text="完了",
            variable=done_var,
            bg="#eeeeee",
            font=self.base_font
        ).pack(pady=(0, 10))

        def save_edit():
            new_text = task_entry.get().strip()
            new_deadline = date_entry.get_date()
            today = datetime.now().date()
            days_left = (new_deadline - today).days
            deadline_display = (
                "本日" if days_left == 0
                else f"{abs(days_left)}日{'後' if days_left > 0 else '前'}"
            )

            task["text"] = f"  {new_text}"
            task["deadline"] = f"{new_deadline.strftime('%m/%d')}（{deadline_display}）"
            task["deadline_raw"] = new_deadline.strftime("%Y-%m-%d")
            task["days_left"] = days_left

            task["tags"] = []
            if priority_var.get():
                task["tags"].append("important")
            if new_deadline < today:
                task["tags"].append("past_due")

            task["done"] = done_var.get()
            if task["done"]:
                task["tags"].append("overstrike")

            self.sort_and_display()
            edit_win.destroy()

        tk.Button(
            edit_win,
            text="保存",
            command=save_edit,
            bg="#dddddd",
            font=self.button_font
        ).pack(pady=10, ipadx=5)

    def sort_and_display(self):
        self.tree.delete(*self.tree.get_children())
        sorted_tasks = sorted(
            self.tasks, key=lambda x: (x["done"], x["days_left"], -x["id"])
        )
        for task in sorted_tasks:
            self.tree.insert(
                "", tk.END, values=(task["text"], task["deadline"]), tags=task["tags"]
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = ToDoApp(root)
    root.mainloop()
