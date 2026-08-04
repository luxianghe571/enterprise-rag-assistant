# -*- coding: utf-8 -*-
"""
快速测试脚本
功能：验证各模块是否正常工作（不启动Web界面）
使用方法：python test_assistant.py
"""

import os
import sys

# 将当前目录加入Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_database():
    """测试SQLite数据库模块"""
    print("=" * 50)
    print("测试1：SQLite数据库模块")
    print("=" * 50)
    try:
        from database import ChatHistoryDB

        # 创建数据库实例
        db = ChatHistoryDB("./db/test_chat_history.db")

        # 测试添加记录
        record_id = db.add_chat_record(
            session_id="test_session_001",
            user_question="你好，请介绍一下自己",
            ai_answer="你好！我是智能企业知识问答助手。",
            source_type="llm"
        )
        print(f"✅ 添加记录成功，记录ID: {record_id}")

        # 测试查询历史
        history = db.get_chat_history("test_session_001")
        print(f"✅ 查询历史成功，共 {len(history)} 条记录")

        # 测试获取所有会话
        sessions = db.get_all_sessions()
        print(f"✅ 获取会话列表成功，共 {len(sessions)} 个会话")

        # 测试获取最近提问
        recent = db.get_recent_questions(5)
        print(f"✅ 获取最近提问成功，共 {len(recent)} 条")

        # 清理测试数据
        db.delete_session("test_session_001")
        print("✅ 清理测试数据成功")

        print("🎉 数据库模块测试通过！\n")
        return True
    except Exception as e:
        print(f"❌ 数据库模块测试失败: {e}\n")
        return False


def test_custom_tools():
    """测试自定义工具"""
    print("=" * 50)
    print("测试2：自定义工具")
    print("=" * 50)
    try:
        from custom_tools import TimeQueryTool, MathCalculatorTool, get_all_tools

        # 测试获取所有工具
        tools = get_all_tools()
        print(f"✅ 获取工具列表成功，共 {len(tools)} 个工具")
        for tool in tools:
            print(f"   - {tool.name}: {tool.description[:50]}...")

        # 测试时间查询工具
        time_tool = TimeQueryTool()
        time_result = time_tool.invoke({"timezone": "Asia/Shanghai"})
        print(f"\n✅ 时间查询工具测试成功")
        print(f"   返回结果: {time_result[:80]}...")

        # 测试数学计算器工具
        math_tool = MathCalculatorTool()
        math_result = math_tool.invoke({"expression": "2 + 3 * 4"})
        print(f"\n✅ 数学计算器工具测试成功")
        print(f"   计算 '2 + 3 * 4': {math_result}")

        # 测试更多计算
        math_result2 = math_tool.invoke({"expression": "(10 + 5) * 3"})
        print(f"   计算 '(10 + 5) * 3': {math_result2}")

        math_result3 = math_tool.invoke({"expression": "100 / 4"})
        print(f"   计算 '100 / 4': {math_result3}")

        print("\n🎉 自定义工具测试通过！\n")
        return True
    except Exception as e:
        print(f"❌ 自定义工具测试失败: {e}\n")
        return False


def test_memory():
    """测试对话记忆模块"""
    print("=" * 50)
    print("测试3：对话记忆管理")
    print("=" * 50)
    try:
        from memory import InMemoryChatHistory, SessionMemoryManager, get_memory_manager

        # 测试内存对话历史
        history = InMemoryChatHistory(max_messages=10)
        history.add_user_message("你好")
        history.add_ai_message("你好！有什么可以帮助你的吗？")
        history.add_user_message("今天天气怎么样？")
        history.add_ai_message("今天天气晴朗，温度适宜。")

        print(f"✅ 内存对话历史创建成功，共 {len(history.messages)} 条消息")

        # 测试格式化输出
        formatted = history.format_for_prompt()
        print(f"✅ 格式化对话历史成功:\n{formatted}")

        # 测试会话管理器
        manager = get_memory_manager(max_messages_per_session=20)
        manager.add_user_message("session1", "会话1的问题")
        manager.add_ai_message("session1", "会话1的回答")
        manager.add_user_message("session2", "会话2的问题")
        manager.add_ai_message("session2", "会话2的回答")

        sessions = manager.get_all_sessions()
        print(f"\n✅ 会话管理器测试成功，共 {len(sessions)} 个会话")

        # 测试清空会话
        manager.clear_session("session1")
        session1_history = manager.get_session_history("session1")
        print(f"✅ 清空会话后，session1消息数: {len(session1_history.messages)}")

        print("\n🎉 对话记忆模块测试通过！\n")
        return True
    except Exception as e:
        print(f"❌ 对话记忆模块测试失败: {e}\n")
        return False


def test_document_processor():
    """测试文档处理器"""
    print("=" * 50)
    print("测试4：文档处理器")
    print("=" * 50)
    try:
        from vector_store import DocumentProcessor

        # 创建测试文档
        test_file = "./data/test_sample.txt"
        os.makedirs("./data", exist_ok=True)
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("""员工手册 - 考勤制度

第一章 总则
为规范公司考勤管理，维护正常工作秩序，特制定本制度。

第二章 工作时间
第一条 公司实行标准工时制，每周工作五天，每日工作八小时。
第二条 工作时间为：上午 9:00-12:00，下午 13:30-18:00。
第三条 午休时间为 12:00-13:30。

第三章 考勤打卡
第四条 员工须每日按时打卡，上下班各打卡一次。
第五条 迟到早退定义：超出规定时间30分钟以内为迟到，提前30分钟以内下班为早退。
第六条 旷工定义：迟到或早退超过30分钟，或无故缺勤的，视为旷工。

第四章 请假制度
第七条 员工请假须提前申请，经批准后方可休假。
第八条 病假需提供医院证明，事假需提前一天申请。
第九条 年假根据工作年限计算，工作满一年可享受5天年假。
""")

        # 测试文档加载
        processor = DocumentProcessor(chunk_size=200, chunk_overlap=20)
        documents = processor.load_document(test_file)
        print(f"✅ 文档加载成功，共 {len(documents)} 页/段")

        # 测试文档分割
        chunks = processor.split_documents(documents)
        print(f"✅ 文档分割成功，共 {len(chunks)} 个块")
        for i, chunk in enumerate(chunks[:3]):
            print(f"   块{i+1}: {chunk.page_content[:60]}...")

        # 清理测试文件
        os.remove(test_file)

        print("\n🎉 文档处理器测试通过！\n")
        return True
    except Exception as e:
        print(f"❌ 文档处理器测试失败: {e}\n")
        return False


def main():
    """主函数：依次运行所有测试"""
    print("\n")
    print("🚀 智能企业知识问答助手 - 模块测试")
    print("=" * 50)

    results = {}

    # 运行各项测试
    results["database"] = test_database()
    results["custom_tools"] = test_custom_tools()
    results["memory"] = test_memory()
    results["document_processor"] = test_document_processor()

    # 汇总结果
    print("=" * 50)
    print("📊 测试结果汇总")
    print("=" * 50)
    passed = sum(1 for v in results.values() if v)
    total = len(results)

    test_names = {
        "database": "SQLite数据库模块",
        "custom_tools": "自定义工具模块",
        "memory": "对话记忆模块",
        "document_processor": "文档处理器模块",
    }

    for key, name in test_names.items():
        status = "✅ 通过" if results[key] else "❌ 失败"
        print(f"  {name}: {status}")

    print(f"\n总计: {passed}/{total} 项测试通过")

    if passed == total:
        print("\n🎉 所有基础模块测试通过！")
        print("💡 接下来可以配置OpenAI API Key，然后运行完整的RAG助手测试。")
        print("   启动Web界面命令: streamlit run app.py")
    else:
        print("\n⚠️  部分测试未通过，请检查相关模块。")

    # 清理测试数据库
    test_db_path = "./db/test_chat_history.db"
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
