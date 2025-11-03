#!/bin/bash
cd "$(dirname "$0")"

# 加载环境变量（正确处理注释和行内注释）
load_env_file() {
    local env_file=$1
    if [ -f "$env_file" ]; then
        while IFS= read -r line; do
            # 移除行首行尾空白
            line=$(echo "$line" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
            # 跳过空行和注释行
            if [[ -z "$line" || "$line" =~ ^# ]]; then
                continue
            fi
            # 移除行内注释（保留 # 之前的部分）
            line=$(echo "$line" | sed 's/[[:space:]]*#.*$//')
            # 如果有等号，导出变量
            if [[ "$line" =~ = ]]; then
                export "$line" 2>/dev/null || true
            fi
        done < "$env_file"
    fi
}

# 加载环境变量
if [ -f ../../config/development.env ]; then
    load_env_file ../../config/development.env
fi

# 激活虚拟环境
source venv/bin/activate

# 启动服务
python main.py

