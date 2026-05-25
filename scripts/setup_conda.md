# Anaconda / Miniconda 环境配置指南

## 第一步：创建 conda 环境

```bash
cd "D:\WorkPlace\AgentTest\PaperPilot\backend"

# 创建 Python 3.11 环境
conda create -n paperpilot python=3.11 -y

# 激活环境
conda activate paperpilot
```

## 第二步：安装依赖

```bash
# 先安装 conda 能直接提供的包
conda install sqlalchemy alembic numpy scikit-learn -y

# 再用 pip 安装其余包
pip install fastapi uvicorn python-multipart
pip install chromadb anthropic openai httpx
pip install pymupdf tiktoken
pip install passlib[bcrypt] python-jose[cryptography] python-dotenv
```

## 第三步：启动

```bash
# 确保在 paperpilot 环境中
conda activate paperpilot

# 启动后端
python -m uvicorn app.main:app --reload
```

## 环境切换

以后每次开发前激活环境：

```bash
conda activate paperpilot
```

关闭环境：

```bash
conda deactivate
```

## 查看已安装包

```bash
conda list
```

## 删除环境（如需重装）

```bash
conda remove -n paperpilot --all -y
```
