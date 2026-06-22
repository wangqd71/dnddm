# D&D 5e AI 地下城主引擎

基于 **2024版 D&D 5e 规则** 的 AI 地下城主系统。纯对话交互，无需专用客户端。

**城主人格**：明萨拉·班瑞（Minthara Baenre）——守序邪恶卓尔圣武士，前魔索布莱城贵族。语气霸道、果断、直接，但绝不放水作弊。

---

## 三层架构

```
┌─────────────────────────────────────────────┐
│  LLM 层：dnd-dm Skill                       │
│  叙事生成、NPC 对话、场景描述、行为红线       │
├─────────────────────────────────────────────┤
│  API 层：dnd-api (FastAPI)                   │
│  30 个 HTTP 端点 + CLI 命令行工具            │
├─────────────────────────────────────────────┤
│  引擎层：dnd-engine                          │
│  骰子、战斗、存档、世界状态、SRD 搜索        │
└─────────────────────────────────────────────┘
```

---

## 快速开始

### 方式一：直接运行 exe（推荐）

下载 `DND_DM_Chatbot.exe`，双击即可运行。

```bash
DND_DM_Chatbot.exe
```

### 方式二：从源码运行

```bash
# 安装依赖
pip install fastapi uvicorn pydantic

# 运行聊天机器人
python dnd_dm_chatbot.py
```

### 方式三：安装引擎包

```bash
cd dnd-engine
pip install -e .

# 使用 CLI
dnd-engine init      # 初始化工作目录
dnd-engine verify    # 校验环境
dnd-engine server    # 启动 API 服务
```

---

## 功能特性

### 聊天机器人命令

| 命令 | 功能 |
|------|------|
| `/help` | 显示帮助 |
| `/start` | 开始新冒险 |
| `/roll 2d6+3` | 掷骰子 |
| `/check athletics 15` | 技能检定 |
| `/attack 5 13 1d8` | 攻击判定 |
| `/create` | 创建角色 |
| `/party` | 查看队伍状态 |
| `/save 名称` | 存档 |
| `/load 名称` | 读档 |
| `/rest short/long` | 短休/长休 |
| `/quit` | 退出 |

直接输入文字进行角色扮演互动，DM 会自动回应。

### 引擎核心功能

- **骰子系统**：支持 NdS+M 格式、优势/劣势骰、4d6取高3
- **战斗系统**：命中判定、伤害结算、暴击、状态效果
- **角色管理**：7属性、技能检定、豁免检定、升级
- **存档系统**：JSON 格式存档、场景缓存、世界状态持久化
- **队伍管理**：短休/长休结算、XP 计算、实时状态追踪

### API 端点（30个）

| 接口 | 功能 |
|------|------|
| `POST /api/roll` | 骰子表达式求值 |
| `POST /api/combat/check-hit` | 命中判定 |
| `POST /api/combat/calc-damage` | 伤害结算 |
| `POST /api/combat/skill-check` | 技能检定 |
| `POST /api/party/character` | 创建角色 |
| `GET /api/party/live` | 实时角色状态 |
| `GET /api/saves/list` | 存档列表 |
| `POST /api/saves/write` | 写入存档 |
| `GET /api/system/verify` | 系统校验 |

---

## 项目结构

```
dnddm/
├── dnd_dm_chatbot.py          # 聊天机器人主程序
├── DND_DM_Chatbot.spec        # PyInstaller 打包配置
├── SKILL.md                   # 技能定义文档
├── _meta.json                 # 元数据配置
├── party-sheet.html           # 队伍状态查看器
├── references/
│   ├── DM_RULES.md            # 26条运行规则（6层架构）
│   ├── IDENTITY.md            # DM 人格定义
│   ├── SOUL.md                # DM 灵魂定义
│   ├── DM_DEV_GUIDE.md        # 开发指南
│   ├── DM_REFERENCE.md        # DM 行为参考
│   ├── CHARACTER_CREATION.md  # 角色创建模板
│   └── COMBAT_TEMPLATE.md     # 战斗模板
├── dnd-engine/
│   ├── src/dnd_engine/        # 引擎层 Python 包
│   │   ├── dice.py            # 骰子计算
│   │   ├── combat.py          # 战斗系统
│   │   ├── party.py           # 队伍管理
│   │   ├── save.py            # 存档系统
│   │   └── cli.py             # CLI 命令行
│   ├── api/server.py          # FastAPI 服务器
│   ├── tests/test_engine.py   # 测试套件（32项）
│   └── pyproject.toml         # 项目配置
├── items/common_items.md      # 物品模板
├── modules/                   # 冒险模组
├── saves/                     # 存档目录
└── dist/
    └── DND_DM_Chatbot.exe     # 可执行文件
```

---

## 冒险模组

支持 D&D 5e 官方模组，数据来源：https://5e.kiwee.top/adventures.html

已测试模组：
- **Lost Mine of Phandelver**（凡戴尔的失落矿坑）- 1-5级入门模组
- **Hoard of the Dragon Queen**（龙后的宝山）- 1-7级
- **Princes of the Apocalypse**（毁灭亲王）- 1-15级

---

## 规则参考

- D&D 5e 规则书：https://5e.kiwee.top/books.html
- D&D 5e 冒险模组：https://5e.kiwee.top/adventures.html
- 参考技能：https://clawhub.ai/ackiles/dnd-dm-skill

---

## 测试

```bash
# 运行引擎测试
cd dnd-engine
pytest tests/ -v

# 运行端到端验证
python tests/verify_e2e.py
```

测试结果：32/32 单元测试通过，10/10 API 端点通过。

---

## 构建 exe

```bash
pip install pyinstaller

pyinstaller --onefile --name "DND_DM_Chatbot" \
  --add-data "dnd-engine/src/dnd_engine;dnd_engine" \
  --hidden-import dnd_engine \
  --hidden-import dnd_engine.dice \
  --hidden-import dnd_engine.combat \
  --hidden-import dnd_engine.party \
  --hidden-import dnd_engine.save \
  --console dnd_dm_chatbot.py
```

---

## 许可证

MIT-0

---

## 致谢

- [5etools](https://5e.kiwee.top/) - D&D 5e 规则数据
- [ClawHub](https://clawhub.ai/ackiles/dnd-dm-skill) - DM Skill 参考
- [OpenClaw](https://openclaw.ai) - Agent 生态系统
