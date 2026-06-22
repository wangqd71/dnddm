"""D&D 5e Engine — FastAPI 服务器。"""

import sys
from pathlib import Path
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# 添加引擎路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dnd_engine import (
    roll_dice, parse_expression, format_dice_result,
    check_hit, calc_damage, skill_check,
    Character, create_character, calc_combat_xp,
    short_rest, long_rest,
    write_save, load_save, list_saves,
    write_live_party, load_live_party,
    write_combat_state, load_combat_state,
    make_character_template, make_save_template
)

app = FastAPI(
    title="D&D 5e Engine API",
    description="D&D 5e 游戏引擎 API 服务",
    version="1.1.9"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ 骰子端点 ============

class RollRequest(BaseModel):
    expression: str  # 如 "2d6+3"

class RollResponse(BaseModel):
    rolls: List[int]
    kept: List[int]
    modifier: int
    total: int
    expression: str
    formatted: str

@app.post("/api/roll", response_model=RollResponse)
async def roll_dice_endpoint(req: RollRequest):
    """骰子表达式求值。"""
    try:
        result = parse_expression(req.expression)
        return RollResponse(
            rolls=result.rolls,
            kept=result.kept,
            modifier=result.modifier,
            total=result.total,
            expression=result.expression,
            formatted=format_dice_result(result)
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============ 战斗端点 ============

class CheckHitRequest(BaseModel):
    attack_roll: int
    target_ac: int
    attack_bonus: int
    is_critical: bool = False

class CheckHitResponse(BaseModel):
    hit: bool
    attack_roll: int
    total: int

@app.post("/api/combat/check-hit", response_model=CheckHitResponse)
async def check_hit_endpoint(req: CheckHitRequest):
    """命中判定。"""
    hit = check_hit(req.attack_roll, req.target_ac, req.attack_bonus, req.is_critical)
    total = req.attack_roll + req.attack_bonus
    return CheckHitResponse(hit=hit, attack_roll=req.attack_roll, total=total)


class CalcDamageRequest(BaseModel):
    weapon_dice: str  # 如 "1d8"
    ability_mod: int
    is_critical: bool = False
    damage_bonus: int = 0

class CalcDamageResponse(BaseModel):
    damage_rolls: List[int]
    damage_total: int
    is_critical: bool
    detail_lines: List[str]

@app.post("/api/combat/calc-damage", response_model=CalcDamageResponse)
async def calc_damage_endpoint(req: CalcDamageRequest):
    """伤害结算。"""
    result = calc_damage(
        req.weapon_dice,
        req.ability_mod,
        req.is_critical,
        req.damage_bonus
    )
    return CalcDamageResponse(
        damage_rolls=result.damage_rolls,
        damage_total=result.damage_total,
        is_critical=result.is_critical,
        detail_lines=result.detail_lines
    )


class SkillCheckRequest(BaseModel):
    skill: str
    ability_mod: int
    dc: int
    proficiency_bonus: int = 0
    is_proficient: bool = False
    advantage: bool = False
    disadvantage: bool = False

class SkillCheckResponse(BaseModel):
    skill: str
    dc: int
    roll: int
    modifier: int
    total: int
    success: bool
    advantage: bool
    disadvantage: bool
    detail_lines: List[str]

@app.post("/api/combat/skill-check", response_model=SkillCheckResponse)
async def skill_check_endpoint(req: SkillCheckRequest):
    """技能检定。"""
    result = skill_check(
        req.skill,
        req.ability_mod,
        req.dc,
        req.proficiency_bonus,
        req.is_proficient,
        req.advantage,
        req.disadvantage
    )
    return SkillCheckResponse(
        skill=result.skill,
        dc=result.dc,
        roll=result.roll,
        modifier=result.modifier,
        total=result.total,
        success=result.success,
        advantage=result.advantage,
        disadvantage=result.disadvantage,
        detail_lines=result.detail_lines
    )


# ============ 队伍端点 ============

class CharacterRequest(BaseModel):
    name: str
    race: str
    char_class: str = ""
    stats_method: str = "standard_array"
    custom_stats: Optional[Dict[str, int]] = None

    def __init__(self, **data):
        # Accept "class" as alias for "char_class"
        if "class" in data and "char_class" not in data:
            data["char_class"] = data.pop("class")
        super().__init__(**data)

class CharacterResponse(BaseModel):
    name: str
    race: str
    class_name: str
    level: int
    hp: int
    max_hp: int
    ac: int
    speed: int
    stats: Dict[str, int]
    modifiers: Dict[str, int]
    proficiency_bonus: int

@app.post("/api/party/character", response_model=CharacterResponse)
async def create_character_endpoint(req: CharacterRequest):
    """创建角色。"""
    char = create_character(
        req.name,
        req.race,
        req.char_class,
        req.stats_method,
        req.custom_stats
    )
    return CharacterResponse(
        name=char.name,
        race=char.race,
        class_name=char.char_class,
        level=char.level,
        hp=char.hp,
        max_hp=char.max_hp,
        ac=char.ac,
        speed=char.speed,
        stats={
            "strength": char.strength,
            "dexterity": char.dexterity,
            "constitution": char.constitution,
            "intelligence": char.intelligence,
            "wisdom": char.wisdom,
            "charisma": char.charisma
        },
        modifiers={
            "strength": char.get_modifier("strength"),
            "dexterity": char.get_modifier("dexterity"),
            "constitution": char.get_modifier("constitution"),
            "intelligence": char.get_modifier("intelligence"),
            "wisdom": char.get_modifier("wisdom"),
            "charisma": char.get_modifier("charisma")
        },
        proficiency_bonus=char.proficiency_bonus
    )


@app.get("/api/party/live")
async def get_live_party():
    """获取实时角色状态。"""
    return {"characters": load_live_party()}


@app.post("/api/party/live/rebuild")
async def rebuild_live_party():
    """从存档重建实时状态。"""
    saves = list_saves()
    if not saves:
        return {"characters": [], "message": "没有存档"}
    
    latest_save = load_save(saves[0]["filename"])
    characters = latest_save.get("party", [])
    write_live_party(characters)
    return {"characters": characters}


# ============ 存档端点 ============

@app.get("/api/saves/list")
async def list_saves_endpoint():
    """获取存档列表。"""
    return {"saves": list_saves()}


class SaveRequest(BaseModel):
    filename: Optional[str] = None
    data: Dict[str, Any]

class SaveResponse(BaseModel):
    filename: str
    timestamp: str

@app.post("/api/saves/write", response_model=SaveResponse)
async def write_save_endpoint(req: SaveRequest):
    """写入存档。"""
    filepath = write_save(req.data, req.filename)
    filename = Path(filepath).name
    return SaveResponse(filename=filename, timestamp=req.data.get("timestamp", ""))


class LoadRequest(BaseModel):
    filename: str

@app.post("/api/saves/load")
async def load_save_endpoint(req: LoadRequest):
    """读取存档。"""
    try:
        return load_save(req.filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="存档不存在")


# ============ SRD 端点 ============

@app.get("/api/srd/search")
async def srd_search(q: str):
    """SRD 全文搜索。"""
    # 简化实现：搜索 rules 目录
    rules_dir = Path("rules")
    results = []
    
    if rules_dir.exists():
        for md_file in rules_dir.glob("*.md"):
            try:
                content = md_file.read_text(encoding='utf-8')
                if q.lower() in content.lower():
                    # 找到匹配的上下文
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        if q.lower() in line.lower():
                            start = max(0, i - 2)
                            end = min(len(lines), i + 3)
                            context = '\n'.join(lines[start:end])
                            results.append({
                                "file": md_file.name,
                                "line": i + 1,
                                "context": context
                            })
            except Exception:
                continue
    
    return {"query": q, "results": results}


# ============ 系统端点 ============

@app.get("/api/system/verify")
async def verify_system():
    """系统校验。"""
    checks = []
    
    # 检查引擎
    try:
        import dnd_engine
        checks.append({"name": "引擎导入", "status": "ok", "version": dnd_engine.__version__})
    except Exception as e:
        checks.append({"name": "引擎导入", "status": "error", "message": str(e)})
    
    # 检查目录
    for dir_name in ["saves", "rules", "modules"]:
        dir_path = Path(dir_name)
        if dir_path.exists():
            checks.append({"name": f"{dir_name}/ 目录", "status": "ok"})
        else:
            checks.append({"name": f"{dir_name}/ 目录", "status": "warning", "message": "目录不存在，将自动创建"})
    
    # 检查存档
    saves = list_saves()
    checks.append({"name": "存档系统", "status": "ok", "count": len(saves)})
    
    return {"checks": checks, "all_ok": all(c["status"] == "ok" for c in checks)}


@app.post("/api/system/init")
async def init_system():
    """初始化工作目录。"""
    dirs = ["saves", "rules", "modules"]
    created = []
    
    for dir_name in dirs:
        dir_path = Path(dir_name)
        if not dir_path.exists():
            dir_path.mkdir(exist_ok=True)
            created.append(dir_name)
    
    # 初始化空存档
    if not list_saves():
        save_data = make_save_template()
        save_data["campaign_name"] = "新冒险"
        write_save(save_data, "save_initial.json")
        created.append("初始存档")
    
    return {"created": created}


@app.get("/api/system/port")
async def get_port():
    """获取当前API端口。"""
    port_file = Path("_api_port.txt")
    if port_file.exists():
        return {"port": port_file.read_text().strip()}
    return {"port": "未知"}


# ============ 世界状态端点 ============

@app.get("/api/state/world")
async def get_world_state():
    """获取世界状态。"""
    saves = list_saves()
    if saves:
        latest = load_save(saves[0]["filename"])
        return latest.get("world_state", {})
    return {}


# ============ 启动 ============

if __name__ == "__main__":
    import uvicorn
    import socket
    
    # 自动检测端口
    def find_free_port():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('', 0))
            return s.getsockname()[1]
    
    port = find_free_port()
    
    # 保存端口
    port_file = Path("_api_port.txt")
    port_file.write_text(str(port))
    
    print(f"D&D 5e Engine API 启动于 http://localhost:{port}")
    print(f"API 文档: http://localhost:{port}/docs")
    
    uvicorn.run(app, host="0.0.0.0", port=port)
