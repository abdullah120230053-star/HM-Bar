import datetime
import qtawesome as qta
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMessageBox, QProgressBar, QPushButton,
    QVBoxLayout, QWidget,
)


class PanelMixin:
    """Expandable DynamicIsland panel builders & task/weather/basics handlers."""

    def create_weather_panel(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(25, 10, 25, 15)
        l.setSpacing(12)
        h1 = QHBoxLayout()
        self.weather_temp_label = QLabel("--°")
        self.weather_temp_label.setStyleSheet("font-size: 38px; font-weight: bold;")
        info = QVBoxLayout()
        loc_name = self.settings.get("location", "Varanasi, India")
        self.weather_city_label = QLabel(loc_name)
        self.weather_city_label.setStyleSheet("font-size: 14px; font-weight: 600;")
        self.weather_cond_label = QLabel("Loading...")
        self.weather_cond_label.setStyleSheet("font-size: 11px; color: #AAA;")
        info.addWidget(self.weather_city_label)
        info.addWidget(self.weather_cond_label)
        h1.addLayout(info)
        h1.addStretch()
        h1.addWidget(self.weather_temp_label)
        l.addLayout(h1)
        self.hourly_layout = QHBoxLayout()
        self.hourly_layout.setSpacing(5)

        self.hourly_slots = []
        for _ in range(5):
            slot_card = QFrame()
            slot_card.setStyleSheet(
                "QFrame { background: rgba(255, 255, 255, 14); "
                "border: 1px solid rgba(255, 255, 255, 18); border-radius: 10px; }"
            )
            slot = QVBoxLayout(slot_card)
            slot.setContentsMargins(4, 6, 4, 6)
            slot.setSpacing(3)
            st = QLabel("--")
            st.setStyleSheet("font-size: 9px; color: #b6c2dc; border: none; background: transparent;")
            st.setAlignment(Qt.AlignmentFlag.AlignCenter)
            si = QLabel()
            si.setStyleSheet("border: none; background: transparent;")
            si.setPixmap(qta.icon("mdi.weather-cloudy", color="white").pixmap(18, 18))
            si.setAlignment(Qt.AlignmentFlag.AlignCenter)
            stp = QLabel("--°")
            stp.setStyleSheet("font-size: 11px; font-weight: 700; border: none; background: transparent;")
            stp.setAlignment(Qt.AlignmentFlag.AlignCenter)
            slot.addWidget(st)
            slot.addWidget(si)
            slot.addWidget(stp)
            self.hourly_layout.addWidget(slot_card)
            self.hourly_slots.append((st, si, stp))
        l.addLayout(self.hourly_layout)
        return w

    def update_weather(self, data):
        self.weather_temp_label.setText(data["temp"])
        self.weather_city_label.setText(data["city"])
        self.weather_cond_label.setText(data["desc"])
        for i, slot in enumerate(data["hourly"]):
            if i < len(self.hourly_slots):
                st, si, stp = self.hourly_slots[i]
                st.setText(slot["time"])
                si.setPixmap(qta.icon(slot["icon"], color="white").pixmap(18, 18))
                stp.setText(slot["temp"])

    def create_calendar_panel(self):
        self.calendar_panel_widget = QWidget()
        self.calendar_panel_widget.setFixedSize(self.CALENDAR_W, self.CALENDAR_H)
        cal_layout = QVBoxLayout(self.calendar_panel_widget)
        cal_layout.setContentsMargins(0, 0, 0, 0)
        cal_layout.setSpacing(0)

        self.task_view_widget = QWidget()
        view_layout = QVBoxLayout(self.task_view_widget)
        view_layout.setContentsMargins(25, 12, 25, 18)
        view_layout.setSpacing(12)

        h = QHBoxLayout()
        t = QLabel("Next Up")
        t.setStyleSheet("font-weight: bold; font-size: 15px;")
        self.ev_count_label = QLabel("0 tasks")
        self.ev_count_label.setStyleSheet("color: #888; font-size: 11px;")
        eb = self.create_action_button("calendar")
        eb.setIcon(qta.icon("mdi.pencil", color="white"))
        eb.clicked.connect(self.open_task_editor)
        h.addWidget(eb)
        h.addSpacing(5)
        h.addWidget(t)
        h.addWidget(self.ev_count_label)
        h.addStretch()
        view_layout.addLayout(h)

        self.tasks_container_widget = QWidget()
        self.tasks_container_layout = QVBoxLayout(self.tasks_container_widget)
        self.tasks_container_layout.setContentsMargins(0, 0, 0, 0)
        self.tasks_container_layout.setSpacing(10)
        view_layout.addWidget(self.tasks_container_widget)
        view_layout.addStretch()

        self.task_edit_widget = QWidget()
        self.task_edit_widget.hide()
        edit_layout = QVBoxLayout(self.task_edit_widget)
        edit_layout.setContentsMargins(25, 20, 25, 20)
        edit_layout.setSpacing(15)

        self.edit_list = QListWidget()
        input_grid = QGridLayout()
        input_grid.setSpacing(10)
        self.edit_name = QLineEdit()
        self.edit_name.setPlaceholderText("Task Name")
        self.edit_time = QLineEdit()
        self.edit_time.setPlaceholderText("Time (e.g. 3:00 PM)")
        self.edit_cat = QComboBox()
        self.edit_cat.addItems(["Work", "Health", "Personal", "Study", "Other"])
        input_grid.addWidget(self.edit_name, 0, 0, 1, 2)
        input_grid.addWidget(self.edit_time, 1, 0)
        input_grid.addWidget(self.edit_cat, 1, 1)

        btn_style = (
            "QPushButton { background-color: rgba(255, 255, 255, 12); color: white; "
            "border: 1px solid rgba(255, 255, 255, 18); border-radius: 10px; padding: 10px; font-weight: 600; }"
            " QPushButton:hover { background-color: rgba(255, 255, 255, 24); }"
        )
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self.add_task_integrated)
        add_btn.setStyleSheet(btn_style)
        del_btn = QPushButton("Delete Selected")
        del_btn.clicked.connect(self.delete_task_integrated)
        del_btn.setStyleSheet(btn_style)
        self.task_save_btn = QPushButton("Save and Close")
        self.task_save_btn.clicked.connect(self.save_and_close_editor)
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(del_btn)

        edit_layout.addWidget(QLabel("Manage Tasks", styleSheet="font-weight: bold; font-size: 16px;"))
        edit_layout.addWidget(self.edit_list)
        edit_layout.addLayout(input_grid)
        edit_layout.addLayout(btn_layout)
        edit_layout.addWidget(self.task_save_btn)

        cal_layout.addWidget(self.task_view_widget)
        cal_layout.addWidget(self.task_edit_widget)

        self.refresh_calendar_panel()
        return self.calendar_panel_widget

    def add_task_integrated(self):
        name = self.edit_name.text()
        if name:
            tasks = self.settings.get("tasks", [])
            tasks.append({"name": name, "category": self.edit_cat.currentText(), "time": self.edit_time.text() or "N/A", "color": "#00A0FF"})
            self.settings["tasks"] = tasks
            self.refresh_calendar_panel()
            self.edit_name.clear()
            self.edit_time.clear()

    def delete_task_integrated(self):
        idx = self.edit_list.currentRow()
        if idx >= 0:
            tasks = self.settings.get("tasks", [])
            tasks.pop(idx)
            self.settings["tasks"] = tasks
            self.refresh_calendar_panel()

    def save_and_close_editor(self):
        self.save_settings()
        self.open_task_editor()

    def open_task_editor(self):
        self.is_editing_tasks = not self.is_editing_tasks
        self.task_view_widget.setVisible(not self.is_editing_tasks)
        self.task_edit_widget.setVisible(self.is_editing_tasks)

        if self.is_editing_tasks:
            self.calendar_panel_widget.setFixedSize(self.EDIT_W, self.EDIT_H)
            self._prev_comp = self.compatibility_mode
            self.compatibility_mode = True
        else:
            self.calendar_panel_widget.setFixedSize(self.CALENDAR_W, self.CALENDAR_H)
            self.compatibility_mode = getattr(self, "_prev_comp", self.compatibility_mode)

        self.recenter_window()
        self.execute_liquid_transition()

    def refresh_calendar_panel(self):
        for child in self.tasks_container_widget.findChildren(QWidget):
            child.hide()
            child.setParent(None)
            child.deleteLater()

        while self.tasks_container_layout.count():
            item = self.tasks_container_layout.takeAt(0)
            if item.layout():
                while item.layout().count():
                    si = item.layout().takeAt(0)
                    if si.widget():
                        si.widget().deleteLater()

        tasks = self.settings.get("tasks", self.default_tasks())
        self.ev_count_label.setText(f"{len(tasks)} tasks")

        self.edit_list.clear()
        for t in tasks:
            self.edit_list.addItem(QListWidgetItem(f"{t['name']} • {t['time']}\n{t.get('category', 'Task').upper()}"))

        shown_count = 0
        for t in tasks[:3]:
            shown_count += 1
            row = QHBoxLayout()
            bar = QFrame()
            bar.setFixedWidth(3)
            category_color = self.accent_color if self.plain_island else t.get('color', '#00A0FF')
            bar.setStyleSheet(f"background-color: {category_color}; border-radius: 1px;")
            det = QVBoxLayout()
            det.setContentsMargins(0, 0, 0, 0)
            det.setSpacing(1)
            n = QLabel(t["name"])
            n.setStyleSheet("font-size: 13px; font-weight: 600; padding: 0px;")
            c = QLabel(t.get("category", "Task"))
            c.setStyleSheet("font-size: 10px; color: #888; padding: 0px;")
            det.addWidget(n)
            det.addWidget(c)
            tm = QLabel(t.get("time", ""))
            tm.setStyleSheet("font-size: 11px; font-weight: 500;")
            row.addWidget(bar)
            row.addLayout(det)
            row.addStretch()
            row.addWidget(tm)
            self.tasks_container_layout.addLayout(row)

        self.CALENDAR_H = 80 + (shown_count * 35) if shown_count else 105
        if not self.is_editing_tasks:
            self.calendar_panel_widget.setFixedSize(self.CALENDAR_W, self.CALENDAR_H)
            if self.current_state == "Hover" and self.features[self.current_feature_index] == "calendar":
                self.execute_liquid_transition()

    def create_perf_panel(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(25, 12, 25, 18)
        l.setSpacing(12)
        header = QHBoxLayout()
        title = QLabel("System Status")
        title.setStyleSheet("font-weight: bold; font-size: 15px;")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.create_action_button("perf"))
        l.addLayout(header)

        def add_item(layout, icon, label):
            v = QVBoxLayout()
            v.setSpacing(4)
            h = QHBoxLayout()
            ico = QLabel()
            ico.setPixmap(qta.icon(icon, color="white").pixmap(14, 14))
            txt = QLabel(label)
            txt.setStyleSheet("font-size: 11px; color: #888; font-weight: 600;")
            h.addWidget(ico)
            h.addWidget(txt)
            h.addStretch()
            val = QLabel("0%")
            val.setStyleSheet("font-size: 13px; font-weight: 600;")
            bar = QProgressBar()
            bar.setFixedHeight(4)
            bar.setTextVisible(False)
            bar.setMaximum(100)
            bar.setStyleSheet(
                "QProgressBar { background-color: #222; border-radius: 2px; border: none; } "
                "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00FF80, stop:1 #80FF00); border-radius: 2px; }"
            )
            v.addLayout(h)
            v.addWidget(val)
            v.addWidget(bar)
            layout.addLayout(v)
            return bar, val

        r1 = QHBoxLayout()
        r1.setSpacing(30)
        self.cpu_bar_L = add_item(r1, "mdi.cpu-64-bit", "CPU")
        self.ram_bar_L = add_item(r1, "mdi.memory", "RAM")
        l.addLayout(r1)

        r2 = QHBoxLayout()
        r2.setSpacing(30)
        self.disk_bar_L = add_item(r2, "mdi.harddisk", "STORAGE")
        self.perf_bars = [self.cpu_bar_L[0], self.ram_bar_L[0], self.disk_bar_L[0]]

        nv = QVBoxLayout()
        nv.setSpacing(4)
        nh = QHBoxLayout()
        nico = QLabel()
        nico.setPixmap(qta.icon("mdi.web", color="white").pixmap(14, 14))
        ntxt = QLabel("NETWORK")
        ntxt.setStyleSheet("font-size: 11px; color: #888; font-weight: 600;")
        nh.addWidget(nico)
        nh.addWidget(ntxt)
        nh.addStretch()
        nv.addLayout(nh)
        self.net_down_L = QLabel("↓ 0 KB/s")
        self.net_up_L = QLabel("↑ 0 KB/s")
        for lb in (self.net_down_L, self.net_up_L):
            lb.setStyleSheet("font-size: 12px; font-weight: 600;")
        nv.addWidget(self.net_down_L)
        nv.addWidget(self.net_up_L)
        r2.addLayout(nv)
        l.addLayout(r2)
        return w

    def create_month_panel(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(25, 8, 25, 18)
        l.setSpacing(8)
        now = datetime.datetime.now()
        days = (datetime.date(now.year, now.month + 1, 1) - datetime.date(now.year, now.month, 1)).days if now.month < 12 else 31
        header = QHBoxLayout()
        title = QLabel(now.strftime("%B Progress"))
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.month_perc_label = QLabel(f"{int(now.day / days * 100)}%")
        self.month_perc_label.setStyleSheet(f"color: {self.accent_color}; font-weight: bold; font-size: 14px;")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.month_perc_label)
        header.addWidget(self.create_action_button("month"))
        l.addLayout(header)
        grid = QGridLayout()
        grid.setSpacing(8)
        grid.setContentsMargins(0, 5, 0, 0)
        self.month_days_now = now.day
        self.month_dots = []
        for i in range(days):
            dot = QFrame()
            dot.setFixedSize(12, 12)
            dot.setToolTip(f"Day {i + 1}")
            color = self.accent_color if (i + 1) <= now.day else "rgba(255, 255, 255, 34)"
            dot.setStyleSheet(f"background-color: {color}; border-radius: 6px;")
            grid.addWidget(dot, i // 10, i % 10)
            self.month_dots.append(dot)
        l.addLayout(grid)
        return w

    def create_basics_panel(self):
        w = QWidget()
        l = QHBoxLayout(w)
        l.setContentsMargins(25, 0, 25, 0)
        l.setSpacing(10)
        l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_l = QPushButton("<", objectName="NavButton")
        btn_r = QPushButton(">", objectName="NavButton")
        btn_l.clicked.connect(lambda: self.scroll_controls(-1))
        btn_r.clicked.connect(lambda: self.scroll_controls(1))
        lbl = QLabel("Basics")
        lbl.setStyleSheet("font-size: 15px; font-weight: 700; color: #BBB; letter-spacing: 1.2px;")
        self.quick_action_button = QPushButton(objectName="ActionButton")
        self.quick_action_button.setMinimumSize(126, 36)
        self.quick_action_button.clicked.connect(self.run_selected_quick_action)
        l.addWidget(btn_l)
        l.addWidget(lbl)
        l.addWidget(self.quick_action_button)
        l.addWidget(btn_r)
        self.basics_label = lbl
        self.update_quick_action()
        return w

    def update_quick_action(self):
        inside = self.island_style == "Notch Nook"
        self.quick_action_button.setVisible(inside)
        self.basics_label.setVisible(not inside)
        item = self.basic_controls_items[self.basic_controls_index]
        self.quick_action_button.setText(item["name"])
        self.quick_action_button.setIcon(qta.icon(item["icon"], color="white"))

    def run_selected_quick_action(self):
        item = self.basic_controls_items[self.basic_controls_index]
        try:
            self.launch_command(item["cmd"])
        except OSError as error:
            QMessageBox.warning(self, item["name"], str(error))
