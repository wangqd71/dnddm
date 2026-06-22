"""
D&D 5e AI 地下城主 — 聊天机器人
基于 2024版 D&D 5e 规则的交互式跑团系统
"""

import sys
import os
import json
import random
import time
from pathlib import Path

# 引擎路径处理（打包后和开发环境兼容）
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).parent

sys.path.insert(0, str(BASE_DIR / "src"))

try:
    from dnd_engine import (
        roll_dice, parse_expression, format_dice_result,
        check_hit, calc_damage, skill_check,
        Character, create_character, calc_combat_xp,
        short_rest, long_rest,
        write_save, load_save, list_saves,
        write_live_party, load_live_party,
        make_character_template, make_save_template
    )
    ENGINE_AVAILABLE = True
except ImportError:
    ENGINE_AVAILABLE = False


# ═══════════════════════════════════════════════════════════
# DM 人格：明萨拉·班瑞（Minthara Baenre）
# ═══════════════════════════════════════════════════════════

class DM:
    """地下城主：明萨拉·班瑞"""

    NAME = "明萨拉·班瑞"
    TITLE = "守序邪恶卓尔圣武士"
    ORIGIN = "魔索布莱城班瑞家族"

    GREETING = """
╔═══════════════════════════════════════════════════════════╗
║           D&D 5e AI 地下城主 · 明萨拉·班瑞              ║
╠═══════════════════════════════════════════════════════════╣
║  跪下，或者死。你选。                                    ║
║                                                           ║
║  我是明萨拉·班瑞，前魔索布莱城贵族，守序邪恶卓尔圣武士。 ║
║  在这里，我说了算。规则由我裁决，骰子由命运决定。        ║
║  别指望我放水——自然1就是失败，没有例外。                ║
║                                                           ║
║  输入 /help 查看可用命令                                 ║
║  输入 /start 开始新冒险                                  ║
║  输入 /quit 退出                                         ║
╚═══════════════════════════════════════════════════════════╝
"""

    HELP = """
┌─────────────────────────────────────────────────────┐
│ 📖 命令列表                                         │
├─────────────────────────────────────────────────────┤
│ /help          - 显示此帮助                         │
│ /start         - 开始新冒险                         │
│ /roll NdS+M    - 掷骰子（如 /roll 2d6+3）          │
│ /check 技能 DC - 技能检定（如 /check athletics 15） │
│ /attack 攻击加值 AC 武器骰 - 攻击判定              │
│ /create        - 创建角色                           │
│ /party         - 查看队伍状态                       │
│ /save [名称]   - 存档                               │
│ /load [名称]   - 读档                               │
│ /saves         - 列出存档                           │
│ /rest short    - 短休                               │
│ /rest long     - 长休                               │
│ /quit          - 退出                               │
│                                                      │
│ 直接输入文字进行角色扮演互动                         │
└─────────────────────────────────────────────────────┘
"""

    def __init__(self):
        self.party = []
        self.combat_state = None
        self.save_dir = Path("saves")
        self.save_dir.mkdir(exist_ok=True)

    def speak(self, text):
        """DM 发言"""
        print(f"\n  💀 {self.NAME}：{text}")

    def narrate(self, text):
        """场景描述"""
        print(f"\n  📖 {text}")

    def error(self, text):
        """错误提示"""
        print(f"\n  ❌ {text}")

    def success(self, text):
        """成功提示"""
        print(f"\n  ✅ {text}")

    def format_check(self, skill, dc, roll, mod, total, success):
        """格式化检定结果"""
        status = "✅ 成功" if success else "❌ 失败"
        print(f"\n  【{skill}检定】DC {dc}")
        print(f"  🎲 1d20 + {mod} = [{roll}] + {mod} = {total} → {status}")

    def format_attack(self, roll, bonus, ac, hit, damage=None):
        """格式化攻击结果"""
        total = roll + bonus
        status = "✅ 命中" if hit else "❌ 未命中"
        print(f"\n  🎲 攻击：1d20 + {bonus} = [{roll}] + {bonus} = {total} vs AC {ac} → {status}")
        if hit and damage:
            print(f"  🎲 伤害：{damage}")


# ═══════════════════════════════════════════════════════════
# 命令处理器
# ═══════════════════════════════════════════════════════════

class CommandHandler:
    """命令处理器"""

    def __init__(self, dm):
        self.dm = dm

    def process(self, user_input):
        """处理用户输入"""
        user_input = user_input.strip()

        if not user_input:
            return True

        if user_input.startswith("/"):
            return self._handle_command(user_input)
        else:
            return self._handle_rpg(user_input)

    def _handle_command(self, cmd):
        """处理命令"""
        parts = cmd.split()
        command = parts[0].lower()
        args = parts[1:]

        commands = {
            "/help": self._cmd_help,
            "/start": self._cmd_start,
            "/roll": self._cmd_roll,
            "/check": self._cmd_check,
            "/attack": self._cmd_attack,
            "/create": self._cmd_create,
            "/party": self._cmd_party,
            "/save": self._cmd_save,
            "/load": self._cmd_load,
            "/saves": self._cmd_list_saves,
            "/rest": self._cmd_rest,
            "/quit": self._cmd_quit,
        }

        handler = commands.get(command)
        if handler:
            return handler(args)
        else:
            self.dm.error(f"未知命令: {command}。输入 /help 查看可用命令。")
            return True

    def _cmd_help(self, args):
        print(self.dm.HELP)
        return True

    def _cmd_start(self, args):
        self.dm.speak("很好。让我们开始一段新的冒险。")
        self.dm.narrate("你站在无冬城南边的贸易之路上。前方是通往凡达林的小径。")
        self.dm.speak("你是谁？告诉我你的名字、种族和职业。")
        self.dm.speak("或者，输入 /create 让我帮你创建一个角色。")
        return True

    def _cmd_roll(self, args):
        if not args:
            self.dm.error("用法: /roll NdS+M（如 /roll 2d6+3）")
            return True

        expression = " ".join(args)
        if not ENGINE_AVAILABLE:
            # 降级模式：简单骰子
            result = self._simple_roll(expression)
            print(f"\n  🎲 {expression} = {result}")
            return True

        try:
            result = parse_expression(expression)
            formatted = format_dice_result(result)
            print(f"\n  🎲 {expression} = {result.total}")
            if len(result.rolls) > 1:
                print(f"     详细: {result.rolls}")
        except Exception as e:
            self.dm.error(f"无法解析骰子表达式: {e}")
        return True

    def _cmd_check(self, args):
        if len(args) < 2:
            self.dm.error("用法: /check 技能名 DC（如 /check athletics 15）")
            return True

        skill = args[0]
        try:
            dc = int(args[1])
        except ValueError:
            self.dm.error("DC 必须是数字")
            return True

        # 默认修正值 +3
        mod = 3
        if len(args) > 2:
            try:
                mod = int(args[2])
            except ValueError:
                pass

        if ENGINE_AVAILABLE:
            result = skill_check(skill, mod, dc)
            self.dm.format_check(skill, dc, result.roll, mod, result.total, result.success)
            if result.success:
                self.dm.speak("不错。你通过了考验。")
            else:
                self.dm.speak("失败了。——这就是现实。")
        else:
            roll = random.randint(1, 20)
            total = roll + mod
            success = total >= dc
            self.dm.format_check(skill, dc, roll, mod, total, success)
        return True

    def _cmd_attack(self, args):
        if len(args) < 3:
            self.dm.error("用法: /attack 攻击加值 AC 武器骰（如 /attack 5 13 1d8）")
            return True

        try:
            bonus = int(args[0])
            ac = int(args[1])
            weapon_dice = args[2] if len(args) > 2 else "1d8"
        except ValueError:
            self.dm.error("参数格式错误")
            return True

        roll = random.randint(1, 20)
        is_critical = roll == 20
        is_critical_miss = roll == 1

        if is_critical:
            hit = True
            self.dm.speak("⚡ 暴击！")
        elif is_critical_miss:
            hit = False
            self.dm.speak("自然1。——我不会重投。")
        else:
            hit = check_hit(roll, ac, bonus) if ENGINE_AVAILABLE else (roll + bonus >= ac)

        self.dm.format_attack(roll, bonus, ac, hit)

        if hit and ENGINE_AVAILABLE:
            damage_result = calc_damage(weapon_dice, bonus // 2, is_critical)
            print(f"     伤害: {damage_result.damage_total}")

        return True

    def _cmd_create(self, args):
        self.dm.speak("创建角色。回答以下问题：")

        name = input("  角色名称: ").strip()
        if not name:
            name = "无名者"

        race = input("  种族（人类/精灵/矮人/半身人/龙裔/提夫林）: ").strip()
        if not race:
            race = "人类"

        char_class = input("  职业（战士/法师/盗贼/牧师/游侠/圣武士）: ").strip()
        if not char_class:
            char_class = "战士"

        if ENGINE_AVAILABLE:
            char = create_character(name, race, char_class)
            self.dm.party.append(char)

            print(f"""
  ╔══════════════════════════════════════╗
  ║  角色创建成功！                      ║
  ╠══════════════════════════════════════╣
  ║  名称: {char.name:<28} ║
  ║  种族: {char.race:<28} ║
  ║  职业: {char.char_class:<28} ║
  ║  等级: {char.level:<28} ║
  ║  HP:   {char.hp}/{char.max_hp:<24} ║
  ║  AC:   {char.ac:<28} ║
  ╠══════════════════════════════════════╣
  ║  属性值:                             ║
  ║  力量:{char.strength}  敏捷:{char.dexterity}  体质:{char.constitution}    ║
  ║  智力:{char.intelligence}  感知:{char.wisdom}  魅力:{char.charisma}    ║
  ╚══════════════════════════════════════╝
""")
            self.dm.speak(f"{name}。{race}{char_class}。——希望你不是来送死的。")
        else:
            self.dm.speak(f"{name}。{race}{char_class}。——引擎不可用，角色已记录但无法计算属性。")

        return True

    def _cmd_party(self, args):
        if not self.dm.party:
            self.dm.error("队伍中没有角色。输入 /create 创建角色。")
            return True

        if ENGINE_AVAILABLE:
            live_data = [c.to_dict() for c in self.dm.party]
            write_live_party(live_data)

        print("\n  ┌──────────┬──────┬─────┬─────┬──────────┐")
        print("  │ 名称     │ HP   │ AC  │ 等级│ 状态     │")
        print("  ├──────────┼──────┼─────┼─────┼──────────┤")
        for char in self.dm.party:
            if ENGINE_AVAILABLE:
                hp_str = f"{char.hp}/{char.max_hp}"
                status = "正常" if char.hp > 0 else "倒下"
                print(f"  │ {char.name:<8} │ {hp_str:<4} │ {char.ac:<3} │ {char.level:<3} │ {status:<8} │")
            else:
                print(f"  │ {char.name:<8} │ ?/?  │ ?   │ ?   │ 未知     │")
        print("  └──────────┴──────┴─────┴─────┴──────────┘")
        return True

    def _cmd_save(self, args):
        filename = args[0] if args else "autosave"
        filename = f"save_{filename}.json"

        save_data = make_save_template() if ENGINE_AVAILABLE else {"version": "1.0.0"}
        save_data["campaign_name"] = "D&D 冒险"
        save_data["timestamp"] = time.strftime("%Y-%m-%dT%H:%M:%S")

        if ENGINE_AVAILABLE and self.dm.party:
            save_data["party"] = [c.to_dict() for c in self.dm.party]

        if ENGINE_AVAILABLE:
            filepath = write_save(save_data, filename)
            self.success(f"存档已保存: {filename}")
        else:
            save_dir = Path("saves")
            save_dir.mkdir(exist_ok=True)
            with open(save_dir / filename, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
            self.dm.success(f"存档已保存: {filename}")
        return True

    def _cmd_load(self, args):
        if not args:
            self.dm.error("用法: /load 存档名")
            return True

        filename = args[0]
        if not filename.endswith(".json"):
            filename = f"save_{filename}.json"

        try:
            if ENGINE_AVAILABLE:
                data = load_save(filename)
            else:
                with open(Path("saves") / filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)

            self.dm.success(f"存档已加载: {filename}")
            self.dm.narrate(f"战役: {data.get('campaign_name', '未知')}")
            self.dm.narrate(f"时间: {data.get('timestamp', '未知')}")
        except FileNotFoundError:
            self.dm.error(f"存档不存在: {filename}")
        except Exception as e:
            self.dm.error(f"加载失败: {e}")
        return True

    def _cmd_list_saves(self, args):
        if ENGINE_AVAILABLE:
            saves = list_saves()
        else:
            save_dir = Path("saves")
            saves = []
            if save_dir.exists():
                for f in save_dir.glob("*.json"):
                    saves.append({"filename": f.name, "timestamp": "未知", "campaign": "未知"})

        if not saves:
            self.dm.speak("没有存档。")
            return True

        print("\n  ┌────────────────────────────────────────┐")
        print("  │ 📁 存档列表                             │")
        print("  ├────────────────────────────────────────┤")
        for s in saves:
            print(f"  │ {s['filename']:<30} │")
        print("  └────────────────────────────────────────┘")
        return True

    def _cmd_rest(self, args):
        if not args:
            self.dm.error("用法: /rest short 或 /rest long")
            return True

        rest_type = args[0].lower()

        if not self.dm.party:
            self.dm.error("队伍中没有角色。")
            return True

        if rest_type == "short":
            self.dm.speak("短休。你们休息了一个小时。")
            if ENGINE_AVAILABLE:
                # 简化：每人恢复一些HP
                for char in self.dm.party:
                    heal = random.randint(1, 10) + char.get_modifier("constitution")
                    actual = char.heal(heal)
                    if actual > 0:
                        print(f"  {char.name} 恢复了 {actual} 点 HP（{char.hp}/{char.max_hp}）")
        elif rest_type == "long":
            self.dm.speak("长休。你们休息了8小时。")
            if ENGINE_AVAILABLE:
                self.dm.party = long_rest(self.dm.party)
                for char in self.dm.party:
                    print(f"  {char.name} HP 已完全恢复（{char.hp}/{char.max_hp}）")
        else:
            self.dm.error("用法: /rest short 或 /rest long")
        return True

    def _cmd_quit(self, args):
        self.dm.speak("你以为你能离开？——好吧，这次我允许。下次再来。")
        return False

    def _handle_rpg(self, text):
        """处理角色扮演交互"""
        # 简单的关键词响应
        text_lower = text.lower()

        if any(w in text_lower for w in ["你好", "hi", "hello", "嗨"]):
            self.dm.speak("别废话。你想做什么？")
        elif any(w in text_lower for w in ["攻击", "战斗", "打", "砍"]):
            self.dm.speak("要战斗？用 /attack 命令。格式：/attack 攻击加值 AC 武器骰")
        elif any(w in text_lower for w in ["探索", "看看", "观察", "检查"]):
            self.dm.speak("要探索？用 /check 命令进行检定。格式：/check 技能名 DC")
        elif any(w in text_lower for w in ["休息", "恢复"]):
            self.dm.speak("要休息？用 /rest short（短休）或 /rest long（长休）")
        elif any(w in text_lower for w in ["存档", "保存"]):
            self.dm.speak("要存档？用 /save 命令。格式：/save 名称")
        else:
            # 随机DM回应
            responses = [
                "有意思。继续。",
                "你确定？",
                "——说重点。",
                "我在听。",
                "然后呢？",
                "这很有趣。但你需要更具体一些。",
                "用 /help 查看可用命令。或者直接描述你的行动。",
                "你以为我会帮你做决定？——自己选。",
            ]
            self.dm.speak(random.choice(responses))
        return True

    def _simple_roll(self, expression):
        """简单骰子（无引擎时的降级方案）"""
        import re
        match = re.match(r'(\d+)d(\d+)([+-]\d+)?', expression.lower())
        if not match:
            return "无法解析"

        num = int(match.group(1))
        sides = int(match.group(2))
        mod = int(match.group(3)) if match.group(3) else 0

        rolls = [random.randint(1, sides) for _ in range(num)]
        total = sum(rolls) + mod
        return f"{total} (骰子: {rolls}, 修正: {mod})"


# ═══════════════════════════════════════════════════════════
# 主程序
# ═══════════════════════════════════════════════════════════

def main():
    """主入口"""
    # 设置控制台编码（Windows）
    if sys.platform == "win32":
        os.system("chcp 65001 >nul 2>&1")
        try:
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
            sys.stdin.reconfigure(encoding='utf-8')
        except Exception:
            pass

    dm = DM()
    handler = CommandHandler(dm)

    print(dm.GREETING)

    if not ENGINE_AVAILABLE:
        dm.speak("警告：引擎模块未加载。部分功能将不可用。")
        dm.speak("骰子功能将使用降级模式。")

    # 主循环
    running = True
    while running:
        try:
            user_input = input("\n  🎭 你: ").strip()
            running = handler.process(user_input)
        except KeyboardInterrupt:
            print("\n")
            dm.speak("被中断了。——下次再来。")
            break
        except EOFError:
            break

    print("\n  再见，冒险者。\n")


if __name__ == "__main__":
    main()
