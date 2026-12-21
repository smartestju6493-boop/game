import os
import math
import random
from PySide6.QtCore import Qt, QPoint, QTimer, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF, QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QProgressBar, QStackedWidget, QToolTip, QMessageBox
)

from minigame import TimingGameWidget

class TamagotchiUI(QWidget):
    def __init__(self, pet_state):
        super().__init__()
        self.pet = pet_state

        # Window configuration
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        
        # Mobile Dimensions
        self.width_val = 360
        self.height_val = 620
        self.resize(self.width_val, self.height_val)
        
        # Draggable setup
        self.drag_pos = QPoint()

        # Animation Tickers
        self.frame = 0
        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self.on_anim_tick)
        self.animation_timer.start(100) # 10 fps

        # Action timers
        self.eating_counter = 0
        self.play_counter = 0
        self.heal_counter = 0

        self.sprite_cache = {}

        self.setup_ui()
        self.retranslate_ui()

        # Place in bottom-right area of desktop
        screen = self.screen().geometry()
        self.move(screen.width() - self.width() - 80, screen.height() - self.height() - 100)

    def get_sprite(self, route, stage_num):
        # stage_num: 2=baby, 3=teen, 4=adult, 5=elder, 6=ghost
        stages = {2: "baby", 3: "teen", 4: "adult", 5: "elder", 6: "ghost"}
        stage_name = stages.get(stage_num, "baby")
        sprite_key = f"{route}_{stage_name}"
        if sprite_key not in self.sprite_cache:
            dir_name = os.path.dirname(os.path.abspath(__file__))
            path = os.path.join(dir_name, "assets", f"{sprite_key}.png")
            if os.path.exists(path):
                self.sprite_cache[sprite_key] = QPixmap(path)
            else:
                self.sprite_cache[sprite_key] = None
        return self.sprite_cache[sprite_key]

    def on_anim_tick(self):
        self.frame = (self.frame + 1) % 40
        
        # Decrement care animations
        if self.eating_counter > 0:
            self.eating_counter -= 1
        if self.play_counter > 0:
            self.play_counter -= 1
        if self.heal_counter > 0:
            self.heal_counter -= 1
            
        self.update()

    def setup_ui(self):
        # Top-level layout (the smartphone body margin)
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(18, 25, 18, 25) # Leaves space for phone bezel

        # Container Widget for the screen
        self.screen_container = QWidget()
        self.screen_container.setStyleSheet("""
            QWidget {
                background-color: #0c0d12;
                border-radius: 20px;
            }
        """)
        self.screen_layout = QVBoxLayout(self.screen_container)
        self.screen_layout.setContentsMargins(12, 12, 12, 12)
        self.screen_layout.setSpacing(8)

        # ------------------ TOP STATUS PANEL ------------------
        self.top_panel = QWidget()
        self.top_panel.setStyleSheet("background-color: rgba(255, 255, 255, 0.95); border-radius: 10px; border: 1px solid #333;")
        top_layout = QVBoxLayout(self.top_panel)
        top_layout.setContentsMargins(8, 6, 8, 6)
        top_layout.setSpacing(4)

        # Level, Age, Coins Info Row
        info_layout = QHBoxLayout()
        self.lvl_lbl = QLabel()
        self.lvl_lbl.setStyleSheet("font-weight: bold; font-size: 10px; color: #222;")
        self.age_lbl = QLabel()
        self.age_lbl.setStyleSheet("font-weight: bold; font-size: 10px; color: #222;")
        self.coins_lbl = QLabel()
        self.coins_lbl.setStyleSheet("font-weight: bold; font-size: 10px; color: #d4af37;")
        
        # Settings Gear button
        self.btn_settings = QPushButton("⚙")
        self.btn_settings.setFixedSize(20, 20)
        self.btn_settings.setStyleSheet("""
            QPushButton {
                font-size: 13px;
                background: transparent;
                border: none;
                color: #444;
            }
            QPushButton:hover {
                color: #9c27b0;
            }
        """)
        self.btn_settings.clicked.connect(self.toggle_settings)

        info_layout.addWidget(self.lvl_lbl)
        info_layout.addWidget(self.age_lbl)
        info_layout.addStretch()
        info_layout.addWidget(self.coins_lbl)
        info_layout.addWidget(self.btn_settings)
        top_layout.addLayout(info_layout)

        # Progress Bars for stats
        self.bars = {}
        for stat in ["hunger", "happiness", "energy", "health"]:
            bar_row = QHBoxLayout()
            lbl = QLabel(stat.capitalize())
            lbl.setMinimumWidth(55)
            lbl.setStyleSheet("font-size: 9px; color: #333; font-weight: bold;")
            
            bar = QProgressBar()
            bar.setMaximum(100)
            bar.setFixedHeight(6)
            bar.setTextVisible(False)
            bar.setStyleSheet("""
                QProgressBar {
                    background-color: #d0d0d5;
                    border-radius: 3px;
                    border: none;
                }
                QProgressBar::chunk {
                    border-radius: 3px;
                }
            """)
            self.bars[stat] = (lbl, bar)
            bar_row.addWidget(lbl)
            bar_row.addWidget(bar)
            top_layout.addLayout(bar_row)

        self.screen_layout.addWidget(self.top_panel)

        # ------------------ CENTRAL CANVASES & MESSAGES ------------------
        self.pet_canvas = QWidget()
        self.pet_canvas.setMinimumHeight(240)
        self.pet_canvas.paintEvent = self.paint_pet_canvas
        self.screen_layout.addWidget(self.pet_canvas)

        # Message display
        self.msg_lbl = QLabel("")
        self.msg_lbl.setWordWrap(True)
        self.msg_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.msg_lbl.setStyleSheet("font-size: 9px; color: #ff3333; font-weight: bold; background: rgba(255, 255, 255, 0.95); border-radius: 6px; padding: 4px; border: 1px solid #ff3333;")
        self.msg_lbl.setMinimumHeight(24)
        self.screen_layout.addWidget(self.msg_lbl)

        # ------------------ HOME CARE BUTTONS (BOTTOM ACTION BAR) ------------------
        self.care_panel = QWidget()
        care_layout = QHBoxLayout(self.care_panel)
        care_layout.setContentsMargins(0, 4, 0, 4)
        care_layout.setSpacing(4)

        self.btn_feed = QPushButton()
        self.btn_feed.clicked.connect(self.open_feed_menu)
        self.btn_play = QPushButton()
        self.btn_play.clicked.connect(self.action_play)
        self.btn_clean = QPushButton()
        self.btn_clean.clicked.connect(self.action_clean)
        self.btn_sleep = QPushButton()
        self.btn_sleep.clicked.connect(self.action_sleep)
        self.btn_shop = QPushButton()
        self.btn_shop.clicked.connect(self.open_shop_menu)

        for btn, style in [
            (self.btn_feed, "#ff9800"), 
            (self.btn_play, "#00bcd4"), 
            (self.btn_clean, "#8bc34a"), 
            (self.btn_sleep, "#9c27b0"), 
            (self.btn_shop, "#e91e63")
        ]:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {style};
                    color: white;
                    font-size: 9px;
                    font-weight: bold;
                    padding: 8px 4px;
                    border-radius: 6px;
                }}
                QPushButton:hover {{
                    background-color: white;
                    color: {style};
                    border: 2px solid {style};
                }}
            """)
            care_layout.addWidget(btn)

        self.screen_layout.addWidget(self.care_panel)

        # Developer signoff at bottom
        self.dev_lbl = QLabel("Antigravity Python Prototype v1.0")
        self.dev_lbl.setStyleSheet("font-size: 8px; color: #555;")
        self.dev_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.screen_layout.addWidget(self.dev_lbl)

        self.main_layout.addWidget(self.screen_container)

        # ------------------ FLOATING OVERLAY SHEETS ------------------
        self.setup_feed_sheet()
        self.setup_shop_sheet()
        self.setup_settings_sheet()
        self.setup_game_sheet()

    def setup_feed_sheet(self):
        self.feed_sheet = QWidget(self.screen_container)
        self.feed_sheet.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.96);
                border: 2px solid #ff9800;
                border-radius: 12px;
            }
            QPushButton {
                background-color: white;
                color: #222;
                border: 1px solid #ccc;
                padding: 6px;
                font-weight: bold;
                font-size: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #ff9800;
                color: white;
            }
        """)
        self.feed_sheet.hide()
        layout = QVBoxLayout(self.feed_sheet)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        title = QLabel("먹이 선택 (Select Food)")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-weight: bold; font-size: 10px; color: #333; border: none; background: transparent;")
        layout.addWidget(title)
        
        btns = QHBoxLayout()
        self.btn_feed_sushi = QPushButton("🍣 초밥 (15C)")
        self.btn_feed_cookie = QPushButton("🍪 쿠키 (5C)")
        self.btn_feed_cancel = QPushButton("취소 (Cancel)")
        
        self.btn_feed_sushi.clicked.connect(lambda: self.feed_food("sushi"))
        self.btn_feed_cookie.clicked.connect(lambda: self.feed_food("cookie"))
        self.btn_feed_cancel.clicked.connect(self.close_all_sheets)
        
        btns.addWidget(self.btn_feed_sushi)
        btns.addWidget(self.btn_feed_cookie)
        btns.addWidget(self.btn_feed_cancel)
        layout.addLayout(btns)

    def setup_shop_sheet(self):
        self.shop_sheet = QWidget(self.screen_container)
        self.shop_sheet.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.98);
                border: 2px solid #e91e63;
                border-radius: 12px;
            }
            QLabel {
                border: none;
                background: transparent;
            }
        """)
        self.shop_sheet.hide()
        layout = QVBoxLayout(self.shop_sheet)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)
        
        header = QHBoxLayout()
        title = QLabel("상점 (Shop)")
        title.setStyleSheet("font-weight: bold; font-size: 11px; color: #222;")
        btn_close = QPushButton("✕")
        btn_close.setFixedSize(18, 18)
        btn_close.setStyleSheet("background: transparent; border: none; font-weight: bold; font-size: 12px; color: #777;")
        btn_close.clicked.connect(self.close_all_sheets)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(btn_close)
        layout.addLayout(header)

        self.shop_items = [
            ("item_sushi", "desc_sushi", 15, "sushi"),
            ("item_cookie", "desc_cookie", 5, "cookie"),
            ("item_ball", "desc_ball", 10, "ball"),
            ("item_pill", "desc_pill", 20, "pill"),
            ("item_revive", "desc_revive", 40, "revive")
        ]

        self.shop_row_widgets = []
        for name_key, desc_key, cost, item_id in self.shop_items:
            row = QWidget()
            row.setStyleSheet("background-color: #fafafa; border-radius: 6px; border: 1px solid #e0e0e0;")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(5, 5, 5, 5)
            
            text_layout = QVBoxLayout()
            text_layout.setSpacing(1)
            name_lbl = QLabel(name_key)
            name_lbl.setStyleSheet("font-weight: bold; font-size: 9px; color: #333;")
            desc_lbl = QLabel(desc_key)
            desc_lbl.setStyleSheet("font-size: 7px; color: #666;")
            text_layout.addWidget(name_lbl)
            text_layout.addWidget(desc_lbl)
            
            buy_btn = QPushButton()
            buy_btn.setStyleSheet("""
                QPushButton {
                    background-color: #e91e63;
                    color: white;
                    font-weight: bold;
                    font-size: 8px;
                    padding: 4px 6px;
                    border-radius: 4px;
                    border: none;
                }
                QPushButton:hover {
                    background-color: #c2185b;
                }
            """)
            buy_btn.clicked.connect(lambda checked=False, i=item_id, c=cost: self.buy_shop_item(i, c))
            
            row_layout.addLayout(text_layout)
            row_layout.addStretch()
            row_layout.addWidget(buy_btn)
            
            layout.addWidget(row)
            self.shop_row_widgets.append((name_lbl, desc_lbl, buy_btn, name_key, desc_key, cost))

    def setup_settings_sheet(self):
        self.settings_sheet = QWidget(self.screen_container)
        self.settings_sheet.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.98);
                border: 2px solid #9c27b0;
                border-radius: 12px;
            }
            QLabel {
                border: none;
                background: transparent;
            }
            QPushButton {
                background-color: white;
                color: #333;
                border: 1px solid #ccc;
                padding: 6px;
                font-size: 9px;
                border-radius: 4px;
            }
        """)
        self.settings_sheet.hide()
        layout = QVBoxLayout(self.settings_sheet)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)
        
        header = QHBoxLayout()
        self.set_title = QLabel()
        self.set_title.setStyleSheet("font-weight: bold; font-size: 11px; color: #222;")
        btn_close = QPushButton("✕")
        btn_close.setFixedSize(18, 18)
        btn_close.setStyleSheet("background: transparent; border: none; font-weight: bold; font-size: 12px; color: #777;")
        btn_close.clicked.connect(self.close_all_sheets)
        header.addWidget(self.set_title)
        header.addStretch()
        header.addWidget(btn_close)
        layout.addLayout(header)

        # Route Selector
        self.route_title = QLabel()
        self.route_title.setStyleSheet("font-weight: bold; font-size: 9px; color: #555;")
        layout.addWidget(self.route_title)

        route_layout = QHBoxLayout()
        self.btn_route_flame = QPushButton()
        self.btn_route_beast = QPushButton()
        self.btn_route_bloom = QPushButton()
        for btn, r_name in [(self.btn_route_flame, "flame"), (self.btn_route_beast, "beast"), (self.btn_route_bloom, "bloom")]:
            btn.clicked.connect(lambda checked=False, r=r_name: self.change_route(r))
            route_layout.addWidget(btn)
        layout.addLayout(route_layout)

        # Language Selector
        self.lang_title = QLabel()
        self.lang_title.setStyleSheet("font-weight: bold; font-size: 9px; color: #555;")
        layout.addWidget(self.lang_title)

        lang_layout = QHBoxLayout()
        self.btn_ko = QPushButton("한국어")
        self.btn_en = QPushButton("English")
        self.btn_ja = QPushButton("日本語")
        for btn, code in [(self.btn_ko, "ko"), (self.btn_en, "en"), (self.btn_ja, "ja")]:
            btn.clicked.connect(lambda checked=False, c=code: self.change_language(c))
            lang_layout.addWidget(btn)
        layout.addLayout(lang_layout)

        # Evolution Info Guide
        self.info_title = QLabel("진화 정보 (Evolution Info)")
        self.info_title.setStyleSheet("font-weight: bold; font-size: 9px; color: #555; margin-top: 4px;")
        self.info_content = QLabel()
        self.info_content.setWordWrap(True)
        self.info_content.setStyleSheet("background-color: #fafafa; border: 1px solid #e0e0e0; border-radius: 6px; padding: 6px; font-size: 8px; color: #444;")
        layout.addWidget(self.info_title)
        layout.addWidget(self.info_content)

        # Reset button
        self.btn_reset = QPushButton()
        self.btn_reset.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-weight: bold;
                padding: 8px;
                font-size: 10px;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        self.btn_reset.clicked.connect(self.reset_game)
        layout.addWidget(self.btn_reset)

    def setup_game_sheet(self):
        self.game_sheet = QWidget(self.screen_container)
        self.game_sheet.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.98);
                border: 2px solid #00bcd4;
                border-radius: 12px;
            }
        """)
        self.game_sheet.hide()
        layout = QVBoxLayout(self.game_sheet)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)
        
        header = QHBoxLayout()
        title = QLabel("미니게임 (Mini-game)")
        title.setStyleSheet("font-weight: bold; font-size: 11px; color: #222; border: none; background: transparent;")
        btn_close = QPushButton("✕")
        btn_close.setFixedSize(18, 18)
        btn_close.setStyleSheet("background: transparent; border: none; font-weight: bold; font-size: 12px; color: #777;")
        btn_close.clicked.connect(self.close_all_sheets)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(btn_close)
        layout.addLayout(header)
        
        self.minigame_widget = TimingGameWidget(self.pet)
        self.minigame_widget.game_finished.connect(self.on_minigame_complete)
        layout.addWidget(self.minigame_widget)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Position overlay sheets inside screen container
        w = self.screen_container.width()
        h = self.screen_container.height()
        
        self.settings_sheet.setGeometry(10, 85, w - 20, h - 95)
        self.shop_sheet.setGeometry(10, 85, w - 20, h - 95)
        self.game_sheet.setGeometry(10, 85, w - 20, h - 95)
        self.feed_sheet.setGeometry(10, h - 145, w - 20, 85)

    def close_all_sheets(self):
        self.feed_sheet.hide()
        self.shop_sheet.hide()
        self.settings_sheet.hide()
        self.game_sheet.hide()

    def toggle_settings(self):
        visible = self.settings_sheet.isVisible()
        self.close_all_sheets()
        if not visible:
            self.settings_sheet.show()
            self.settings_sheet.raise_()

    def open_feed_menu(self):
        visible = self.feed_sheet.isVisible()
        self.close_all_sheets()
        if not visible:
            self.feed_sheet.show()
            self.feed_sheet.raise_()

    def open_shop_menu(self):
        visible = self.shop_sheet.isVisible()
        self.close_all_sheets()
        if not visible:
            self.shop_sheet.show()
            self.shop_sheet.raise_()

    def feed_food(self, food_type):
        self.close_all_sheets()
        if food_type == "sushi":
            self.buy_shop_item("sushi", 15)
        elif food_type == "cookie":
            self.buy_shop_item("cookie", 5)



    def change_language(self, code):
        self.pet.lang = code
        self.pet.save()
        self.retranslate_ui()
        self.minigame_widget.refresh_lang()
        self.update()

    def change_route(self, route):
        # 설정에서 루트 버튼을 누르면 진화 루트를 바꾼다 (단계와 나이는 그대로)
        self.pet.route = route
        self.pet.save()
        self.retranslate_ui()
        self.update()

    def retranslate_ui(self):
        # App title (tooltip or window title)
        self.setWindowTitle(self.pet.t("app_title"))
        
        # Care Actions
        self.btn_feed.setText(self.pet.t("feed"))
        self.btn_play.setText(self.pet.t("play"))
        self.btn_clean.setText(self.pet.t("clean"))
        self.btn_sleep.setText(self.pet.t("sleep") if not self.pet.is_sleeping else self.pet.t("wake"))
        self.btn_shop.setText(self.pet.t("shop"))

        # Stats bar labels
        self.bars["hunger"][0].setText(self.pet.t("hunger"))
        self.bars["happiness"][0].setText(self.pet.t("happiness"))
        self.bars["energy"][0].setText(self.pet.t("energy"))
        self.bars["health"][0].setText(self.pet.t("health"))

        # Shop Items
        for name_lbl, desc_lbl, buy_btn, name_key, desc_key, cost in self.shop_row_widgets:
            name_lbl.setText(self.pet.t(name_key))
            desc_lbl.setText(self.pet.t(desc_key))
            buy_btn.setText(f"{self.pet.t('buy')} ({cost}C)")

        # Settings
        self.set_title.setText(self.pet.t("settings"))
        self.lang_title.setText(self.pet.t("lang_select"))
        self.route_title.setText(self.pet.t("route_select"))
        self.btn_route_flame.setText(self.pet.t("flame_route"))
        self.btn_route_beast.setText(self.pet.t("beast_route"))
        self.btn_route_bloom.setText(self.pet.t("bloom_route"))
        self.btn_reset.setText(self.pet.t("reset_btn"))

        # Update Evolution Info Guide Content dynamically
        r = self.pet.route
        chain = " ➔ ".join([self.pet.t("egg")] + [self.pet.t(f"{r}_{n}") for n in range(2, 6)])
        info_text = (
            f"{self.pet.t(r + '_route')}:\n"
            f"{chain}\n"
            f"{self.pet.t('evo_current')}: {self.pet.get_stage_name()}\n"
            f"{self.pet.t('evo_ghost')}: {self.pet.t(r + '_6')}"
        )
        self.info_content.setText(info_text)

        # Style updates for active language button
        for btn, code in [(self.btn_ko, "ko"), (self.btn_en, "en"), (self.btn_ja, "ja")]:
            if self.pet.lang == code:
                btn.setStyleSheet("background-color: #2196f3; color: white; padding: 6px; font-size: 10px; border-radius: 4px; border: 1px solid #2196f3; font-weight: bold;")
            else:
                btn.setStyleSheet("background-color: white; color: #333; padding: 6px; font-size: 10px; border-radius: 4px; border: 1px solid #ccc;")

        # Style updates for active route button
        for btn, route in [(self.btn_route_flame, "flame"), (self.btn_route_beast, "beast"), (self.btn_route_bloom, "bloom")]:
            if self.pet.route == route:
                btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 6px; font-size: 10px; border-radius: 4px; border: 1px solid #4CAF50; font-weight: bold;")
            else:
                btn.setStyleSheet("background-color: white; color: #333; padding: 6px; font-size: 10px; border-radius: 4px; border: 1px solid #ccc;")

        # Redraw
        self.refresh_stats_display()

    def refresh_stats_display(self):
        # Stats progress bars
        self.lvl_lbl.setText(f"{self.pet.t('level')}. {self.pet.level}")
        self.age_lbl.setText(f"{self.pet.t('age')}: {self.pet.get_age_display()}{self.pet.t('days')}")
        self.coins_lbl.setText(f"🪙 {self.pet.coins} C")
        
        # Bar colors & values
        for stat, val in [("hunger", self.pet.hunger), ("happiness", self.pet.happiness), 
                          ("energy", self.pet.energy), ("health", self.pet.health)]:
            _, bar = self.bars[stat]
            bar.setValue(int(val))
            # Dynamic colors based on values
            if val < 20:
                bar.setStyleSheet("QProgressBar::chunk { background-color: #f44336; }") # red
            elif val < 55:
                bar.setStyleSheet("QProgressBar::chunk { background-color: #ff9800; }") # orange
            else:
                bar.setStyleSheet("QProgressBar::chunk { background-color: #4CAF50; }") # green

        # Update sleep button label
        self.btn_sleep.setText(self.pet.t("sleep") if not self.pet.is_sleeping else self.pet.t("wake"))

        # Message
        if self.pet.message:
            self.msg_lbl.setText(self.pet.message)
            self.msg_lbl.show()
        else:
            self.msg_lbl.hide()

    def buy_shop_item(self, item_id, cost):
        success, msg = False, ""
        if item_id == "sushi" or item_id == "cookie":
            success, msg = self.pet.feed(item_id)
            if success:
                self.eating_counter = 18 # Eating animation trigger
        elif item_id == "ball":
            success, msg = self.pet.play_toy()
            if success:
                self.play_counter = 18 # Play animation trigger
        elif item_id == "pill":
            success, msg = self.pet.heal()
            if success:
                self.heal_counter = 18 # Heal animation trigger
        elif item_id == "revive":
            success, msg = self.pet.buy_revive()
            if success:
                self.heal_counter = 20

        self.show_toast(msg)
        self.refresh_stats_display()
        self.update()

    def action_play(self):
        # Open the mini-game overlay sheet
        visible = self.game_sheet.isVisible()
        self.close_all_sheets()
        if not visible:
            self.game_sheet.show()
            self.game_sheet.raise_()

    def action_clean(self):
        success, msg = self.pet.clean()
        if success:
            self.play_counter = 10
        self.show_toast(msg)
        self.refresh_stats_display()

    def action_sleep(self):
        success, msg = self.pet.toggle_sleep()
        self.show_toast(msg)
        self.refresh_stats_display()

    def on_minigame_complete(self, coins, happy):
        self.close_all_sheets()
        self.play_counter = 20
        self.refresh_stats_display()
        self.update()

    def reset_game(self):
        # Show prompt in active language
        reply = QMessageBox.question(
            self, 
            self.pet.t("reset_btn"), 
            self.pet.t("reset_warn"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.pet.reset_to_default()
            self.pet.save()
            self.retranslate_ui()
            self.close_all_sheets()

    def show_toast(self, message):
        if message:
            QToolTip.showText(self.mapToGlobal(QPoint(self.width()/2, self.height()/2 - 50)), message, self, QRectF(), 3000)

    # Window dragging logic
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()

    def paintEvent(self, event):
        """Paints a beautiful smartphone frame around the app container."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw Smartphone Bezel (rounded rect)
        bezel_color = QColor(40, 40, 45) # Dark matte grey
        painter.setBrush(QBrush(bezel_color))
        painter.setPen(QPen(QColor(60, 60, 65), 2))
        painter.drawRoundedRect(5, 5, self.width_val - 10, self.height_val - 10, 30, 30)

        # Draw Camera Notch at the top
        painter.setBrush(QBrush(QColor(15, 15, 15)))
        painter.setPen(Qt.PenStyle.NoPen)
        notch_w, notch_h = 70, 16
        painter.drawRoundedRect(self.width_val/2 - notch_w/2, 10, notch_w, notch_h, 8, 8)
        # Small lens circle
        painter.setBrush(QBrush(QColor(30, 30, 80)))
        painter.drawEllipse(self.width_val/2 - notch_w/2 + 10, 15, 6, 6)

        # Draw Home drag bar at the bottom
        painter.setBrush(QBrush(QColor(200, 200, 200, 180)))
        bar_w, bar_h = 90, 4
        painter.drawRoundedRect(self.width_val/2 - bar_w/2, self.height_val - 16, bar_w, bar_h, 2, 2)

    def paint_pet_canvas(self, event):
        """Renders the pet and active events on the home view screen."""
        painter = QPainter(self.pet_canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        canvas_w = self.pet_canvas.width()
        canvas_h = self.pet_canvas.height()
        cx = canvas_w / 2
        cy = canvas_h / 2 + 10

        # Draw dynamic digital background matching the route's sprite background
        if self.pet.is_sleeping:
            bg_color = QColor(18, 18, 36) # dark night
        elif not self.pet.is_alive():
            bg_color = QColor(43, 43, 43) # dark grey
        else:
            bg_color = {
                "flame": QColor(27, 139, 177),
                "beast": QColor(175, 95, 10),
                "bloom": QColor(51, 82, 102),
            }.get(self.pet.route, QColor(51, 82, 102))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(0, 0, canvas_w, canvas_h, 12, 12)

        # Bouncing breathe offset
        bounce = math.sin(self.frame * 2 * math.pi / 20) * 3
        
        # Care animations overrides wiggling
        is_acting = False
        act_y = 0
        if self.eating_counter > 0:
            is_acting = True
            bounce = -abs(math.sin(self.frame * 0.8) * 8) # fast happy jumps
        elif self.play_counter > 0:
            is_acting = True
            bounce = math.sin(self.frame * 0.5) * 5
            # rotation/shear can be added
        elif self.heal_counter > 0:
            is_acting = True
            bounce = 0

        # Draw Pet based on growth stage
        stage = self.pet.stage
        
        # Sleeping screen overlay
        if self.pet.is_sleeping:
            # Draw dark night background on canvas
            painter.setBrush(QBrush(QColor(40, 45, 80)))
            painter.drawRoundedRect(0, 0, canvas_w, canvas_h, 12, 12)
            
            # Draw moon
            painter.setBrush(QBrush(QColor(255, 235, 120)))
            painter.drawEllipse(canvas_w - 45, 20, 25, 25)
            # moon shade
            painter.setBrush(QBrush(QColor(40, 45, 80)))
            painter.drawEllipse(canvas_w - 53, 20, 25, 25)

        # Determine pet color
        if stage == 6: # Ghost/Dead
            body_color = QColor(220, 220, 230, 180) # transparent grey
        elif self.pet.is_sick:
            body_color = QColor(150, 220, 150) # sick green
        else:
            # Stage specific colors
            stage_colors = {
                1: QColor(255, 218, 185), # Egg - Peach
                2: QColor(255, 182, 193), # Baby - pink
                3: QColor(255, 160, 122), # Teen - light salmon
                4: QColor(255, 127, 80),  # Adult - coral
                5: QColor(176, 224, 230)  # Elder - powder blue
            }
            body_color = stage_colors.get(stage, QColor(255, 200, 100))

        # DRAW EGG
        if stage == 1:
            w, h = 60, 80
            egg_y = cy - h/2 + bounce
            painter.setPen(QPen(QColor(50, 50, 50), 2))
            painter.setBrush(QBrush(body_color))
            painter.drawEllipse(QRectF(cx - w/2, egg_y, w, h))
            
            # Draw decorative ribbon/pattern on egg
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(255, 100, 100)))
            # zig zag pattern
            pattern = QPolygonF([
                QPoint(cx - w/2 + 3, egg_y + h/2),
                QPoint(cx - w/4, egg_y + h/2 - 8),
                QPoint(cx, egg_y + h/2 + 4),
                QPoint(cx + w/4, egg_y + h/2 - 8),
                QPoint(cx + w/2 - 3, egg_y + h/2),
                QPoint(cx + w/2 - 6, egg_y + h/2 + 8),
                QPoint(cx + w/4, egg_y + h/2 + 2),
                QPoint(cx, egg_y + h/2 + 12),
                QPoint(cx - w/4, egg_y + h/2 + 2),
                QPoint(cx - w/2 + 6, egg_y + h/2 + 8)
            ])
            painter.drawPolygon(pattern)

        # DRAW MONSTER SPRITES
        else:
            sprite = self.get_sprite(self.pet.route, stage)
            if sprite:
                aspect_ratio = sprite.width() / sprite.height()
                target_h = 100
                target_w = int(target_h * aspect_ratio)
                
                # Cap dimensions
                if target_w > 130:
                    target_w = 130
                    target_h = int(target_w / aspect_ratio)
                
                rect = QRectF(cx - target_w/2, cy - target_h/2 + bounce, target_w, target_h)
                
                # Draw translucent if ghost (Stage 6)
                if stage == 6:
                    painter.setOpacity(0.75)
                
                painter.drawPixmap(rect.toRect(), sprite)
                painter.setOpacity(1.0) # restore opacity

        # ------------------ EVENT GRAPHICS OVERLAYS ------------------
        # Eating Action
        if self.eating_counter > 0 and stage > 1:
            # Draw food item approaching mouth
            food_x = cx - 35 + (18 - self.eating_counter) * 1.5
            painter.setBrush(QBrush(QColor(230, 80, 80) if self.frame % 2 == 0 else QColor(240, 180, 80)))
            painter.drawEllipse(QRectF(food_x, cy + 5, 8, 8))
            
            # Draw chew sparkles
            painter.setPen(QPen(QColor(255, 200, 50), 2))
            painter.drawLine(cx + 15, cy - 10, cx + 22, cy - 18)
            painter.drawLine(cx + 18, cy + 10, cx + 25, cy + 15)

        # Healing Action
        if self.heal_counter > 0:
            # Draw a big green cross
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(76, 175, 80, 200)))
            painter.drawRect(QRectF(cx - 6, cy - 25, 12, 50))
            painter.drawRect(QRectF(cx - 25, cy - 6, 50, 12))

        # Sleeping Bubble (Zzz)
        if self.pet.is_sleeping and stage < 6:
            # draw closed eyes
            painter.setPen(QPen(QColor(50, 50, 50), 2.5))
            painter.drawLine(cx - 15, cy - 2, cx - 7, cy - 4)
            painter.drawLine(cx + 7, cy - 4, cx + 15, cy - 2)

            # draw Zzz
            z_offset = (self.frame % 15) * 2.5
            z_scale = 6 + (self.frame % 15) * 0.5
            painter.setPen(QPen(QColor(240, 240, 255), 1.5))
            painter.setFont(QFont("Consolas", int(z_scale), QFont.Weight.Bold))
            painter.drawText(cx + 25 + z_offset/2, cy - 20 - z_offset, "Z")
            painter.drawText(cx + 35 + z_offset/2, cy - 10 - z_offset * 0.8, "z")

        # Sick Overlay
        if self.pet.is_sick and stage < 6:
            # small skull icon wiggling on top
            skull_y = cy - 48 + math.sin(self.frame * 0.8) * 3
            painter.setPen(QPen(QColor(80, 80, 80), 1.5))
            painter.setBrush(QBrush(QColor(230, 230, 230)))
            painter.drawRoundedRect(QRectF(cx - 8, skull_y, 16, 12), 4, 4)
            painter.drawRect(QRectF(cx - 5, skull_y + 11, 10, 4))
            
            # skull eyes
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(40, 40, 40)))
            painter.drawEllipse(cx - 4, skull_y + 3, 3, 3)
            painter.drawEllipse(cx + 1, skull_y + 3, 3, 3)

        # Poop (Dirty) Overlay
        if self.pet.is_dirty and stage < 6:
            # small brown coil of poop at the bottom right corner
            poop_x, poop_y = cx + 45, cy + 30
            painter.setPen(QPen(QColor(100, 60, 20), 1.5))
            painter.setBrush(QBrush(QColor(140, 90, 50))) # brown
            
            # draw stacked shapes
            painter.drawEllipse(QRectF(poop_x - 12, poop_y + 6, 24, 10))
            painter.drawEllipse(QRectF(poop_x - 8, poop_y, 16, 8))
            painter.drawEllipse(QRectF(poop_x - 4, poop_y - 4, 8, 6))

    def draw_eyes(self, painter, cx, cy, eye_w, eye_h):
        # Blink every 6 seconds
        is_blinking = (self.frame % 60) > 56
        
        # Don't blink if sleeping
        if self.pet.is_sleeping:
            return
            
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(50, 50, 50)))

        if is_blinking:
            painter.setPen(QPen(QColor(50, 50, 50), 2))
            painter.drawLine(cx - 12, cy, cx - 6, cy)
            painter.drawLine(cx + 6, cy, cx + 12, cy)
        else:
            painter.drawEllipse(QRectF(cx - 11 - eye_w/2, cy - eye_h/2, eye_w, eye_h))
            painter.drawEllipse(QRectF(cx + 11 - eye_w/2, cy - eye_h/2, eye_w, eye_h))
            # glint
            painter.setBrush(QBrush(QColor(255, 255, 255)))
            painter.drawEllipse(QRectF(cx - 11 - eye_w/2 + 1, cy - eye_h/2 + 1, 2, 2))
            painter.drawEllipse(QRectF(cx + 11 - eye_w/2 + 1, cy - eye_h/2 + 1, 2, 2))
