from functools import lru_cache
from io import BytesIO

from fastapi import HTTPException


@lru_cache(maxsize=1)
def engine():
    from rapidocr import RapidOCR
    return RapidOCR()


def extract(data: bytes) -> str:
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(413, "文件请控制在 8 MB 以内")
    try:
        if data.startswith(b"%PDF-"):
            from pypdf import PdfReader
            pdf = PdfReader(BytesIO(data))
            if pdf.is_encrypted or len(pdf.pages) > 10:
                raise HTTPException(422, "请使用未加密且不超过 10 页的简历")
            text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        else:
            from PIL import Image
            with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as img:
                if img.width * img.height > 20_000_000:
                    raise HTTPException(413, "图片分辨率过高，请裁剪后重试")
                img.thumbnail((2200, 2200))
                output = engine()(img.convert("RGB"))
                text = "\n".join(output.txts or [])
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "读取失败，请换清晰的 JPG、PNG、WebP 或文字版 PDF，也可以直接输入。") from None
    if not text.strip():
        raise HTTPException(422, "未识别到文字，扫描版 PDF 请改传截图，也可直接描述。")
    if len(text) > 10000:
        raise HTTPException(422, "内容过长，请截取与求职有关的部分。")
    return text.strip()
