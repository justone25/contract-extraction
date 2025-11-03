#!/usr/bin/env python3
"""
快速修复 routes.py 语法错误的脚本
"""
import re

def fix_indentation_errors(file_path):
    """修复缩进错误"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')
    fixed_lines = []

    for i, line in enumerate(lines):
        line_num = i + 1

        # 修复特定的缩进问题
        if 'if response.status_code == 200:' in line:
            fixed_lines.append(line)
            # 接下来的几行需要增加缩进
            continue
        elif line_num in [312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324]:
            # 这些行需要正确的缩进 - 比if语句多一级
            if line.strip():
                fixed_lines.append('    ' + line.lstrip())
            else:
                fixed_lines.append(line)
        elif line_num == 325 and 'else:' in line:
            # 这个 else 需要与 if 对应
            fixed_lines.append('                        else:')
        elif line_num == 326 and 'business_id = f"CHAT_' in line:
            fixed_lines.append('                            business_id = f"CHAT_{uuid.uuid4().hex[:8].upper()}"')
        elif line_num == 327 and 'logger.warning' in line:
            fixed_lines.append('                            logger.warning(f"获取业务编号列表失败，生成临时编号: {business_id}")')
        else:
            fixed_lines.append(line)

    # 写回文件
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(fixed_lines))

    print(f"已修复 {file_path} 的缩进错误")

if __name__ == "__main__":
    fix_indentation_errors("api/routes.py")