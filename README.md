# Claude Notify Util

Claude Code 中文智能语音通知Hooks，支持豆包语音服务，让您的AI助手能够语音随时提醒您。

## ✨ 特性

- 🎙️ **多TTS服务支持**: 火山引擎、OpenAI
- 🔗 **Claude Hooks集成**: 专为代码开发场景优化
- 🚀 **流式语音合成**: 基于WebSocket的实时语音生成
- 💻 **跨平台支持**: Windows
- ⚡ **快速响应**: 3秒内开始播放语音
- 🔧 **可扩展性**: 可以参考豆包语音，实现其他api

## 🚀 快速开始

### 1. 安装依赖

```bash
# 安装 UV 包管理器
curl -LsSf https://astral.sh/uv/install.sh | sh

# 克隆项目
git clone https://github.com/yourusername/claude_notify_util.git
cd claude_notify_util
```

### 2. 配置环境变量

```bash
# 复制配置模板
cp env.example .env

# 编辑 .env 文件，填入您的API密钥
VOLC_APP_ID=your_app_id
VOLC_ACCESS_TOKEN=your_access_token
VOLC_CLUSTER=your_cluster
VOLC_VOICE_TYPE=your_voice_type
```

### 3. 测试功能

```bash
# 通知系统-常用于Hooks-Notify场景
uv run notification.py --notify 'hello world'
```

## 🔧 Claude Hooks 配置

### 在 Claude 中配置


1. 创建settings.json文件，可以参考本项目settings.json文件，或者直接复制到/.claude
2. 将notification.py和byte_tts.py复制到项目的/.claude/hooks/目录
3. 项目根目录下的env添加豆包语音配置
4. 重启claude
5. 可以正常享用人美声甜的语音提醒助手了


5. 如果想要修改hooks方式
  - 找到 settings.json 中的 "Hooks"
  - 选择对应的Hooks类型，例如Stop、Notification,添加通知命令
  - 按照自己的要求修改，参考官方文档

```bash
# 等待用户输入时
uv run /path/to/notification.py --notify "Claude is waiting for your input"

# 任务完成时
uv run /path/to/notification.py --test "Task completed successfully"

```

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！