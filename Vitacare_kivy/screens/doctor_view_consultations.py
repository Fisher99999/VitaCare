import logging
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from kivymd.uix.card import MDCard
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton
from kivymd.app import MDApp

logger = logging.getLogger(__name__)


class DoctorViewConsultationsScreen(Screen):
    """Screen that displays consultations created by the logged-in doctor."""

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        self.load_consultations()

    def go_back(self, *args):
        """Return to the doctor home screen."""
        if hasattr(self.manager, "current"):
            self.manager.current = "doctor_home"

    def show_popup(self, message, title="Info", button_text="OK"):
        """Show a simple info dialog."""
        app = MDApp.get_running_app()
        dialog = MDDialog(
            title=title,
            text=str(message),
            buttons=[
                MDFlatButton(
                    text=button_text,
                    theme_text_color="Custom",
                    text_color=app.theme_cls.primary_color,
                    on_release=lambda *args: dialog.dismiss(),
                )
            ],
        )
        dialog.open()

    def load_consultations(self):
        """Populate the view with the consultations stored on the manager."""
        container = self.ids.get("consultation_container")
        if not container:
            logger.warning("consultation_container not found in layout")
            return

        container.clear_widgets()

        consultations = getattr(self.manager, "consultations_list", []) or []
        if not consultations:
            container.add_widget(
                MDLabel(
                    text="No consultations found.",
                    halign="center",
                    theme_text_color="Secondary",
                    size_hint_y=None,
                    height=dp(40),
                )
            )
            return

        for consult in consultations:
            summary = consult.get("summary") or consult.get("notes") or "No summary provided"
            follow_up = consult.get("follow_up") or "None"
            patient_name = (
                consult.get("patient_name")
                or consult.get("patient", {}).get("full_name")
                or consult.get("patient_email")
                or "Patient"
            )
            date = consult.get("date") or consult.get("created_at") or "Unknown date"

            card = MDCard(
                orientation="vertical",
                size_hint=(1, None),
                padding=(dp(16), dp(12), dp(16), dp(12)),
                radius=[dp(12)],
                elevation=2,
            )
            card.bind(minimum_height=card.setter("height"))

            content = MDBoxLayout(orientation="vertical", spacing=dp(6), adaptive_height=True)
            content.add_widget(
                MDLabel(
                    text=f"Patient: {patient_name}",
                    theme_text_color="Primary",
                    font_style="Subtitle1",
                )
            )
            content.add_widget(
                MDLabel(
                    text=f"Date: {date}",
                    theme_text_color="Secondary",
                    font_style="Caption",
                )
            )
            content.add_widget(
                MDLabel(
                    text=f"Summary: {summary}",
                    theme_text_color="Primary",
                    font_style="Body2",
                )
            )
            content.add_widget(
                MDLabel(
                    text=f"Follow-up: {follow_up}",
                    theme_text_color="Secondary",
                    font_style="Body2",
                )
            )

            card.add_widget(content)
            container.add_widget(card)
