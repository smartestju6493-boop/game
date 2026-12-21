import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from game import TamagotchiState
from ui import TamagotchiUI

def main():
    app = QApplication(sys.argv)
    
    # Initialize game state
    game_state = TamagotchiState()
    
    # Initialize user interface
    ui = TamagotchiUI(game_state)
    ui.show()

    # Tick timer (updates game stats every 5 seconds)
    tick_timer = QTimer()
    
    def on_tick():
        state_changed, evolved = game_state.tick()
        if state_changed:
            ui.refresh_stats_display()
            # If evolved, trigger a refresh on the graphics canvas
            ui.update()

    tick_timer.timeout.connect(on_tick)
    tick_timer.start(5000) # 5 seconds tick rate

    # Clean boot sync
    ui.refresh_stats_display()

    # Execute
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
