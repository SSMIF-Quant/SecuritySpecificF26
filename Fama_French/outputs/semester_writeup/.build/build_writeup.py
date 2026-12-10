from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


out = Path(__file__).resolve().parents[1] / 'SSMIF Fall 2026 Final Write-Up - Pranav Goyal.docx'
doc = Document()
doc.core_properties.title = 'SSMIF Fall 2026 Final Write-Up'
doc.core_properties.author = 'Pranav Goyal'
doc.core_properties.subject = 'Security Specific team, Fama–French subteam'
section = doc.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = section.bottom_margin = Inches(1)
section.left_margin = section.right_margin = Inches(1)
section.footer_distance = Inches(.45)

for style in doc.styles:
    if style.type in (WD_STYLE_TYPE.PARAGRAPH, WD_STYLE_TYPE.CHARACTER):
        style.font.name = 'Times New Roman'
        style.font.color.rgb = RGBColor(0, 0, 0)
        fonts = style.element.get_or_add_rPr().rFonts
        for attribute in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme', 'csTheme'):
            fonts.attrib.pop(qn('w:' + attribute), None)
        fonts.set(qn('w:eastAsia'), 'Times New Roman')
        fonts.set(qn('w:cs'), 'Times New Roman')

normal = doc.styles['Normal']
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.1
normal.paragraph_format.space_after = Pt(6)
title = doc.styles['Title']
title.font.size = Pt(19)
title.font.bold = True
title.paragraph_format.space_after = Pt(5)
for border in title.element.xpath('./w:pPr/w:pBdr/w:bottom'):
    border.set(qn('w:val'), 'nil')
heading = doc.styles['Heading 1']
heading.font.size = Pt(15)
heading.font.bold = True
heading.paragraph_format.space_before = Pt(11)
heading.paragraph_format.space_after = Pt(5)

footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
field = OxmlElement('w:fldSimple')
field.set(qn('w:instr'), 'PAGE')
footer._p.append(field)


def p(value, style=None):
    return doc.add_paragraph(value, style=style)


def h(value, new_page=False):
    paragraph = doc.add_heading(value, level=1)
    if new_page:
        paragraph.paragraph_format.page_break_before = True
        paragraph.paragraph_format.space_before = Pt(0)


def table(records, widths, numeric=()):
    grid = doc.add_table(rows=0, cols=len(widths))
    grid.style = 'Table Grid'
    grid.autofit = False
    for col, width in zip(grid.columns, widths):
        col.width = Inches(width)
    borders = OxmlElement('w:tblBorders')
    for name in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        border = OxmlElement('w:' + name)
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '4')
        border.set(qn('w:color'), 'D9D9D9')
        borders.append(border)
    grid._tbl.tblPr.append(borders)
    for index, record in enumerate(records):
        row = grid.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        if index == 0:
            row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for column, (cell, value, width) in enumerate(zip(row.cells, record, widths)):
            cell.width = Inches(width)
            cell.text = value
            if index == 0:
                shade = OxmlElement('w:shd')
                shade.set(qn('w:fill'), 'E9EEF4')
                cell._tc.get_or_add_tcPr().append(shade)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_before = Pt(3)
            paragraph.paragraph_format.space_after = Pt(3)
            paragraph.paragraph_format.keep_with_next = index == 0
            if column in numeric:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            for run in paragraph.runs:
                run.bold = index == 0
                run.font.size = Pt(11)


doc.add_heading('SSMIF Fall 2026 Final Write-Up', level=0)
p('Extensions to the Fama–French Five-Factor Model')
p('Pranav Goyal\nSecurity Specific team, Fama–French subteam\nDecember 8, 2026')
p('I studied whether adding equity factors to the Fama–French five-factor model (FF5) helps explain individual stock returns. I began with SPY and Microsoft, then moved the team’s Excel analysis into a reproducible 15-stock study. Average in-sample R² rose from 54.1% for FF5 to 65.9% with all five additions. It fell to 62.2% when I removed each target stock from its own dollar-volume factor. The separate forecasting exercise found little improvement over a historical-mean benchmark.')

h('1. Initial research and data preparation')
p('My first notebook tested 384 factor combinations across SPY and Microsoft, including intercept-only baselines. Along with FF5, momentum and U.S. Quality Minus Junk (QMJ), I tested lagged Amihud illiquidity for Microsoft. I computed the absolute daily return divided by dollar volume, averaged it by month and lagged the result one month. For the later 15-stock study, I used the published Pástor–Stambaugh traded liquidity factor as a common factor across stocks.')
table([
    ('Input', 'Source and use'),
    ('FF5, RF and momentum', 'Kenneth French Data Library. FF5 is the baseline and RF is the risk-free rate.'),
    ('BAB and QMJ', 'AQR’s published U.S. monthly series for beta and quality exposure.'),
    ('Traded liquidity', 'Pástor–Stambaugh LIQ_V monthly return series.'),
    ('Stock histories', 'Excel workbook for legacy replication and volume ranks. Yahoo for prices and dividends, with independent Nasdaq checks.'),
], (1.65, 4.85))

h('2. Workbook replication and source checks')
p('I rebuilt the Excel inputs and regressions in Python, preserving the original workbook. The nine Chevron specifications in the main legacy comparison matched the stored results within the audit tolerance. The FF5 baseline had 71 observations and R² of 0.579757. I reproduced the workbook’s original VOL series and found seven correlation formulas whose inputs differed from their labels.')
p('I checked dates, units and overlapping returns against official factor downloads. I compared Yahoo price and volume histories with Nasdaq for all 15 stocks and checked dividends and splits where independent records were available. For the main analysis, I compounded returns with cash dividends reinvested at the ex-date close on a consistent split basis. I subtracted monthly RF to get stock excess returns.')

h('3. Model design and testing', new_page=True)
p('Every primary regression uses the same 71 months from February 2020 through December 2025. The 15 stocks and ten specifications give 150 primary fits. I also kept corresponding legacy price-return and maximum-available runs, for 450 fits across the three groups.')
table([
    ('Model', 'Factors in addition to FF5', 'Total'),
    ('M1', 'None', '5'),
    ('M2', 'Momentum (MOM)', '6'),
    ('M3', 'Betting Against Beta (BAB)', '6'),
    ('M4', 'Quality Minus Junk (QMJ)', '6'),
    ('M5', 'Traded liquidity (LIQ)', '6'),
    ('M6', 'Original dollar-volume factor (VOL)', '6'),
    ('M7', 'MOM, BAB and QMJ', '8'),
    ('M8', 'MOM, BAB, QMJ and LIQ', '9'),
    ('M9', 'MOM, BAB, QMJ, LIQ and original VOL', '10'),
    ('M10', 'MOM, BAB, QMJ, LIQ and leave-one-out VOL', '10'),
], (0.7, 4.9, 0.9), numeric=(2,))

h('How I built and tested VOL')
p('I ranked the stocks on prior-month dollar volume, approximated by month-end close times monthly shares traded. VOL is this month’s equal-weighted return of the five highest-ranked stocks minus the return of the five lowest. In the original construction, the stock being explained can also contribute to the factor. For M10, I left it out before ranking, kept five stocks in each leg and rebuilt the factor for each target.')
p('I estimated the models by ordinary least squares with an intercept. I compared R² and adjusted R² on matched observations, then tested the added coefficients with conventional nested F-tests and Newey–West HAC Wald tests. HAC allows changes in error variance and serial dependence, using three lags for the 71-month sample. I used Benjamini–Hochberg (BH) and Benjamini–Yekutieli (BY) to control the false discovery rate within defined sets of tests. I also checked residuals, rolling exposures, factor overlap and alternative VOL constructions.')

h('4. Results', new_page=True)
figure = p('')
figure.paragraph_format.keep_with_next = True
figure.add_run().add_picture(str(Path(__file__).with_name('mean_r2_report.png')), width=Inches(6.5))
caption = p('Figure 1. Ordinary in-sample R² averaged across 15 separate stock regressions. Every fit uses February 2020 through December 2025.')
for run in caption.runs:
    run.italic = True
    run.font.size = Pt(10)
p('M8, which includes the four published additions, averaged 59.4% R². M9 reached 65.9% with original VOL, compared with 62.2% for M10. The difference shows that the fitted results are sensitive to how the volume portfolio is formed.')
table([
    ('Addition to FF5', 'Higher adjusted R²', 'HAC + BH at 5%'),
    ('MOM', '6 of 15', '0'),
    ('BAB', '11 of 15', '2'),
    ('QMJ', '5 of 15', '1'),
    ('LIQ', '5 of 15', '2'),
    ('Original VOL', '13 of 15', '11'),
], (2.2, 2.1, 2.2), numeric=(1, 2))
result_note = p('The table uses the original 75 tests, one for each stock and individual addition. BAB improved adjusted R² for the most stocks among the published additions. When I substituted leave-one-out VOL and repeated the adjustment for that revised set, VOL improved adjusted R² in 10 stocks and passed HAC and BH in four. The BAB significance count fell from two to one under the revised adjustment. QMJ correlated 0.695 with FF5’s profitability factor, RMW, suggesting substantial overlap.')
result_note.paragraph_format.space_before = Pt(7)
p('I tested two-month-lagged factors in an expanding-window forecast over 21 evaluation months. Only one of 150 stock-model comparisons beat the historical-mean benchmark on out-of-sample R². The short evaluation period and revised data vintages limit what I can infer about real-time forecasting.')

h('5. Turnover audit', new_page=True)
p('Sid developed the original turnover factor (TUR). He ranked the same 15 stocks on prior-month share volume divided by shares outstanding and used this month’s equal-weighted top-five return minus bottom-five return. His calculation reused each stock’s most recent yfinance shares-outstanding figure across the historical sample. A later snapshot can change how stocks would have ranked using information available at the time.')
p('I found TUR in the workbook audit, reproduced the CVX regression using the saved factor series and documented the difference between the refit R² of 0.635213 and the stored 0.635188. I implemented the ranking procedure and ran 15 separate exploratory regressions on the saved factor. I kept those tests outside the main model comparison. I paused this work pending the original 15 shares figures and retrieval date, which are needed to verify the historical rankings and rebuild leave-one-out TUR.')

h('6. Deliverables and handoff')
p('The Python project preserves the source files and generates a results workbook, CSV tables, figures, a data verification report and a workbook audit. The repository has 49 automated tests covering alignment, return handling, portfolio formation, inference and replication. I also prepared two editable slides and speaker notes for the Quant Team update. The slides show the model specifications and testing workflow, then R² across all 150 stock-model pairs.')
table([
    ('Task', 'Repository location or command'),
    ('Reproduce the study', 'python main.py from the SSMIF directory using cached inputs'),
    ('Run automated checks', 'python -m pytest -q'),
    ('Read the results and data checks', 'outputs/research_results.xlsx and outputs/reports/'),
    ('Review the workbook audit and slides', 'outputs/feature_parity/ and outputs/presentation/'),
], (2.3, 4.2))

h('7. Limitations and next steps')
p('Thirteen stock series still require investigation, primarily for independent dividend and corporate-action coverage. The current figures are provisional and describe a selected group of 15 stocks over 71 months. The next step is to finish return validation and rerun the matched-sample comparisons. If turnover work resumes, the original snapshot would support a replication and historical shares available at each ranking date would support a separate robustness test.')

doc.save(out)
print(out)
