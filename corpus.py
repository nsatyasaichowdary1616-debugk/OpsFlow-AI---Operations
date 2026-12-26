"""Generate fictional development and evaluation PDFs. No application imports."""

from pathlib import Path
import json, random, io
from reportlab.pdfgen.canvas import Canvas
from PIL import Image, ImageDraw


def generate(folder):
    folder.mkdir(exist_ok=True, parents=True)
    cases = []
    for i in range(100):
        j = i % 20
        base = i - j
        # Block-local related invoices never cross the development split.
        k = base + 1 if j in (2, 3, 4) else i
        number = ["ST/%04d", "N-%05d", "%06d"][k % 3] % (7000 + k)
        vendor = [
            "Atlas Supplies",
            "Apex Technologies",
            "Vertex Studio",
            "Fictional Paper Works",
        ][k % 4]
        date = f"2025-{k % 12 + 1:02}-{k % 27 + 1:02}"
        sub = (123456 if j == 5 else 1000 + 100 * k) * 100 + (100 if j == 4 else 0)
        rate = [0, 5, 12, 18][k % 4]
        tax = sub * rate // 100
        total = sub + tax + (20000 if j == 6 else 0)
        amounts = [sub // 2, sub - sub // 2]
        fmt = lambda a: f"{a // 100}.{a % 100:02}"
        subtotal = fmt(sub) if j != 5 else "1,23,456.00"
        lines = [
            ("Supplier" if k % 2 else "Vendor") + ": " + vendor,
            ("Invoice No" if k % 3 else "Invoice") + ": " + number,
            "Date: " + date,
            "Currency: " + ("USD" if j == 7 else "INR"),
        ]
        if j == 8:
            lines.pop(1)
        if k % 2:
            lines.reverse()
        if j == 9:
            lines += ["Discount applied before tax"]
        scan = j in (15, 16, 17, 18)
        if not scan:
            lines.extend(
                [
                    f"Item: {label}|1|{fmt(a)}"
                    for label, a in zip(["Print", "Design"], amounts)
                ]
            )
        lines += ["Subtotal: " + subtotal]
        lines += (
            ["IGST: " + fmt(tax)]
            if k % 2
            else ["CGST: " + fmt(tax // 2), "SGST: " + fmt(tax - tax // 2)]
        )
        lines += ["Total: " + fmt(total)]
        if j == 19:
            lines = ["Request for a consultation", "Please confirm availability."]
        dest = folder / f"paper-{i:03}.pdf"
        p = Canvas(str(dest), pagesize=(500, 680), invariant=1)
        if scan:
            from PIL import ImageFont

            im = Image.new("L", (1000, 1360), 255)
            draw = ImageDraw.Draw(im)
            font = ImageFont.load_default(size=32)
            for idx, line in enumerate(["TAX INVOICE"] + lines):
                draw.text((80, 80 + idx * 100), line, font=font, fill=0)
            if j == 16:
                im = im.rotate(90)
            if j == 17:
                im = im.resize((340, 462)).resize(im.size)
            if j == 18:
                r = random.Random(i)
                for _ in range(15000):
                    draw.point(
                        (r.randrange(1000), r.randrange(1360)), fill=r.randrange(255)
                    )
            p.drawInlineImage(im, 0, 0, 500, 680)
        else:
            p.setFillColorRGB(0.1, 0.23, 0.36)
            p.setFont("Helvetica-Bold", 23)
            p.drawString(35, 620, "ENQUIRY" if j == 19 else "TAX INVOICE")
            p.setFont("Helvetica", 14)
            for idx, line in enumerate(lines):
                p.drawString(
                    35 + (110 if idx >= 4 and k % 3 else 0), 565 - 42 * idx, line
                )
            p.setFont("Helvetica", 10)
            p.drawString(35, 42, f"SYNTHETIC   /   Copy {i}")
        p.save()
        if j == 2:
            dest.write_bytes((folder / f"paper-{k:03}.pdf").read_bytes())
        cases.append(
            dict(
                file=dest.name,
                split="dev" if i < 20 else "holdout",
                mode="ocr" if scan else "native",
                case={
                    2: "exact",
                    3: "semantic",
                    4: "near",
                    5: "indian",
                    6: "mismatch",
                    7: "USD",
                    8: "missing",
                    9: "discount",
                    15: "scan",
                    16: "rotated",
                    17: "low resolution",
                    18: "noise",
                    19: "enquiry",
                }.get(j, "regular"),
                duplicate=j in (2, 3),
                doc_number=number,
                vendor_id=vendor,
                doc_date=date,
                total=total,
                tax=tax,
                items=None if scan else amounts,
                complete=j not in (8, 19),
            )
        )
    return cases


if __name__ == "__main__":
    data = generate(Path("evaluation/pdfs"))
    Path("evaluation/manifest.json").write_text(json.dumps(data, indent=2) + "\n")
