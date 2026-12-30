"""Android Back routing, independent of the window system's actual focus."""
import sys
import unittest
from unittest.mock import Mock, patch

import aqt
from kioku import windows


class AndroidBackTest(unittest.TestCase):
    def setUp(self):
        self.mw = Mock(state="review")
        self.platform = Mock()
        self.qt = Mock()
        self.qt.activePopupWidget.return_value = None
        self.qt.activeModalWidget.return_value = None
        self.qt.activeWindow.return_value = self.mw
        self.enterContext(patch.object(aqt, "mw", self.mw, create=True))
        self.enterContext(patch.object(windows, "QApplication", self.qt))
        self.enterContext(patch.object(windows, "sip", Mock(isdeleted=lambda w: False)))
        self.enterContext(patch.dict(sys.modules, kioku_platform=self.platform))

    def test_one_step_at_a_time(self):
        windows._go_back()
        self.mw.moveToState.assert_called_once_with("overview")
        self.mw.moveToState.reset_mock()
        self.mw.state = "overview"
        windows._go_back()
        self.mw.moveToState.assert_called_once_with("deckBrowser")
        self.platform.move_to_back.assert_not_called()
        self.mw.state = "deckBrowser"
        windows._go_back()
        self.platform.move_to_back.assert_called_once_with()

    def test_popup_before_modal_before_secondary_window(self):
        popup, modal, secondary = Mock(), Mock(), Mock()
        self.qt.activePopupWidget.return_value = popup
        self.qt.activeModalWidget.return_value = modal
        self.qt.activeWindow.return_value = secondary
        windows._go_back()
        popup.close.assert_called_once_with()
        modal.close.assert_not_called()
        self.qt.activePopupWidget.return_value = None
        windows._go_back()
        modal.close.assert_called_once_with()
        secondary.close.assert_not_called()
        self.qt.activeModalWidget.return_value = None
        windows._go_back()
        secondary.close.assert_called_once_with()
        self.mw.moveToState.assert_not_called()
        self.platform.move_to_back.assert_not_called()

    def test_transient_state_or_hidden_main_window(self):
        self.mw.state = "startup"
        windows._go_back()
        self.mw.state = "review"
        self.mw.isVisible.return_value = False
        windows._go_back()
        self.mw.moveToState.assert_not_called()
        self.platform.move_to_back.assert_not_called()

    def test_webview_focus_does_not_background_task(self):
        self.qt.activeWindow.return_value = None
        windows._go_back()
        self.mw.moveToState.assert_called_once_with("overview")
        self.mw.state = "deckBrowser"
        windows._go_back()
        self.platform.move_to_back.assert_not_called()
