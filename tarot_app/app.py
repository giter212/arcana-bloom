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
from .cards import MAJOR_ARCANA, display_name
from .reading import orientation_text, single_reading_text, three_reading_text
from .runtime import bundle_root, display_root, resolve_icon_path
from .styles import build_stylesheet

UI_FONT_FAMILY = "Microsoft YaHei UI"
DISPLAY_FONT_FAMILY = "Georgia"
CARD_IMAGE_FILES = {card["name"]: f"{index}.png" for index, card in enumerate(MAJOR_ARCANA)}

HELP_HTML = """
<h3>什么是塔罗牌？</h3>
<p>塔罗牌更像帮助梳理问题、情绪和选择路径的镜子，而不是机械预测器。它的价值在于把你已经感受到、但还没有说清楚的东西整理出来，帮助你更快看见重点。</p>
<h3>使用说明</h3>
<p>单张更适合快速看清一个问题，比如“我现在到底在纠结什么”“这件事为什么让我不舒服”。三张牌阵默认按“过去 / 现在 / 趋势”来拆，更适合看一段关系、一个合作，或者一个拖了很久的选择。</p>
<p>抽牌前建议先把问题缩小。与其问“我的人生会怎样”，不如问“我最近这次合作里最需要调整的是什么”。问题越具体，牌面的反馈通常越清晰。</p>
<h3>正位与逆位</h3>
<p>正位不等于好，逆位也不等于坏。正位通常代表状态较直接、较外显；逆位更常见的是阻滞、延迟、内耗、失衡，或者同一主题正在转向内在层面。</p>
<h3>如何阅读结果</h3>
<p>界面里的“先看重点”会先告诉你现在真正该看的是什么；“关系和状态”会继续拆开这件事为什么会别扭、停住、或者反复消耗；“接下来怎么做”只保留更适合落地的那一步。</p>
<p>如果你抽到的内容让你不舒服，不必急着把它理解成坏结果。很多牌并不是在否定你，而是在指出一个你已经隐约意识到、但还没有认真处理的问题。</p>
<h3>单张牌与三张牌怎么选？</h3>
<p>当你只想获得一个清晰提醒时，用单张牌更高效；当你想知道事情从哪里来、现在卡在哪里、接下来会往哪里走时，用三张牌会更有层次。</p>
<h3>一个更好的使用习惯</h3>
<p>你可以先抽一次单张牌确认焦点，再视情况展开三张牌阵去看脉络。这样通常比一开始就连续抽很多次更容易看清现状，也能减少自己把注意力带偏。</p>
<h3>需要注意的事</h3>
<p>塔罗更适合作为思考工具，不适合替代医疗、法律、投资等高风险决策。如果问题本身涉及专业判断，牌面最多只能作为辅助提醒，而不应代替事实和专业意见。</p>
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

        self.title_label = QLabel("等待抽牌", alignment=Qt.AlignCenter)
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
            self.image_label.setText("牌面加载失败")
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
        self.image_label.setText("等待翻牌")
        self.image_label.setPixmap(QPixmap())
        self.title_label.setText("尚未揭示")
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
        self.setWindowTitle("塔罗牌介绍")
        self.resize(720, 620)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(14)

        title = QLabel("塔罗牌与本应用的使用方式")
        title.setObjectName("sectionTitle")

        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setObjectName("helpBrowser")
        browser.setHtml(HELP_HTML)

        close_button = HoverButton("关闭")
        close_button.clicked.connect(self.accept)

        layout.addWidget(title)
        layout.addWidget(browser, stretch=1)
        layout.addWidget(close_button)


class TarotWindow(QMainWindow):
    def __init__(self, asset_root: Path) -> None:
        super().__init__()
        self.assets_dir = ensure_assets(asset_root, display_root())
        self.icon_path = resolve_icon_path()
        self.setWindowTitle("Arcana Bloom")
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
        subtitle = QLabel("22 张大阿尔卡那桌面解读。点击按钮，看看你现在到底卡在哪里。")
        subtitle.setWordWrap(True)
        subtitle.setObjectName("heroSubtitle")

        self.single_button = HoverButton("抽一张单牌")
        self.spread_button = HoverButton("展开三张牌阵")
        self.reset_button = HoverButton("清空结果")
        self.help_button = HoverButton("帮助")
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

        hint = QLabel("建议：先用单张牌看清重点，再用三张牌阵拆开事情为什么会变成现在这样。")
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

        self.summary_pane = ReadingPane("先看重点", "先选择一个动作开始抽牌。")
        self.upright_pane = ReadingPane("关系和状态", "抽牌后，这里会直接说清楚现在的问题更像是怎么回事。")
        self.advice_pane = ReadingPane("接下来怎么做", "问题越具体，建议就越容易真正用得上。")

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
        self.summary_pane.set_body("先选择一个动作开始抽牌。")
        self.upright_pane.set_body("抽牌后，这里会出现更完整的现状拆解。")
        self.advice_pane.set_body("让问题足够具体，建议才会更贴近现实。")

    def draw_single(self) -> None:
        card = random.choice(MAJOR_ARCANA)
        reversed_flag = random.choice([False, True])
        self._show_cards([(card, reversed_flag)])
        summary, interpretation, advice = single_reading_text(card, reversed_flag)
        self.summary_pane.set_body(summary)
        self.upright_pane.set_body(interpretation)
        self.advice_pane.set_body(advice)

    def draw_three(self) -> None:
        picks = random.sample(MAJOR_ARCANA, 3)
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
    app.setApplicationName("Arcana Bloom")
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
