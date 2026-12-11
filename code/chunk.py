import re, json, glob, os
from bs4 import BeautifulSoup

# using intel's 10k  section titles
INTEL = ["A Year in Review", "Segments and Prior Year Results", "Consolidated Revenue", "Consolidated Gross Margin",
         "Operating Expenses", "Restructuring and Other Charges", "Liquidity and Capital Resources",
         "Critical Accounting Estimates", "Risk Factors", "Sales and Marketing",
         "Quantitative and Qualitative Disclosures About Market Risk", "Cybersecurity", "Properties",
         "Market for Our Common Stock", "Financial Statements and Supplemental Details", "Research and Development",
         "Supply Chain", "Customers"]


def read_blocks(path):
    soup = BeautifulSoup(open(path).read(), "lxml")
    for h in soup.body.find_all(style=lambda x: x and "display:none" in x):
        h.decompose()
    blocks = []
    for el in soup.body.find_all(["div", "p", "table"]):
        if el.find_parent("table"):
            continue
        if el.name == "table":
            rows = []
            for tr in el.find_all("tr"):
                row = []
                for td in tr.find_all(["td", "th"]):
                    c = td.get_text(" ", strip=True)
                    # the filings put $, % and ) in their own cells
                    if c in ("%", ")", ")%", "pts", "bps") and row:
                        row[-1] += c
                    elif c not in ("", "$"):
                        row.append(c)
                if row:
                    rows.append(row)
            if sum(len(r) for r in rows) > 2:
                blocks.append(rows)
        elif not el.find(["div", "p", "table"]):
            t = el.get_text(" ", strip=True)
            if t and t != "Table of Contents" and not re.match(r"^\d+$", t):
                blocks.append(t)
    return blocks


def table_lines(rows):
    # rows before the first row with numbers in it are the column headers
    cols, body = [], []
    for r in rows:
        nums = [x for x in r if re.match(r"^[\(\$]*-?[\d,\.]+[\)%]*$", x) or x in ("—", "-", "—%")]
        if not body and all(re.match(r"^(19|20)\d\d$", x) for x in nums) and not (len(r) == 1 and len(r[0]) > 60):
            for i, x in enumerate(r):
                if i < len(cols):
                    cols[i] += " " + x
                else:
                    cols.append(x)
        else:
            body.append(r)
    lines = []
    for r in body:
        vals = r[1:]
        # values line up with the rightmost columns
        start = len(cols) - len(vals)
        parts = [cols[start + i] + " " + v if start + i >= 0 else v for i, v in enumerate(vals)]
        lines.append((r[0] + ": " + "; ".join(parts)).strip())
    return cols, body, lines


naive, struct = [], []
for path in sorted(glob.glob("data/raw/*_10-K_*.htm")):
    name = os.path.basename(path)[:-4]
    tick, fy = name.split("_")[0], name.split("_")[2]
    blocks = read_blocks(path)

    # naive - every word in order and tables flattened and cut every 256 words
    words = []
    for b in blocks:
        words += b.split() if type(b) == str else " ".join(" ".join(r) for r in b).split()
    for i in range(0, len(words), 256):
        naive.append({"id": "%s-n%d" % (name, i // 256), "company": tick, "fy": fy, "text": " ".join(words[i:i + 256])})

    # structured - prose stays inside its section and every table is its own passage
    mine = []
    section = "Cover"
    buf = []
    prev = ""

    def add(kind, body, flat):
        meta = "%s 10-K %s | %s\n" % (tick, fy, section)
        mine.append({"id": "%s-s%d" % (name, len(mine)), "company": tick, "fy": fy, "section": section, "type": kind,
                     "text": meta + body, "noheaders": meta + flat, "nometa": body})

    def flush():
        if buf:
            add("prose", " ".join(buf), " ".join(buf))
        buf.clear()

    for b in blocks:
        if type(b) == str:
            if (re.match(r"^item\s+\d+[a-c]?\b", b, re.I) and len(b) < 200) or (tick == "INTC" and b in INTEL):
                flush()
                section = " ".join(b.split())
                continue
            ws = b.split()
            if len(" ".join(buf).split()) + len(ws) > 256:
                flush()
            while len(ws) > 256:
                add("prose", " ".join(ws[:256]), " ".join(ws[:256]))
                ws = ws[256:]
            if ws:
                buf.append(" ".join(ws))
            prev = b
        else:
            flush()
            cap = prev if len(prev.split()) <= 60 else " ".join(prev.split()[-60:])
            cols, body, lines = table_lines(b)
            head = "Table: " + cap + "\n" + ("Columns: " + " | ".join(cols) + "\n" if cols else "")
            # a long table is split and each piece repeats the caption and headers
            piece, rows = [], []
            for ln, r in zip(lines, body):
                if piece and len((head + " ".join(piece) + ln).split()) > 256:
                    add("table", head + "\n".join(piece), cap + " " + " ".join(" ".join(x) for x in rows))
                    piece, rows = [], []
                piece.append(ln)
                rows.append(r)
            if piece:
                add("table", head + "\n".join(piece), cap + " " + " ".join(" ".join(x) for x in rows))
    flush()
    struct += mine
    print(name, len(mine))

os.makedirs("data/passages", exist_ok=True)
json.dump(naive, open("data/passages/naive.json", "w"))
json.dump(struct, open("data/passages/struct.json", "w"))
