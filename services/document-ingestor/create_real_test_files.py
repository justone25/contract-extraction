#!/usr/bin/env python3
"""
创建真实的测试文件
用于测试文档处理功能
"""
import os
import sys

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))

def create_real_docx():
    """创建真实的 DOCX 文件"""
    try:
        from docx import Document
        from docx.shared import Inches

        # 创建文档
        doc = Document()

        # 添加标题
        doc.add_heading('借款合同', 0)

        # 添加内容
        paragraph = doc.add_paragraph('第一条 当事人信息')
        paragraph = doc.add_paragraph('甲方：ABC科技有限公司')
        paragraph = doc.add_paragraph('乙方：XYZ金融有限公司')

        paragraph = doc.add_paragraph('第二条 借款金额')
        paragraph = doc.add_paragraph('借款金额：500,000.00元')

        paragraph = doc.add_paragraph('第三条 借款期限')
        paragraph = doc.add_paragraph('借款期限：12个月')
        paragraph = doc.add_paragraph('借款日期：2024年01月01日')

        paragraph = doc.add_paragraph('第四条 利率')
        paragraph = doc.add_paragraph('年利率：5%')

        # 保存文件
        doc.save('test_contract.docx')
        print("✅ 真实 DOCX 文件创建成功: test_contract.docx")
        return True

    except ImportError:
        print("❌ python-docx 不可用，无法创建真实 DOCX 文件")
        return False
    except Exception as e:
        print(f"❌ 创建 DOCX 文件失败: {e}")
        return False

def create_test_text():
    """创建测试文本文件"""
    content = """借款合同

第一条 当事人信息
甲方：张三（身份证号：123456789012345678）
乙方：李四（身份证号：987654321098765432）

第二条 借款金额
借款金额：100,000.00元
大写：人民币拾万元整

第三条 借款期限
借款期限：6个月
借款日期：2024年01月01日
还款日期：2024年07月01日

第四条 利率和费用
年利率：6%
利息总额：3,000.00元

第五条 担保条款
担保人：王五
担保范围：本金及利息
担保方式：连带责任保证

第六条 违约责任
逾期利率：每日万分之五
违约金：借款金额的10%

甲方签字：__________
乙方签字：__________
日期：2024年01月01日
"""

    with open('test_contract.txt', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ 测试文本文件创建成功: test_contract.txt")

def create_simple_pdf():
    """创建简单的 PDF 文件（使用 reportlab）"""
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter

        c = canvas.Canvas("test_contract.pdf", pagesize=letter)
        width, height = letter

        # 标题
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, height - 100, "借款合同")

        # 内容
        c.setFont("Helvetica", 12)
        text_lines = [
            "第一条 当事人信息",
            "甲方：ABC公司",
            "乙方：XYZ公司",
            "",
            "第二条 借款金额",
            "借款金额：200,000.00元",
            "",
            "第三条 借款期限",
            "借款期限：12个月",
            "借款日期：2024年01月01日"
        ]

        y_position = height - 150
        for line in text_lines:
            c.drawString(100, y_position, line)
            y_position -= 20

        c.save()
        print("✅ 简单 PDF 文件创建成功: test_contract.pdf")
        return True

    except ImportError:
        print("❌ reportlab 不可用，无法创建 PDF 文件")
        return False
    except Exception as e:
        print(f"❌ 创建 PDF 文件失败: {e}")
        return False

def create_simple_image():
    """创建简单的图片文件（使用 PIL）"""
    try:
        from PIL import Image, ImageDraw, ImageFont

        # 创建白色背景图片
        img = Image.new('RGB', (800, 600), color='white')
        draw = ImageDraw.Draw(img)

        # 尝试使用默认字体
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 20)
        except:
            font = ImageFont.load_default()

        # 绘制文本
        text_lines = [
            "担保合同",
            "",
            "甲方：王五",
            "乙方：银行",
            "",
            "担保金额：300,000.00元",
            "担保期限：24个月",
            "担保方式：房产抵押",
            "",
            "签订日期：2024年01月01日"
        ]

        y_position = 50
        for line in text_lines:
            draw.text((50, y_position), line, fill='black', font=font)
            y_position += 40

        # 保存图片
        img.save('test_contract.jpg')
        print("✅ 简单 JPG 图片创建成功: test_contract.jpg")
        return True

    except ImportError:
        print("❌ PIL 不可用，无法创建图片文件")
        return False
    except Exception as e:
        print(f"❌ 创建图片文件失败: {e}")
        return False

def main():
    """主函数"""
    print("🔧 创建真实测试文件")
    print("=" * 40)

    # 创建各种测试文件
    create_test_text()
    create_real_docx()
    create_simple_pdf()
    create_simple_image()

    print("\n✅ 测试文件创建完成")
    print("\n📋 可用的测试文件:")
    for file in ['test_contract.txt', 'test_contract.docx', 'test_contract.pdf', 'test_contract.jpg']:
        if os.path.exists(file):
            size = os.path.getsize(file)
            print(f"   ✅ {file} ({size} 字节)")
        else:
            print(f"   ❌ {file} (未创建)")

    print("\n💡 使用方法:")
    print("   python test_with_real_files.py")

if __name__ == "__main__":
    main()