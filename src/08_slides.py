"""PoC 報告スライド: results/ と figures/ から「メッセージ & ボディ構成」の PDF を作る。"""
# 要件: 做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
#   日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from common import FIGURES, RESULTS, SLIDES, fonts

FONT = fonts[0] if fonts else "Meiryo"
NAVY, INK, SUB, PALE, WHITE, ACCENT = "17324D", "22303C", "5B6770", "EDF2F7", "FFFFFF", "C8640A"
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def text(slide, content: str, x, y, w, h, size=14, color=INK, bold=False, anchor=MSO_ANCHOR.TOP, gap=6,
         align=PP_ALIGN.LEFT, box=None):
    """文字を置く。改行で段落を分け、**で囲んだ部分を太字にする。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    frame = (box or slide.shapes.add_textbox(*map(Inches, (x, y, w, h)))).text_frame
    frame.word_wrap, frame.vertical_anchor = True, anchor
    if box is None:
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    for i, line in enumerate(content.split("\n")):
        par = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        par.space_after, par.alignment = Pt(gap), align
        for k, piece in enumerate(line.split("**")):
            if piece:
                run = par.add_run()
                run.text = piece
                run.font.size, run.font.bold, run.font.name = Pt(size), bold or k % 2 == 1, FONT
                run.font.color.rgb = RGBColor.from_string(color)
                ea = run._r.get_or_add_rPr().makeelement(qn("a:ea"), {"typeface": FONT})
                run._r.get_or_add_rPr().append(ea)


def panel(slide, x, y, w, h, color=PALE):
    """背景用の四角形を置く。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *map(Inches, (x, y, w, h)))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(color)
    shape.line.fill.background()
    shape._element.remove(shape._element.find(qn("p:style")))
    return shape


def page(message: str, summary: str | None = None):
    """結論（メッセージ）をタイトルに置いたページを作る。summary は本文下のまとめ。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    title = slide.shapes.title
    title.left, title.top, title.width, title.height = map(Inches, (0.6, 0.4, 12.13, 1.05))
    title.text_frame.margin_left = title.text_frame.margin_right = 0
    text(slide, message, 0, 0, 0, 0, 25, NAVY, True, MSO_ANCHOR.MIDDLE, 0, box=title)
    if summary:
        panel(slide, 0.6, 6.0, 12.13, 0.9)
        text(slide, summary, 0.85, 6.0, 11.65, 0.9, 15, anchor=MSO_ANCHOR.MIDDLE, gap=2)
    text(slide, str(len(prs.slides)), 11.73, 7.08, 1, 0.25, 10, SUB, align=PP_ALIGN.RIGHT)
    return slide


def picture(slide, name: str, x, y, w, h):
    """図を縦横比を保って枠内の中央に置く。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    iw, ih = Image.open(FIGURES / f"{name}.png").size
    scale = min(w / iw, h / ih)
    slide.shapes.add_picture(str(FIGURES / f"{name}.png"), Inches(x + (w - iw * scale) / 2),
                             Inches(y + (h - ih * scale) / 2), Inches(iw * scale), Inches(ih * scale))


def table(slide, rows, x, y, widths, height=0.5, size=13):
    """1行目を見出しとする表を置く。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    t = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)),
                               Inches(height * len(rows))).table
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(height)
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(NAVY if i == 0 else PALE if i % 2 == 0 else WHITE)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            frame = cell.text_frame
            text(slide, str(value), 0, 0, 0, 0, size, WHITE if i == 0 else INK, i == 0, MSO_ANCHOR.MIDDLE, 0,
                 box=type("Box", (), {"text_frame": frame}))


def timeline(slide):
    """学習・検証・テストの分け方を図にする。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    left, month = 2.3, 10.4 / 24
    for m in range(0, 24, 3):
        text(slide, f"{2016 + (m + 6) // 12}/{(m + 6) % 12 + 1}", left + m * month, 1.65, 1, 0.3, 12, SUB)
    for i in range(4):
        y, test = 2.0 + i * 0.45, 12 + 3 * i
        text(slide, f"区間{i + 1}", 0.6, y, 1.5, 0.34, 14, anchor=MSO_ANCHOR.MIDDLE)
        for start, length, color in ((0, test - 2, "B9C4CE"), (test - 2, 2, "E9B36B"), (test, 3, "1F5FA8")):
            panel(slide, left + start * month, y, length * month - 0.03, 0.34, color)
    text(slide, "灰: 学習　　橙: 検証（木の本数、上限の幅を決める）　　青: テスト（評価だけに使う）", left, 3.85, 10, 0.3, 13, SUB)


def build() -> None:
    """全15ページを組み立てる。数値はすべて results/ から読む。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    acc = pd.read_csv(RESULTS / "accuracy.csv").set_index(["dataset", "h", "model"])
    head = pd.read_csv(RESULTS / "value_headroom.csv").set_index(["dataset", "h", "model"])
    alarm = pd.read_csv(RESULTS / "value_alarm.csv").set_index(["dataset", "h", "model"])
    cond = pd.read_csv(RESULTS / "error_by_condition.csv").set_index(["dataset", "h", "by", "value"])["error"].sort_index()
    corr = pd.read_csv(RESULTS / "eda_correlation.csv").set_index(["dataset", "kind"])
    sel = pd.read_csv(RESULTS / "model_selection.csv").set_index("design")
    resp = pd.read_csv(RESULTS / "limit_load_response.csv").set_index(["dataset", "h"])
    shift = pd.read_csv(RESULTS / "limit_level_shift.csv").set_index(["dataset", "month"])
    qual = pd.read_csv(RESULTS / "eda_quality.csv").set_index(["dataset", "column"])
    names, hs = ["ETTh1", "ETTh2", "ETTm1", "ETTm2"], [1, 3, 6, 12, 24]
    mae = lambda d, h, m: acc.loc[(d, h, m), "mae"]
    cut = lambda d, h, m: 1 - mae(d, h, "lgb_plan") / mae(d, h, m)
    room = lambda d, h, m: head.loc[(d, h, m), "headroom"]
    al = lambda d, h, c, m="lgb_plan": alarm.loc[(d, h, m), c]
    both = lambda f, sep="、": f"ETTh1 {f('ETTh1')}{sep}ETTh2 {f('ETTh2')}"

    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = RGBColor.from_string(NAVY)
    title = s.shapes.title
    title.left, title.top, title.width, title.height = map(Inches, (0.9, 2.2, 11.5, 1.5))
    text(s, "変圧器の油温予測による負荷配分の支援", 0, 0, 0, 0, 38, WHITE, True, MSO_ANCHOR.MIDDLE, 0, box=title)
    text(s, "PoC（技術検証）報告", 1.0, 3.8, 11, 0.5, 20, "C9D6E2")
    text(s, "2026年12月30日　LIU JINYU", 1.0, 6.3, 11, 0.4, 14, "C9D6E2")

    s = page(f"6時間先の油温を平均誤差{mae('ETTh1',6,'lgb_plan'):.1f}〜{mae('ETTh2',6,'lgb_plan'):.1f}℃で予測できました。"
             "警報の支援には使えますが、負荷の増加量を決める用途には追加検証が必要です")
    cards = [("予測精度（6時間先の MAE）", f"{mae('ETTh1',6,'lgb_plan'):.2f} / {mae('ETTh2',6,'lgb_plan'):.2f}℃",
              f"現在値のまま（persistence）より{cut('ETTh1',6,'persistence'):.0%} / {cut('ETTh2',6,'persistence'):.0%}、"
              f"線形回帰より{cut('ETTh1',6,'linear'):.0%} / {cut('ETTh2',6,'linear'):.0%}小さい"),
             ("事前の察知（6時間前）", f"{al('ETTh1',6,'onset_recall'):.0%} / {al('ETTh2',6,'onset_recall'):.0%}",
              f"新たに管理値を超えた{int(al('ETTh1',6,'onsets'))}件 / {int(al('ETTh2',6,'onsets'))}件のうち、6時間前に警報を出せた割合。"
              f"警報が当たった割合は{al('ETTh1',6,'precision'):.0%} / {al('ETTh2',6,'precision'):.0%}"),
             ("必要な余裕（6時間先）", f"{room('ETTh1',6,'lgb_plan'):.1f} / {room('ETTh2',6,'lgb_plan'):.1f}℃",
              f"現在値のままで判断する場合の{room('ETTh1',6,'persistence'):.1f} / {room('ETTh2',6,'persistence'):.1f}℃から縮小。"
              "どちらも、実績が上限以下に収まった割合は" + (lambda v: f"{v.min():.0%}〜{v.max():.0%}")(
                  head.loc[[(d, 6, m) for d in ("ETTh1", "ETTh2") for m in ("persistence", "lgb_plan")], "coverage"]))]
    for i, (a, b, c) in enumerate(cards):
        x = 0.6 + i * 4.11
        panel(s, x, 1.75, 3.91, 3.1)
        text(s, a, x + .25, 1.95, 3.45, .3, 14, SUB, True)
        text(s, b, x + .25, 2.35, 3.5, .7, 28, ACCENT, True)
        text(s, c, x + .25, 3.2, 3.45, 1.6, 14)
    text(s, "**提案**　まず、数時間後の過熱リスクを知らせる警報として試験運用する。並行して外気温の取得と、負荷を変える試験を行い、負荷配分の最適化に進めるかを判断する。",
         0.6, 5.2, 12.13, 0.8, 16)
    text(s, "数値は ETTh1 / ETTh2 の順。テスト期間は2017年7月〜2018年6月。管理値は仮の値（4ページ）。", 0.6, 6.55, 11, 0.3, 12, SUB)

    s = page("数時間先の油温が見えないため、負荷を事前に計画できず、余裕も大きく取っています",
             "**本 PoC の問い**　油温を予測すると、実際の負荷運用の判断にどの程度の価値を出せるか。")
    for i, (a, b) in enumerate((("現状", "現時点の油温と経験則で、負荷の配分を決めている。"),
                                ("課題", "・数時間先の油温を見積もれず、配分を事前に計画できない\n・温度上昇に備えて余裕を大きく取り、変圧器の能力を使い切れていない"),
                                ("検証すること", "・何時間先まで、どの精度で予測できるか\n・過熱リスクを何時間前に察知できるか\n・余裕をどれだけ減らせるか"))):
        x = 0.6 + i * 4.11
        panel(s, x, 1.75, 3.91, 3.85, NAVY if i == 2 else PALE)
        text(s, a, x + .3, 2.0, 3.3, .4, 20, WHITE if i == 2 else NAVY, True)
        text(s, b, x + .3, 2.65, 3.35, 2.8, 16, WHITE if i == 2 else INK, gap=10)

    s = page("将来の負荷は計画値として使い、資料にない条件は仮定を置きました")
    table(s, [["項目", "前提・仮定", "理由"],
              ["将来の負荷", "予測対象の時刻 T の実測負荷を計画値とみなし、特徴量に使う", "貴社の前提（計画と実測の差は1%未満）。±1%・±5%のずれも検証"],
              ["予測する先", "1・3・6・12・24時間先。6時間先を中心に報告", "「数時間先」という課題に合わせた"],
              ["管理値", "予測対象の24時間前から過去30日間の油温の95%点", "実際の許容温度が不明なため。警報の成績はこの値で変わる"],
              ["安全の水準", "上限予測 = 予測 + 検証データの誤差の95%点", "許容できるリスクに合わせて変更できる"],
              ["記録が止まった日", "毎月31日（計14日）を学習と評価から除く", "全列が終日同じ値で、実測とは考えにくい（7ページ）"],
              ["データ", "ETTh1・h2 = 2台の1時間値、ETTm1・m2 = 同じ2台の15分値", "正時の値が一致。外部の学習データは不使用"]],
          0.6, 1.7, [1.8, 5.4, 4.93], 0.66, 14)

    a, b = shift.loc[("ETTh1", 7)], shift.loc[("ETTh2", 7)]
    s = page(f"油温には季節と1日の周期があります。ETTh1 は同じ7月でも、1年で{a.OT_first - a.OT_second:.0f}℃低くなりました",
             f"**示唆**　7月の平均は ETTh1 が{a.OT_first:.1f} → {a.OT_second:.1f}℃、ETTh2 が{b.OT_first:.1f} → {b.OT_second:.1f}℃。"
             "油温の水準が変わっても使えるよう、**現在からの変化量**を予測する。時刻・月を特徴量に入れる。")
    picture(s, "eda_seasonality", 0.6, 1.6, 12.13, 4.2)

    raw, det = corr.xs("raw", level=1), corr.xs("detrended", level=1)
    s = page(f"負荷と油温の相関は最大でも{raw.loc[['ETTh1','ETTh2']].abs().max().max():.2f}で、負荷だけでは油温を説明できません",
             f"**示唆**　短期の動きだけで見ると、相関は最大{det.loc[['ETTh1','ETTh2']].abs().max().max():.2f}に下がる。"
             "外気温や冷却の状態など、データにない要因が大きいと考えられる。直近の油温の動きを主な手がかりにし、負荷は補助に使う。")
    picture(s, "eda_correlation", 0.6, 1.6, 12.13, 4.2)

    q = qual.loc[("ETTh2", "MUFL")]
    s = page("欠損値は0件でしたが、値が動かない期間が見つかりました",
             f"**示唆**　ETTh2 の MUFL は{q.longest_constant_hours / 24:.0f}日間、{q.longest_constant_value:.1f}のまま。毎月31日（計{int(q.frozen_days)}日）は、"
             "4データとも全7列が終日同じ値。欠損の有無だけでなく、**値が動かない時間**も監視する必要がある。")
    picture(s, "eda_quality", 0.6, 1.6, 12.13, 4.2)

    s = page("時系列順に分割し、四季を1回ずつ含む12か月で評価しました")
    timeline(s)
    table(s, [["データ漏れを防ぐ対策", "内容"],
              ["予測対象の時刻で区切る", "予測対象の時刻 T が次の区間に入る行は、学習・検証から除く"],
              ["将来の油温を使わない", "予測時点より後の油温を書き換えても、特徴量が変わらないことをテストで確認"],
              ["テストで設計を選ばない", "モデルの設計、木の本数、上限の幅は、すべて検証データで決める"]],
          0.6, 4.4, [3.6, 8.53], 0.5, 14)

    adopted = sel.iloc[0]
    diff = lambda k: " / ".join(f"{sel.loc[k, d] / adopted[d] - 1:+.1%}" for d in ("ETTh1", "ETTh2"))
    s = page("LightGBM で変化量を予測します。油温の値そのものを予測すると、検証誤差が2割以上増えました",
             "**判断**　最も効いたのは予測対象の選び方。損失や葉の数による差は2%未満のため、外れ値に強い L1 損失と標準的な葉の数31を使う。"
             "曜日・月は ETTh2 で効き、ETTh1 では逆効果だったが、季節性に対応するため入れる。")
    table(s, [["特徴量", "内容"],
              ["油温のラグ", "1〜168時間前、T と同じ時刻の1・2・7日前"],
              ["移動平均", "3・6・24・168時間"],
              ["時間", "T の時刻、曜日、月"],
              ["負荷の実績", "6列の現在値と24時間平均"],
              ["負荷の計画値", "6列の T の値と、T までの平均"]], 0.6, 1.75, [1.6, 4.3], 0.62, 13)
    table(s, [["設計を変えたとき（6時間先）", "検証 MAE の変化"], *[[k, diff(k)] for k in sel.index[1:]]],
          6.9, 1.75, [3.4, 2.43], 0.62, 14)
    text(s, f"採用した設計の検証 MAE: {adopted.ETTh1:.2f} / {adopted.ETTh2:.2f}℃（ETTh1 / ETTh2）。プラスは悪化。", 6.9, 5.58, 5.83, 0.3, 12, SUB)

    better = {k: sum(acc.loc[(d, h, "lgb_plan"), k] < min(acc.loc[(d, h, m), k] for m in ("persistence", "linear"))
                     for d in names for h in hs) for k in ("mae", "rmse")}
    low, high = min(cut(d, 6, "linear") for d in names), max(cut(d, 6, "linear") for d in names)
    s = page(f"LightGBM の MAE は、{"20条件すべて" if better["mae"] == 20 else f"20条件中{better['mae']}条件"}で2つのベースラインより小さくなりました",
             f"**結果**　6時間先の MAE は、4データとも線形回帰より{low:.0%}〜{high:.0%}小さい。RMSE で上回ったのは{better['rmse']}条件。"
             f"ETTh2 の24時間先は persistence との差が{cut('ETTh2',24,'persistence'):.0%}にとどまり、**実用の目安は12時間先まで**。")
    picture(s, "accuracy_by_dataset", 0.6, 1.5, 12.13, 4.4)

    gain = {(d, h): 1 - mae(d, h, "lgb_plan") / mae(d, h, "lgb_no_plan") for d in names for h in hs}
    s = page(f"負荷計画値の効果は小さく、MAE の改善は最大でも{max(gain.values()):.0%}でした",
             "**結果**　精度の大部分は油温の履歴と時刻から得られている。計画値がない変圧器にも、ほぼ同じ精度で展開できる可能性がある。")
    picture(s, "plan_effect", 0.6, 1.6, 7.6, 4.25)
    e = lambda m: f"{mae('ETTh1',6,m):.3f} / {mae('ETTh2',6,m):.3f}"
    text(s, "6時間先の MAE（℃）", 8.5, 1.75, 4.3, 0.3, 14, NAVY, True)
    table(s, [["計画のずれ", "ETTh1 / ETTh2"], ["なし", e("lgb_plan")], ["±1%（貴社の前提）", e("plan_err1")],
              ["±5%", e("plan_err5")], ["計画値を使わない", e("lgb_no_plan")]], 8.5, 2.15, [2.2, 2.03], 0.5, 14)
    text(s, f"改善率は{min(gain.values()):.1%}〜{max(gain.values()):.1%}。1時間先の3データと、12時間先の ETTh1・ETTm1 では、わずかに悪化した。", 8.5, 4.85, 4.23, 0.9, 14)

    z = cond.loc["ETTh2", 6, "hour"]
    lv = cond.loc["ETTh2", 6, "level"]
    s = page(f"誤差が大きいのは ETTh2 の日中です。{z.idxmax()}時台の MAE は{z.max():.1f}℃で、{z.idxmin()}時台の{z.max() / z.min():.1f}倍でした",
             f"**特徴**　ETTh2 は油温が高い時間（同じ月の上位20%）で MAE が{lv[5]:.1f}℃と大きい。警報が最も必要な場面で精度が落ちる。"
             f"ETTh1 は時刻による差が小さく、油温が低い時間に誤差が大きい。")
    picture(s, "error_by_condition", 0.6, 1.6, 12.13, 4.2)

    s = page(f"6時間先に見込む余裕は、現在値で判断する場合より{1-room('ETTh1',6,'lgb_plan')/room('ETTh1',6,'persistence'):.0%}〜"
             f"{1-room('ETTh2',6,'lgb_plan')/room('ETTh2',6,'persistence'):.0%}小さくできます",
             f"**価値**　過大な余裕を減らす根拠になる。ただし線形回帰との差は小さく、ETTh2 の12時間先では線形回帰"
             f"（{room('ETTh2',12,'linear'):.1f}℃）のほうが LightGBM（{room('ETTh2',12,'lgb_plan'):.1f}℃）より小さい。")
    picture(s, "value_headroom", 0.6, 1.6, 8.6, 4.2)
    cov = lambda d, c: f"{head.loc[(d, 6, 'lgb_plan'), c]:.0%}"
    text(s, "余裕とは", 9.5, 1.75, 3.2, .3, 16, NAVY, True)
    text(s, "上限予測と実績の差。小さいほど、変圧器の能力を使い切れる。", 9.5, 2.15, 3.23, 1, 14)
    text(s, "6時間先の安全性", 9.5, 3.15, 3.2, .3, 16, NAVY, True)
    text(s, f"実績が上限以下だった割合\n**全体**　{cov('ETTh1','coverage')} / {cov('ETTh2','coverage')}\n"
            f"**高温時**　{cov('ETTh1','coverage_hot')} / {cov('ETTh2','coverage_hot')}\n高温時は各月の上位10%。ETTh2 の高温時は上限を超えやすい。",
         9.5, 3.55, 3.23, 2.2, 14)

    s = page(f"新たな過熱リスクの{al('ETTh2',6,'onset_recall'):.0%}〜{al('ETTh1',6,'onset_recall'):.0%}を6時間前に察知できます。ただし、警報の半分以上は空振りです",
             f"**価値**　3時間前なら{al('ETTh2',3,'onset_recall'):.0%}〜{al('ETTh1',3,'onset_recall'):.0%}を察知でき、負荷を移す準備に使える。"
             "空振りが多いため、自動で負荷を抑えるのではなく、**運用者に確認を促す警報**として使うのが妥当。")
    picture(s, "value_alarm", 0.6, 1.5, 8.2, 4.4)
    text(s, "指標の意味", 9.2, 1.75, 3.5, .3, 16, NAVY, True)
    text(s, "**発生検知率**　新たに管理値を超えた件数のうち、その時間前に警報を出せた割合\n**適中率**　警報を出した時間のうち、実際に超えた割合",
         9.2, 2.15, 3.53, 1.9, 14)
    text(s, "不要な警報（6時間前）", 9.2, 4.0, 3.5, .3, 16, NAVY, True)
    text(s, f"persistence → LightGBM、12か月計\nETTh1　{int(al('ETTh1',6,'false_hours','persistence')):,} → {int(al('ETTh1',6,'false_hours')):,}時間\n"
            f"ETTh2　{int(al('ETTh2',6,'false_hours','persistence')):,} → {int(al('ETTh2',6,'false_hours')):,}時間", 9.2, 4.4, 3.53, 1.4, 14)

    # 要件: 整理这次方法的局限，比如数据期间、只覆盖一台变压器、外部气温缺失等，并提出今后的改进方案。
    #   日本語訳: 今回の手法の限界（データ期間、変圧器 1 台のみ、外気温の欠如など）と、今後の改善案を整理してください。
    s = page("負荷を変えた影響はまだ予測できません。外気温の取得と、負荷を変える試験が次の一歩です")
    table(s, [["限界", "確認できた事実", "今後の改善案"],
              ["負荷の効果が分からない", f"負荷計画を20%増やしても、6時間先の予測は平均{resp.loc[('ETTh1',6),'mean']:.2f}〜{resp.loc[('ETTh2',6),'mean']:.2f}℃しか上がらない。"
               f"下がる場合も{resp.loc[('ETTh1',6),'share_down']:.0%}〜{resp.loc[('ETTh2',6),'share_down']:.0%}ある", "安全な範囲で負荷を変える試験を行い、熱の物理モデルと組み合わせる"],
              ["外気温・冷却の情報がない", f"ETTh1 の1月は HUFL が{shift.loc[('ETTh1',1),'HUFL_first']:.1f} → {shift.loc[('ETTh1',1),'HUFL_second']:.1f}に増えたのに、"
               f"油温は{shift.loc[('ETTh1',1),'OT_first']:.1f} → {shift.loc[('ETTh1',1),'OT_second']:.1f}℃に低下", "外気温、天気予報、冷却ファンの稼働を特徴量に加える"],
              ["高温時に弱い", f"上限に収まる割合が、ETTh2 の高温時は{cov('ETTh2','coverage_hot')}に下がる", "高温時だけ上限の幅を広げる。既存の温度保護は残す"],
              ["データ期間が短い", "約2年分。同じ季節を2回しか見ていない", "運用しながらデータをため、定期的に学習し直す"],
              ["変圧器は2台だけ", "2台で精度も誤差の出方も異なる", "対象を広げ、変圧器ごとに検証する"],
              ["管理値が仮の値", "過去30日の95%点で代用", "実際の許容温度と、抑制にかかる費用を確認する"]],
          0.6, 1.65, [2.5, 5.5, 4.13], 0.68, 13)
    text(s, "データの出典: Zhou et al., “Informer”, AAAI 2021（github.com/zhouhaoyi/ETDataset）。分析・実装・資料作成に生成 AI（Claude）を利用。",
         0.6, 6.75, 11, 0.3, 11, SUB)


def main() -> None:
    """LibreOffice で PDF に変換し、slides/ に保存する。

    要件:
        做一份面向客户的 PoC 报告幻灯片，用「メッセージ & ボディ構成」：每页标题是结论（消息），正文放支撑结论的图表。内容包括背景与目的、EDA 的启示、方法设计、结果、业务价值、局限与改进，10～15 页，用日语，输出成 PDF 放在 slides/。客户懂机器学习，可以用专业术语。
        日本語訳: クライアント向け PoC 報告スライドを「メッセージ & ボディ構成」で作成してください。各ページのタイトルを結論（メッセージ）にし、本文にその根拠となる図表を置きます。内容は背景・目的、EDA の示唆、手法設計、結果、ビジネス価値、限界と改善案で、10〜15 ページ、日本語で、PDF として slides/ に出力してください。クライアントは機械学習の知識がある想定なので、専門用語を使って構いません。
    """
    build()
    prs.core_properties.title, prs.core_properties.author = "変圧器の油温予測による負荷配分の支援", "LIU JINYU"
    office = shutil.which("soffice") or shutil.which("libreoffice")
    with tempfile.TemporaryDirectory() as folder:
        deck = Path(folder) / "ETT_PoC_report.pptx"
        prs.save(deck)
        if office is None:
            shutil.copy(deck, SLIDES)
            raise SystemExit("LibreOffice がないため PPTX を保存しました。PDF に書き出してください。")
        subprocess.run([office, "--headless", "--convert-to", "pdf", "--outdir", str(SLIDES), str(deck)],
                       check=True, capture_output=True)
    print(SLIDES / "ETT_PoC_report.pdf", len(prs.slides), "ページ")


if __name__ == "__main__":
    main()
