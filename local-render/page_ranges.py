"""Resolve original HTML page ranges without renumbering slides."""
import re

def select_pages(total, ranges='', start_page=1, skip_cover=False):
    if ranges.strip():
        selected=[]
        for part in re.split(r'[,，、;；]+', ranges.strip()):
            match=re.fullmatch(r'\s*(\d+)\s*(?:[-—–至~～]\s*(\d+))?\s*',part)
            if not match:
                raise ValueError('页码范围格式错误，请填写如 5-10,20-25 或 3')
            first=int(match[1]);last=int(match[2] or first)
            if not 1<=first<=last<=total:
                raise ValueError(f'页码范围必须在 1 到 {total} 之间，结束页不能小于开始页')
            selected.extend(range(first-1,last))
        selected=sorted(set(selected))
    else:
        if not 1<=start_page<=total:
            raise ValueError(f'起始页必须在 1 到 {total} 之间')
        selected=list(range(start_page-1,total))
    if skip_cover:
        selected=[i for i in selected if i!=0]
    if not selected:
        raise ValueError('所选范围没有可渲染页面，请检查跳过封面设置')
    return selected
