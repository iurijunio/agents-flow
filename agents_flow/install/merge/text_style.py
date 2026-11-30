"""Line endings, BOM and final new line of a text file, kept across a rewrite."""

from dataclasses import dataclass

BOM = "\ufeff"
CRLF = "\r\n"
LF = "\n"


@dataclass(frozen=True)
class TextStyle:
    """How a file writes its lines."""

    newline: str = LF
    bom: bool = False
    final_newline: bool = True


NEW_FILE = TextStyle()


def split_style(text: str) -> tuple[str, TextStyle]:
    """The text with LF line endings and no BOM, and the style it had."""
    bom = text.startswith(BOM)
    body = text.removeprefix(BOM)
    newline = CRLF if CRLF in body else LF
    body = body.replace(CRLF, LF)
    final = body.endswith(LF) or not body
    return body, TextStyle(newline, bom, final)


def apply_style(body: str, style: TextStyle) -> str:
    """The LF text written back in the given style."""
    body = body.rstrip(LF) + LF if style.final_newline and body else body.rstrip(LF)
    text = body.replace(LF, style.newline)
    return BOM + text if style.bom else text
