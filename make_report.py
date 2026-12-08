from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image, Table,
                                TableStyle, PageBreak, KeepTogether)


ROOT = Path(__file__).resolve().parent
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/Library/Fonts/Arial.ttf",
]
FONT_PATH = next((p for p in FONT_CANDIDATES if Path(p).exists()), None)

if FONT_PATH is None:
    raise RuntimeError("Install DejaVu Sans or Arial to build the PDF report.")

pdfmetrics.registerFont(TTFont("DejaVu", FONT_PATH))
PLOTS = ROOT / "plots"
OUT = ROOT / "report.pdf"

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="MainTitle", parent=styles["Title"], fontName="DejaVu",
                          fontSize=21, leading=25, alignment=TA_CENTER, spaceAfter=8))
styles.add(ParagraphStyle(name="FamilyTitle", parent=styles["Heading1"], fontName="DejaVu", fontSize=17,
                          leading=20, spaceAfter=8))
styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontName="DejaVu", fontSize=9.5,
                          leading=13, alignment=TA_LEFT, spaceAfter=7))
styles.add(ParagraphStyle(name="CaptionSmall", parent=styles["BodyText"], fontName="DejaVu", fontSize=8,
                          leading=10, textColor=colors.HexColor("#555555")))

story = []
story.append(Paragraph("Домашнее задание 3. Push-Relabel", styles["MainTitle"]))
story.append(Paragraph("Сравнение FIFO, Global relabeling, Highest-label и Gap relabeling", ParagraphStyle(name="SubTitle", parent=styles["Heading2"], fontName="DejaVu", fontSize=13, leading=16)))
story.append(Spacer(1, 0.25*cm))

p1 = ("На открытых тестах выполнено 144 запуска (24 графа x 6 конфигураций); 132 завершились за 60 с "
      "и во всех найденный поток совпал с answers.json, 12 остановлены по таймауту (FIFO - 6, HL - 3, "
      "FIFO+GR - 1, HL+GR+Gap - 2). Ключевая эвристика - global relabeling: на genrmf_long и rlg_wide при "
      "|V| ~ 16 тыс. FIFO не укладывается в минуту, а FIFO+GR решает задачу за ~ 1.4 с, HL+GR+Gap - за ~ 1.2 с. "
      "Gap сам по себе тоже сильно помогает (FIFO+Gap: genrmf_long 10.6 с, rlg_wide 3.0 с) и обычно уступает "
      "global, кроме vision_grid, где FIFO+Gap быстрее всех (0.25 с). "
      "Highest-label без global и gap хуже всех: на vision_grid 23.8 с против 0.8 с у FIFO (|V| ~ 16 тыс.), "
      "на rlg_wide таймаут. Вместе с global он выигрывает только на genrmf_long (HL+GR 0.55 с - лучший результат), "
      "а на rlg_wide и vision_grid без gap остаётся заметно хуже FIFO+GR (4.7 с против 1.4 с и 18.4 с против 0.4 с). "
      "Универсально лучшей комбинации нет: в среднем лидируют FIFO+GR и HL+GR+Gap, а на ak эвристики не "
      "помогают (FIFO 17.6 с, FIFO+Gap 15.4 с, варианты с HL 34-48 с).")
p2 = ("Собственный граф: узкий путь s-t и большая мёртвая компонента - сильно связный клубок (двунаправленное "
      "кольцо плюс случайные рёбра), в который s заливает поток, но выхода в t нет. Без эвристик избыток "
      "циркулирует внутри клубка, пока высоты не дорастут до |V|, поэтому число Relabel у FIFO растёт примерно "
      "квадратично (23341 при |V| = 256 -> 8.7 млн при |V| = 4096, время 0.1 с -> 45 с). Global relabeling одним "
      "обратным BFS от стока помечает всю компоненту недостижимой (высота |V| + 1): обычных Relabel 0, время "
      "0.5 - 7 мс (в ~6700 раз быстрее FIFO при |V| = 4096). Gap тоже помогает (131 мс), highest-label без них даёт "
      "5.1 с. Поток во всех вариантах равен 1000000.")
story.append(Paragraph(p1, styles["BodySmall"]))
story.append(Paragraph(p2, styles["BodySmall"]))
p3 = ("<b>Воспроизведение</b> (Python 3.10+):<br/>"
      "python benchmark.py --tests tests --out results.csv --timeout 60 - замеры на публичных тестах "
      "(--configs и --families выбирают конфигурации и семейства;<br/>FIFO+Gap, HL и HL+GR измерены отдельным запуском "
      "--configs FIFO+Gap HL HL+GR --out results_rest.csv);<br/>"
      " python generate_custom.py -n 2048 --out custom_graph.txt и "
      "python benchmark_custom.py --sizes 256 512 1024 2048 4096 --out custom_results.csv - собственный граф.<br/>"
      "Обозначения: FIFO - базовый PushRelabel, GR - global relabeling, Gap - gap relabeling, "
      "HL - highest-label. Счётчик push включает начальное насыщение рёбер из s.")
story.append(Paragraph(p3, styles["CaptionSmall"]))
story.append(Paragraph("Все графики построены по CSV;<br/>"
                       "время включает создание остаточной сети и работу алгоритма, "
                       "но не чтение/разбор входного файла. Обрыв линии на графике означает, "
                       "что запуск не уложился в 60 с (таймаут).", styles["CaptionSmall"]))
story.append(PageBreak())

families = [
    ("ac", "Плотный ациклический граф"),
    ("ak", "Тест Черкасского-Гольдберга"),
    ("genrmf_long", "Длинная цепочка 2D-решёток"),
    ("rlg_wide", "Широкий слоистый граф"),
    ("vision_grid", "2D-решётка (vision_grid)"),
    ("custom_dead_end", "Собственный граф: dead-end клубок"),
]
labels = [("time_ms", "Время, мс"), ("pushes", "Число Push"), ("relabels", "Число обычных Relabel")]

for idx, (family, title) in enumerate(families):
    story.append(Paragraph(title, styles["FamilyTitle"]))
    imgs = []
    
    for metric, label in labels:
        path = PLOTS / f"{family}_{metric}.png"
        
        if path.exists():
            img = Image(str(path), width=12.8*cm, height=8.0*cm)
            imgs.append([img])
        else:
            imgs.append([Paragraph(f"Нет графика: {label}", styles["BodySmall"])])
            
    table = Table(imgs, colWidths=[13.0*cm])
    table.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 1),
        ("RIGHTPADDING", (0,0), (-1,-1), 1),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ]))
    story.append(table)
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Сверху вниз: время выполнения, число Push, число обычных Relabel.",
                               styles["CaptionSmall"]))
    
    if idx != len(families)-1:
        story.append(PageBreak())

doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                        rightMargin=1.1*cm, leftMargin=1.1*cm,
                        topMargin=1.0*cm, bottomMargin=1.0*cm)
doc.build(story)
print(OUT)
