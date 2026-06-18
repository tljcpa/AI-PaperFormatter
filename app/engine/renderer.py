import os
import json
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from typing import Tuple, List, Optional

from app.models.schema import DocumentDSL, ContentType, FontStyle, Alignment

class DocxRenderer:
    """
    物理渲染引擎：将 DocumentDSL 数据结构转换为二进制 .docx 文件。
    """

    def __init__(self):
        pass

    def _hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """将 Hex (#000000) 转为 RGB Tuple"""
        if not hex_color:
            return (0, 0, 0)
        hex_color = hex_color.lstrip('#')
        try:
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        except:
            return (0, 0, 0)

    def _apply_paragraph_format(self, paragraph, style: FontStyle):
        """应用段落级样式 (对齐、缩进、行距)"""
        if not style:
            return

        # 1. 对齐
        if style.align == Alignment.CENTER:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif style.align == Alignment.RIGHT:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif style.align == Alignment.JUSTIFY:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif style.align == Alignment.LEFT:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

        # 2. 行距
        if style.line_spacing:
            paragraph.paragraph_format.line_spacing = style.line_spacing
        
        # 3. 段间距
        if style.space_before:
            paragraph.paragraph_format.space_before = Pt(style.space_before)
        if style.space_after:
            paragraph.paragraph_format.space_after = Pt(style.space_after)

    def _apply_run_format(self, run, style: FontStyle):
        """应用字符级样式 (字体、大小、颜色、粗体)"""
        if not style:
            return

        # 1. 字体大小
        if style.size:
            run.font.size = Pt(style.size)

        # 2. 粗体/斜体
        if style.bold is not None:
            run.font.bold = style.bold
        if style.italic is not None:
            run.font.italic = style.italic

        # 3. 颜色
        if style.color:
            run.font.color.rgb = RGBColor(*self._hex_to_rgb(style.color))

        # 4. 字体设置 (核心：中西文兼容)
        if style.family:
            run.font.name = style.family
            # 强制设置东亚字体 (针对中文)
            run._element.rPr.rFonts.set(qn('w:eastAsia'), style.family)

    def _parse_table_data(self, source_data: Optional[str]) -> List[List[str]]:
        """
        解析表格原始数据。
        source_data 约定为 JSON 字符串，描述一个二维数组 (行列结构)。
        支持两种结构：
        1. 直接的二维数组: [["表头1","表头2"], ["a","b"]]
        2. 带 rows 字段的对象: {"rows": [["表头1","表头2"], ["a","b"]]}
        解析失败时返回空列表，由调用方决定如何降级处理。
        """
        # 没有数据直接返回空，避免后续 json.loads 报错
        if not source_data:
            return []

        try:
            parsed = json.loads(source_data)
        except Exception:
            # 不是合法 JSON，无法构造表格，返回空让调用方降级
            return []

        # 兼容对象形式：取出 rows 字段
        if isinstance(parsed, dict):
            parsed = parsed.get("rows", [])

        # 此时必须是 list，否则视为非法
        if not isinstance(parsed, list):
            return []

        # 逐行规整：每个单元格统一转成字符串，防止数字/None 导致 add_run 报错
        normalized_rows = []
        for row in parsed:
            # 单行也必须是 list，否则跳过这一行
            if not isinstance(row, list):
                continue
            normalized_cells = []
            for cell in row:
                if cell is None:
                    normalized_cells.append("")
                else:
                    normalized_cells.append(str(cell))
            normalized_rows.append(normalized_cells)

        return normalized_rows

    def _render_table(self, doc, rows: List[List[str]], style: FontStyle):
        """
        将二维数据渲染为 Word 表格。
        - 列数取所有行中的最大列数，短行自动补空单元格。
        - 第一行视为表头，加粗显示。
        - 表格整体居中，使用 Table Grid 样式带网格线。
        - 单元格文字沿用传入的 caption 样式 (字体/字号)，但不强制其对齐方式。
        """
        # 计算列数：取最长一行的长度，保证不会因列数不齐而越界
        max_cols = 0
        for row in rows:
            if len(row) > max_cols:
                max_cols = len(row)

        # 行数或列数为 0 时无法建表，直接返回
        if max_cols == 0 or len(rows) == 0:
            return

        # 创建表格，初始为 0 行，逐行 add_row，避免预留空行
        table = doc.add_table(rows=0, cols=max_cols)

        # 使用内置 Table Grid 样式，确保打印出网格线
        try:
            table.style = "Table Grid"
        except Exception:
            # 某些环境下样式名缺失，忽略即可，表格仍可生成
            pass

        # 表格整体居中
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        # 逐行写入
        for row_index, row_data in enumerate(rows):
            cells = table.add_row().cells
            for col_index in range(max_cols):
                # 短行补空字符串
                if col_index < len(row_data):
                    cell_text = row_data[col_index]
                else:
                    cell_text = ""

                cell = cells[col_index]
                # 单元格默认自带一个空段落，复用它而不是新增
                paragraph = cell.paragraphs[0]
                run = paragraph.add_run(cell_text)

                # 应用字符级样式 (字体/字号/颜色)
                if style:
                    self._apply_run_format(run, style)

                # 第一行作为表头加粗
                if row_index == 0:
                    run.font.bold = True

    def render(self, dsl: DocumentDSL, output_path: str) -> str:
        """
        渲染入口函数。
        """
        doc = Document()

        # 遍历 DSL 中的每一个内容块
        for block in dsl.content_blocks:
            
            # --- 确定当前块使用的样式 ---
            # 逻辑：Global Style < Override Style
            
            # 1. 获取该类型的全局默认样式
            base_style = getattr(dsl.style_config, block.type.value, None)
            
            # 2. 检查是否有块级覆盖 (User Override specific block)
            active_style = base_style
            if block.style_override:
                # 这里做一个简单的属性覆盖合并 (浅层)
                # 实际生产中可以使用 MergerEngine._deep_update
                if active_style:
                    # 复制一份以免修改全局配置
                    active_style = active_style.model_copy(update=block.style_override.model_dump(exclude_unset=True))
                else:
                    active_style = block.style_override

            # --- 执行渲染 ---
            if block.type in [ContentType.HEADING_1, ContentType.HEADING_2, ContentType.HEADING_3, ContentType.BODY_TEXT, ContentType.CAPTION]:
                # 创建段落
                p = doc.add_paragraph()
                # 应用段落样式
                if active_style:
                    self._apply_paragraph_format(p, active_style)
                
                # 添加文字 Run
                run = p.add_run(block.text)
                # 应用文字样式
                if active_style:
                    self._apply_run_format(run, active_style)
            
            elif block.type == ContentType.IMAGE_HOOK:
                # 简单处理图片占位符
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(f"[图片占位符: {block.source_data}]")
                run.font.color.rgb = RGBColor(255, 0, 0)

            elif block.type == ContentType.TABLE_HOOK:
                # 表格钩子：把 source_data 中的二维数据真正插入为 Word 表格
                rows = self._parse_table_data(block.source_data)

                if rows:
                    # 表格单元格沿用 caption 样式 (论文里表格文字一般与图表说明字体一致)
                    table_text_style = getattr(dsl.style_config, ContentType.CAPTION.value, None)

                    # 如果 block.text 不为空，作为表格标题/说明放在表格上方
                    # (中文论文规范中表标题在表上方，故先渲染标题再渲染表格)
                    if block.text:
                        caption_p = doc.add_paragraph()
                        if table_text_style:
                            self._apply_paragraph_format(caption_p, table_text_style)
                        caption_run = caption_p.add_run(block.text)
                        if table_text_style:
                            self._apply_run_format(caption_run, table_text_style)

                    self._render_table(doc, rows, table_text_style)
                else:
                    # 解析失败时降级为红色占位符，保证流程不中断且问题可见
                    p = doc.add_paragraph()
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = p.add_run(f"[表格数据解析失败: {block.source_data}]")
                    run.font.color.rgb = RGBColor(255, 0, 0)

        # 保存文件
        doc.save(output_path)
        return output_path

# 单例导出
renderer = DocxRenderer() 
