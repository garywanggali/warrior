class Weapon:
    def __init__(self, weapon_type, attack_power):
        self.type = weapon_type  # 'sword', 'bomb', 'arrow'
        self.attack_power = attack_power
        self.uses_left = 3 if weapon_type == 'arrow' else float('inf')

class Sword(Weapon):
    def __init__(self, initial_attack):
        super().__init__('sword', initial_attack)

    def use(self):
        current_power = self.attack_power
        self.attack_power = int(self.attack_power * 0.8)  # 80% of previous, rounded down
        if self.attack_power == 0:
            self.attack_power = -1  # Mark as broken
        return current_power

class Bomb(Weapon):
    def __init__(self):
        super().__init__('bomb', 0)

class Arrow(Weapon):
    def __init__(self, attack_power):
        super().__init__('arrow', attack_power)
        self.uses_left = 3

    def use(self):
        if self.uses_left > 0:
            self.uses_left -= 1
            return self.attack_power
        return 0

class Warrior:
    def __init__(self, warrior_id, life_value, attack_power, side):
        self.id = warrior_id
        self.life_value = life_value
        self.initial_life_value = life_value
        self.attack_power = attack_power
        self.side = side  # 'red' or 'blue'
        self.type = self.__class__.__name__.lower()
        self.weapons = {}  # {'sword': Sword, 'bomb': Bomb, 'arrow': Arrow}
        self.position = 0  # 0 means at own headquarters
        self.step_count = 0

    def take_damage(self, damage):
        self.life_value -= damage
        if self.life_value < 0:
            self.life_value = 0

    def get_total_attack(self):
        total = self.attack_power
        if 'sword' in self.weapons and self.weapons['sword'].attack_power > 0:
            total += self.weapons['sword'].attack_power
        return total

    def get_counter_attack_damage(self):
        counter_attack = self.attack_power // 2  # Half attack power, rounded down
        if 'sword' in self.weapons and self.weapons['sword'].attack_power > 0:
            counter_attack += self.weapons['sword'].attack_power
        return counter_attack

    def has_weapon(self, weapon_type):
        return weapon_type in self.weapons and (
            weapon_type != 'sword' or self.weapons[weapon_type].attack_power > 0
        ) and (
            weapon_type != 'arrow' or self.weapons[weapon_type].uses_left > 0
        )

    def has_sword(self):
        return self.has_weapon('sword')

    def has_bomb(self):
        return self.has_weapon('bomb')

    def has_arrow(self):
        return self.has_weapon('arrow')

    def shoot_arrow(self):
        if 'arrow' in self.weapons:
            return self.weapons['arrow'].use()
        return 0

    def after_attack(self):
        # Use sword after attacking
        if 'sword' in self.weapons:
            self.weapons['sword'].use()
            if self.weapons['sword'].attack_power <= 0:
                del self.weapons['sword']

    def after_victory(self):
        pass  # Override in subclasses

    def after_defeat(self):
        pass  # Override in subclasses

    def headquarter_reward(self, amount):
        # Warrior receives life elements from HQ
        self.life_value += amount

    def get_birth_special_message(self):
        return ""

    def get_weapons_description(self):
        weapons_list = []

        if 'arrow' in self.weapons and self.weapons['arrow'].uses_left > 0:
            weapons_list.append(f"arrow({self.weapons['arrow'].uses_left})")
        if 'bomb' in self.weapons:
            weapons_list.append("bomb")
        if 'sword' in self.weapons and self.weapons['sword'].attack_power > 0:
            weapons_list.append(f"sword({self.weapons['sword'].attack_power})")

        if weapons_list:
            return "has " + ",".join(weapons_list)
        else:
            return "has no weapon"

    def seize_weapons(self, defeated_warrior):
        # Wolf ability - seize weapons from defeated enemy
        pass

class Dragon(Warrior):
    def __init__(self, warrior_id, life_value, attack_power, side, remaining_life, cost):
        super().__init__(warrior_id, life_value, attack_power, side)

        # Dragon has weapon ID = n % 3
        weapon_id = warrior_id % 3
        if weapon_id == 0:  # Sword
            sword_power = int(attack_power * 0.2)  # 20% of attack, rounded down
            if sword_power > 0:
                self.weapons['sword'] = Sword(sword_power)
        elif weapon_id == 1:  # Bomb
            self.weapons['bomb'] = Bomb()
        else:  # Arrow
            # Arrow attack power R will be set by game engine
            pass

        # Morale calculation
        self.morale = remaining_life / cost if cost > 0 else 0

    def set_arrow_power(self, R):
        # Called by game engine to set arrow power
        if self.id % 3 == 2:
            self.weapons['arrow'] = Arrow(R)

    def get_birth_special_message(self):
        return f"Its morale is {self.morale:.2f}"

    def after_victory(self):
        self.morale += 0.2

    def after_defeat(self):
        self.morale -= 0.2

class Ninja(Warrior):
    def __init__(self, warrior_id, life_value, attack_power, side):
        super().__init__(warrior_id, life_value, attack_power, side)

        # Ninja has two weapons: n % 3 and (n + 1) % 3
        weapon_ids = [warrior_id % 3, (warrior_id + 1) % 3]

        for weapon_id in weapon_ids:
            if weapon_id == 0:  # Sword
                sword_power = int(attack_power * 0.2)  # 20% of attack, rounded down
                if sword_power > 0:
                    self.weapons['sword'] = Sword(sword_power)
            elif weapon_id == 1:  # Bomb
                self.weapons['bomb'] = Bomb()
            else:  # Arrow
                # Arrow attack power R will be set by game engine
                pass

    def set_arrow_power(self, R):
        # Called by game engine to set arrow power
        weapon_ids = [self.id % 3, (self.id + 1) % 3]
        if 2 in weapon_ids:
            self.weapons['arrow'] = Arrow(R)

    def get_counter_attack_damage(self):
        # Ninja never counterattacks
        return 0

class Iceman(Warrior):
    def __init__(self, warrior_id, life_value, attack_power, side):
        super().__init__(warrior_id, life_value, attack_power, side)

        # Iceman has weapon ID = n % 3
        weapon_id = warrior_id % 3
        if weapon_id == 0:  # Sword
            sword_power = int(attack_power * 0.2)  # 20% of attack, rounded down
            if sword_power > 0:
                self.weapons['sword'] = Sword(sword_power)
        elif weapon_id == 1:  # Bomb
            self.weapons['bomb'] = Bomb()
        else:  # Arrow
            # Arrow attack power R will be set by game engine
            pass

    def set_arrow_power(self, R):
        # Called by game engine to set arrow power
        if self.id % 3 == 2:
            self.weapons['arrow'] = Arrow(R)

    def march_step(self):
        # Iceman special: every 2 steps, life -9 (minimum 1), attack +20
        self.step_count += 1
        if self.step_count % 2 == 0:
            self.life_value = max(1, self.life_value - 9)
            self.attack_power += 20

class Lion(Warrior):
    def __init__(self, warrior_id, life_value, attack_power, side, remaining_life):
        super().__init__(warrior_id, life_value, attack_power, side)
        self.loyalty = remaining_life

    def get_birth_special_message(self):
        return f"Its loyalty is {self.loyalty}"

    def after_defeat(self):
        # Lion loses loyalty after failed battle
        # K value will be passed by game engine
        pass

    def reduce_loyalty(self, K):
        self.loyalty -= K

    def get_life_before_death(self):
        # Lion transfers its pre-battle life value to opponent when killed
        return self.initial_life_value

class Wolf(Warrior):
    def __init__(self, warrior_id, life_value, attack_power, side):
        super().__init__(warrior_id, life_value, attack_power, side)
        # Wolf is born without weapons

    def seize_weapons(self, defeated_warrior):
        # Wolf seizes opponent's weapons if victorious
        for weapon_type, weapon in defeated_warrior.weapons.items():
            if weapon_type not in self.weapons:  # Only if wolf doesn't already have this type
                self.weapons[weapon_type] = weapon