# For more information, please refer to https://aka.ms/vscode-docker-python
FROM python:3.11-slim-bookworm

# 在安装依赖前更新系统包，以修复已知漏洞
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

# 设置容器内的工作目录
WORKDIR /app

# 将 requirements.txt 复制到工作目录
COPY requirements.txt .

# 安装项目依赖
# 使用国内镜像源加速下载并解决DNS问题
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 将项目所有文件复制到工作目录
COPY . .

# 容器启动时执行的命令
CMD ["python", "bot.py"]
