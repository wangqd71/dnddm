"""D&D 5e Engine — CLI 命令行工具。"""

import sys
import argparse
import json
from pathlib import Path


def cmd_init(args):
    """初始化工作目录。"""
    dirs = ["saves", "rules", "modules"]
    created = []
    
    for dir_name in dirs:
        dir_path = Path(dir_name)
        if not dir_path.exists():
            dir_path.mkdir(exist_ok=True)
            created.append(dir_name)
            print(f"✓ 创建目录: {dir_name}/")
        else:
            print(f"○ 目录已存在: {dir_name}/")
    
    # 初始化空存档
    sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
    from dnd_engine.save import make_save_template, write_save, list_saves
    
    if not list_saves():
        save_data = make_save_template()
        save_data["campaign_name"] = "新冒险"
        filepath = write_save(save_data, "save_initial.json")
        created.append("初始存档")
        print(f"✓ 创建初始存档: {filepath}")
    
    # 创建 live_party.json
    party_file = Path("live_party.json")
    if not party_file.exists():
        party_file.write_text('{"characters": []}', encoding='utf-8')
        created.append("live_party.json")
        print(f"✓ 创建: live_party.json")
    
    print(f"\n✅ 初始化完成！共创建 {len(created)} 个项目。")
    print("\n下一步：")
    print("1. 将规则书放入 rules/ 目录")
    print("2. 将模组文件放入 modules/ 目录")
    print("3. 启动 API 服务：python dnd-engine/api/server.py")
    print("4. 运行 /verify 校验环境")


def cmd_verify(args):
    """校验环境。"""
    print("🔍 校验环境...\n")
    
    checks = []
    
    # 检查引擎
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
        import dnd_engine
        checks.append(("引擎导入", "✅", f"版本 {dnd_engine.__version__}"))
    except Exception as e:
        checks.append(("引擎导入", "❌", str(e)))
    
    # 检查目录
    for dir_name in ["saves", "rules", "modules"]:
        dir_path = Path(dir_name)
        if dir_path.exists():
            count = len(list(dir_path.glob("*")))
            checks.append((f"{dir_name}/ 目录", "✅", f"{count} 个文件"))
        else:
            checks.append((f"{dir_name}/ 目录", "⚠️", "不存在"))
    
    # 检查存档
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
        from dnd_engine.save import list_saves
        saves = list_saves()
        checks.append(("存档系统", "✅", f"{len(saves)} 个存档"))
    except Exception as e:
        checks.append(("存档系统", "❌", str(e)))
    
    # 检查角色文件
    party_file = Path("live_party.json")
    if party_file.exists():
        try:
            with open(party_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            char_count = len(data.get("characters", []))
            checks.append(("角色文件", "✅", f"{char_count} 个角色"))
        except Exception as e:
            checks.append(("角色文件", "❌", str(e)))
    else:
        checks.append(("角色文件", "⚠️", "不存在"))
    
    # 输出结果
    for name, status, detail in checks:
        print(f"{status} {name}: {detail}")
    
    # 总结
    all_ok = all(status == "✅" for _, status, _ in checks)
    print(f"\n{'✅ 环境校验通过！' if all_ok else '⚠️ 存在问题，请检查上述项目'}")


def cmd_server(args):
    """启动API服务。"""
    import socket
    
    # 自动检测端口
    def find_free_port():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('', 0))
            return s.getsockname()[1]
    
    port = args.port if args.port != "auto" else find_free_port()
    port = int(port)
    
    # 保存端口
    port_file = Path("_api_port.txt")
    port_file.write_text(str(port))
    
    print(f"🚀 D&D 5e Engine API 启动于 http://localhost:{port}")
    print(f"📖 API 文档: http://localhost:{port}/docs")
    print(f"按 Ctrl+C 停止服务\n")
    
    import uvicorn
    sys.path.insert(0, str(Path(__file__).parent / "api"))
    from server import app
    
    uvicorn.run(app, host="0.0.0.0", port=port)


def main():
    parser = argparse.ArgumentParser(
        description="D&D 5e Engine CLI 工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  dnd-engine init          初始化工作目录
  dnd-engine verify        校验环境
  dnd-engine server        启动API服务
  dnd-engine server --port 8080  指定端口启动
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # init 命令
    subparsers.add_parser("init", help="初始化工作目录")
    
    # verify 命令
    subparsers.add_parser("verify", help="校验环境")
    
    # server 命令
    server_parser = subparsers.add_parser("server", help="启动API服务")
    server_parser.add_argument(
        "--port", 
        default="auto",
        help="端口号（默认：自动检测）"
    )
    
    args = parser.parse_args()
    
    if args.command == "init":
        cmd_init(args)
    elif args.command == "verify":
        cmd_verify(args)
    elif args.command == "server":
        cmd_server(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
