# gui/screens/overview_screen.py
import os
import customtkinter as ctk
from tkinter import messagebox, filedialog
from PIL import Image
from gui.theme import THEME_COLORS, FONT_FAMILY
from gui.components.card import CustomCard
from gui.controllers.overview_controller import OverviewController
from db_helper import DatabaseHelper
from gui.excel_attendance_exporter import export_session_attendance_excel

class OverviewScreen(ctk.CTkFrame):
    def __init__(self, parent, mode="teacher"):
        super().__init__(parent, fg_color="transparent")
        self.mode = mode
        self.controller = OverviewController()
        self.db = DatabaseHelper()
        self.init_ui()
        self.load_data_from_db()

    def init_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=40, pady=(30, 15))
        ctk.CTkLabel(header, text="Bảng Điều Khiển Tổng Quan", font=(FONT_FAMILY, 28, "bold"), text_color=THEME_COLORS["text_main"]).pack(anchor="w")
        ctk.CTkLabel(header, text="Phân tích lớp học và thống kê giám sát theo thời gian thực", font=(FONT_FAMILY, 14), text_color=THEME_COLORS["text_muted"]).pack(anchor="w", pady=(5,0))

        self.stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.stats_frame.pack(fill="x", padx=30, pady=10)

        if self.mode == "admin":
            self.stats_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="equal")
            titles = ["TỔNG SINH VIÊN", "TỔNG LỚP HỌC", "CÓ MẶT (BUỔI CUỐI)", "TỶ LỆ CHUYÊN CẦN", "CẢNH BÁO AI"]
            colors = [THEME_COLORS["text_main"], THEME_COLORS["primary"], THEME_COLORS["success_text"], THEME_COLORS["text_title"], THEME_COLORS["warning"]]
        else:
            self.stats_frame.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="equal")
            titles = ["TỔNG SINH VIÊN", "CÓ MẶT (BUỔI CUỐI)", "TỶ LỆ CHUYÊN CẦN", "CẢNH BÁO AI"]
            colors = [THEME_COLORS["text_main"], THEME_COLORS["success_text"], THEME_COLORS["text_title"], THEME_COLORS["warning"]]

        self.lbl_total_sv = None
        self.lbl_total_class = None
        self.lbl_present_sv = None
        self.lbl_focus_rate = None
        self.lbl_ai_alerts = None
        self._setup_stats(titles, colors)

        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.pack(fill="both", expand=True, padx=30, pady=(10, 20))
        bottom_frame.grid_rowconfigure(0, weight=1)
        bottom_frame.grid_columnconfigure(0, weight=5, uniform="bottom_layout")
        bottom_frame.grid_columnconfigure(1, weight=5, uniform="bottom_layout")

        left_panel = CustomCard(bottom_frame)
        left_panel.grid(row=0, column=0, padx=10, sticky="nsew")

        if self.mode == "admin":
            ctk.CTkLabel(left_panel, text="DANH SÁCH LỚP HỌC & SINH VIÊN", font=(FONT_FAMILY, 14, "bold"), text_color=THEME_COLORS["text_title"]).pack(anchor="w", padx=20, pady=15)
            self.class_scroll_frame = ctk.CTkScrollableFrame(left_panel, fg_color=THEME_COLORS["bg_input"], corner_radius=8)
            self.class_scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        else:
            ctk.CTkLabel(left_panel, text="DANH SACH SINH VIEN TRONG DB", font=(FONT_FAMILY, 14, "bold"), text_color=THEME_COLORS["text_title"]).pack(anchor="w", padx=20, pady=15)
            self.sv_scroll_frame = ctk.CTkScrollableFrame(left_panel, fg_color=THEME_COLORS["bg_input"], corner_radius=8)
            self.sv_scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        right_panel = CustomCard(bottom_frame)
        right_panel.grid(row=0, column=1, padx=10, sticky="nsew")
        ctk.CTkLabel(right_panel, text="LỊCH SỬ BUỔI HỌC ĐÃ DIỄN RA", font=(FONT_FAMILY, 14, "bold"), text_color=THEME_COLORS["text_title"]).pack(anchor="w", padx=20, pady=15)
        self.session_scroll_frame = ctk.CTkScrollableFrame(right_panel, fg_color=THEME_COLORS["bg_input"], corner_radius=8)
        self.session_scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def _setup_stats(self, titles, colors):
        cards = []
        for i in range(len(titles)):
            card = CustomCard(self.stats_frame)
            card.grid(row=0, column=i, padx=10, sticky="nsew")
            ctk.CTkLabel(card, text=titles[i], font=(FONT_FAMILY, 12, "bold"), text_color=THEME_COLORS["text_muted"]).pack(anchor="w", padx=20, pady=(15, 5))
            val_frame = ctk.CTkFrame(card, fg_color="transparent")
            val_frame.pack(fill="x", padx=20, pady=(0, 15))
            lbl_val = ctk.CTkLabel(val_frame, text="--", font=(FONT_FAMILY, 32, "bold"), text_color=colors[i])
            lbl_val.pack(side="left")
            cards.append(lbl_val)

        if self.mode == "admin":
            self.lbl_total_sv, self.lbl_total_class, self.lbl_present_sv, self.lbl_focus_rate, self.lbl_ai_alerts = cards
        else:
            self.lbl_total_sv, self.lbl_present_sv, self.lbl_focus_rate, self.lbl_ai_alerts = cards

    def _build_table_header(self, parent, columns):
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", pady=(6, 8), padx=5)
        for index, (title, width, weight) in enumerate(columns):
            header.grid_columnconfigure(index, minsize=width, weight=weight)
            ctk.CTkLabel(header, text=title, font=(FONT_FAMILY, 12, "bold"), text_color=THEME_COLORS["text_muted"], anchor="w").grid(row=0, column=index, sticky="ew", padx=(0, 10))

    def _add_student_row(self, student_id, name, class_name):
        row = ctk.CTkFrame(self.sv_scroll_frame, fg_color="transparent")
        row.pack(fill="x", pady=4, padx=5)
        row.grid_columnconfigure(0, minsize=90, weight=0)
        row.grid_columnconfigure(1, minsize=160, weight=1)
        row.grid_columnconfigure(2, minsize=80, weight=0)
        row.grid_columnconfigure(3, minsize=150, weight=0)
        ctk.CTkLabel(row, text=str(student_id), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_main"], anchor="w").grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(row, text=str(name), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_main"], anchor="w").grid(row=0, column=1, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(row, text=str(class_name), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_muted"], anchor="w").grid(row=0, column=2, sticky="ew", padx=(0, 10))
        action_frame = ctk.CTkFrame(row, fg_color="transparent")
        action_frame.grid(row=0, column=3, sticky="ew")
        ctk.CTkButton(action_frame, text="Xem", width=50, height=28, font=(FONT_FAMILY, 11), fg_color=THEME_COLORS["bg_card_hover"], text_color=THEME_COLORS["text_main"], hover_color=THEME_COLORS["border"], command=lambda sid=student_id: self._show_student_detail(sid)).pack(side="left", padx=(0, 5))
        ctk.CTkButton(action_frame, text="Sua", width=50, height=28, font=(FONT_FAMILY, 11), fg_color=THEME_COLORS["primary"], hover_color=THEME_COLORS["primary_hover"], command=lambda sid=student_id: self.open_edit_student_dialog(sid)).pack(side="left", padx=(0, 5))
        ctk.CTkButton(action_frame, text="Xoa", width=50, height=28, font=(FONT_FAMILY, 11), fg_color=THEME_COLORS["danger"], hover_color="#B91C1C", command=lambda sid=student_id, sname=name: self.handle_delete_student(sid, sname)).pack(side="left")

    def _show_student_detail(self, student_id):
        """Mở popup xem chi tiết sinh viên — ảnh 120x120, lớp, email, SĐT"""
        student = self.controller.get_student_by_id(student_id)
        if not student:
            messagebox.showerror("Lỗi", f"Không tìm thấy sinh viên: {student_id}")
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Chi tiết: {student['full_name']}")
        dialog.geometry("520x540")
        dialog.configure(fg_color=THEME_COLORS["bg_main"])
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog._avatar_refs = []

        card = CustomCard(dialog)
        card.pack(fill="both", expand=True, padx=20, pady=20)

        # Avatar 120x120
        avatar_path = student.get("avatar_path")
        avatar_size = 120
        if avatar_path and os.path.exists(avatar_path):
            try:
                pil_img = Image.open(avatar_path)
                pil_img = pil_img.resize((avatar_size, avatar_size), Image.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(avatar_size, avatar_size))
                dialog._avatar_refs.append(ctk_img)
                ctk.CTkLabel(card, image=ctk_img, text="", width=avatar_size, height=avatar_size).pack(pady=(25, 12))
            except Exception:
                initials = "".join([p[0].upper() for p in student["full_name"].split() if p][:2])
                ctk.CTkLabel(card, text=initials, font=(FONT_FAMILY, 36, "bold"),
                             text_color="#FFFFFF", fg_color=THEME_COLORS["primary"],
                             width=avatar_size, height=avatar_size, corner_radius=avatar_size // 2).pack(pady=(25, 12))
        else:
            initials = "".join([p[0].upper() for p in student["full_name"].split() if p][:2])
            ctk.CTkLabel(card, text=initials, font=(FONT_FAMILY, 36, "bold"),
                         text_color="#FFFFFF", fg_color=THEME_COLORS["primary"],
                         width=avatar_size, height=avatar_size, corner_radius=avatar_size // 2).pack(pady=(25, 12))

        ctk.CTkLabel(card, text=student["full_name"], font=(FONT_FAMILY, 20, "bold"),
                     text_color=THEME_COLORS["text_main"]).pack()
        ctk.CTkLabel(card, text=f"MSSV: {student['student_id']}", font=(FONT_FAMILY, 13),
                     text_color=THEME_COLORS["text_muted"]).pack(pady=(2, 15))

        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(fill="x", padx=30)

        info_items = [
            ("Lớp", student["class_name"] or "Chưa phân lớp", THEME_COLORS["primary"]),
            ("Email", student["email"] or "Chưa có email", THEME_COLORS["text_main"]),
            ("Điện thoại", student["phone"] or "Chưa có SĐT", THEME_COLORS["text_main"]),
        ]
        for label, value, color in info_items:
            r = ctk.CTkFrame(info_frame, fg_color="transparent")
            r.pack(fill="x", pady=6)
            ctk.CTkLabel(r, text=f"{label}:", font=(FONT_FAMILY, 13, "bold"),
                         text_color=THEME_COLORS["text_muted"], width=100, anchor="w").pack(side="left")
            ctk.CTkLabel(r, text=str(value), font=(FONT_FAMILY, 13),
                         text_color=color, anchor="w").pack(side="left", padx=(5, 0))

        ctk.CTkButton(card, text="Đóng", width=120, height=38,
                      fg_color=THEME_COLORS["bg_dark"], text_color=THEME_COLORS["text_main"],
                      hover_color=THEME_COLORS["bg_card_hover"],
                      command=lambda: (dialog.grab_release(), dialog.destroy())).pack(pady=(20, 25))

    def handle_delete_student(self, student_id, student_name):
        confirm = messagebox.askyesno("Xac nhan xoa", f"Ban co chac chan muon xoa sinh vien:\n\nMSSV: {student_id}\nHo ten: {student_name}\n\nToan bo du lieu diem danh va trang thai hoc tap\nlien quan se bi xoa vinh vien!")
        if not confirm:
            return
        result = self.controller.handle_delete_student(student_id)
        if result["status"] == "success":
            messagebox.showinfo("Thanh cong", result["message"])
            self.load_data_from_db()
        else:
            messagebox.showerror("Loi", result["message"])

    def open_edit_student_dialog(self, student_id):
        student = self.controller.get_student_by_id(student_id)
        if not student:
            messagebox.showerror("Loi", f"Khong tim thay sinh vien co MSSV: {student_id}")
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Chinh sua: {student['full_name']}")
        dialog.geometry("500x620")
        dialog.configure(fg_color=THEME_COLORS["bg_main"])
        dialog.attributes("-topmost", True)
        dialog.grab_set()
        card = CustomCard(dialog)
        card.pack(fill="both", expand=True, padx=20, pady=20)
        ctk.CTkLabel(card, text=f"Chinh Sua Sinh Vien: {student_id}", font=(FONT_FAMILY, 20, "bold"), text_color=THEME_COLORS["text_title"]).pack(anchor="w", padx=25, pady=(20, 15))
        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=25)
        entries = {}
        fields = [("full_name", "Ho va Ten", student["full_name"]), ("class_name", "Lop", student["class_name"] or ""), ("email", "Email", student["email"]), ("phone", "So Dien Thoai", student["phone"] or "")]
        for key, label, value in fields:
            ctk.CTkLabel(form, text=label, font=(FONT_FAMILY, 12, "bold"), text_color=THEME_COLORS["text_muted"]).pack(anchor="w", pady=(8, 3))
            entry = ctk.CTkEntry(form, fg_color=THEME_COLORS["bg_input"], border_color=THEME_COLORS["border"], text_color=THEME_COLORS["text_main"], height=42, font=(FONT_FAMILY, 14))
            entry.pack(fill="x")
            if value:
                entry.insert(0, value)
            entries[key] = entry
        new_image_path = {"value": None}
        img_frame = ctk.CTkFrame(form, fg_color="transparent")
        img_frame.pack(fill="x", pady=(12, 0))
        ctk.CTkLabel(img_frame, text="Anh chan dung (tuy chon)", font=(FONT_FAMILY, 12, "bold"), text_color=THEME_COLORS["text_muted"]).pack(anchor="w", pady=(0, 3))
        lbl_img_status = ctk.CTkLabel(img_frame, text="Giu nguyen anh cu", font=(FONT_FAMILY, 12), text_color=THEME_COLORS["text_muted"])
        lbl_img_status.pack(side="left", padx=(0, 10))
        def browse_new_image():
            import os
            path = filedialog.askopenfilename(title="Chon anh moi", filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp")])
            if path:
                new_image_path["value"] = path
                lbl_img_status.configure(text=os.path.basename(path), text_color=THEME_COLORS["success_text"])
        ctk.CTkButton(img_frame, text="Doi anh", width=90, height=32, font=(FONT_FAMILY, 12), fg_color=THEME_COLORS["bg_dark"], text_color=THEME_COLORS["text_main"], hover_color=THEME_COLORS["bg_card_hover"], command=browse_new_image).pack(side="right")
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=25, pady=(15, 20))
        def submit_edit():
            result = self.controller.handle_update_student(student_id=student_id, full_name=entries["full_name"].get(), class_name=entries["class_name"].get(), email=entries["email"].get(), phone=entries["phone"].get(), new_image_path=new_image_path["value"])
            if result["status"] == "success":
                messagebox.showinfo("Thanh cong", result["message"], parent=dialog)
                dialog.grab_release()
                dialog.destroy()
                self.load_data_from_db()
            else:
                messagebox.showerror("Loi", result["message"], parent=dialog)
        ctk.CTkButton(btn_frame, text="Huy", width=100, height=42, fg_color=THEME_COLORS["bg_dark"], text_color=THEME_COLORS["text_main"], hover_color=THEME_COLORS["bg_card_hover"], command=lambda: (dialog.grab_release(), dialog.destroy())).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btn_frame, text="Luu thay doi", width=140, height=42, font=(FONT_FAMILY, 14, "bold"), fg_color=THEME_COLORS["primary"], hover_color=THEME_COLORS["primary_hover"], command=submit_edit).pack(side="right")

    def _add_session_row(self, session_id, title, date, time_range, class_name=None):
        row = ctk.CTkFrame(self.session_scroll_frame, fg_color="transparent", height=40, corner_radius=6)
        row.pack(fill="x", pady=4, padx=5)
        row.pack_propagate(False)

        if class_name and self.mode == "admin":
            row.grid_columnconfigure(0, minsize=180, weight=1)
            row.grid_columnconfigure(1, minsize=90, weight=0)
            row.grid_columnconfigure(2, minsize=90, weight=0)
            row.grid_columnconfigure(3, minsize=100, weight=0)
            widgets = [
                ctk.CTkLabel(row, text=str(title), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_main"], anchor="w"),
                ctk.CTkLabel(row, text=f"  {class_name}  ", font=(FONT_FAMILY, 11, "bold"), text_color=THEME_COLORS["primary"], fg_color=THEME_COLORS["success_bg"], corner_radius=5, anchor="w"),
                ctk.CTkLabel(row, text=str(date), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_muted"], anchor="w"),
                ctk.CTkLabel(row, text=str(time_range), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_muted"], anchor="w"),
            ]
            widgets[0].grid(row=0, column=0, sticky="ew", padx=(8, 10), pady=8)
            widgets[1].grid(row=0, column=1, sticky="w", padx=(0, 10), pady=8)
            widgets[2].grid(row=0, column=2, sticky="ew", padx=(0, 10), pady=8)
            widgets[3].grid(row=0, column=3, sticky="ew", pady=8)
        else:
            row.grid_columnconfigure(0, minsize=210, weight=1)
            row.grid_columnconfigure(1, minsize=95, weight=0)
            row.grid_columnconfigure(2, minsize=120, weight=0)
            widgets = [
                ctk.CTkLabel(row, text=str(title), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_main"], anchor="w"),
                ctk.CTkLabel(row, text=str(date), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_muted"], anchor="w"),
                ctk.CTkLabel(row, text=str(time_range), font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_muted"], anchor="w"),
            ]
            widgets[0].grid(row=0, column=0, sticky="ew", padx=(8, 10), pady=8)
            widgets[1].grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=8)
            widgets[2].grid(row=0, column=2, sticky="ew", pady=8)

        command = lambda _event: self.show_session_details(session_id, title, date)
        row.bind("<Button-1>", command)
        for widget in widgets:
            widget.bind("<Button-1>", command)

    def _add_class_card(self, class_name, student_count, class_code):
        """Thêm 1 card lớp vào panel trái (Admin mode)"""
        card = ctk.CTkFrame(self.class_scroll_frame, fg_color=THEME_COLORS["bg_card"], corner_radius=8)
        card.pack(fill="x", pady=4, padx=5)

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=12, pady=(10, 4))

        ctk.CTkLabel(top_row, text=class_name, font=(FONT_FAMILY, 14, "bold"),
                     text_color=THEME_COLORS["text_main"]).pack(side="left")

        badge = ctk.CTkLabel(top_row, text=f"  {student_count} SV  ",
                             font=(FONT_FAMILY, 12, "bold"),
                             text_color=THEME_COLORS["primary"],
                             fg_color=THEME_COLORS["success_bg"], corner_radius=6)
        badge.pack(side="right")

        ctk.CTkLabel(card, text=f"Mã lớp: {class_code}",
                     font=(FONT_FAMILY, 11), text_color=THEME_COLORS["text_muted"]).pack(anchor="w", padx=12, pady=(0, 10))

    def load_data_from_db(self):
        for widget in self.session_scroll_frame.winfo_children():
            widget.destroy()

        stats = self.controller.get_stats_data()
        self.lbl_total_sv.configure(text=stats["total"])
        self.lbl_present_sv.configure(text=stats["present"])
        self.lbl_focus_rate.configure(text=stats["rate"])
        self.lbl_ai_alerts.configure(text=stats["alerts"])

        if self.mode == "admin":
            # Đếm số lớp
            try:
                classrooms = self.db.get_all_classrooms_with_stats()
                self.lbl_total_class.configure(text=str(len(classrooms)))
            except Exception:
                classrooms = []
                self.lbl_total_class.configure(text="0")

            # Panel trái: DS lớp + số SV
            for widget in self.class_scroll_frame.winfo_children():
                widget.destroy()

            if not classrooms:
                ctk.CTkLabel(self.class_scroll_frame, text="Chưa có lớp học nào.",
                             font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_muted"]).pack(pady=20)
            else:
                for c in classrooms:
                    self._add_class_card(c["class_name"], c["student_count"], c["class_code"])
        else:
            for widget in self.sv_scroll_frame.winfo_children():
                widget.destroy()
            self._build_table_header(self.sv_scroll_frame, [("Ma SV", 90, 0), ("Ho va ten", 160, 1), ("Lop", 80, 0), ("Hanh dong", 120, 0)])
            students = self.controller.load_all_students()
            for mssv, name, class_name in students:
                self._add_student_row(mssv, name, class_name)

        # Buổi học — hiện thêm class_name cho admin
        if self.mode == "admin":
            self._build_table_header(self.session_scroll_frame, [("Bài giảng", 180, 1), ("Lớp", 90, 0), ("Ngày", 90, 0), ("Thời gian", 100, 0)])
        else:
            self._build_table_header(self.session_scroll_frame, [("Bai giang", 210, 1), ("Ngay", 95, 0), ("Thoi gian", 120, 0)])

        sessions = self.db.get_all_sessions()
        for s in sessions:
            s_id = s["session_id"]
            title = s["course_name"]
            date = s["lecture_date"]
            time_range = f"{s.get('start_time', '--:--')} - {s.get('end_time', '--:--')}"
            cn = s.get("class_name")
            self._add_session_row(s_id, title, date, time_range, class_name=cn)

    def refresh_and_load_data(self):
        self.load_data_from_db()

    def show_session_details(self, session_id, session_title, session_date):
        detail_window = ctk.CTkToplevel(self)
        detail_window.title(f"Chi tiết: {session_title}")
        detail_window.geometry("750x500")
        detail_window.configure(fg_color=THEME_COLORS["bg_main"])
        detail_window.transient(self.winfo_toplevel())
        detail_window.grab_set()
        detail_window.focus_set()
        info_frame = CustomCard(detail_window)
        info_frame.pack(fill="x", padx=20, pady=15)
        info_header = ctk.CTkFrame(info_frame, fg_color="transparent")
        info_header.pack(fill="x", padx=20, pady=(15, 5))
        ctk.CTkLabel(info_header, text=f"Bài học: {session_title}", font=(FONT_FAMILY, 16, "bold"), text_color=THEME_COLORS["text_title"]).pack(side="left")
        def export_excel():
            file_path = filedialog.asksaveasfilename(title="Lưu báo cáo điểm danh", defaultextension=".xlsx", initialfile=f"DiemDanh_{session_id}_{session_date}.xlsx", filetypes=[("Excel Files", "*.xlsx"), ("All Files", "*.*")])
            if not file_path:
                return
            try:
                export_data = self.controller.db.get_session_export_data(session_id)
                if not export_data:
                    raise ValueError("Không tìm thấy dữ liệu buổi học để xuất Excel.")
                export_session_attendance_excel(file_path, export_data)
                messagebox.showinfo("Thành công", f"Đã xuất báo cáo thành công tại:\n{file_path}", parent=detail_window)
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể xuất báo cáo:\n{e}", parent=detail_window)
        ctk.CTkButton(info_header, text="Xuất Excel", width=100, height=30, font=(FONT_FAMILY, 12, "bold"), fg_color=THEME_COLORS["primary"], hover_color=THEME_COLORS["primary_hover"], command=export_excel).pack(side="right")
        ctk.CTkLabel(info_frame, text=f"Thời gian: {session_date} | ID phiên học: {session_id}", font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_muted"]).pack(anchor="w", padx=20, pady=(0, 15))
        list_card = CustomCard(detail_window)
        list_card.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        attendance_scroll = ctk.CTkScrollableFrame(list_card, fg_color=THEME_COLORS["bg_input"], corner_radius=8)
        attendance_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self._build_table_header(attendance_scroll, [("MSSV", 95, 0), ("Họ và tên", 220, 1), ("Điểm danh", 100, 0), ("Trạng thái AI", 130, 0)])
        attendance_data = self.controller.get_session_attendance_details(session_id)
        for mssv, name, status, ai_state in attendance_data:
            status = status if status else "Vắng mặt"
            ai_state = ai_state if ai_state else "Không có dữ liệu"
            status_color = THEME_COLORS["success_text"] if status == "Có mặt" else THEME_COLORS["danger"]
            if ai_state == "Tập trung":
                ai_color = THEME_COLORS["success_text"]
            elif "ngủ" in ai_state.lower() or "gục" in ai_state.lower():
                ai_color = THEME_COLORS["danger"]
            elif "mất tập trung" in ai_state.lower():
                ai_color = THEME_COLORS["warning"]
            else:
                ai_color = THEME_COLORS["text_muted"]
            row = ctk.CTkFrame(attendance_scroll, fg_color="transparent")
            row.pack(fill="x", pady=6, padx=5)
            row.grid_columnconfigure(0, minsize=95, weight=0)
            row.grid_columnconfigure(1, minsize=220, weight=1)
            row.grid_columnconfigure(2, minsize=100, weight=0)
            row.grid_columnconfigure(3, minsize=130, weight=0)
            ctk.CTkLabel(row, text=mssv, font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_main"], anchor="w").grid(row=0, column=0, sticky="ew", padx=(0, 10))
            ctk.CTkLabel(row, text=name, font=(FONT_FAMILY, 13), text_color=THEME_COLORS["text_main"], anchor="w").grid(row=0, column=1, sticky="ew", padx=(0, 10))
            ctk.CTkLabel(row, text=status, font=(FONT_FAMILY, 13, "bold"), text_color=status_color, anchor="w").grid(row=0, column=2, sticky="ew", padx=(0, 10))
            ctk.CTkLabel(row, text=ai_state, font=(FONT_FAMILY, 13, "bold"), text_color=ai_color, anchor="w").grid(row=0, column=3, sticky="ew")
