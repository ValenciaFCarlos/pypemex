"""Builds a tiny text-only PDF from lists of lines, so tests need no real PDF in the repo."""


def _escape(text: str) -> str:
    safe = text.encode("cp1252", "replace").decode("cp1252")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(pages: list[list]) -> bytes:
    """One page per list of lines (Helvetica 7 pt, one line per row, top to bottom).

    A line is a string, or a list of ``(x, text)`` cells printed at those horizontal positions (points)."""
    objects: dict[int, bytes] = {1: b"<< /Type /Catalog /Pages 2 0 R >>"}
    kids = [3 + 2 * i for i in range(len(pages))]
    objects[2] = ("<< /Type /Pages /Count %d /Kids [%s] >>" % (
        len(pages), " ".join(f"{k} 0 R" for k in kids))).encode()
    font = 3 + 2 * len(pages)
    for index, lines in enumerate(pages):
        page, content = 3 + 2 * index, 4 + 2 * index
        ops = ["BT", "/F1 7 Tf", "9 TL", "15 780 Td"]
        for line in lines:
            if not isinstance(line, str):   # a line of cells: [(x in points, text), ...] at fixed positions
                ops.append("T*")
                moved = 0
                for x, text in line:
                    ops.append(f"{x - 15 - moved} 0 Td ({_escape(text)}) Tj")
                    moved = x - 15
                ops.append(f"{-moved} 0 Td")
                continue
            ops.append(f"({_escape(line)}) '")
        ops.append("ET")
        stream = "\n".join(ops).encode("cp1252", "replace")
        objects[page] = (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Contents {content} 0 R /Resources << /Font << /F1 {font} 0 R >> >> >>"
        ).encode()
        objects[content] = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
    objects[font] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    out = bytearray(b"%PDF-1.4\n")
    offsets = {}
    for number in sorted(objects):
        offsets[number] = len(out)
        out += b"%d 0 obj\n" % number + objects[number] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for number in sorted(objects):
        out += b"%010d 00000 n \n" % offsets[number]
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)
