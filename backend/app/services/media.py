"""媒体工具：SVG 占位图生成 & 路径处理"""
from pathlib import Path

from ..config import MEDIA_DIR


def media_url(path: str) -> str:
    """将本地文件路径转为 /media/ 下的公开 URL"""
    if not path:
        return ""
    return f"/media/{Path(path).name}"


def write_svg_placeholder(filename: str, title: str, description: str, tone: str) -> str:
    """生成 SVG 占位图，写入 media 目录，返回文件路径"""
    safe_name = filename.replace("/", "_")
    path = MEDIA_DIR / safe_name
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="768" height="1024">'
        f'<rect width="100%" height="100%" fill="{tone}" />'
        '<rect x="32" y="32" width="704" height="960" rx="28" fill="rgba(255,255,255,0.78)" />'
        f'<text x="64" y="140" font-size="42" font-family="Arial" fill="#10233d">{title}</text>'
        '<foreignObject x="64" y="190" width="640" height="720">'
        '<div xmlns="http://www.w3.org/1999/xhtml" style="font-family:Arial;color:#243b53;font-size:24px;line-height:1.5;">'
        f"{description}"
        "</div>"
        "</foreignObject>"
        "</svg>"
    )
    path.write_text(svg, encoding="utf-8")
    return str(path)
