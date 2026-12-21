from PySide6.QtCore import Qt, QTimer, Signal, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel, QHBoxLayout

class TimingGameWidget(QWidget):
    # Signal emitted when game completes, args: coins_earned (int), happiness_earned (int)
    game_finished = Signal(int, int)

    def __init__(self, pet_state):
        super().__init__()
        self.pet = pet_state

        self.wiggling = False
        self.cursor_x = 10
        self.cursor_dir = 1
        self.cursor_speed = 6
        
        # Track dimensions
        self.track_width = 240
        self.track_height = 20
        self.track_x = 30
        self.track_y = 60
        
        # Success zone (middle 40 pixels)
        self.success_start = 130
        self.success_end = 170

        # Wiggle Timer (approx 60 fps)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_cursor)

        self.setup_ui()
        self.refresh_lang()

    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 10, 15, 10)
        self.layout.setSpacing(8)

        # Title
        self.title_label = QLabel()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #333;")
        self.layout.addWidget(self.title_label)

        # Desc
        self.desc_label = QLabel()
        self.desc_label.setWordWrap(True)
        self.desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.desc_label.setStyleSheet("font-size: 10px; color: #666;")
        self.layout.addWidget(self.desc_label)

        # Spacing for canvas drawing
        self.draw_area_placeholder = QWidget()
        self.draw_area_placeholder.setMinimumHeight(110)
        self.layout.addWidget(self.draw_area_placeholder)

        # Game state label (displays Hit/Miss/Rewards)
        self.result_label = QLabel("")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        self.layout.addWidget(self.result_label)

        # Buttons
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("START")
        self.start_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 6px;")
        self.start_btn.clicked.connect(self.start_game)
        button_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("STOP")
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("background-color: #f44336; color: white; font-weight: bold; padding: 6px;")
        self.stop_btn.clicked.connect(self.stop_game)
        button_layout.addWidget(self.stop_btn)

        self.layout.addLayout(button_layout)

    def refresh_lang(self):
        self.title_label.setText(self.pet.t("game_title"))
        self.desc_label.setText(self.pet.t("game_desc"))
        self.start_btn.setText(self.pet.t("play") if not self.wiggling else self.pet.t("play"))
        self.stop_btn.setText(self.pet.t("btn_stop"))
        
        # update button labels according to active language (e.g. if wiggling)
        if self.wiggling:
            self.start_btn.setText(self.pet.t("play"))
        else:
            self.start_btn.setText(self.pet.t("play"))

    def start_game(self):
        if not self.pet.is_alive():
            self.result_label.setText(self.pet.t("game_dead_err"))
            self.result_label.setStyleSheet("color: red; font-weight: bold;")
            return
            
        if self.pet.is_sleeping:
            self.result_label.setText(self.pet.t("sleeping_msg"))
            self.result_label.setStyleSheet("color: blue; font-weight: bold;")
            return

        if self.pet.energy < 15:
            self.result_label.setText(self.pet.t("game_energy_low"))
            self.result_label.setStyleSheet("color: orange; font-weight: bold;")
            return

        # Start sliding
        self.wiggling = True
        self.cursor_x = self.track_x + 10
        self.cursor_dir = 1
        
        # Set speed slightly random to add challenge
        import random
        self.cursor_speed = random.randint(5, 9)

        self.result_label.setText("")
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.timer.start(16)  # ~60 fps
        self.update()

    def stop_game(self):
        if not self.wiggling:
            return

        self.wiggling = False
        self.timer.stop()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)

        # Drain energy
        self.pet.energy = max(0.0, self.pet.energy - 15.0)

        # Check hit
        hit = self.success_start <= self.cursor_x <= self.success_end
        
        if hit:
            coins_reward = 15
            happy_reward = 20
            
            # Apply rewards
            self.pet.coins += coins_reward
            self.pet.happiness = min(100.0, self.pet.happiness + happy_reward)
            
            self.result_label.setText(self.pet.t("game_success") + "\n" + 
                                     self.pet.t("reward_msg", coins=coins_reward, happy=happy_reward))
            self.result_label.setStyleSheet("color: green; font-weight: bold;")
            
            # Emit signal for animation triggers in UI
            self.game_finished.emit(coins_reward, happy_reward)
        else:
            happy_reward = 5
            self.pet.happiness = min(100.0, self.pet.happiness + happy_reward)
            
            self.result_label.setText(self.pet.t("game_fail") + "\n" + 
                                     self.pet.t("reward_msg", coins=0, happy=happy_reward))
            self.result_label.setStyleSheet("color: red; font-weight: bold;")
            
            self.game_finished.emit(0, happy_reward)

        self.pet.save()
        self.update()

    def update_cursor(self):
        if not self.wiggling:
            return

        # Move
        self.cursor_x += self.cursor_speed * self.cursor_dir
        
        # Bounce boundaries
        max_x = self.track_x + self.track_width
        min_x = self.track_x
        
        if self.cursor_x >= max_x:
            self.cursor_x = max_x
            self.cursor_dir = -1
        elif self.cursor_x <= min_x:
            self.cursor_x = min_x
            self.cursor_dir = 1
            
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        
        # We draw directly on this widget
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw Slider Track Outline
        painter.setPen(QPen(QColor(100, 100, 100), 2))
        painter.setBrush(QBrush(QColor(240, 240, 240)))
        painter.drawRoundedRect(self.track_x, self.track_y, self.track_width, self.track_height, 4, 4)

        # Draw Target Success Zone (Green area in the middle)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(76, 175, 80, 180))) # semi-transparent green
        painter.drawRect(self.success_start, self.track_y + 1, self.success_end - self.success_start, self.track_height - 2)

        # Draw Needle/Cursor (represented as a vertical indicator line and a triangle)
        painter.setPen(QPen(QColor(244, 67, 54), 3)) # Red cursor
        painter.drawLine(int(self.cursor_x), self.track_y - 8, int(self.cursor_x), self.track_y + self.track_height + 8)

        # Draw a small indicator triangle on top
        painter.setBrush(QBrush(QColor(244, 67, 54)))
        painter.setPen(Qt.PenStyle.NoPen)
        triangle = [
            QRectF(self.cursor_x - 6, self.track_y - 12, 12, 6)
        ]
        painter.drawPolygon([
            self.mapFromGlobal(self.mapToGlobal(self.pos())) # dummy
        ])
        
        # Actually draw indicator triangle:
        from PySide6.QtGui import QPolygonF
        from PySide6.QtCore import QPointF
        poly = QPolygonF([
            QPointF(self.cursor_x, self.track_y - 2),
            QPointF(self.cursor_x - 6, self.track_y - 10),
            QPointF(self.cursor_x + 6, self.track_y - 10)
        ])
        painter.drawPolygon(poly)
        
        # Draw a visual success mark if wiggling stopped
        if not self.wiggling and self.start_btn.isEnabled():
            # Draw checkmark or X
            painter.setFont(QFont("Arial", 16, QFont.Weight.Bold))
            hit = self.success_start <= self.cursor_x <= self.success_end
            if hit:
                painter.setPen(QColor(76, 175, 80))
                painter.drawText(150, 42, "✔")
            else:
                painter.setPen(QColor(244, 67, 54))
                painter.drawText(150, 42, "✘")
