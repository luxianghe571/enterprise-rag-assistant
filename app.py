# -*- coding: utf-8 -*-
"""
Streamlit Web界面模块 - 高级毛玻璃拟态风格
设计理念：深空渐变背景 + 浮动光晕 + 磨砂玻璃层级 + 精致微交互
"""

import os
import sys
import uuid
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rag_assistant import RAGAssistant


st.set_page_config(
    page_title="智能企业知识问答助手",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)


def inject_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@600;700&family=Noto+Sans+SC:wght@300;400;500;600&display=swap');
    
    :root {
        --glass-bg: rgba(255, 255, 255, 0.08);
        --glass-bg-strong: rgba(255, 255, 255, 0.12);
        --glass-border: rgba(255, 255, 255, 0.18);
        --glass-border-strong: rgba(255, 255, 255, 0.28);
        --text-primary: rgba(255, 255, 255, 0.95);
        --text-secondary: rgba(255, 255, 255, 0.65);
        --text-tertiary: rgba(255, 255, 255, 0.45);
        --accent: #a78bfa;
        --accent-glow: rgba(167, 139, 250, 0.4);
    }
    
    * {
        font-family: 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* ===== 背景：深空渐变 + 浮动光晕 ===== */
    .stApp {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
        min-height: 100vh;
        position: relative;
        overflow: hidden;
    }
    
    .stApp::before {
        content: '';
        position: fixed;
        top: -20%;
        left: -10%;
        width: 500px;
        height: 500px;
        background: radial-gradient(circle, rgba(139, 92, 246, 0.35) 0%, transparent 70%);
        border-radius: 50%;
        filter: blur(60px);
        animation: float1 12s ease-in-out infinite;
        pointer-events: none;
        z-index: 0;
    }
    
    .stApp::after {
        content: '';
        position: fixed;
        bottom: -15%;
        right: -5%;
        width: 600px;
        height: 600px;
        background: radial-gradient(circle, rgba(59, 130, 246, 0.3) 0%, transparent 70%);
        border-radius: 50%;
        filter: blur(80px);
        animation: float2 15s ease-in-out infinite;
        pointer-events: none;
        z-index: 0;
    }
    
    @keyframes float1 {
        0%, 100% { transform: translate(0, 0) scale(1); }
        50% { transform: translate(40px, 30px) scale(1.1); }
    }
    
    @keyframes float2 {
        0%, 100% { transform: translate(0, 0) scale(1); }
        50% { transform: translate(-30px, -40px) scale(1.15); }
    }
    
    /* 噪点纹理 */
    [data-testid="stAppViewContainer"] > .main {
        position: relative;
        z-index: 1;
    }
    
    [data-testid="stAppViewContainer"] > .main::before {
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
        opacity: 0.04;
        pointer-events: none;
        z-index: 0;
    }
    
    /* ===== 侧边栏：深玻璃 ===== */
    [data-testid="stSidebar"] {
        background: rgba(15, 12, 41, 0.6) !important;
        backdrop-filter: blur(24px) saturate(180%);
        -webkit-backdrop-filter: blur(24px) saturate(180%);
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
        box-shadow: 4px 0 40px rgba(0, 0, 0, 0.3);
    }
    
    [data-testid="stSidebar"] .stMarkdown {
        color: var(--text-primary) !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: var(--text-tertiary) !important;
    }
    
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] h4 {
        color: var(--text-primary) !important;
        font-weight: 600 !important;
        letter-spacing: 0.3px;
    }
    
    /* ===== 主区域 ===== */
    .main .stMarkdown {
        color: var(--text-primary);
    }
    
    .main h1, .main h2, .main h3, .main h4 {
        color: var(--text-primary) !important;
        font-weight: 600 !important;
    }
    
    /* ===== Metric 卡片 ===== */
    [data-testid="stMetricValue"] {
        color: var(--text-primary) !important;
        font-size: 1.6rem !important;
        font-weight: 700 !important;
        font-family: 'Noto Serif SC', serif;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-secondary) !important;
        font-size: 0.8rem !important;
    }
    [data-testid="stMetric"] {
        background: var(--glass-bg);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--glass-border);
        border-radius: 16px;
        padding: 14px 18px;
        margin: 6px 0;
        position: relative;
        overflow: hidden;
    }
    
    [data-testid="stMetric"]::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
    }
    
    /* ===== 输入框 ===== */
    [data-testid="stTextInputRootElement"] {
        background: var(--glass-bg) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 14px !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    
    [data-testid="stTextInputRootElement"]:focus-within {
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 4px var(--accent-glow), 0 0 20px rgba(167, 139, 250, 0.15) !important;
        background: var(--glass-bg-strong) !important;
    }
    
    [data-testid="stTextInputRootElement"] input {
        background: transparent !important;
        color: var(--text-primary) !important;
        padding: 14px 18px !important;
        font-size: 0.95rem !important;
    }
    
    [data-testid="stTextInputRootElement"] input::placeholder {
        color: var(--text-tertiary) !important;
    }
    
    [data-testid="stTextInputRootElement"] > div {
        background: transparent !important;
    }
    
    /* ===== 按钮 ===== */
    .stButton > button,
    .stFormSubmitButton > button {
        background: linear-gradient(135deg, rgba(167, 139, 250, 0.25) 0%, rgba(99, 102, 241, 0.25) 100%) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        color: var(--text-primary) !important;
        border: 1px solid rgba(167, 139, 250, 0.35) !important;
        border-radius: 14px !important;
        font-weight: 500 !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15) !important;
        letter-spacing: 0.3px;
    }
    
    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        background: linear-gradient(135deg, rgba(167, 139, 250, 0.4) 0%, rgba(99, 102, 241, 0.4) 100%) !important;
        box-shadow: 0 8px 28px rgba(167, 139, 250, 0.25), 0 4px 12px rgba(0, 0, 0, 0.2) !important;
        transform: translateY(-2px) !important;
        border-color: rgba(167, 139, 250, 0.55) !important;
    }
    
    .stButton > button:active,
    .stFormSubmitButton > button:active {
        transform: translateY(0) scale(0.98) !important;
    }
    
    /* ===== 上传组件 ===== */
    [data-testid="stFileUploader"] {
        background: var(--glass-bg) !important;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px dashed var(--glass-border) !important;
        border-radius: 14px !important;
        color: var(--text-primary) !important;
        transition: all 0.3s ease;
        padding: 8px;
    }
    
    [data-testid="stFileUploader"]:hover {
        background: var(--glass-bg-strong) !important;
        border-color: var(--accent) !important;
        border-style: solid !important;
    }
    
    [data-testid="stFileUploader"] section {
        background: transparent !important;
        color: var(--text-secondary) !important;
    }
    
    [data-testid="stFileUploader"] section small {
        color: var(--text-tertiary) !important;
    }
    
    [data-testid="stFileUploader"] button {
        background: linear-gradient(135deg, rgba(167, 139, 250, 0.25) 0%, rgba(99, 102, 241, 0.25) 100%) !important;
        color: var(--text-primary) !important;
        border: 1px solid rgba(167, 139, 250, 0.35) !important;
        border-radius: 10px !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
    }
    
    [data-testid="stFileUploader"] button:hover {
        background: linear-gradient(135deg, rgba(167, 139, 250, 0.4) 0%, rgba(99, 102, 241, 0.4) 100%) !important;
        border-color: rgba(167, 139, 250, 0.55) !important;
    }
    
    [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] {
        color: var(--text-secondary) !important;
    }
    
    [data-testid="stFileUploaderFileName"] {
        color: var(--text-primary) !important;
    }
    
    /* ===== Info 提示框 ===== */
    .stAlert {
        background: var(--glass-bg) !important;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--glass-border) !important;
        color: var(--text-primary) !important;
        border-radius: 14px !important;
    }
    
    .stAlert [data-testid="stAlertContentInfo"] {
        color: var(--text-primary) !important;
    }
    
    .stAlert [data-testid="stAlertContentSuccess"] {
        color: #86efac !important;
    }
    
    .stAlert [data-testid="stAlertContentError"] {
        color: #fca5a5 !important;
    }
    
    .stAlert [data-testid="stAlertContentWarning"] {
        color: #fcd34d !important;
    }
    
    /* ===== 分隔线 ===== */
    hr {
        border-color: rgba(255, 255, 255, 0.06) !important;
        margin: 1rem 0 !important;
    }
    
    /* ===== 聊天消息 ===== */
    .chat-row {
        display: flex;
        margin: 18px 0;
        width: 100%;
        box-sizing: border-box;
        padding: 0 8px;
        animation: messageIn 0.5s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    @keyframes messageIn {
        from {
            opacity: 0;
            transform: translateY(12px) scale(0.98);
        }
        to {
            opacity: 1;
            transform: translateY(0) scale(1);
        }
    }
    
    .chat-row.user {
        justify-content: flex-end;
    }
    
    .chat-row.assistant {
        justify-content: flex-start;
    }
    
    .chat-user {
        background: linear-gradient(135deg, rgba(167, 139, 250, 0.35) 0%, rgba(99, 102, 241, 0.35) 100%);
        backdrop-filter: blur(12px) saturate(180%);
        -webkit-backdrop-filter: blur(12px) saturate(180%);
        color: #ffffff;
        padding: 14px 20px;
        border-radius: 22px 22px 6px 22px;
        max-width: 62%;
        line-height: 1.75;
        font-size: 0.95rem;
        word-wrap: break-word;
        word-break: break-word;
        border: 1px solid rgba(167, 139, 250, 0.35);
        box-shadow: 0 4px 20px rgba(167, 139, 250, 0.15), 0 2px 8px rgba(0, 0, 0, 0.15);
        position: relative;
    }
    
    .chat-user::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.35), transparent);
        border-radius: 22px 22px 0 0;
    }
    
    .chat-assistant {
        background: rgba(15, 12, 41, 0.6);
        backdrop-filter: blur(20px) saturate(180%);
        -webkit-backdrop-filter: blur(20px) saturate(180%);
        color: var(--text-primary);
        padding: 16px 22px;
        border-radius: 22px 22px 22px 6px;
        max-width: 72%;
        border: 1px solid rgba(255, 255, 255, 0.08);
        line-height: 1.75;
        font-size: 0.95rem;
        word-wrap: break-word;
        word-break: break-word;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.2);
        position: relative;
    }
    
    .chat-assistant::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
        border-radius: 22px 22px 0 0;
    }
    
    .chat-source {
        font-size: 0.72rem;
        color: var(--text-tertiary);
        margin-top: 10px;
        font-weight: 500;
        letter-spacing: 0.5px;
        padding-top: 8px;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        text-transform: uppercase;
    }
    
    /* ===== 空状态 ===== */
    .empty-state {
        text-align: center;
        padding: 5rem 2rem;
        color: var(--text-primary);
        animation: fadeUp 0.9s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    @keyframes fadeUp {
        from {
            opacity: 0;
            transform: translateY(24px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .empty-state-icon {
        font-size: 4.5rem;
        margin-bottom: 1.2rem;
        animation: float 4s ease-in-out infinite;
        display: inline-block;
        filter: drop-shadow(0 0 30px rgba(167, 139, 250, 0.3));
    }
    
    @keyframes float {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-12px); }
    }
    
    .empty-state-title {
        font-size: 1.5rem;
        font-weight: 600;
        margin-bottom: 0.6rem;
        font-family: 'Noto Serif SC', serif;
        letter-spacing: 1px;
    }
    
    .empty-state-desc {
        color: var(--text-secondary);
        font-size: 0.95rem;
        line-height: 1.8;
    }
    
    /* ===== 滚动条 ===== */
    ::-webkit-scrollbar {
        width: 5px;
        height: 5px;
    }
    
    ::-webkit-scrollbar-track {
        background: transparent;
    }
    
    ::-webkit-scrollbar-thumb {
        background: rgba(255, 255, 255, 0.15);
        border-radius: 3px;
        transition: background 0.3s ease;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(255, 255, 255, 0.28);
    }
    
    /* ===== 隐藏默认元素 ===== */
    #MainMenu {
        visibility: hidden;
    }
    
    footer {
        visibility: hidden;
    }
    
    /* 隐藏顶部工具栏 */
    [data-testid="stToolbar"] {
        display: none !important;
    }
    
    /* 隐藏顶部空白区域 */
    [data-testid="stHeader"] {
        background: transparent !important;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    }
    
    /* ===== 侧边栏标题 ===== */
    .sidebar-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 4px;
        display: flex;
        align-items: center;
        gap: 12px;
        font-family: 'Noto Serif SC', serif;
        letter-spacing: 1px;
    }
    
    .sidebar-subtitle {
        font-size: 0.78rem;
        color: var(--text-tertiary);
        margin-bottom: 1.2rem;
        letter-spacing: 0.5px;
    }
    
    .sidebar-section-title {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--text-secondary);
        margin-bottom: 10px;
        letter-spacing: 2px;
        text-transform: uppercase;
    }
    
    /* ===== 工具卡片 ===== */
    .tool-card {
        background: var(--glass-bg);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--glass-border);
        border-radius: 14px;
        padding: 14px 10px;
        text-align: center;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .tool-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
    }
    
    .tool-card:hover {
        background: var(--glass-bg-strong);
        transform: translateY(-3px);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
        border-color: rgba(167, 139, 250, 0.3);
    }
    
    .tool-icon {
        font-size: 1.6rem;
        margin-bottom: 6px;
        filter: drop-shadow(0 2px 8px rgba(0,0,0,0.2));
    }
    
    .tool-name {
        font-size: 0.82rem;
        color: var(--text-primary);
        font-weight: 500;
        letter-spacing: 0.3px;
    }
    
    /* ===== 标题区域 ===== */
    .header-container {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 1.2rem;
        padding: 0 4px;
    }
    
    .header-title {
        font-size: 1.6rem;
        font-weight: 700;
        color: var(--text-primary);
        display: flex;
        align-items: center;
        gap: 14px;
        font-family: 'Noto Serif SC', serif;
        letter-spacing: 1px;
    }
    
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: var(--glass-bg);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--glass-border);
        border-radius: 20px;
        padding: 6px 16px;
        font-size: 0.82rem;
        color: var(--text-secondary);
        letter-spacing: 0.5px;
    }
    
    .status-dot {
        width: 8px;
        height: 8px;
        background: #34d399;
        border-radius: 50%;
        animation: pulse 2.5s ease-in-out infinite;
        box-shadow: 0 0 8px rgba(52, 211, 153, 0.5);
    }
    
    @keyframes pulse {
        0%, 100% {
            opacity: 1;
            box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.5);
        }
        50% {
            opacity: 0.7;
            box-shadow: 0 0 0 8px rgba(52, 211, 153, 0);
        }
    }
    
    /* ===== 历史记录项 ===== */
    .history-item {
        background: var(--glass-bg);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 10px 14px;
        margin: 6px 0;
        font-size: 0.82rem;
        color: var(--text-secondary);
        transition: all 0.25s ease;
        cursor: default;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        line-height: 1.5;
    }
    
    .history-item:hover {
        background: var(--glass-bg-strong);
        border-color: var(--glass-border);
        color: var(--text-primary);
        transform: translateX(2px);
    }
    
    /* ===== 输入区域容器 ===== */
    .input-container {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(24px) saturate(180%);
        -webkit-backdrop-filter: blur(24px) saturate(180%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 20px;
        padding: 18px;
        margin-top: 16px;
        position: relative;
        overflow: hidden;
    }
    
    .input-container::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
    }
    
    /* ===== Spinner ===== */
    .stSpinner > div {
        border-color: var(--accent) !important;
        border-right-color: transparent !important;
    }
    
    /* ===== Selectbox ===== */
    .stSelectbox > div > div > select {
        background: var(--glass-bg) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 12px !important;
    }
    
    /* ===== Checkbox ===== */
    [data-testid="stCheckbox"] label {
        color: var(--text-secondary) !important;
    }
    
    /* ===== Slider ===== */
    [data-testid="stSlider"] label {
        color: var(--text-secondary) !important;
    }
    
    /* ===== 主区域内容容器 ===== */
    .main .block-container {
        padding-top: 2rem !important;
        padding-bottom: 2rem !important;
        max-width: 900px !important;
    }
    
    /* ===== Expander ===== */
    [data-testid="stExpander"] {
        background: var(--glass-bg) !important;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--glass-border) !important;
        border-radius: 14px !important;
    }
    
    [data-testid="stExpander"] summary {
        color: var(--text-primary) !important;
    }
    
    /* ===== Tabs ===== */
    .stTabs [data-testid="stTabs"] {
        background: var(--glass-bg);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-radius: 14px;
        padding: 8px;
    }
    
    .stTabs [data-testid="stTab"] {
        color: var(--text-secondary) !important;
    }
    
    .stTabs [aria-selected="true"] {
        color: var(--text-primary) !important;
    }
    
    /* ===== Code block ===== */
    .stCodeBlock {
        background: rgba(0, 0, 0, 0.3) !important;
        border-radius: 12px !important;
        border: 1px solid var(--glass-border) !important;
    }
    
    /* ===== Dataframe ===== */
    .stDataFrame {
        background: var(--glass-bg) !important;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-radius: 12px;
        border: 1px solid var(--glass-border) !important;
    }
    
    /* ===== 聊天消息 Markdown 内容 ===== */
    .chat-assistant p, .chat-user p {
        margin: 0.5rem 0;
    }
    
    .chat-assistant p:first-child, .chat-user p:first-child {
        margin-top: 0;
    }
    
    .chat-assistant p:last-child, .chat-user p:last-child {
        margin-bottom: 0;
    }
    
    .chat-assistant code, .chat-user code {
        background: rgba(0, 0, 0, 0.25);
        padding: 2px 6px;
        border-radius: 6px;
        font-size: 0.88em;
        color: #e9d5ff;
    }
    
    .chat-assistant pre, .chat-user pre {
        background: rgba(0, 0, 0, 0.3);
        border-radius: 10px;
        padding: 12px;
        overflow-x: auto;
        border: 1px solid var(--glass-border);
    }
    
    .chat-assistant ul, .chat-user ul,
    .chat-assistant ol, .chat-user ol {
        padding-left: 1.5rem;
        margin: 0.5rem 0;
    }
    
    .chat-assistant li, .chat-user li {
        margin: 0.25rem 0;
    }
    
    .chat-assistant blockquote, .chat-user blockquote {
        border-left: 3px solid var(--accent);
        padding-left: 1rem;
        margin: 0.5rem 0;
        color: var(--text-secondary);
        font-style: italic;
    }
    
    /* ===== 侧边栏内部间距 ===== */
    [data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 1rem !important;
    }
    </style>
    """, unsafe_allow_html=True)


def init_state():
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "assistant" not in st.session_state:
        try:
            st.session_state.assistant = RAGAssistant()
        except Exception as e:
            st.session_state.assistant = None
            st.session_state.init_error = str(e)
    if "upload_dir" not in st.session_state:
        upload_dir = os.path.join(os.path.dirname(__file__), "uploads")
        os.makedirs(upload_dir, exist_ok=True)
        st.session_state.upload_dir = upload_dir


def render_sidebar():
    with st.sidebar:
        st.markdown("""
        <div class="sidebar-title">
            <span style="font-size:1.8rem;filter:drop-shadow(0 0 12px rgba(167,139,250,0.4));">✦</span>
            <span>智能知识问答</span>
        </div>
        <div class="sidebar-subtitle">ENTERPRISE RAG ASSISTANT</div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        st.markdown('<div class="sidebar-section-title">知识库状态</div>', unsafe_allow_html=True)
        if st.session_state.assistant:
            try:
                count = st.session_state.assistant.get_knowledge_base_count()
                st.metric("文档块数", count)
            except:
                st.metric("文档块数", 0)
        else:
            st.info("助手初始化中...")
        
        st.divider()
        
        st.markdown('<div class="sidebar-section-title">智能工具</div>', unsafe_allow_html=True)
        tool_col1, tool_col2 = st.columns(2)
        with tool_col1:
            st.markdown("""
            <div class="tool-card">
                <div class="tool-icon">⏰</div>
                <div class="tool-name">时间查询</div>
            </div>
            """, unsafe_allow_html=True)
        with tool_col2:
            st.markdown("""
            <div class="tool-card">
                <div class="tool-icon">🔢</div>
                <div class="tool-name">数学计算</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.divider()
        
        st.markdown('<div class="sidebar-section-title">文档上传</div>', unsafe_allow_html=True)
        uploaded = st.file_uploader("支持 PDF / TXT 格式", type=["pdf", "txt"])
        if uploaded:
            fp = os.path.join(st.session_state.upload_dir, uploaded.name)
            with open(fp, "wb") as f:
                f.write(uploaded.getbuffer())
            st.success(f"已保存：{uploaded.name}")
            
            if st.button("添加到知识库", use_container_width=True):
                if st.session_state.assistant:
                    with st.spinner(""):
                        try:
                            n = st.session_state.assistant.add_document(fp)
                            st.success(f"添加成功！共 {n} 个文档块")
                            st.rerun()
                        except Exception as e:
                            st.error(f"添加失败：{e}")
        
        st.divider()
        
        st.markdown('<div class="sidebar-section-title">会话管理</div>', unsafe_allow_html=True)
        ses_col1, ses_col2 = st.columns(2)
        with ses_col1:
            if st.button("新对话", use_container_width=True):
                st.session_state.session_id = str(uuid.uuid4())
                st.session_state.messages = []
                st.rerun()
        with ses_col2:
            if st.button("清空", use_container_width=True):
                st.session_state.messages = []
                if st.session_state.assistant:
                    st.session_state.assistant.clear_session_memory(st.session_state.session_id)
                st.rerun()
        
        st.divider()
        
        if st.button("清空知识库", use_container_width=True):
            if st.session_state.assistant:
                st.session_state.assistant.clear_knowledge_base()
                st.success("知识库已清空")
                st.rerun()
        
        st.divider()
        
        st.markdown('<div class="sidebar-section-title">历史提问</div>', unsafe_allow_html=True)
        if st.session_state.assistant:
            try:
                history = st.session_state.assistant.get_recent_questions(limit=8)
                if history:
                    for item in history:
                        q = item.get("user_question", "")
                        if len(q) > 28:
                            q = q[:28] + "..."
                        st.markdown(f'<div class="history-item">💬 {q}</div>', unsafe_allow_html=True)
                else:
                    st.caption("暂无历史提问")
            except:
                st.caption("暂无历史提问")
        else:
            st.caption("暂无历史提问")
        
        st.caption(f"Session: {st.session_state.session_id[:8]}")


def render_main():
    status = "在线" if st.session_state.assistant else "离线"
    
    st.markdown(f"""
    <div class="header-container">
        <div class="header-title">
            <span style="font-size:2rem;filter:drop-shadow(0 0 16px rgba(167,139,250,0.35));">💬</span>
            <span>对话窗口</span>
        </div>
        <div class="status-badge">
            <span class="status-dot"></span>
            <span>{status}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.divider()
    
    if not st.session_state.assistant:
        st.error(f"助手初始化失败：{st.session_state.get('init_error', '未知错误')}")
        st.info("请检查 .env 文件中的配置是否正确")
        return
    
    chat_container = st.container()
    with chat_container:
        if not st.session_state.messages:
            st.markdown("""
            <div class="empty-state">
                <div class="empty-state-icon">✦</div>
                <div class="empty-state-title">你好，我是你的智能助手</div>
                <div class="empty-state-desc">
                    上传文档到知识库后，我可以基于文档回答问题<br>
                    也支持时间查询、数学计算等智能工具能力
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            for msg in st.session_state.messages:
                if msg["role"] == "user":
                    st.markdown(f'''
                    <div class="chat-row user">
                        <div class="chat-user">{msg["content"]}</div>
                    </div>
                    ''', unsafe_allow_html=True)
                else:
                    source_map = {
                        "rag": "📚 知识库检索",
                        "tool_time": "⏰ 时间查询工具",
                        "tool_math": "🔢 数学计算工具",
                        "llm": "🧠 AI 直接回答",
                        "error": "⚠️ 处理出错"
                    }
                    src = source_map.get(msg.get("source_type"), "")
                    st.markdown(f'''
                    <div class="chat-row assistant">
                        <div class="chat-assistant">{msg["content"]}
                            <div class="chat-source">{src}</div>
                        </div>
                    </div>
                    ''', unsafe_allow_html=True)
    
    st.divider()
    
    st.markdown('<div class="input-container">', unsafe_allow_html=True)
    with st.form(key="chat_form", clear_on_submit=True):
        cols = st.columns([7, 1])
        with cols[0]:
            user_input = st.text_input(
                "输入问题",
                label_visibility="collapsed",
                placeholder="请输入您的问题，按 Enter 发送..."
            )
        with cols[1]:
            submitted = st.form_submit_button("发送", use_container_width=True)
        
        if submitted and user_input:
            st.session_state.messages.append({"role": "user", "content": user_input})
            
            with st.spinner(""):
                try:
                    result = st.session_state.assistant.ask(
                        question=user_input,
                        session_id=st.session_state.session_id
                    )
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": result["answer"],
                        "source_type": result["source_type"]
                    })
                except Exception as e:
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"处理出错：{str(e)}",
                        "source_type": "error"
                    })
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)


def main():
    inject_css()
    init_state()
    render_sidebar()
    render_main()


if __name__ == "__main__":
    main()
