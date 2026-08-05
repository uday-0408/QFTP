"""
Theme and styling system for QR Transfer UI.

Provides modern, professional dark theme with rounded cards, proper spacing, and animations.
"""

from enum import Enum


class Colors(Enum):
    """Color palette for the application."""
    # Primary colors
    PRIMARY = "#00A6FF"
    PRIMARY_HOVER = "#0088CC"
    PRIMARY_PRESSED = "#006699"
    
    # Dark theme
    BACKGROUND = "#0D1117"
    SURFACE_DARK = "#161B22"
    SURFACE_LIGHT = "#21262D"
    
    # Text colors
    TEXT_PRIMARY = "#FFFFFF"
    TEXT_SECONDARY = "#8B949E"
    TEXT_MUTED = "#6E7681"
    
    # Status colors
    SUCCESS = "#1F6FEB"
    WARNING = "#FFA657"
    ERROR = "#F85149"
    INFO = "#58A6FF"
    
    # Borders
    BORDER = "#30363D"
    BORDER_LIGHT = "#444C56"
    
    # Light theme
    LIGHT_BACKGROUND = "#FFFFFF"
    LIGHT_SURFACE = "#F6F8FA"
    LIGHT_TEXT = "#24292F"
    LIGHT_BORDER = "#D0D7DE"


class Theme:
    """Helper class for easy access to theme colors as strings."""
    PRIMARY = Colors.PRIMARY.value
    PRIMARY_HOVER = Colors.PRIMARY_HOVER.value
    BACKGROUND = Colors.BACKGROUND.value
    SURFACE = Colors.SURFACE_DARK.value
    SURFACE_HOVER = Colors.SURFACE_LIGHT.value
    TEXT_PRIMARY = Colors.TEXT_PRIMARY.value
    TEXT_SECONDARY = Colors.TEXT_SECONDARY.value
    TEXT_MUTED = Colors.TEXT_MUTED.value
    TEXT_DISABLED = "#484F58"
    BORDER = Colors.BORDER.value
    SUCCESS = Colors.SUCCESS.value
    ERROR = Colors.ERROR.value
    DANGER = Colors.ERROR.value
    WARNING = Colors.WARNING.value
    INFO = Colors.INFO.value


class Metrics(Enum):
    """UI metrics and spacing."""
    # Spacing
    SPACING_XS = 4
    SPACING_SM = 8
    SPACING_MD = 12
    SPACING_LG = 16
    SPACING_XL = 24
    SPACING_2XL = 32
    
    # Border radius
    RADIUS_SM = 4
    RADIUS_MD = 8
    RADIUS_LG = 12
    RADIUS_XL = 16
    
    # Font sizes
    FONT_SIZE_SM = 12
    FONT_SIZE_MD = 13
    FONT_SIZE_LG = 14
    FONT_SIZE_XL = 16
    FONT_SIZE_2XL = 18
    FONT_SIZE_3XL = 24
    
    # Component sizes
    BUTTON_HEIGHT = 36
    INPUT_HEIGHT = 36
    CARD_PADDING = 16
    
    # Shadows
    SHADOW_ELEVATION_1 = "0px 1px 3px rgba(0, 0, 0, 0.12)"
    SHADOW_ELEVATION_2 = "0px 3px 6px rgba(0, 0, 0, 0.15)"
    SHADOW_ELEVATION_3 = "0px 6px 12px rgba(0, 0, 0, 0.20)"


class DarkTheme:
    """Dark theme stylesheet."""
    
    @staticmethod
    def get_stylesheet() -> str:
        """
        Generate complete dark theme stylesheet.
        
        Returns:
            str: Qt stylesheet for dark theme
        """
        return f"""
        /* Main Window */
        QMainWindow {{
            background-color: {Colors.BACKGROUND.value};
            color: {Colors.TEXT_PRIMARY.value};
        }}
        
        /* Central Widget */
        QWidget {{
            background-color: {Colors.BACKGROUND.value};
            color: {Colors.TEXT_PRIMARY.value};
        }}
        
        /* Cards/Frames */
        .QFrame {{
            background-color: {Colors.SURFACE_DARK.value};
            border: 1px solid {Colors.BORDER.value};
            border-radius: {Metrics.RADIUS_MD.value}px;
        }}
        
        /* Labels */
        QLabel {{
            color: {Colors.TEXT_PRIMARY.value};
        }}
        
        QLabel[secondary="true"] {{
            color: {Colors.TEXT_SECONDARY.value};
        }}
        
        /* Buttons */
        QPushButton {{
            background-color: {Colors.PRIMARY.value};
            color: {Colors.TEXT_PRIMARY.value};
            border: none;
            border-radius: {Metrics.RADIUS_MD.value}px;
            padding: {Metrics.SPACING_SM.value}px {Metrics.SPACING_LG.value}px;
            font-size: {Metrics.FONT_SIZE_MD.value}px;
            font-weight: bold;
            min-height: {Metrics.BUTTON_HEIGHT.value}px;
        }}
        
        QPushButton:hover {{
            background-color: {Colors.PRIMARY_HOVER.value};
        }}
        
        QPushButton:pressed {{
            background-color: {Colors.PRIMARY_PRESSED.value};
        }}
        
        QPushButton:disabled {{
            background-color: {Colors.SURFACE_LIGHT.value};
            color: {Colors.TEXT_MUTED.value};
        }}
        
        /* Secondary Button */
        QPushButton[secondary="true"] {{
            background-color: {Colors.SURFACE_LIGHT.value};
            color: {Colors.TEXT_PRIMARY.value};
            border: 1px solid {Colors.BORDER_LIGHT.value};
        }}
        
        QPushButton[secondary="true"]:hover {{
            background-color: {Colors.BORDER.value};
        }}
        
        /* Danger Button */
        QPushButton[danger="true"] {{
            background-color: {Colors.ERROR.value};
        }}
        
        QPushButton[danger="true"]:hover {{
            background-color: #da3633;
        }}
        
        /* Line Edit / Input Fields */
        QLineEdit {{
            background-color: {Colors.SURFACE_LIGHT.value};
            color: {Colors.TEXT_PRIMARY.value};
            border: 1px solid {Colors.BORDER.value};
            border-radius: {Metrics.RADIUS_MD.value}px;
            padding: {Metrics.SPACING_SM.value}px {Metrics.SPACING_MD.value}px;
            min-height: {Metrics.INPUT_HEIGHT.value}px;
            font-size: {Metrics.FONT_SIZE_MD.value}px;
        }}
        
        QLineEdit:focus {{
            border: 2px solid {Colors.PRIMARY.value};
        }}
        
        /* Text Edit */
        QTextEdit {{
            background-color: {Colors.SURFACE_LIGHT.value};
            color: {Colors.TEXT_PRIMARY.value};
            border: 1px solid {Colors.BORDER.value};
            border-radius: {Metrics.RADIUS_MD.value}px;
            padding: {Metrics.SPACING_SM.value}px {Metrics.SPACING_MD.value}px;
            font-size: {Metrics.FONT_SIZE_MD.value}px;
        }}
        
        QTextEdit:focus {{
            border: 2px solid {Colors.PRIMARY.value};
        }}
        
        /* ComboBox */
        QComboBox {{
            background-color: {Colors.SURFACE_LIGHT.value};
            color: {Colors.TEXT_PRIMARY.value};
            border: 1px solid {Colors.BORDER.value};
            border-radius: {Metrics.RADIUS_MD.value}px;
            padding: {Metrics.SPACING_SM.value}px {Metrics.SPACING_MD.value}px;
            min-height: {Metrics.INPUT_HEIGHT.value}px;
        }}
        
        QComboBox:focus {{
            border: 2px solid {Colors.PRIMARY.value};
        }}
        
        QComboBox::drop-down {{
            border: none;
            width: 30px;
        }}
        
        QComboBox::down-arrow {{
            image: url(none);
            background-color: {Colors.PRIMARY.value};
            width: 12px;
            height: 12px;
            border-radius: 2px;
        }}
        
        /* Progress Bar */
        QProgressBar {{
            background-color: {Colors.SURFACE_LIGHT.value};
            border: 1px solid {Colors.BORDER.value};
            border-radius: {Metrics.RADIUS_SM.value}px;
            height: 8px;
            margin: 0px;
        }}
        
        QProgressBar::chunk {{
            background-color: {Colors.PRIMARY.value};
            border-radius: {Metrics.RADIUS_SM.value}px;
        }}
        
        /* Scrollbar */
        QScrollBar:vertical {{
            background-color: {Colors.SURFACE_DARK.value};
            width: 12px;
            border: none;
        }}
        
        QScrollBar::handle:vertical {{
            background-color: {Colors.BORDER_LIGHT.value};
            border-radius: 6px;
            min-height: 20px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background-color: {Colors.BORDER.value};
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
        }}
        
        /* Tabs */
        QTabWidget::pane {{
            border: 1px solid {Colors.BORDER.value};
        }}
        
        QTabBar::tab {{
            background-color: {Colors.SURFACE_DARK.value};
            color: {Colors.TEXT_SECONDARY.value};
            padding: {Metrics.SPACING_SM.value}px {Metrics.SPACING_LG.value}px;
            border: none;
            border-bottom: 2px solid transparent;
        }}
        
        QTabBar::tab:selected {{
            color: {Colors.PRIMARY.value};
            border-bottom: 2px solid {Colors.PRIMARY.value};
        }}
        
        QTabBar::tab:hover {{
            color: {Colors.TEXT_PRIMARY.value};
        }}
        
        /* Spinbox */
        QSpinBox, QDoubleSpinBox {{
            background-color: {Colors.SURFACE_LIGHT.value};
            color: {Colors.TEXT_PRIMARY.value};
            border: 1px solid {Colors.BORDER.value};
            border-radius: {Metrics.RADIUS_MD.value}px;
            padding: {Metrics.SPACING_SM.value}px {Metrics.SPACING_MD.value}px;
            min-height: {Metrics.INPUT_HEIGHT.value}px;
        }}
        
        QSpinBox::up-button, QDoubleSpinBox::up-button {{
            background-color: {Colors.SURFACE_LIGHT.value};
            border: none;
        }}
        
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            background-color: {Colors.SURFACE_LIGHT.value};
            border: none;
        }}
        """


class LightTheme:
    """Light theme stylesheet (future implementation)."""
    
    @staticmethod
    def get_stylesheet() -> str:
        """Get light theme stylesheet."""
        # TODO: Implement light theme
        return ""


def get_theme_stylesheet(theme: str = "dark") -> str:
    """
    Get stylesheet for the specified theme.
    
    Args:
        theme: Theme name ('dark' or 'light')
        
    Returns:
        str: Qt stylesheet
    """
    if theme.lower() == "light":
        return LightTheme.get_stylesheet()
    else:
        return DarkTheme.get_stylesheet()
