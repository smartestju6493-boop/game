import os
import json
import random
import time
from localization import LOCALIZATION

class TamagotchiState:
    def __init__(self, save_path="tamagotchi_state.json"):
        dir_name = os.path.dirname(os.path.abspath(__file__))
        self.save_path = os.path.join(dir_name, save_path)
        
        self.reset_to_default()
        self.load()

    def reset_to_default(self):
        # Current active language
        self.lang = "ko"
        
        # Profile
        self.route = "flame"  # "flame", "beast", or "bloom"
        self.name = "Taromon"
        self.stage = 1  # 1: Egg, 2: Baby, 3: Teen, 4: Adult, 5: Elder, 6: Ghost (Dead)
        self.level = 1
        self.age_seconds = 0
        self.coins = 50
        
        # Stats (0 to 100)
        self.hunger = 50.0  # 100 is full, 0 is starving
        self.happiness = 50.0 # 100 is extremely happy
        self.energy = 80.0    # 100 is full energy
        self.health = 100.0   # 0 is dead
        
        # Status Flags
        self.is_sleeping = False
        self.is_dirty = False
        self.is_sick = False
        
        # Log/Messages
        self.message = ""

    def to_dict(self):
        return {
            "lang": self.lang,
            "route": self.route,
            "name": self.name,
            "stage": self.stage,
            "level": self.level,
            "age_seconds": self.age_seconds,
            "coins": self.coins,
            "hunger": self.hunger,
            "happiness": self.happiness,
            "energy": self.energy,
            "health": self.health,
            "is_sleeping": self.is_sleeping,
            "is_dirty": self.is_dirty,
            "is_sick": self.is_sick
        }

    def from_dict(self, data):
        self.lang = data.get("lang", self.lang)
        self.route = data.get("route", self.route)
        self.route = {"agumon": "flame", "gabumon": "beast", "guilmon": "bloom"}.get(self.route, self.route)
        self.name = data.get("name", self.name)
        self.stage = data.get("stage", self.stage)
        self.level = data.get("level", self.level)
        self.age_seconds = data.get("age_seconds", self.age_seconds)
        self.coins = data.get("coins", self.coins)
        self.hunger = data.get("hunger", self.hunger)
        self.happiness = data.get("happiness", self.happiness)
        self.energy = data.get("energy", self.energy)
        self.health = data.get("health", self.health)
        self.is_sleeping = data.get("is_sleeping", self.is_sleeping)
        self.is_dirty = data.get("is_dirty", self.is_dirty)
        self.is_sick = data.get("is_sick", self.is_sick)

    def save(self):
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving Tamagotchi state: {e}")

    def load(self):
        if os.path.exists(self.save_path):
            try:
                with open(self.save_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.from_dict(data)
            except Exception as e:
                print(f"Error loading Tamagotchi state, resetting: {e}")
                self.reset_to_default()

    def t(self, key, **kwargs):
        """Translates a key based on the current language."""
        lang_dict = LOCALIZATION.get(self.lang, LOCALIZATION["ko"])
        text = lang_dict.get(key, key)
        if kwargs:
            try:
                text = text.format(**kwargs)
            except Exception:
                pass
        return text

    def get_stage_name(self):
        if self.stage == 1:
            return self.t("egg")
        # Returns e.g. self.t("flame_2") for the Flame route Baby stage
        return self.t(f"{self.route}_{self.stage}")

    def is_alive(self):
        return self.stage < 6

    def tick(self):
        """Ticks the game state, normally called every 5 seconds."""
        if not self.is_alive():
            self.message = self.t("dead_msg")
            return False, False # (state_changed, evolved)

        self.age_seconds += 5
        evolved = self.check_evolution()

        # Update stats based on sleep state
        if self.is_sleeping:
            self.energy = min(100.0, self.energy + 8.0)
            self.hunger = max(0.0, self.hunger - 1.0)
            if self.energy >= 100.0:
                self.is_sleeping = False
                self.message = self.t("awake_msg")
        else:
            # Stats decay
            self.hunger = max(0.0, self.hunger - 2.0)
            self.happiness = max(0.0, self.happiness - 1.5)
            self.energy = max(0.0, self.energy - 1.0)

            # Poop (dirty) check: 8% chance if alive, not sleeping, and not already dirty
            if not self.is_dirty and self.stage > 1 and random.random() < 0.08:
                self.is_dirty = True
                self.message = self.t("dirty_msg")

            # Sick check: 10% chance if dirty, 5% if starving
            if not self.is_sick and self.stage > 1:
                sick_chance = 0.0
                if self.is_dirty:
                    sick_chance += 0.10
                if self.hunger <= 10.0:
                    sick_chance += 0.08
                if random.random() < sick_chance:
                    self.is_sick = True
                    self.message = self.t("sick_msg")

        # Health impacts
        if self.hunger <= 0.0:
            self.health = max(0.0, self.health - 6.0)
        if self.is_dirty:
            self.health = max(0.0, self.health - 3.0)
        if self.is_sick:
            self.health = max(0.0, self.health - 4.0)
            self.happiness = max(0.0, self.happiness - 2.0)

        # Check death
        if self.health <= 0.0:
            self.stage = 6  # Dead / Ghost
            self.is_sleeping = False
            self.is_dirty = False
            self.is_sick = False
            self.message = self.t("dead_msg")
            self.save()
            return True, False

        self.save()
        return True, evolved

    def check_evolution(self):
        """Evolves the pet based on age (scaled down for playable demo)."""
        old_stage = self.stage
        
        # Scaled thresholds:
        # Egg -> Baby: 30 seconds (Age 0 -> 1)
        # Baby -> Teen: 90 seconds (Age 1 -> 3)
        # Teen -> Adult: 210 seconds (Age 3 -> 7)
        # Adult -> Elder: 450 seconds (Age 7 -> 15)
        # Elder -> Death by old age: 800 seconds (Age 15 -> 26)
        
        if self.stage == 1 and self.age_seconds >= 30:
            self.stage = 2
        elif self.stage == 2 and self.age_seconds >= 90:
            self.stage = 3
        elif self.stage == 3 and self.age_seconds >= 210:
            self.stage = 4
        elif self.stage == 4 and self.age_seconds >= 450:
            self.stage = 5
        elif self.stage == 5 and self.age_seconds >= 800:
            self.stage = 6 # Dies of old age
            self.health = 0.0
            self.is_sleeping = False
            self.is_dirty = False
            self.is_sick = False

        if self.stage != old_stage:
            if self.stage == 6:
                self.message = self.t("dead_msg")
            else:
                self.level = self.stage
                self.message = self.t("evolve_msg", stage=self.get_stage_name())
            return True
        return False

    def get_age_display(self):
        # 1 "day" of age = 30 seconds
        return int(self.age_seconds / 30)

    # Actions
    def feed(self, food_type):
        if not self.is_alive():
            return False, self.t("dead_msg")
        if self.is_sleeping:
            return False, self.t("sleeping_msg")

        if food_type == "sushi":
            if self.coins < 15:
                return False, self.t("not_enough_coins")
            self.coins -= 15
            self.hunger = min(100.0, self.hunger + 40.0)
            self.happiness = min(100.0, self.happiness + 5.0)
            self.save()
            return True, self.t("bought_msg", item=self.t("item_sushi"))
            
        elif food_type == "cookie":
            if self.coins < 5:
                return False, self.t("not_enough_coins")
            self.coins -= 5
            self.hunger = min(100.0, self.hunger + 10.0)
            self.happiness = min(100.0, self.happiness + 25.0)
            self.save()
            return True, self.t("bought_msg", item=self.t("item_cookie"))
        
        return False, ""

    def play_toy(self):
        if not self.is_alive():
            return False, self.t("dead_msg")
        if self.is_sleeping:
            return False, self.t("sleeping_msg")
        if self.coins < 10:
            return False, self.t("not_enough_coins")
        if self.energy < 10:
            return False, self.t("game_energy_low")

        self.coins -= 10
        self.happiness = min(100.0, self.happiness + 30.0)
        self.energy = max(0.0, self.energy - 10.0)
        self.save()
        return True, self.t("bought_msg", item=self.t("item_ball"))

    def heal(self):
        if not self.is_alive():
            return False, self.t("dead_msg")
        if self.is_sleeping:
            return False, self.t("sleeping_msg")
        if self.coins < 20:
            return False, self.t("not_enough_coins")

        self.coins -= 20
        self.health = min(100.0, self.health + 50.0)
        self.is_sick = False
        self.save()
        return True, self.t("bought_msg", item=self.t("item_pill"))

    def clean(self):
        if not self.is_alive():
            return False, self.t("dead_msg")
        if self.is_sleeping:
            return False, self.t("sleeping_msg")
        if not self.is_dirty:
            return False, "Already clean!"

        self.is_dirty = False
        self.happiness = min(100.0, self.happiness + 10.0)
        self.save()
        return True, "Cleaned!"

    def toggle_sleep(self):
        if not self.is_alive():
            return False, self.t("dead_msg")
        
        self.is_sleeping = not self.is_sleeping
        if self.is_sleeping:
            self.message = self.t("sleeping_msg")
        else:
            self.message = self.t("awake_msg")
        self.save()
        return True, self.message

    def buy_revive(self):
        if self.is_alive():
            return False, self.t("already_alive")
        if self.coins < 40:
            return False, self.t("not_enough_coins")

        self.coins -= 40
        self.stage = 2 # Revive back to Baby stage
        self.level = 2
        self.age_seconds = 30 # Set age to 1 day
        self.hunger = 50.0
        self.happiness = 50.0
        self.energy = 50.0
        self.health = 80.0
        self.is_sleeping = False
        self.is_dirty = False
        self.is_sick = False
        self.message = self.t("revived_msg")
        self.save()
        return True, self.message
