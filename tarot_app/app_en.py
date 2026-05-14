from __future__ import annotations

import random
import sys
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .assets import ensure_assets
from .cards_en import MAJOR_ARCANA_EN, display_name
from .reading_en import orientation_text, single_reading_text, three_reading_text
from .runtime import bundle_root, display_root, resolve_icon_path
from .styles import build_stylesheet

UI_FONT_FAMILY = "Microsoft YaHei UI"
DISPLAY_FONT_FAMILY = "Georgia"
CARD_IMAGE_FILES = {card["name"]: f"{index}.png" for index, card in enumerate(MAJOR_ARCANA_EN)}

HELP_HTML = """
<h3>What Tarot Is For</h3>
<p>Tarot works best as a way to sort out a situation, not as a machine for fixed answers. It is most useful when you want help naming what already feels off, unclear, or emotionally tangled.</p>
<h3>How To Use This App</h3>
<p>A single-card draw is better when you want one clean read on what matters most right now. A three-card spread is better when you want to understand how a situation formed, what is stuck, and what direction it may take if nothing changes.</p>
<p>Ask smaller questions. Instead of asking “What will happen to my whole life?”, ask “What am I refusing to face in this relationship?” or “Why does this situation keep draining me?”</p>
<h3>Upright And Reversed</h3>
<p>Upright does not automatically mean good, and reversed does not automatically mean bad. Upright usually reads as more direct or visible. Reversed often points to delay, avoidance, inner conflict, or loss of balance.</p>
<h3>How To Read The Sections</h3>
<p>“What matters most” gives the short version. “What is really going on” slows down and names the pattern more clearly. “What to do next” stays practical and keeps the focus on what you can actually do with the reading.</p>
<p>If a reading feels uncomfortable, that does not mean it is a bad sign. Often it simply means the cards are naming something you already sensed but have not dealt with directly yet.</p>
<h3>One Card Or Three?</h3>
<p>Use one card when you need focus. Use three when you need context.</p>
<h3>A Better Habit</h3>
<p>Start with one card, then move to three only if you still need to understand the pattern more fully. That usually gives cleaner answers than pulling over and over from a stressed state.</p>
<h3>Important Limits</h3>
<p>Tarot is not a substitute for medical, legal, or financial judgment. If the issue depends on professional facts, let the reading stay in a supporting role.</p>
"""


def register_font(path: str, fallback: str) -> str:
    font_id = QFontDatabase.addApplicationFont(path)
    if font_id >= 0:
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            return families[0]
    return fallback


class HoverButton(QPushButton):
    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self._default_pos: QPoint | None = None

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(3, 10, 16, 150))
        self.setGraphicsEffect(shadow)
        self._shadow = shadow

        self._hover_animation = QVariantAnimation(self)
        self._hover_animation.setDuration(140)
        self._hover_animation.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_animation.valueChanged.connect(self._apply_hover_value)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._default_pos is None:
            self._default_pos = self.pos()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._animate_hover(1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._animate_hover(0.0)

    def _animate_hover(self, target: float) -> None:
        self._hover_animation.stop()
        start = self._hover_animation.currentValue()
        if start is None:
            start = 0.0
        self._hover_animation.setStartValue(float(start))
        self._hover_animation.setEndValue(target)
        self._hover_animation.start()

    def _apply_hover_value(self, value) -> None:
        progress = float(value)
        self._shadow.setBlurRadius(18 + progress * 16)
        self._shadow.setOffset(0, 6 + progress * 2)
        if self._default_pos is not None:
            self.move(self._default_pos - QPoint(0, round(progress * 2)))


class CardStage(QFrame):
    def __init__(self, owner: "TarotCardWidget") -> None:
        super().__init__()
        self._owner = owner
        self.setObjectName("cardStage")
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setFixedSize(250, 438)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._owner.update_pixmap()


class CardsSurface(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("cardsSurface")

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(16, 16, -16, -16)
        painter.setPen(QPen(QColor(212, 175, 105, 34), 1.2))
        painter.drawRoundedRect(rect, 24, 24)

        inner = rect.adjusted(12, 12, -12, -12)
        painter.setPen(QPen(QColor(226, 192, 124, 85), 1))
        painter.drawArc(inner.left(), inner.top(), 48, 48, 0, 90 * 16)
        painter.drawArc(inner.right() - 48, inner.top(), 48, 48, 90 * 16, 90 * 16)
        painter.drawArc(inner.left(), inner.bottom() - 48, 48, 48, 270 * 16, 90 * 16)
        painter.drawArc(inner.right() - 48, inner.bottom() - 48, 48, 48, 180 * 16, 90 * 16)

        center_y = rect.top() + 26
        painter.setPen(QPen(QColor(212, 175, 105, 46), 1))
        painter.drawLine(rect.left() + 92, center_y, rect.right() - 92, center_y)
        painter.setBrush(QColor(234, 203, 136, 100))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(rect.center().x() - 3, center_y - 3, 6, 6)


class TarotCardWidget:
    def __init__(self) -> None:
        self.image_stage = CardStage(self)

        stage_layout = QVBoxLayout(self.image_stage)
        stage_layout.setContentsMargins(8, 10, 8, 10)
        stage_layout.setSpacing(0)

        self.image_label = QLabel(alignment=Qt.AlignCenter)
        self.image_label.setObjectName("cardImage")
        self.image_label.setMinimumSize(240, 420)
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image_label.setContentsMargins(2, 4, 2, 4)
        self.image_label.setWordWrap(True)
        self.image_label.setScaledContents(False)
        stage_layout.addWidget(self.image_label, alignment=Qt.AlignCenter)

        self.info_panel = QFrame()
        self.info_panel.setObjectName("cardInfo")
        self.info_panel.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.info_panel.setFixedWidth(250)

        info_layout = QVBoxLayout(self.info_panel)
        info_layout.setContentsMargins(18, 14, 18, 14)
        info_layout.setSpacing(4)
        info_layout.addStretch(1)

        self.title_label = QLabel("Waiting for a draw", alignment=Qt.AlignCenter)
        self.title_label.setObjectName("cardTitle")
        self.orientation_label = QLabel("", alignment=Qt.AlignCenter)
        self.orientation_label.setObjectName("cardOrientation")
        info_layout.addWidget(self.title_label)
        info_layout.addWidget(self.orientation_label)
        info_layout.addStretch(1)

        shadow = QGraphicsDropShadowEffect(self.image_label)
        shadow.setBlurRadius(42)
        shadow.setOffset(0, 18)
        shadow.setColor(QColor(3, 10, 16, 210))
        self.image_label.setGraphicsEffect(shadow)
        self._shadow = shadow

        self._pixmap: QPixmap | None = None
        self._hover_animation = QVariantAnimation(self.info_panel)
        self._hover_animation.setDuration(160)
        self._hover_animation.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_animation.valueChanged.connect(self._apply_hover_value)

        self.image_stage.enterEvent = self._wrap_enter(self.image_stage.enterEvent)
        self.image_stage.leaveEvent = self._wrap_leave(self.image_stage.leaveEvent)
        self.info_panel.enterEvent = self._wrap_enter(self.info_panel.enterEvent)
        self.info_panel.leaveEvent = self._wrap_leave(self.info_panel.leaveEvent)

    def _wrap_enter(self, original):
        def handler(event):
            original(event)
            self._animate_hover(1.0)

        return handler

    def _wrap_leave(self, original):
        def handler(event):
            original(event)
            self._animate_hover(0.0)

        return handler

    def _animate_hover(self, target: float) -> None:
        self._hover_animation.stop()
        start = self._hover_animation.currentValue()
        if start is None:
            start = 0.0
        self._hover_animation.setStartValue(float(start))
        self._hover_animation.setEndValue(target)
        self._hover_animation.start()

    def _apply_hover_value(self, value) -> None:
        progress = float(value)
        self._shadow.setBlurRadius(42 + progress * 18)
        self._shadow.setOffset(0, 18 + progress * 2)
        hovered = progress > 0.01
        if self.info_panel.property("hovered") != hovered:
            self.info_panel.setProperty("hovered", hovered)
            self.info_panel.style().unpolish(self.info_panel)
            self.info_panel.style().polish(self.info_panel)

    def set_card(self, image_path: Path, title: str, reversed_flag: bool) -> None:
        pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            self.clear_card()
            self.image_label.setText("Card image failed to load")
            self.title_label.setText(title)
            self.orientation_label.setText(orientation_text(reversed_flag))
            self.orientation_label.setVisible(True)
            return
        self._pixmap = pixmap
        self.update_pixmap()
        self.title_label.setText(title)
        self.orientation_label.setText(orientation_text(reversed_flag))
        self.orientation_label.setVisible(True)

    def clear_card(self) -> None:
        self._pixmap = None
        self.image_label.setText("Waiting to reveal the card")
        self.image_label.setPixmap(QPixmap())
        self.title_label.setText("Not revealed yet")
        self.orientation_label.clear()
        self.orientation_label.setVisible(False)
        self._shadow.setBlurRadius(42)
        self._shadow.setOffset(0, 18)
        self.info_panel.setProperty("hovered", False)
        self.info_panel.style().unpolish(self.info_panel)
        self.info_panel.style().polish(self.info_panel)

    def update_pixmap(self) -> None:
        if not self._pixmap or self._pixmap.isNull():
            return
        available_size = self.image_label.contentsRect().size()
        if not available_size.isValid() or available_size.width() <= 0 or available_size.height() <= 0:
            available_size = self.image_label.size()
        scaled = self._pixmap.scaled(available_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(scaled)

    def set_visible(self, visible: bool) -> None:
        self.image_stage.setVisible(visible)
        self.info_panel.setVisible(visible)


class ReadingPane(QFrame):
    def __init__(self, heading: str, body: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("readingPane")
        title = QLabel(heading)
        title.setObjectName("sectionTitle")
        self.body_label = QLabel(body)
        self.body_label.setWordWrap(True)
        self.body_label.setObjectName("sectionBody")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(self.body_label)

    def set_body(self, text: str) -> None:
        self.body_label.setText(text)


class HelpDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About Tarot")
        self.resize(720, 620)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(14)

        title = QLabel("How to use this reading app")
        title.setObjectName("sectionTitle")

        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setObjectName("helpBrowser")
        browser.setHtml(HELP_HTML)

        close_button = HoverButton("Close")
        close_button.clicked.connect(self.accept)

        layout.addWidget(title)
        layout.addWidget(browser, stretch=1)
        layout.addWidget(close_button)


class TarotWindow(QMainWindow):
    def __init__(self, asset_root: Path) -> None:
        super().__init__()
        self.assets_dir = ensure_assets(asset_root, display_root())
        self.icon_path = resolve_icon_path()
        self.setWindowTitle("Arcana Bloom English")
        self.resize(1380, 860)
        self.setMinimumSize(1180, 760)
        if self.icon_path:
            self.setWindowIcon(QIcon(str(self.icon_path)))

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(24)

        left_panel = QFrame()
        left_panel.setObjectName("glassPanel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(28, 28, 28, 28)
        left_layout.setSpacing(18)

        eyebrow = QLabel("TAROT STUDIO")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("Arcana Bloom")
        title.setObjectName("heroTitle")
        subtitle = QLabel("A clear English tarot reading app for real-life questions, patterns, and next steps.")
        subtitle.setWordWrap(True)
        subtitle.setObjectName("heroSubtitle")

        self.single_button = HoverButton("Draw One Card")
        self.spread_button = HoverButton("Open Three-Card Spread")
        self.reset_button = HoverButton("Clear Reading")
        self.help_button = HoverButton("Help")
        self.reset_button.setObjectName("secondaryButton")
        self.help_button.setObjectName("secondaryButton")

        for button in (self.single_button, self.spread_button, self.reset_button, self.help_button):
            button.setMinimumHeight(54)

        left_layout.addWidget(eyebrow)
        left_layout.addWidget(title)
        left_layout.addWidget(subtitle)
        left_layout.addSpacing(8)
        left_layout.addWidget(self.single_button)
        left_layout.addWidget(self.spread_button)
        left_layout.addWidget(self.reset_button)
        left_layout.addWidget(self.help_button)
        left_layout.addStretch(1)

        hint = QLabel("Start with one card for focus, then use three if you need the fuller pattern.")
        hint.setObjectName("footNote")
        hint.setWordWrap(True)
        left_layout.addWidget(hint)

        right_shell = QFrame()
        right_shell.setObjectName("rightShell")
        right_shell_layout = QVBoxLayout(right_shell)
        right_shell_layout.setContentsMargins(14, 14, 14, 14)
        right_shell_layout.setSpacing(0)

        right_panel = QScrollArea()
        right_panel.setWidgetResizable(True)
        right_panel.setFrameShape(QFrame.NoFrame)
        right_panel.setObjectName("readingScroll")
        right_panel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        right_panel.viewport().setAutoFillBackground(False)

        content = QWidget()
        content.setObjectName("rightContent")
        right_panel.setWidget(content)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(8, 8, 8, 8)
        content_layout.setSpacing(20)

        self.card_widgets = [TarotCardWidget(), TarotCardWidget(), TarotCardWidget()]

        self.cards_layout = QHBoxLayout()
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(18)
        self.cards_layout.setAlignment(Qt.AlignCenter)
        for widget in self.card_widgets:
            self.cards_layout.addWidget(widget.image_stage, 0, Qt.AlignHCenter | Qt.AlignVCenter)

        self.cards_container = QWidget()
        self.cards_container.setObjectName("cardsContainer")
        self.cards_container.setLayout(self.cards_layout)

        self.cards_surface = CardsSurface()
        cards_surface_layout = QVBoxLayout(self.cards_surface)
        cards_surface_layout.setContentsMargins(30, 34, 30, 34)
        cards_surface_layout.setSpacing(0)
        cards_surface_layout.addWidget(self.cards_container, 0, Qt.AlignCenter)

        self.cards_info_layout = QHBoxLayout()
        self.cards_info_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_info_layout.setSpacing(18)
        self.cards_info_layout.setAlignment(Qt.AlignCenter)
        for widget in self.card_widgets:
            self.cards_info_layout.addWidget(widget.info_panel, 0, Qt.AlignHCenter)

        self.cards_info_container = QWidget()
        self.cards_info_container.setObjectName("cardsInfoContainer")
        self.cards_info_container.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.cards_info_container.setLayout(self.cards_info_layout)

        self.summary_pane = ReadingPane("What Matters Most", "Choose a draw to begin.")
        self.upright_pane = ReadingPane("What Is Really Going On", "After you draw, this section will name the pattern more clearly.")
        self.advice_pane = ReadingPane("What To Do Next", "The more specific the question, the more practical the advice gets.")

        content_layout.addWidget(self.cards_surface)
        content_layout.addWidget(self.cards_info_container, 0, Qt.AlignHCenter)
        content_layout.addWidget(self.summary_pane)
        content_layout.addWidget(self.upright_pane)
        content_layout.addWidget(self.advice_pane)
        content_layout.addStretch(1)

        right_shell_layout.addWidget(right_panel)

        root.addWidget(left_panel, stretch=3)
        root.addWidget(right_shell, stretch=7)

        self.single_button.clicked.connect(self.draw_single)
        self.spread_button.clicked.connect(self.draw_three)
        self.reset_button.clicked.connect(self.reset_reading)
        self.help_button.clicked.connect(self.show_help)

        self._animations: list[QPropertyAnimation] = []
        self.reset_reading()
        self._apply_styles()
        self._refresh_cards_layout(3)

    def _apply_styles(self) -> None:
        self.setStyleSheet(build_stylesheet(UI_FONT_FAMILY, DISPLAY_FONT_FAMILY))

    def reset_reading(self) -> None:
        for widget in self.card_widgets:
            widget.set_visible(True)
            widget.clear_card()
        self._refresh_cards_layout(3)
        self.summary_pane.set_body("Choose a draw to begin.")
        self.upright_pane.set_body("After you draw, this section will break down the situation more clearly.")
        self.advice_pane.set_body("Keep the question specific if you want the reading to stay useful.")

    def draw_single(self) -> None:
        card = random.choice(MAJOR_ARCANA_EN)
        reversed_flag = random.choice([False, True])
        self._show_cards([(card, reversed_flag)])
        summary, interpretation, advice = single_reading_text(card, reversed_flag)
        self.summary_pane.set_body(summary)
        self.upright_pane.set_body(interpretation)
        self.advice_pane.set_body(advice)

    def draw_three(self) -> None:
        picks = random.sample(MAJOR_ARCANA_EN, 3)
        orientations = [random.choice([False, True]) for _ in range(3)]
        self._show_cards(list(zip(picks, orientations, strict=True)))
        summary, interpretation, advice = three_reading_text(picks, orientations)
        self.summary_pane.set_body(summary)
        self.upright_pane.set_body(interpretation)
        self.advice_pane.set_body(advice)

    def _show_cards(self, selections: list[tuple[dict, bool]]) -> None:
        self._clear_animations()
        single_mode = len(selections) == 1
        for idx, widget in enumerate(self.card_widgets):
            if idx < len(selections):
                widget.set_visible(True)
                card, reversed_flag = selections[idx]
                widget.set_card(self._image_path(card), display_name(card), reversed_flag)
            else:
                widget.set_visible(not single_mode)
                widget.clear_card()
        self._refresh_cards_layout(len(selections))
        for idx, widget in enumerate(self.card_widgets[: len(selections)]):
            self._animate_card(widget.image_stage, idx)

    def _refresh_cards_layout(self, visible_count: int) -> None:
        spacing = self.cards_layout.spacing()
        stage_width = self.card_widgets[0].image_stage.width()
        info_width = self.card_widgets[0].info_panel.width()

        cards_width = visible_count * stage_width + max(0, visible_count - 1) * spacing
        info_width_total = visible_count * info_width + max(0, visible_count - 1) * spacing

        self.cards_container.setFixedWidth(cards_width)
        self.cards_info_container.setFixedWidth(info_width_total)
        self.cards_surface.setMinimumHeight(self.card_widgets[0].image_stage.height() + 68)

        self.cards_layout.invalidate()
        self.cards_layout.activate()
        self.cards_info_layout.invalidate()
        self.cards_info_layout.activate()
        self.cards_container.updateGeometry()
        self.cards_info_container.updateGeometry()
        self.cards_surface.updateGeometry()

    def _animate_card(self, widget: QWidget, index: int) -> None:
        end_pos = widget.pos()
        start_pos = end_pos + QPoint(0, 28)
        widget.move(start_pos)

        animation = QPropertyAnimation(widget, b"pos", self)
        animation.setDuration(380 + index * 90)
        animation.setStartValue(start_pos)
        animation.setEndValue(end_pos)
        animation.setEasingCurve(QEasingCurve.OutCubic)
        animation.finished.connect(lambda anim=animation: self._dispose_animation(anim))
        animation.start()
        self._animations.append(animation)

    def _dispose_animation(self, animation: QPropertyAnimation) -> None:
        if animation in self._animations:
            self._animations.remove(animation)
        animation.deleteLater()

    def _clear_animations(self) -> None:
        while self._animations:
            animation = self._animations.pop()
            target = animation.targetObject()
            if isinstance(target, QWidget):
                target.move(animation.endValue())
            animation.stop()
            animation.deleteLater()

    def show_help(self) -> None:
        dialog = HelpDialog(self)
        if self.icon_path:
            dialog.setWindowIcon(QIcon(str(self.icon_path)))
        dialog.exec()

    def _image_path(self, card: dict) -> Path:
        return self.assets_dir / CARD_IMAGE_FILES[card["name"]]


def create_app() -> QApplication:
    app = QApplication(sys.argv)
    global UI_FONT_FAMILY, DISPLAY_FONT_FAMILY
    UI_FONT_FAMILY = register_font("C:/Windows/Fonts/msyh.ttc", UI_FONT_FAMILY)
    DISPLAY_FONT_FAMILY = register_font("C:/Windows/Fonts/georgia.ttf", DISPLAY_FONT_FAMILY)
    app.setApplicationName("Arcana Bloom English")
    app.setFont(QFont(UI_FONT_FAMILY, 10))
    icon_path = resolve_icon_path()
    if icon_path:
        app.setWindowIcon(QIcon(str(icon_path)))
    return app


def build_window(asset_root: Path | None = None) -> TarotWindow:
    resolved_asset_root = asset_root or bundle_root()
    return TarotWindow(resolved_asset_root)


def main() -> int:
    app = create_app()
    window = build_window()
    window.show()
    return app.exec()
