# Document Ingestor Service - 安装指南

## 问题说明

如果你遇到以下错误：
```
ERROR: Could not install packages due to an OSError: [Errno 13] Permission denied: '/opt/poetry/lib/python3.12/site-packages/passlib'
```

这是因为系统使用了 Poetry 管理的 Python 环境，pip 试图安装到系统级别目录导致权限不足。

## 解决方案：使用虚拟环境

### 方法 1：自动设置（推荐）

```bash
# 进入服务目录
cd contract-extraction/services/document-ingestor

# 运行设置脚本（会自动创建虚拟环境并安装依赖）
./setup-venv.sh
```

### 方法 2：手动设置

```bash
# 1. 创建虚拟环境
python3 -m venv venv

# 2. 激活虚拟环境
source venv/bin/activate

# 3. 升级 pip
pip install --upgrade pip

# 4. 安装依赖
pip install -r requirements.txt
```

## 使用虚拟环境

### 激活虚拟环境

```bash
# 方法 1：使用快捷脚本
source activate.sh

# 方法 2：直接激活
source venv/bin/activate
```

激活后，你会看到命令行前缀变为 `(venv)`：
```
(venv) ➜  document-ingestor
```

### 运行服务

```bash
# 确保虚拟环境已激活
source venv/bin/activate

# 运行服务
python main.py

# 或使用启动脚本（会自动激活虚拟环境）
./start.sh
```

### 退出虚拟环境

```bash
deactivate
```

## 验证安装

```bash
# 激活虚拟环境
source venv/bin/activate

# 检查 Python 路径（应该指向 venv 目录）
which python
# 输出: /path/to/contract-extraction/services/document-ingestor/venv/bin/python

# 检查已安装的包
pip list

# 运行测试
python test_upload.py
```

## 常见问题

### Q1: 为什么需要虚拟环境？

**A:** 虚拟环境的好处：
- 隔离项目依赖，避免版本冲突
- 不需要 sudo 权限
- 不污染系统 Python 环境
- 每个项目可以使用不同版本的包

### Q2: 虚拟环境在哪里？

**A:** 虚拟环境创建在项目目录下的 `venv/` 文件夹中：
```
document-ingestor/
├── venv/              # 虚拟环境（不会提交到 git）
│   ├── bin/
│   ├── lib/
│   └── ...
├── main.py
├── requirements.txt
└── ...
```

### Q3: 如何删除虚拟环境？

**A:** 直接删除 venv 目录：
```bash
rm -rf venv
```

然后重新运行 `./setup-venv.sh` 创建新的虚拟环境。

### Q4: 每次都要激活虚拟环境吗？

**A:** 是的，每次打开新的终端窗口都需要激活：
```bash
source venv/bin/activate
```

或者使用启动脚本 `./start.sh`，它会自动激活虚拟环境。

### Q5: 如何在 VS Code 中使用虚拟环境？

**A:** 
1. 打开命令面板（Cmd+Shift+P）
2. 选择 "Python: Select Interpreter"
3. 选择 `./venv/bin/python`

VS Code 会自动在终端中激活虚拟环境。

### Q6: Poetry 和 venv 有什么区别？

**A:** 
- **Poetry**: 项目依赖管理工具，类似 npm
- **venv**: Python 内置的虚拟环境工具

我们使用 venv 因为：
- 更简单，不需要额外安装
- 与 pip 和 requirements.txt 配合良好
- 适合这个项目的需求

## 其他 Python 服务

其他 Python 服务（field-extractor、report-writer 等）也应该使用相同的方式设置虚拟环境：

```bash
# 为每个服务创建虚拟环境
cd contract-extraction/services/field-extractor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cd ../report-writer
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# ... 其他服务
```

## 生产环境建议

在生产环境中，建议使用：
- Docker 容器（已在 docker-compose.yml 中配置）
- 或者使用 Poetry 进行依赖管理
- 或者使用 pipenv

## 参考资料

- [Python venv 文档](https://docs.python.org/3/library/venv.html)
- [pip 用户指南](https://pip.pypa.io/en/stable/user_guide/)
- [虚拟环境最佳实践](https://realpython.com/python-virtual-environments-a-primer/)
