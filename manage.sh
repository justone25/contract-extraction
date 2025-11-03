#!/bin/bash

# 合同提取系统 - 统一启停脚本
# 使用方法:
#   ./manage.sh [start|stop|restart|status] [service-name]
#   ./manage.sh [start|stop|restart|status]  # 对所有服务操作
#
# 示例:
#   ./manage.sh start                    # 启动所有服务
#   ./manage.sh restart contract-agent    # 重启contract-agent服务
#   ./manage.sh stop document-ingestor   # 停止document-ingestor服务

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 服务配置
SERVICES_DIR="$SCRIPT_DIR/services"
CONFIG_FILE="$SCRIPT_DIR/config/development.env"
DOCKER_COMPOSE_FILE="$SCRIPT_DIR/docker-compose.yml"

# 服务定义（使用函数替代关联数组以兼容 zsh）
get_service_port() {
    case "$1" in
        document-ingestor) echo "8001" ;;
        field-extractor) echo "8002" ;;
        rule-engine) echo "8082" ;;
        report-writer) echo "8004" ;;
        mock-data-sources) echo "8083" ;;
        contract-agent) echo "8006" ;;
        chat-frontend) echo "3000" ;;
        *) echo "" ;;
    esac
}

get_service_dir() {
    case "$1" in
        document-ingestor) echo "services/document-ingestor" ;;
        field-extractor) echo "services/field-extractor" ;;
        rule-engine) echo "services/rule-engine" ;;
        report-writer) echo "services/report-writer" ;;
        mock-data-sources) echo "services/mock-data-sources" ;;
        contract-agent) echo "services/contract-agent" ;;
        chat-frontend) echo "services/chat-frontend" ;;
        *) echo "" ;;
    esac
}

get_service_type() {
    case "$1" in
        document-ingestor|field-extractor|report-writer|mock-data-sources|contract-agent) echo "python" ;;
        rule-engine) echo "java" ;;
        chat-frontend) echo "node" ;;
        *) echo "" ;;
    esac
}

# 所有服务列表
ALL_SERVICES="document-ingestor field-extractor rule-engine report-writer mock-data-sources contract-agent chat-frontend"

# 工具函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_debug() {
    echo -e "${BLUE}[DEBUG]${NC} $1"
}

# 显示使用帮助
show_usage() {
    echo "用法: $0 {start|stop|restart|status} [service-name]"
    echo ""
    echo "命令说明:"
    echo "  start [service]     - 启动服务（不指定服务名则启动所有服务）"
    echo "  stop [service]      - 停止服务（不指定服务名则停止所有服务）"
    echo "  restart [service]   - 重启服务（不指定服务名则重启所有服务）"
    echo "  status [service]    - 查看服务状态（不指定服务名则显示所有服务状态）"
    echo ""
    echo "可用服务:"
    for service in $ALL_SERVICES; do
        port=$(get_service_port "$service")
        type=$(get_service_type "$service")
        echo "  - $service (端口: $port, 类型: $type)"
    done
    echo ""
    echo "示例:"
    echo "  $0 start                          # 启动所有服务"
    echo "  $0 restart contract-agent          # 重启contract-agent服务"
    echo "  $0 stop document-ingestor         # 停止document-ingestor服务"
    echo "  $0 status                         # 查看所有服务状态"
}

# 检查服务名称是否有效
validate_service() {
    local service=$1
    for s in $ALL_SERVICES; do
        if [ "$s" = "$service" ]; then
            return 0
        fi
    done
    return 1
}

# 检查端口是否被占用
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# 释放端口
free_port() {
    local port=$1
    if check_port $port; then
        log_warn "端口 $port 已被占用，正在释放..."
        lsof -ti :$port | xargs kill -9 2>/dev/null || true
        sleep 1
    fi
}

# 检查服务健康状态
check_service_health() {
    local service=$1
    local port=$2
    local url=""

    # 根据服务类型设置不同的健康检查 URL
    case "$service" in
        rule-engine)
            url="http://localhost:$port/api/rule-engine/mcp/health"
            ;;
        document-ingestor|mock-data-sources|contract-agent)
            url="http://localhost:$port/health"
            ;;
        field-extractor|report-writer)
            # 这些服务可能没有 /health 端点，使用根路径或端口检查
            url="http://localhost:$port/"
            ;;
        chat-frontend)
            # 前端服务使用根路径
            url="http://localhost:$port/"
            ;;
        *)
            url="http://localhost:$port/health"
            ;;
    esac

    # 等待服务启动
    for i in {1..30}; do
        if curl -s -f "$url" >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done
    return 1
}

# 启动基础设施服务（Docker Compose）
start_infrastructure() {
    log_info "启动基础设施服务（Docker Compose）..."

    if [ ! -f "$DOCKER_COMPOSE_FILE" ]; then
        log_error "Docker Compose 文件不存在: $DOCKER_COMPOSE_FILE"
        return 1
    fi

    cd "$SCRIPT_DIR"
    docker-compose -f "$DOCKER_COMPOSE_FILE" up -d

    log_info "等待基础设施服务启动..."
    sleep 5

    # 检查关键服务
    if docker ps | grep -q contract-postgres; then
        log_info "✓ PostgreSQL 已启动"
    fi

    if docker ps | grep -q contract-redis; then
        log_info "✓ Redis 已启动"
    fi

    if docker ps | grep -q contract-minio; then
        log_info "✓ MinIO 已启动"
    fi
}

# 停止基础设施服务
stop_infrastructure() {
    log_info "停止基础设施服务..."
    cd "$SCRIPT_DIR"
    docker-compose -f "$DOCKER_COMPOSE_FILE" down
    log_info "✓ 基础设施服务已停止"
}

# 加载环境变量（正确处理注释和行内注释）
load_env_file() {
    local env_file=$1
    if [ -f "$env_file" ]; then
        # 过滤注释行和空行，处理行内注释，然后导出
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

# 启动单个服务
start_single_service() {
    local service=$1
    local port=$(get_service_port "$service")
    local service_type=$(get_service_type "$service")

    if [ -z "$port" ]; then
        log_error "未知服务: $service"
        return 1
    fi

    log_info "启动 $service (端口: $port, 类型: $service_type)..."

    case "$service_type" in
        python)
            start_python_service "$service" "$port"
            ;;
        java)
            start_java_service "$service" "$port"
            ;;
        node)
            start_node_service "$service" "$port"
            ;;
        *)
            log_error "未知服务类型: $service_type"
            return 1
            ;;
    esac

    # 等待服务健康检查
    wait_for_service "$service" "$port"
}

# 启动 Python 服务
start_python_service() {
    local service=$1
    local port=$2
    local service_dir=$(get_service_dir "$service")
    local pid_file="/tmp/${service}.pid"
    local log_file="/tmp/${service}.log"
    local start_script="main.py"

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            log_warn "$service 已在运行中 (PID: $pid)"
            return 0
        fi
        rm -f "$pid_file"
    fi

    if [ ! -d "$SCRIPT_DIR/$service_dir" ]; then
        log_error "服务目录不存在: $service_dir"
        return 1
    fi

    free_port $port
    cd "$SCRIPT_DIR/$service_dir"

    # 检查虚拟环境
    if [ ! -d "venv" ]; then
        log_warn "$service 虚拟环境不存在，跳过启动"
        return 1
    fi

    # 特殊服务的启动脚本
    if [ "$service" == "mock-data-sources" ] && [ -f "start-api-server.sh" ]; then
        start_script="start-api-server.sh"
        log_info "使用服务启动脚本: $start_script"
        nohup bash "$start_script" > "$log_file" 2>&1 &
    else
        # 使用标准方式启动
        log_info "使用标准启动方式"
        load_env_file "$SCRIPT_DIR/config/development.env"
        nohup bash -c "source venv/bin/activate && python $start_script" > "$log_file" 2>&1 &
    fi

    local pid=$!
    echo $pid > "$pid_file"

    log_info "  PID: $pid"
    log_info "  日志: $log_file"

    return 0
}

# 启动 Java 服务（规则引擎）
start_java_service() {
    local service="rule-engine"
    local port="8082"
    local service_dir=$(get_service_dir "$service")
    local pid_file="/tmp/${service}.pid"
    local log_file="/tmp/${service}.log"

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            log_warn "$service 已在运行中 (PID: $pid)"
            return 0
        fi
        rm -f "$pid_file"
    fi

    if [ ! -d "$SCRIPT_DIR/$service_dir" ]; then
        log_error "服务目录不存在: $service_dir"
        return 1
    fi

    free_port $port
    cd "$SCRIPT_DIR/$service_dir"

    # 检查 JAR 文件
    if [ ! -f "target/rule-engine-1.0.0.jar" ]; then
        log_warn "$service JAR 文件不存在，正在编译..."
        if ! command -v mvn &> /dev/null; then
            log_error "Maven 未安装，无法编译 $service"
            return 1
        fi
        mvn clean package -DskipTests
    fi

    # 加载环境变量
    load_env_file "$SCRIPT_DIR/config/development.env"

    # 启动服务
    nohup java -jar target/rule-engine-1.0.0.jar > "$log_file" 2>&1 &

    local pid=$!
    echo $pid > "$pid_file"

    log_info "  PID: $pid"
    log_info "  日志: $log_file"

    return 0
}

# 启动 Node.js 服务（前端）
start_node_service() {
    local service=$1
    local port=$2
    local service_dir=$(get_service_dir "$service")
    local pid_file="/tmp/${service}.pid"
    local log_file="/tmp/${service}.log"

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            log_warn "$service 已在运行中 (PID: $pid)"
            return 0
        fi
        rm -f "$pid_file"
    fi

    if [ ! -d "$SCRIPT_DIR/$service_dir" ]; then
        log_error "服务目录不存在: $service_dir"
        return 1
    fi

    free_port $port
    cd "$SCRIPT_DIR/$service_dir"

    # 检查 node_modules 是否存在
    if [ ! -d "node_modules" ]; then
        log_warn "$service node_modules 不存在，正在安装依赖..."
        if ! command -v npm &> /dev/null; then
            log_error "npm 未安装，无法启动 $service"
            return 1
        fi
        npm install
    fi

    # 启动服务
    nohup npm run dev > "$log_file" 2>&1 &

    local pid=$!
    echo $pid > "$pid_file"

    log_info "  PID: $pid"
    log_info "  日志: $log_file"

    return 0
}

# 等待服务健康检查
wait_for_service() {
    local service=$1
    local port=$2
    local log_file="/tmp/${service}.log"
    local max_attempts=30
    local attempt=0

    while [ $attempt -lt $max_attempts ]; do
        if check_service_health "$service" "$port"; then
            log_info "✓ $service 启动成功"
            return 0
        fi
        sleep 1
        attempt=$((attempt + 1))
    done

    log_warn "$service 启动超时，请检查日志: $log_file"
    return 1
}

# 停止单个服务
stop_single_service() {
    local service=$1
    local port=$(get_service_port "$service")
    local pid_file="/tmp/${service}.pid"

    log_info "停止 $service..."

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            log_info "停止 $service (PID: $pid)..."
            kill $pid
            sleep 2
            if ps -p "$pid" > /dev/null 2>&1; then
                kill -9 $pid
            fi

            # 对于 Node.js 服务，还需要停止子进程
            if [ "$service" == "chat-frontend" ]; then
                local child_pids=$(lsof -ti :$port 2>/dev/null || true)
                if [ -n "$child_pids" ]; then
                    log_info "停止 $service 的子进程 (端口: $port)..."
                    echo "$child_pids" | xargs kill -9 2>/dev/null || true
                fi
            fi

            rm -f "$pid_file"
            log_info "✓ $service 已停止"
        else
            rm -f "$pid_file"
            log_warn "$service 未运行"
        fi
    else
        # 检查端口是否被占用（可能是手动启动的服务）
        if [ -n "$port" ] && check_port "$port"; then
            log_warn "$service 端口 $port 被占用，但无 PID 文件，尝试停止..."
            local pids=$(lsof -ti :$port 2>/dev/null || true)
            if [ -n "$pids" ]; then
                echo "$pids" | xargs kill -9 2>/dev/null || true
                log_info "✓ $service 已停止"
            fi
        else
            log_warn "$service 未运行"
        fi
    fi
}

# 重启单个服务
restart_single_service() {
    local service=$1
    log_info "重启 $service..."
    stop_single_service "$service"
    sleep 2
    start_single_service "$service"
}

# 查看单个服务状态
status_single_service() {
    local service=$1
    local port=$(get_service_port "$service")
    local pid_file="/tmp/${service}.pid"
    local service_type=$(get_service_type "$service")

    echo -e "${BLUE}服务: $service${NC}"
    echo "  类型: $service_type"
    echo "  端口: $port"

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            if check_port "$port"; then
                echo -e "  状态: ${GREEN}运行中${NC} (PID: $pid)"
            else
                echo -e "  状态: ${YELLOW}异常${NC} (PID: $pid, 但端口 $port 未监听)"
            fi
        else
            echo -e "  状态: ${RED}已停止${NC} (PID 文件存在但进程不存在)"
            rm -f "$pid_file"
        fi
    else
        if check_port "$port"; then
            echo -e "  状态: ${YELLOW}运行中${NC} (端口 $port 被占用，但无 PID 文件)"
        else
            echo -e "  状态: ${RED}已停止${NC}"
        fi
    fi

    # 显示日志文件位置
    local log_file="/tmp/${service}.log"
    if [ -f "$log_file" ]; then
        echo "  日志: $log_file"
    fi

    echo ""
}

# 启动所有服务
start_all() {
    log_info "========================================="
    log_info "启动合同提取系统"
    log_info "========================================="
    echo ""

    # 1. 启动基础设施服务
    start_infrastructure
    echo ""

    # 2. 启动应用服务
    log_info "启动应用服务..."

    # 并发启动所有服务
    for service in $ALL_SERVICES; do
        start_single_service "$service" &
    done

    # 等待所有后台任务完成
    wait

    echo ""
    log_info "========================================="
    log_info "所有服务启动完成"
    log_info "========================================="
    echo ""
    status_all
}

# 停止所有服务
stop_all() {
    log_info "========================================="
    log_info "停止合同提取系统"
    log_info "========================================="
    echo ""

    # 停止应用服务
    log_info "停止应用服务..."
    for service in $ALL_SERVICES; do
        stop_single_service "$service"
    done

    echo ""

    # 停止基础设施服务
    stop_infrastructure

    echo ""
    log_info "========================================="
    log_info "所有服务已停止"
    log_info "========================================="
}

# 查看所有服务状态
status_all() {
    log_info "========================================="
    log_info "服务状态"
    log_info "========================================="
    echo ""

    # Docker 服务状态
    log_info "基础设施服务（Docker）:"
    if docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "contract-|milvus" >/dev/null 2>&1; then
        docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "contract-|milvus"
        echo ""
    else
        log_warn "  无运行中的 Docker 服务"
        echo ""
    fi

    # 应用服务状态
    log_info "应用服务:"
    for service in $ALL_SERVICES; do
        status_single_service "$service"
    done
}

# 重启所有服务
restart_all() {
    log_info "重启所有服务..."
    stop_all
    sleep 2
    start_all
}

# 主函数
main() {
    local command=${1:-}
    local service=${2:-}

    # 检查命令
    case "$command" in
        start|stop|restart|status)
            ;;
        *)
            show_usage
            exit 1
            ;;
    esac

    # 如果指定了服务名称，验证服务是否存在
    if [ -n "$service" ]; then
        if ! validate_service "$service"; then
            log_error "未知服务: $service"
            echo ""
            show_usage
            exit 1
        fi
    fi

    # 执行命令
    case "$command" in
        start)
            if [ -n "$service" ]; then
                # 启动单个服务
                log_info "启动单个服务: $service"
                # 确保基础设施服务运行
                if ! docker ps | grep -q "contract-"; then
                    log_info "启动基础设施服务..."
                    start_infrastructure
                fi
                echo ""
                start_single_service "$service"
            else
                # 启动所有服务
                start_all
            fi
            ;;
        stop)
            if [ -n "$service" ]; then
                # 停止单个服务
                log_info "停止单个服务: $service"
                echo ""
                stop_single_service "$service"
            else
                # 停止所有服务
                stop_all
            fi
            ;;
        restart)
            if [ -n "$service" ]; then
                # 重启单个服务
                log_info "重启单个服务: $service"
                echo ""
                restart_single_service "$service"
            else
                # 重启所有服务
                restart_all
            fi
            ;;
        status)
            if [ -n "$service" ]; then
                # 查看单个服务状态
                status_single_service "$service"
            else
                # 查看所有服务状态
                status_all
            fi
            ;;
    esac
}

main "$@"