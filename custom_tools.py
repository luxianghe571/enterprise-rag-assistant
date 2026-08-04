# -*- coding: utf-8 -*-
"""
自定义Agent工具模块
功能：提供实时时间查询工具、简易数学计算器工具等自定义工具
所有工具遵循LangChain Tool规范，可被Agent自主调用
"""

import re
from datetime import datetime
from typing import Optional, Type
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


# ==================== 实时时间查询工具 ====================

class TimeQueryInput(BaseModel):
    """时间查询工具的输入参数模型"""
    timezone: Optional[str] = Field(
        default="Asia/Shanghai",
        description="时区，默认为Asia/Shanghai（北京时间）"
    )


class TimeQueryTool(BaseTool):
    """
    实时时间查询工具
    功能：查询当前日期和时间
    使用场景：当用户询问当前时间、日期、星期几等时间相关问题时使用
    """
    name: str = "time_query"
    description: str = (
        "查询当前实时日期和时间的工具。"
        "当用户询问'现在几点'、'今天几号'、'今天星期几'、'当前时间'等与时间相关的问题时，"
        "请使用此工具获取准确的当前时间信息。"
    )
    args_schema: Type[BaseModel] = TimeQueryInput

    def _run(self, timezone: str = "Asia/Shanghai") -> str:
        """
        执行时间查询
        :param timezone: 时区
        :return: 格式化的时间字符串
        """
        try:
            # 获取当前时间
            now = datetime.now()

            # 格式化时间信息
            weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
            weekday = weekdays[now.weekday()]

            time_info = {
                "current_time": now.strftime("%Y-%m-%d %H:%M:%S"),
                "date": now.strftime("%Y年%m月%d日"),
                "time": now.strftime("%H时%M分%S秒"),
                "weekday": weekday,
                "timezone": timezone
            }

            result = (
                f"当前时间信息：\n"
                f"- 完整时间：{time_info['current_time']}\n"
                f"- 日期：{time_info['date']}\n"
                f"- 星期：{time_info['weekday']}\n"
                f"- 时区：{time_info['timezone']}"
            )
            return result

        except Exception as e:
            return f"查询时间时出错：{str(e)}"

    async def _arun(self, timezone: str = "Asia/Shanghai") -> str:
        """异步版本（此处同步实现即可）"""
        return self._run(timezone)


# ==================== 简易数学计算器工具 ====================

class MathCalculatorInput(BaseModel):
    """数学计算器工具的输入参数模型"""
    expression: str = Field(
        ...,
        description="需要计算的数学表达式，例如：'2 + 3 * 4'、'100 / 5'、'(10 + 5) * 3'"
    )


class MathCalculatorTool(BaseTool):
    """
    简易数学计算器工具
    功能：执行基本的数学运算（加、减、乘、除、括号等）
    使用场景：当用户提出数学计算问题时使用，如算术运算、简单代数计算等
    """
    name: str = "math_calculator"
    description: str = (
        "简易数学计算器工具，支持基本的数学运算。"
        "当用户提出数学计算问题（如加减乘除、带括号的运算等）时，请使用此工具进行计算。"
        "支持的运算：加法(+)、减法(-)、乘法(*)、除法(/)、括号运算、幂运算(**)等。"
        "输入应为纯数学表达式，例如：'2 + 3'、'10 * (5 + 3)'、'100 / 4'、'2 ** 10'"
    )
    args_schema: Type[BaseModel] = MathCalculatorInput

    def _run(self, expression: str) -> str:
        """
        执行数学计算
        :param expression: 数学表达式
        :return: 计算结果
        """
        try:
            # 安全过滤：只允许数字、运算符、括号和空格
            # 防止恶意代码注入
            allowed_pattern = r'^[\d+\-*/().\s%**]+$'
            if not re.match(allowed_pattern, expression):
                return (
                    f"计算失败：表达式包含不允许的字符。\n"
                    f"仅支持数字和以下运算符：+、-、*、/、(、)、**、%\n"
                    f"您输入的表达式：{expression}"
                )

            # 计算表达式
            result = eval(expression, {"__builtins__": {}}, {})

            # 格式化输出
            if isinstance(result, float) and result == int(result):
                result_str = str(int(result))
            else:
                result_str = str(result)

            return f"计算结果：{expression} = {result_str}"

        except ZeroDivisionError:
            return "计算错误：除数不能为零"
        except SyntaxError:
            return f"计算错误：表达式语法不正确，请检查表达式格式。\n输入：{expression}"
        except Exception as e:
            return f"计算出错：{str(e)}"

    async def _arun(self, expression: str) -> str:
        """异步版本"""
        return self._run(expression)


# ==================== 工具工厂函数 ====================

def get_all_tools() -> list:
    """
    获取所有可用的自定义工具列表
    :return: 工具对象列表
    """
    return [
        TimeQueryTool(),
        MathCalculatorTool()
    ]


def get_tool_by_name(tool_name: str) -> Optional[BaseTool]:
    """
    根据工具名称获取工具对象
    :param tool_name: 工具名称
    :return: 工具对象，未找到返回None
    """
    tools = get_all_tools()
    for tool in tools:
        if tool.name == tool_name:
            return tool
    return None
