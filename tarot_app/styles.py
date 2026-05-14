from __future__ import annotations


def build_stylesheet(ui_font_family: str, display_font_family: str) -> str:
    return f"""
        QWidget {{
            color: #f3ebd3;
            font-family: '{ui_font_family}';
            font-size: 15px;
        }}
        QMainWindow {{
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 #102129,
                stop: 0.45 #183641,
                stop: 1 #0b1319
            );
        }}
        #glassPanel, #rightShell, #readingPane, #cardInfo {{
            background-color: rgba(13, 24, 31, 214);
            border: 1px solid rgba(221, 188, 120, 0.45);
            border-radius: 26px;
        }}
        #cardsSurface {{
            background-color: rgba(2, 5, 8, 0.92);
            border: 1px solid rgba(221, 188, 120, 0.22);
            border-radius: 30px;
        }}
        #rightShell {{
            background-color: rgba(12, 22, 29, 206);
        }}
        #cardStage, #cardsContainer, #cardsInfoContainer, #rightContent,
        #readingScroll, #readingScroll > QWidget {{
            background: transparent;
            border: none;
        }}
        #cardInfo[hovered="true"] {{
            background-color: rgba(18, 33, 41, 228);
            border: 1px solid rgba(241, 206, 135, 0.72);
        }}
        QScrollBar:vertical {{
            background: rgba(255, 255, 255, 0.04);
            width: 10px;
            margin: 10px 0 10px 0;
            border-radius: 5px;
        }}
        QScrollBar::handle:vertical {{
            background: rgba(221, 188, 120, 0.55);
            min-height: 36px;
            border-radius: 5px;
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: transparent;
            height: 0px;
        }}
        #eyebrow {{
            color: #e0b766;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 2px;
        }}
        #heroTitle {{
            font-family: '{display_font_family}';
            font-size: 36px;
            font-weight: 700;
        }}
        #heroSubtitle {{
            color: rgba(243, 235, 211, 0.78);
            font-size: 15px;
            line-height: 1.6;
        }}
        QPushButton {{
            background-color: #d4af69;
            color: #122029;
            border: none;
            border-radius: 18px;
            font-size: 15px;
            font-weight: 700;
            padding: 12px 18px;
        }}
        QPushButton:hover {{
            background-color: #e4c27e;
            padding-top: 11px;
            padding-bottom: 13px;
        }}
        QPushButton:pressed {{
            background-color: #c59c57;
        }}
        #secondaryButton {{
            background-color: rgba(255, 255, 255, 0.08);
            color: #f3ebd3;
            border: 1px solid rgba(221, 188, 120, 0.35);
        }}
        #secondaryButton:hover {{
            background-color: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(236, 204, 136, 0.65);
        }}
        #cardTitle {{
            font-family: '{display_font_family}';
            font-size: 20px;
            font-weight: 700;
        }}
        #cardOrientation {{
            color: #d9b772;
            font-size: 14px;
            font-weight: 700;
        }}
        #sectionTitle {{
            font-family: '{display_font_family}';
            font-size: 22px;
            font-weight: 700;
            color: #f5eddb;
        }}
        #sectionBody {{
            color: rgba(243, 235, 211, 0.84);
            font-size: 15px;
            line-height: 1.8;
        }}
        #footNote {{
            color: rgba(243, 235, 211, 0.58);
            font-size: 13px;
        }}
        QTextBrowser, #helpBrowser {{
            background-color: rgba(9, 18, 24, 0.92);
            border: 1px solid rgba(221, 188, 120, 0.24);
            border-radius: 18px;
            padding: 12px;
            color: rgba(243, 235, 211, 0.92);
        }}
    """
