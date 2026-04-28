"""
API配置页面
支持多提供商配置和自定义API
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QComboBox,
    QTextEdit, QMessageBox, QScrollArea, QFormLayout
)
from PyQt6.QtCore import Qt
import json
import os
from pathlib import Path


class APIConfigPage(QWidget):
    """API配置页面"""
    
    def __init__(self):
        super().__init__()
        self.config_file = Path.home() / ".novel_writer_api_config.json"
        self.init_ui()
        self.load_config()
        
    def init_ui(self):
        """初始化UI"""
        # 先初始化输入框引用字典
        self.provider_inputs = {}
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # 标题
        title_label = QLabel("⚙️ API配置")
        title_label.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #d4af37;
            padding: 10px;
        """)
        main_layout.addWidget(title_label)
        
        # 说明文本
        info_label = QLabel(
            "💡 提示：配置您的AI API密钥，支持多个提供商。\n"
            "配置将保存在用户目录下，重启后自动加载。"
        )
        info_label.setStyleSheet("""
            color: #e8dcc4;
            font-size: 13px;
            padding: 10px;
            background-color: rgba(212, 175, 55, 0.1);
            border-radius: 5px;
        """)
        main_layout.addWidget(info_label)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(15)
        
        # OpenAI配置
        openai_group = self.create_provider_group(
            "OpenAI",
            "openai",
            "https://api.openai.com/v1",
            "gpt-4,gpt-3.5-turbo"
        )
        scroll_layout.addWidget(openai_group)
        
        # Claude配置
        claude_group = self.create_provider_group(
            "Anthropic (Claude)",
            "anthropic",
            "https://api.anthropic.com",
            "claude-3-opus,claude-3-sonnet,claude-3-haiku"
        )
        scroll_layout.addWidget(claude_group)
        
        # DeepSeek配置
        deepseek_group = self.create_provider_group(
            "DeepSeek",
            "deepseek",
            "https://api.deepseek.com",
            "deepseek-chat,deepseek-coder"
        )
        scroll_layout.addWidget(deepseek_group)
        
        # 通义千问配置
        qwen_group = self.create_provider_group(
            "阿里云通义千问",
            "qwen",
            "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "qwen-max,qwen-plus,qwen-turbo"
        )
        scroll_layout.addWidget(qwen_group)
        
        # 自定义API配置
        custom_group = self.create_custom_api_group()
        scroll_layout.addWidget(custom_group)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll)
        
        # 底部按钮
        button_layout = QHBoxLayout()
        
        save_btn = QPushButton("💾 保存配置")
        save_btn.setObjectName("gold_button")
        save_btn.clicked.connect(self.save_config)
        save_btn.setMinimumHeight(45)
        button_layout.addWidget(save_btn)
        
        test_btn = QPushButton("🧪 测试连接")
        test_btn.setObjectName("secondary_button")
        test_btn.clicked.connect(self.test_connection)
        test_btn.setMinimumHeight(45)
        button_layout.addWidget(test_btn)
        
        reset_btn = QPushButton("🔄 重置")
        reset_btn.setObjectName("danger_button")
        reset_btn.clicked.connect(self.reset_config)
        reset_btn.setMinimumHeight(45)
        button_layout.addWidget(reset_btn)
        
        main_layout.addLayout(button_layout)
        
        self.setLayout(main_layout)
        
    def create_provider_group(self, title, provider_id, default_url, default_models):
        """创建提供商配置组"""
        group = QGroupBox(f"🔑 {title}")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                color: #d4af37;
                border: 2px solid #d4af37;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        layout = QFormLayout()
        layout.setSpacing(10)
        layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        
        # API密钥
        api_key_input = QLineEdit()
        api_key_input.setPlaceholderText("请输入API密钥")
        api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("API密钥:", api_key_input)
        
        # API地址
        api_base_input = QLineEdit()
        api_base_input.setText(default_url)
        api_base_input.setPlaceholderText("API基础URL")
        layout.addRow("API地址:", api_base_input)
        
        # 模型列表
        models_input = QLineEdit()
        models_input.setText(default_models)
        models_input.setPlaceholderText("模型名称，多个用逗号分隔")
        layout.addRow("可用模型:", models_input)
        
        # 启用开关
        enable_check = QComboBox()
        enable_check.addItems(["启用", "禁用"])
        layout.addRow("状态:", enable_check)
        
        group.setLayout(layout)
        
        # 存储输入框引用
        self.provider_inputs[provider_id] = {
            'api_key': api_key_input,
            'api_base': api_base_input,
            'models': models_input,
            'enabled': enable_check
        }
        
        return group
    
    def create_custom_api_group(self):
        """创建自定义API配置组"""
        group = QGroupBox("🌐 自定义API提供商")
        group.setStyleSheet("""
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                color: #d4af37;
                border: 2px dashed #d4af37;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        layout = QFormLayout()
        layout.setSpacing(10)
        layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        
        # 提供商名称
        custom_name_input = QLineEdit()
        custom_name_input.setPlaceholderText("例如：我的私有API")
        layout.addRow("提供商名称:", custom_name_input)
        
        # API密钥
        custom_key_input = QLineEdit()
        custom_key_input.setPlaceholderText("请输入API密钥")
        custom_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("API密钥:", custom_key_input)
        
        # API地址
        custom_base_input = QLineEdit()
        custom_base_input.setPlaceholderText("https://your-api.com/v1")
        layout.addRow("API地址:", custom_base_input)
        
        # 模型列表
        custom_models_input = QLineEdit()
        custom_models_input.setPlaceholderText("model1,model2,model3")
        layout.addRow("可用模型:", custom_models_input)
        
        # 启用开关
        custom_enable = QComboBox()
        custom_enable.addItems(["启用", "禁用"])
        layout.addRow("状态:", custom_enable)
        
        group.setLayout(layout)
        
        # 存储输入框引用
        self.provider_inputs['custom'] = {
            'name': custom_name_input,
            'api_key': custom_key_input,
            'api_base': custom_base_input,
            'models': custom_models_input,
            'enabled': custom_enable
        }
        
        return group
    
    def save_config(self):
        """保存配置"""
        try:
            config = {}
            
            for provider_id, inputs in self.provider_inputs.items():
                if provider_id == 'custom':
                    # 自定义提供商
                    name = inputs['name'].text().strip()
                    if not name:
                        continue
                    
                    config[provider_id] = {
                        'name': name,
                        'api_key': inputs['api_key'].text().strip(),
                        'api_base': inputs['api_base'].text().strip(),
                        'models': [m.strip() for m in inputs['models'].text().split(',') if m.strip()],
                        'enabled': inputs['enabled'].currentText() == "启用"
                    }
                else:
                    # 标准提供商
                    api_key = inputs['api_key'].text().strip()
                    if not api_key:
                        continue
                    
                    config[provider_id] = {
                        'api_key': api_key,
                        'api_base': inputs['api_base'].text().strip(),
                        'models': [m.strip() for m in inputs['models'].text().split(',') if m.strip()],
                        'enabled': inputs['enabled'].currentText() == "启用"
                    }
            
            # 保存到文件
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            # 同时更新.env.local文件
            self.update_env_file(config)
            
            QMessageBox.information(
                self,
                "成功",
                "✅ API配置已保存！\n\n配置将立即生效。"
            )
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "错误",
                f"❌ 保存失败：{str(e)}"
            )
    
    def load_config(self):
        """加载配置"""
        try:
            if not self.config_file.exists():
                return
            
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            for provider_id, data in config.items():
                if provider_id in self.provider_inputs:
                    inputs = self.provider_inputs[provider_id]
                    
                    if provider_id == 'custom' and 'name' in data:
                        inputs['name'].setText(data['name'])
                    
                    if 'api_key' in data:
                        inputs['api_key'].setText(data['api_key'])
                    
                    if 'api_base' in data:
                        inputs['api_base'].setText(data['api_base'])
                    
                    if 'models' in data:
                        inputs['models'].setText(','.join(data['models']))
                    
                    if 'enabled' in data:
                        inputs['enabled'].setCurrentText("启用" if data['enabled'] else "禁用")
                        
        except Exception as e:
            print(f"加载配置失败: {e}")
    
    def update_env_file(self, config):
        """更新.env.local文件"""
        try:
            env_file = Path.cwd() / ".env.local"
            
            # 找到第一个启用的提供商
            active_provider = None
            for provider_id, data in config.items():
                if data.get('enabled', False):
                    active_provider = provider_id
                    break
            
            if not active_provider:
                return
            
            provider_data = config[active_provider]
            
            # 读取现有内容
            env_lines = []
            if env_file.exists():
                with open(env_file, 'r', encoding='utf-8') as f:
                    env_lines = f.readlines()
            
            # 更新或添加配置
            new_lines = []
            updated_keys = set()
            
            for line in env_lines:
                if line.startswith('LLM_PROVIDER='):
                    new_lines.append(f'LLM_PROVIDER={active_provider}\n')
                    updated_keys.add('LLM_PROVIDER')
                elif line.startswith('LLM_API_KEY='):
                    new_lines.append(f'LLM_API_KEY={provider_data["api_key"]}\n')
                    updated_keys.add('LLM_API_KEY')
                elif line.startswith('LLM_BASE_URL='):
                    new_lines.append(f'LLM_BASE_URL={provider_data["api_base"]}\n')
                    updated_keys.add('LLM_BASE_URL')
                elif line.startswith('LLM_MODEL='):
                    models = provider_data.get('models', [])
                    if models:
                        new_lines.append(f'LLM_MODEL={models[0]}\n')
                        updated_keys.add('LLM_MODEL')
                else:
                    new_lines.append(line)
            
            # 添加缺失的配置
            if 'LLM_PROVIDER' not in updated_keys:
                new_lines.append(f'\nLLM_PROVIDER={active_provider}\n')
            if 'LLM_API_KEY' not in updated_keys:
                new_lines.append(f'LLM_API_KEY={provider_data["api_key"]}\n')
            if 'LLM_BASE_URL' not in updated_keys:
                new_lines.append(f'LLM_BASE_URL={provider_data["api_base"]}\n')
            if 'LLM_MODEL' not in updated_keys:
                models = provider_data.get('models', [])
                if models:
                    new_lines.append(f'LLM_MODEL={models[0]}\n')
            
            # 写入文件
            with open(env_file, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
                
        except Exception as e:
            print(f"更新.env文件失败: {e}")
    
    def test_connection(self):
        """测试API连接"""
        QMessageBox.information(
            self,
            "测试连接",
            "🧪 功能开发中...\n\n将会测试当前配置的API连接是否正常。"
        )
    
    def reset_config(self):
        """重置配置"""
        reply = QMessageBox.question(
            self,
            "确认重置",
            "确定要清空所有API配置吗？\n此操作不可恢复！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # 清空所有输入框
            for provider_id, inputs in self.provider_inputs.items():
                if provider_id == 'custom':
                    inputs['name'].clear()
                
                inputs['api_key'].clear()
                inputs['api_base'].clear()
                inputs['models'].clear()
                inputs['enabled'].setCurrentText("禁用")
            
            # 删除配置文件
            if self.config_file.exists():
                self.config_file.unlink()
            
            QMessageBox.information(
                self,
                "成功",
                "✅ 配置已重置！"
            )
