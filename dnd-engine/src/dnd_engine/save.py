"""D&D 5e Engine — 存档系统模块。"""

import json
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path


def get_save_dir() -> Path:
    """获取存档目录。"""
    save_dir = Path("saves")
    save_dir.mkdir(exist_ok=True)
    return save_dir


def make_character_template() -> Dict[str, Any]:
    """生成角色模板。"""
    return {
        "name": "",
        "race": "",
        "class": "",
        "level": 1,
        "hp": 0,
        "max_hp": 0,
        "temp_hp": 0,
        "ac": 10,
        "speed": 30,
        "stats": {
            "strength": 10,
            "dexterity": 10,
            "constitution": 10,
            "intelligence": 10,
            "wisdom": 10,
            "charisma": 10
        },
        "modifiers": {
            "strength": 0,
            "dexterity": 0,
            "constitution": 0,
            "intelligence": 0,
            "wisdom": 0,
            "charisma": 0
        },
        "proficiencies": [],
        "skills": {},
        "saves": {},
        "attacks": [],
        "inventory": [],
        "spells": [],
        "conditions": [],
        "death_saves": {"successes": 0, "failures": 0},
        "hit_dice": {"total": 1, "remaining": 1},
        "exhaustion": 0,
        "inspiration": False,
        "proficiency_bonus": 2
    }


def make_save_template() -> Dict[str, Any]:
    """生成存档模板。"""
    return {
        "version": "1.0.0",
        "timestamp": "",
        "campaign_name": "",
        "current_chapter": 1,
        "party": [],
        "world_state": {
            "location": "",
            "time_of_day": "",
            "weather": "",
            "active_quests": [],
            "completed_quests": [],
            "known_npcs": [],
            "inventory": []
        },
        "scene_cache": {},
        "combat_state": None,
        "flags": {}
    }


def make_quest_template() -> Dict[str, Any]:
    """生成任务模板。"""
    return {
        "id": "",
        "title": "",
        "description": "",
        "status": "active",  # active, completed, failed
        "objectives": [],
        "rewards": {},
        "start_chapter": 1,
        "end_chapter": None
    }


def write_save(data: Dict[str, Any], filename: Optional[str] = None) -> str:
    """
    写入存档文件。
    
    Args:
        data: 存档数据
        filename: 文件名（可选，默认自动生成）
    
    Returns:
        存档文件路径
    """
    save_dir = get_save_dir()
    
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"save_{timestamp}.json"
    
    filepath = save_dir / filename
    
    # 添加时间戳
    data["timestamp"] = datetime.now().isoformat()
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return str(filepath)


def load_save(filename: str) -> Dict[str, Any]:
    """
    读取存档文件。
    
    Args:
        filename: 文件名
    
    Returns:
        存档数据
    
    Raises:
        FileNotFoundError: 存档不存在
    """
    save_dir = get_save_dir()
    filepath = save_dir / filename
    
    if not filepath.exists():
        raise FileNotFoundError(f"存档不存在: {filename}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def list_saves() -> List[Dict[str, str]]:
    """
    列出所有存档。
    
    Returns:
        存档信息列表 [{"filename": "...", "timestamp": "...", "campaign": "..."}]
    """
    save_dir = get_save_dir()
    saves = []
    
    for filepath in save_dir.glob("save_*.json"):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            saves.append({
                "filename": filepath.name,
                "timestamp": data.get("timestamp", "未知"),
                "campaign": data.get("campaign_name", "未知"),
                "chapter": data.get("current_chapter", 1)
            })
        except (json.JSONDecodeError, KeyError):
            continue
    
    # 按时间排序
    saves.sort(key=lambda x: x["timestamp"], reverse=True)
    return saves


def write_live_party(characters: List[Dict[str, Any]]) -> str:
    """写入实时角色状态。"""
    filepath = Path("live_party.json")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump({"characters": characters}, f, ensure_ascii=False, indent=2)
    
    return str(filepath)


def load_live_party() -> List[Dict[str, Any]]:
    """读取实时角色状态。"""
    filepath = Path("live_party.json")
    
    if not filepath.exists():
        return []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data.get("characters", [])


def write_combat_state(state: Dict[str, Any]) -> str:
    """写入战斗状态。"""
    filepath = Path("combat_state.json")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    
    return str(filepath)


def load_combat_state() -> Optional[Dict[str, Any]]:
    """读取战斗状态。"""
    filepath = Path("combat_state.json")
    
    if not filepath.exists():
        return None
    
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_scene_cache(scene_id: str, data: Dict[str, Any]) -> str:
    """写入场景缓存。"""
    filepath = Path(f"_scene_cache_{scene_id}.json")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return str(filepath)


def load_scene_cache(scene_id: str) -> Optional[Dict[str, Any]]:
    """读取场景缓存。"""
    filepath = Path(f"_scene_cache_{scene_id}.json")
    
    if not filepath.exists():
        return None
    
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)
