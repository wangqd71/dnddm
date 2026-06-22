"""D&D 5e Engine — 队伍管理模块。"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .dice import ability_score_array, roll_dice


@dataclass
class Character:
    """角色。"""
    name: str
    race: str
    char_class: str
    level: int = 1
    hp: int = 0
    max_hp: int = 0
    temp_hp: int = 0
    ac: int = 10
    speed: int = 30
    
    # 属性值
    strength: int = 10
    dexterity: int = 10
    constitution: int = 10
    intelligence: int = 10
    wisdom: int = 10
    charisma: int = 10
    
    # 熟练项
    proficiencies: List[str] = field(default_factory=list)
    proficiency_bonus: int = 2
    
    # 死亡豁免
    death_save_successes: int = 0
    death_save_failures: int = 0
    
    # 命中骰
    hit_dice_total: int = 1
    hit_dice_remaining: int = 1
    
    # 状态
    conditions: List[str] = field(default_factory=list)
    exhaustion: int = 0
    inspiration: bool = False
    
    def get_modifier(self, ability: str) -> int:
        """获取属性修正值。"""
        score = getattr(self, ability, 10)
        return (score - 10) // 2
    
    def get_ability_mod(self, ability: str) -> int:
        """获取属性修正值（别名）。"""
        return self.get_modifier(ability)
    
    def get_save(self, ability: str) -> int:
        """获取豁免检定值。"""
        mod = self.get_modifier(ability)
        if ability in self.proficiencies:
            mod += self.proficiency_bonus
        return mod
    
    def get_skill(self, skill: str) -> int:
        """获取技能检定值。"""
        # 技能到属性的映射
        skill_to_ability = {
            "athletics": "strength",
            "acrobatics": "dexterity",
            "sleight_of_hand": "dexterity",
            "stealth": "dexterity",
            "arcana": "intelligence",
            "history": "intelligence",
            "investigation": "intelligence",
            "nature": "intelligence",
            "religion": "intelligence",
            "animal_handling": "wisdom",
            "insight": "wisdom",
            "medicine": "wisdom",
            "perception": "wisdom",
            "survival": "wisdom",
            "deception": "charisma",
            "intimidation": "charisma",
            "performance": "charisma",
            "persuasion": "charisma"
        }
        
        ability = skill_to_ability.get(skill, "intelligence")
        mod = self.get_modifier(ability)
        
        if skill in self.proficiencies:
            mod += self.proficiency_bonus
        
        return mod
    
    def level_up(self):
        """升级。"""
        self.level += 1
        
        # 更新熟练加值
        if self.level >= 17:
            self.proficiency_bonus = 6
        elif self.level >= 13:
            self.proficiency_bonus = 5
        elif self.level >= 9:
            self.proficiency_bonus = 4
        elif self.level >= 5:
            self.proficiency_bonus = 3
        else:
            self.proficiency_bonus = 2
        
        # 增加命中骰
        self.hit_dice_total += 1
        self.hit_dice_remaining += 1
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "name": self.name,
            "race": self.race,
            "class": self.char_class,
            "level": self.level,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "temp_hp": self.temp_hp,
            "ac": self.ac,
            "speed": self.speed,
            "stats": {
                "strength": self.strength,
                "dexterity": self.dexterity,
                "constitution": self.constitution,
                "intelligence": self.intelligence,
                "wisdom": self.wisdom,
                "charisma": self.charisma
            },
            "modifiers": {
                "strength": self.get_modifier("strength"),
                "dexterity": self.get_modifier("dexterity"),
                "constitution": self.get_modifier("constitution"),
                "intelligence": self.get_modifier("intelligence"),
                "wisdom": self.get_modifier("wisdom"),
                "charisma": self.get_modifier("charisma")
            },
            "proficiencies": self.proficiencies,
            "proficiency_bonus": self.proficiency_bonus,
            "conditions": self.conditions,
            "exhaustion": self.exhaustion,
            "inspiration": self.inspiration,
            "hit_dice": {
                "total": self.hit_dice_total,
                "remaining": self.hit_dice_remaining
            },
            "death_saves": {
                "successes": self.death_save_successes,
                "failures": self.death_save_failures
            }
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Character':
        """从字典创建角色。"""
        stats = data.get("stats", {})
        
        char = cls(
            name=data.get("name", ""),
            race=data.get("race", ""),
            char_class=data.get("class", ""),
            level=data.get("level", 1),
            hp=data.get("hp", 0),
            max_hp=data.get("max_hp", 0),
            temp_hp=data.get("temp_hp", 0),
            ac=data.get("ac", 10),
            speed=data.get("speed", 30),
            strength=stats.get("strength", 10),
            dexterity=stats.get("dexterity", 10),
            constitution=stats.get("constitution", 10),
            intelligence=stats.get("intelligence", 10),
            wisdom=stats.get("wisdom", 10),
            charisma=stats.get("charisma", 10),
            proficiencies=data.get("proficiencies", []),
            proficiency_bonus=data.get("proficiency_bonus", 2),
            conditions=data.get("conditions", []),
            exhaustion=data.get("exhaustion", 0),
            inspiration=data.get("inspiration", False)
        )
        
        hit_dice = data.get("hit_dice", {})
        char.hit_dice_total = hit_dice.get("total", 1)
        char.hit_dice_remaining = hit_dice.get("remaining", 1)
        
        death_saves = data.get("death_saves", {})
        char.death_save_successes = death_saves.get("successes", 0)
        char.death_save_failures = death_saves.get("failures", 0)
        
        return char


def create_character(
    name: str,
    race: str,
    char_class: str,
    stats_method: str = "standard_array",
    custom_stats: Optional[Dict[str, int]] = None
) -> Character:
    """
    创建角色。
    
    Args:
        name: 角色名
        race: 种族
        char_class: 职业
        stats_method: 属性生成方式（standard_array, point_buy, roll）
        custom_stats: 自定义属性值
    
    Returns:
        Character 对象
    """
    char = Character(name=name, race=race, char_class=char_class)
    
    # 设置属性值
    if custom_stats:
        for ability, score in custom_stats.items():
            if hasattr(char, ability):
                setattr(char, ability, score)
    elif stats_method == "standard_array":
        # 标准数组：15, 14, 13, 12, 10, 8
        scores = [15, 14, 13, 12, 10, 8]
        abilities = ["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"]
        for ability, score in zip(abilities, scores):
            setattr(char, ability, score)
    elif stats_method == "roll":
        # 4d6取高3
        scores = ability_score_array()
        abilities = ["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"]
        for ability, score in zip(abilities, scores):
            setattr(char, ability, score)
    
    # 根据职业设置初始HP
    hit_dice = {
        "barbarian": 12,
        "fighter": 10,
        "paladin": 10,
        "ranger": 10,
        "bard": 8,
        "cleric": 8,
        "druid": 8,
        "monk": 8,
        "rogue": 8,
        "warlock": 8,
        "sorcerer": 6,
        "wizard": 6,
        "artificer": 8
    }
    
    hd = hit_dice.get(char_class.lower(), 8)
    char.hit_dice_total = 1
    char.hit_dice_remaining = 1
    
    # 1级HP = 骰子最大值 + 体质修正
    con_mod = char.get_modifier("constitution")
    char.max_hp = hd + con_mod
    char.hp = char.max_hp
    
    # AC基础值（无护甲10 + 敏捷修正）
    char.ac = 10 + char.get_modifier("dexterity")
    
    return char


def calc_combat_xp(characters: List[Character], cr: float) -> Dict[str, int]:
    """
    计算战斗经验值。
    
    Args:
        characters: 参与战斗的角色列表
        cr: 怪物CR（挑战等级）
    
    Returns:
        每个角色获得的XP
    """
    # XP表（按CR）
    xp_table = {
        0: 10, 0.125: 25, 0.25: 50, 0.5: 100,
        1: 200, 2: 450, 3: 700, 4: 1100, 5: 1800,
        6: 2300, 7: 2900, 8: 3900, 9: 5000, 10: 5900,
        11: 7200, 12: 8400, 13: 10000, 14: 11500, 15: 13000,
        16: 15000, 17: 18000, 18: 20000, 19: 22000, 20: 25000,
        21: 33000, 22: 41000, 23: 50000, 24: 62000, 25: 75000,
        26: 90000, 27: 105000, 28: 120000, 29: 135000, 30: 155000
    }
    
    # 获取总XP
    total_xp = xp_table.get(cr, 0)
    
    # 平分给所有角色
    xp_per_character = total_xp // len(characters) if characters else 0
    
    return {char.name: xp_per_character for char in characters}


def short_rest(characters: List[Character], hit_dice_spent: Dict[str, int]) -> List[Character]:
    """
    短休结算。
    
    Args:
        characters: 角色列表
        hit_dice_spent: 每个角色花费的命中骰数
    
    Returns:
        更新后的角色列表
    """
    for char in characters:
        if char.name in hit_dice_spent:
            spent = hit_dice_spent[char.name]
            spent = min(spent, char.hit_dice_remaining)
            char.hit_dice_remaining -= spent
            
            # 掷命中骰恢复HP
            for _ in range(spent):
                hd_size = 8  # 简化处理
                roll = roll_dice(1, hd_size)[0]
                con_mod = char.get_modifier("constitution")
                heal = max(0, roll + con_mod)
                char.hp = min(char.max_hp, char.hp + heal)
    
    return characters


def long_rest(characters: List[Character]) -> List[Character]:
    """
    长休结算。
    
    Args:
        characters: 角色列表
    
    Returns:
        更新后的角色列表
    """
    for char in characters:
        # 恢复所有HP
        char.hp = char.max_hp
        
        # 恢复一半命中骰（至少1个）
        heal_dice = max(1, char.hit_dice_total // 2)
        char.hit_dice_remaining = min(char.hit_dice_total, char.hit_dice_remaining + heal_dice)
        
        # 清除所有状态效果
        char.conditions.clear()
        
        # 减少1级 exhaustion
        if char.exhaustion > 0:
            char.exhaustion -= 1
    
    return characters
