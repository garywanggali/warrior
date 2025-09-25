from flask import Flask, render_template, jsonify, request
import random
import json
import sys
import os

# 添加当前目录到 Python 路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)

# 导入你的原有类
from warrior import Dragon, Ninja, Iceman, Lion, Wolf, Weapon, Sword, Bomb, Arrow

class City:
    def __init__(self, city_id):
        self.id = city_id
        self.red_warrior = None
        self.blue_warrior = None
        self.flag = None
        self.consecutive_wins = {'red': 0, 'blue': 0}
        self.life_elements = 0

    def has_battle(self):
        return self.red_warrior is not None and self.blue_warrior is not None

    def get_attacker_defender(self):
        if not self.has_battle():
            return None, None

        red_attacks = False
        if self.flag == 'red':
            red_attacks = True
        elif self.flag == 'blue':
            red_attacks = False
        elif self.id % 2 == 1:
            red_attacks = True
        else:
            red_attacks = False

        if red_attacks:
            return self.red_warrior, self.blue_warrior
        else:
            return self.blue_warrior, self.red_warrior

class Headquarter:
    def __init__(self, name, M, warrior_life_values, warrior_attack_values, N, R, K):
        """
        name: "red" or "blue"
        M: 总部生命元
        warrior_life_values: 每种战士的血量列表 [dragon, ninja, iceman, lion, wolf]
        warrior_attack_values: 每种战士的攻击力列表
        N: 城市数
        R: 箭攻击力
        K: 狮子忠诚度下降量
        """
        self.name = name
        self.life_elements = M
        self.warrior_life_values = warrior_life_values
        self.warrior_attack_values = warrior_attack_values
        self.K = K
        self.num_cities = N
        self.arrow_attack_power = R

        self.warrior_counts = [0, 0, 0, 0, 0]  # 每种战士数量
        self.warrior_id = 1
        self.stopped = False
        self.taken = False
        self.warriors_reached_enemy = 0
        self.warriors_at_hq = []

        # 红蓝方生产顺序不同
        if name == "red":
            self.production_order = ["iceman", "lion", "wolf", "ninja", "dragon"]
        else:
            self.production_order = ["lion", "dragon", "ninja", "iceman", "wolf"]

        self.current_type_index = 0

    def can_produce_warrior(self, warrior_type):
        """判断当前生命元是否能生产该类型战士"""
        type_index = {"dragon": 0, "ninja": 1, "iceman": 2, "lion": 3, "wolf": 4}
        cost = self.warrior_life_values[type_index[warrior_type]]
        return self.life_elements >= cost

    def produce_warrior(self):
        """尝试生产一个战士"""
        if self.stopped or self.taken:
            return None

        attempts = 0
        while attempts < 5:
            warrior_type = self.production_order[self.current_type_index]

            if self.can_produce_warrior(warrior_type):
                type_index = {"dragon": 0, "ninja": 1, "iceman": 2, "lion": 3, "wolf": 4}
                cost = self.warrior_life_values[type_index[warrior_type]]
                attack = self.warrior_attack_values[type_index[warrior_type]]

                self.life_elements -= cost
                remaining_life = self.life_elements

                warrior = self.create_warrior(warrior_type, self.warrior_id, cost, attack, remaining_life)
                self.warrior_counts[type_index[warrior_type]] += 1
                self.warrior_id += 1
                self.current_type_index = (self.current_type_index + 1) % 5

                return warrior

            # 当前类型生产不了，换下一个类型
            self.current_type_index = (self.current_type_index + 1) % 5
            attempts += 1

        # 所有类型都生产不了，停止生产
        self.stopped = True
        return None

    def create_warrior(self, warrior_type, warrior_id, life_value, attack_value, remaining_life):
        """生成具体战士对象"""
        if warrior_type == "dragon":
            warrior = Dragon(warrior_id, life_value, attack_value, self.name, remaining_life, life_value)
        elif warrior_type == "ninja":
            warrior = Ninja(warrior_id, life_value, attack_value, self.name)
        elif warrior_type == "iceman":
            warrior = Iceman(warrior_id, life_value, attack_value, self.name)
        elif warrior_type == "lion":
            warrior = Lion(warrior_id, life_value, attack_value, self.name, remaining_life)
        elif warrior_type == "wolf":
            warrior = Wolf(warrior_id, life_value, attack_value, self.name)

        # 弓箭攻击力赋值
        if hasattr(warrior, 'set_arrow_power'):
            warrior.set_arrow_power(self.arrow_attack_power)

        return warrior



class WarcraftSimulation:
    def __init__(self, M, N, R, K, T, warrior_life_values, warrior_attack_values):
        self.M = M
        self.N = N
        self.R = R
        self.K = K
        self.T = T
        
        self.warrior_life_values = warrior_life_values
        self.warrior_attack_values = warrior_attack_values
        
        self.red_hq = Headquarter("red", M, warrior_life_values, warrior_attack_values, N, R, K)
        self.blue_hq = Headquarter("blue", M, warrior_life_values, warrior_attack_values, N, R, K)
        
        self.cities = {i: City(i) for i in range(1, N + 1)}
        self.time_minutes = 0
        self.events = []
        self.hourly_states = {}
        self.game_ended = False

    def format_time(self, minutes):
        hours = minutes // 60
        mins = minutes % 60
        return f"{hours:03d}:{mins:02d}"

    def add_event(self, message):
        event_time = self.time_minutes // 60
        if event_time not in self.hourly_states:
            self.hourly_states[event_time] = {"events": [], "warriors": {}}
        
        self.hourly_states[event_time]["events"].append(f"{self.format_time(self.time_minutes)} {message}")
        self.events.append(f"{self.format_time(self.time_minutes)} {message}")

    def capture_warrior_state(self):
        """捕获当前所有战士的状态"""
        hour = self.time_minutes // 60
        if hour not in self.hourly_states:
            self.hourly_states[hour] = {"events": [], "warriors": {}}
        
        warriors_state = {}
        
        # 总部中的战士
        for warrior in self.red_hq.warriors_at_hq:
            city_id = 0  # 红方总部
            if city_id not in warriors_state:
                warriors_state[city_id] = []
            warriors_state[city_id].append({
                "side": "red", 
                "type": warrior.type, 
                "id": warrior.id,
                "life": warrior.life_value
            })
            
        for warrior in self.blue_hq.warriors_at_hq:
            city_id = self.N + 1  # 蓝方总部
            if city_id not in warriors_state:
                warriors_state[city_id] = []
            warriors_state[city_id].append({
                "side": "blue", 
                "type": warrior.type, 
                "id": warrior.id,
                "life": warrior.life_value
            })
        
        # 城市中的战士
        for city_id, city in self.cities.items():
            warriors_in_city = []
            if city.red_warrior:
                warriors_in_city.append({
                    "side": "red", 
                    "type": city.red_warrior.type, 
                    "id": city.red_warrior.id,
                    "life": city.red_warrior.life_value
                })
                
            if city.blue_warrior:
                warriors_in_city.append({
                    "side": "blue", 
                    "type": city.blue_warrior.type, 
                    "id": city.blue_warrior.id,
                    "life": city.blue_warrior.life_value
                })
            
            if warriors_in_city:
                warriors_state[city_id] = warriors_in_city
        
        self.hourly_states[hour]["warriors"] = warriors_state

    def run_simulation(self):
        """运行完整的模拟 - 修复版本"""
        print(f"开始模拟: HQ生命值={self.M}, 城市数={self.N}, 战士血量={self.warrior_life_values}")
        
        # 初始状态捕获
        self.capture_warrior_state()
        
        while self.time_minutes <= self.T * 60 and not self.game_ended:
            self.simulate_time_step()
            self.time_minutes += 1
            
            # 每小时结束时捕获状态
            if self.time_minutes % 60 == 0:
                self.capture_warrior_state()
                
            if self.time_minutes > 1000:  # 防止无限循环
                break
                
        print(f"模拟结束，共{len(self.hourly_states)}小时数据")
        return self.hourly_states, self.events

    def simulate_time_step(self):
        """模拟一分钟的事件 - 修复版本"""
        minute = self.time_minutes % 60
        
        if minute == 0:
            self.warrior_production()
        elif minute == 5:
            self.lion_escape()
        elif minute == 10:
            self.warrior_march()
        elif minute == 20:
            self.city_produce_elements()
        elif minute == 30:
            self.take_city_elements()
        elif minute == 35:
            self.arrow_attack()
        elif minute == 40:
            self.battle_phase()
        # 可以继续添加其他事件...

    def warrior_production(self):
        """战士生产"""
        red_warrior = self.red_hq.produce_warrior()
        if red_warrior:
            self.add_event(f"red {red_warrior.type} {red_warrior.id} born")
            # 添加特殊消息
            special_msg = ""
            if hasattr(red_warrior, 'morale') and isinstance(red_warrior, Dragon):
                special_msg = f" Its morale is {red_warrior.morale:.2f}"
            elif hasattr(red_warrior, 'loyalty') and isinstance(red_warrior, Lion):
                special_msg = f" Its loyalty is {red_warrior.loyalty}"
            if special_msg:
                self.add_event(special_msg)
                
            self.red_hq.warriors_at_hq.append(red_warrior)

        blue_warrior = self.blue_hq.produce_warrior()
        if blue_warrior:
            self.add_event(f"blue {blue_warrior.type} {blue_warrior.id} born")
            # 添加特殊消息
            special_msg = ""
            if hasattr(blue_warrior, 'morale') and isinstance(blue_warrior, Dragon):
                special_msg = f" Its morale is {blue_warrior.morale:.2f}"
            elif hasattr(blue_warrior, 'loyalty') and isinstance(blue_warrior, Lion):
                special_msg = f" Its loyalty is {blue_warrior.loyalty}"
            if special_msg:
                self.add_event(special_msg)
                
            self.blue_hq.warriors_at_hq.append(blue_warrior)

    def lion_escape(self):
        """狮子逃跑"""
        for city_id, city in self.cities.items():
            if city.red_warrior and isinstance(city.red_warrior, Lion):
                if city.red_warrior.loyalty <= 0:
                    self.add_event(f"red lion {city.red_warrior.id} ran away")
                    city.red_warrior = None
                    
            if city.blue_warrior and isinstance(city.blue_warrior, Lion):
                if city.blue_warrior.loyalty <= 0:
                    self.add_event(f"blue lion {city.blue_warrior.id} ran away")
                    city.blue_warrior = None

    def warrior_march(self):
        """战士行军"""
        moves = []
        
        # 从总部出发
        for warrior in self.red_hq.warriors_at_hq:
            moves.append((warrior, 0, 1))  # 从红方总部到城市1
        self.red_hq.warriors_at_hq = []
        
        for warrior in self.blue_hq.warriors_at_hq:
            moves.append((warrior, self.N + 1, self.N))  # 从蓝方总部到城市N
        self.blue_hq.warriors_at_hq = []
        
        # 城市间移动
        for city_id in range(1, self.N + 1):
            city = self.cities[city_id]
            if city.red_warrior:
                new_pos = city_id + 1
                moves.append((city.red_warrior, city_id, new_pos))
            if city.blue_warrior:
                new_pos = city_id - 1
                moves.append((city.blue_warrior, city_id, new_pos))
        
        # 清空城市
        for city in self.cities.values():
            city.red_warrior = None
            city.blue_warrior = None
        
        # 执行移动
        for warrior, old_pos, new_pos in moves:
            if new_pos == 0:  # 蓝方到达红方总部
                self.add_event(f"blue {warrior.type} {warrior.id} reached red headquarter with {warrior.life_value} elements and force {warrior.attack_power}")
                self.blue_hq.warriors_reached_enemy += 1
                if self.blue_hq.warriors_reached_enemy >= 2 and not self.red_hq.taken:
                    self.add_event("red headquarter was taken")
                    self.red_hq.taken = True
                    self.game_ended = True
                    
            elif new_pos == self.N + 1:  # 红方到达蓝方总部
                self.add_event(f"red {warrior.type} {warrior.id} reached blue headquarter with {warrior.life_value} elements and force {warrior.attack_power}")
                self.red_hq.warriors_reached_enemy += 1
                if self.red_hq.warriors_reached_enemy >= 2 and not self.blue_hq.taken:
                    self.add_event("blue headquarter was taken")
                    self.blue_hq.taken = True
                    self.game_ended = True
                    
            else:  # 移动到城市
                city = self.cities[new_pos]
                if warrior.side == "red":
                    city.red_warrior = warrior
                else:
                    city.blue_warrior = warrior
                    
                # Iceman 特殊能力
                if hasattr(warrior, 'march_step'):
                    warrior.march_step()
                    
                self.add_event(f"{warrior.side} {warrior.type} {warrior.id} marched to city {new_pos} with {warrior.life_value} elements and force {warrior.attack_power}")

    def city_produce_elements(self):
        """城市生产生命元"""
        for city in self.cities.values():
            city.life_elements += 10

    def take_city_elements(self):
        """占领城市生命元"""
        for city in self.cities.values():
            if city.red_warrior and not city.blue_warrior:
                self.red_hq.life_elements += city.life_elements
                if city.life_elements > 0:
                    self.add_event(f"red {city.red_warrior.type} {city.red_warrior.id} earned {city.life_elements} elements for his headquarter")
                city.life_elements = 0
            elif city.blue_warrior and not city.red_warrior:
                self.blue_hq.life_elements += city.life_elements
                if city.life_elements > 0:
                    self.add_event(f"blue {city.blue_warrior.type} {city.blue_warrior.id} earned {city.life_elements} elements for his headquarter")
                city.life_elements = 0

    def arrow_attack(self):
        """弓箭攻击"""
        for city_id in range(1, self.N + 1):
            city = self.cities[city_id]
            
            # 红方战士向东射击
            if city.red_warrior and hasattr(city.red_warrior, 'has_arrow') and city.red_warrior.has_arrow():
                next_city_id = city_id + 1
                if next_city_id <= self.N:
                    next_city = self.cities[next_city_id]
                    if next_city.blue_warrior:
                        damage = city.red_warrior.shoot_arrow()
                        next_city.blue_warrior.take_damage(damage)
                        if next_city.blue_warrior.life_value <= 0:
                            self.add_event(f"red {city.red_warrior.type} {city.red_warrior.id} shot and killed blue {next_city.blue_warrior.type} {next_city.blue_warrior.id}")
                            next_city.blue_warrior = None
                        else:
                            self.add_event(f"red {city.red_warrior.type} {city.red_warrior.id} shot")
            
            # 蓝方战士向西射击
            if city.blue_warrior and hasattr(city.blue_warrior, 'has_arrow') and city.blue_warrior.has_arrow():
                next_city_id = city_id - 1
                if next_city_id >= 1:
                    next_city = self.cities[next_city_id]
                    if next_city.red_warrior:
                        damage = city.blue_warrior.shoot_arrow()
                        next_city.red_warrior.take_damage(damage)
                        if next_city.red_warrior.life_value <= 0:
                            self.add_event(f"blue {city.blue_warrior.type} {city.blue_warrior.id} shot and killed red {next_city.red_warrior.type} {next_city.red_warrior.id}")
                            next_city.red_warrior = None
                        else:
                            self.add_event(f"blue {city.blue_warrior.type} {city.blue_warrior.id} shot")

    def battle_phase(self):
        """战斗阶段"""
        for city_id, city in self.cities.items():
            if city.has_battle():
                attacker, defender = city.get_attacker_defender()
                if attacker and defender:
                    self.conduct_battle(city, attacker, defender)

    def conduct_battle(self, city, attacker, defender):
        """进行战斗"""
        # 简化版战斗逻辑
        damage = attacker.get_total_attack()
        self.add_event(f"{attacker.side} {attacker.type} {attacker.id} attacked {defender.side} {defender.type} {defender.id} in city {city.id}")
        
        defender.take_damage(damage)
        
        if defender.life_value <= 0:
            self.add_event(f"{defender.side} {defender.type} {defender.id} was killed in city {city.id}")
            
            # 移除失败的战士
            if defender.side == "red":
                city.red_warrior = None
            else:
                city.blue_warrior = None
                
            # 胜利者获得奖励
            reward = min(8, getattr(self, f"{attacker.side}_hq").life_elements)
            if reward > 0:
                getattr(self, f"{attacker.side}_hq").life_elements -= reward
                attacker.headquarter_reward(reward)
                
            # 龙欢呼
            if isinstance(attacker, Dragon) and hasattr(attacker, 'morale') and attacker.morale > 0.8:
                self.add_event(f"{attacker.side} {attacker.type} {attacker.id} yelled in city {city.id}")
                
            # 更新连胜记录
            city.consecutive_wins[attacker.side] += 1
            city.consecutive_wins[defender.side] = 0
            
            if city.consecutive_wins[attacker.side] >= 2 and city.flag != attacker.side:
                city.flag = attacker.side
                self.add_event(f"{attacker.side} flag raised in city {city.id}")

# Flask 路由部分保持不变...
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/simulate", methods=["POST"])
def simulate():
    params = request.get_json()
    
    hq_life = params.get("hq_life", 100)
    total_cities = params.get("total_cities", 5)
    red_controls = params.get("red_controls", [])
    blue_controls = params.get("blue_controls", [])
    
    print(f"收到请求: HQ生命={hq_life}, 城市数={total_cities}")
    print(f"红方控制: {red_controls}, 蓝方控制: {blue_controls}")
    
    warrior_types = ["dragon", "ninja", "iceman", "lion", "wolf"]
    final_life_values = []

    # 优先使用用户输入的血量
    for wt in warrior_types:
        red_val = params.get(f"red_{wt}")
        blue_val = params.get(f"blue_{wt}")
        value = red_val if red_val is not None else (blue_val if blue_val is not None else 3 + warrior_types.index(wt))
        final_life_values.append(value)
        print(f"{wt}血量: {value}")

    attack_values = [10, 10, 10, 10, 10]

    # 创建并运行模拟
    simulation = WarcraftSimulation(
        M=hq_life,
        N=total_cities,
        R=5,
        K=1,
        T=10,
        warrior_life_values=final_life_values,
        warrior_attack_values=attack_values
    )
    
    hourly_states, events = simulation.run_simulation()
    
    # 打印缓存的所有小时数据
    print("=== hourly_states 缓存数据 ===")
    for hour, data in hourly_states.items():
        print(f"小时 {hour}:")
        print(json.dumps(data, indent=2, ensure_ascii=False))

    print(f"模拟完成，生成{len(hourly_states)}小时数据")
    
    return jsonify({
        "hourly_states": hourly_states,
        "events": {hour: data["events"] for hour, data in hourly_states.items()},
        "max_hour": max(hourly_states.keys()) if hourly_states else 0,
        "parameter_assignment": {
            "red_controls": [warrior_types[i] for i in red_controls],
            "blue_controls": [warrior_types[i] for i in blue_controls]
        }
    })




if __name__ == "__main__":
    app.run(debug=True, port=5000)