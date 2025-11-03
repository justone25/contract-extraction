#!/usr/bin/env python3
"""
快速修复主服务 routes.py 的脚本
"""
import re

def fix_routes_syntax():
    """修复 routes.py 的语法错误"""
    file_path = "api/routes.py"

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 修复第322行的缩进问题
    content = re.sub(
        r'(\s+)logger\.warning\(f"文件上传前生成临时业务编号: \{business_id\}"\)',
        r'                            logger.warning(f"文件上传前生成临时业务编号: {business_id}")',
        content
    )

    # 修复后续几行的缩进
    content = re.sub(
        r'(\s+)content = f\'⚠️ 已生成临时业务编号',
        r'                                content = f\'⚠️ 已生成临时业务编号',
        content
    )

    content = re.sub(
        r'(\s+)yield f"data: \{SSEMessage\(type=\'text\', content=content, message_id=message_id\)\.model_dump_json\(\)\}\\n\\n"',
        r'                                yield f"data: {SSEMessage(type=\'text\', content=content, message_id=message_id).model_dump_json()}\\n\\n"',
        content
    )

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

    print("✅ routes.py 语法错误已修复")

if __name__ == "__main__":
    fix_routes_syntax()