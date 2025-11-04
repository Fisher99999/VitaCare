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


class DoctorViewPrescriptionsScreen(Screen):
    """Screen that displays prescriptions created by the logged-in doctor."""

    def on_pre_enter(self, *args):
        super().on_pre_enter(*args)
        self.load_prescriptions()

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

    def load_prescriptions(self):
        """Populate the view with the prescriptions stored on the manager."""
        container = self.ids.get("prescription_container")
        if not container:
            logger.warning("prescription_container not found in layout")
            return

        container.clear_widgets()

        prescriptions = getattr(self.manager, "prescriptions_list", []) or []
        if not prescriptions:
            container.add_widget(
                MDLabel(
                    text="No prescriptions found.",
                    halign="center",
                    theme_text_color="Secondary",
                    size_hint_y=None,
                    height=dp(40),
                )
            )
            return

        for prescription in prescriptions:
            patient_name = (
                prescription.get("patient_name")
                or prescription.get("patient", {}).get("full_name")
                or prescription.get("patient_email")
                or "Patient"
            )
            medication = prescription.get("medication") or prescription.get("medication_name") or "N/A"
            dosage = prescription.get("dosage") or "N/A"
            notes = prescription.get("notes") or ""
            date_issued = prescription.get("date_issued") or prescription.get("date") or "Unknown date"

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
                    text=f"Date: {date_issued}",
                    theme_text_color="Secondary",
                    font_style="Caption",
                )
            )
            content.add_widget(
                MDLabel(
                    text=f"Medication: {medication}",
                    theme_text_color="Primary",
                    font_style="Body2",
                )
            )
            content.add_widget(
                MDLabel(
                    text=f"Dosage: {dosage}",
                    theme_text_color="Secondary",
                    font_style="Body2",
                )
            )
            if notes:
                content.add_widget(
                    MDLabel(
                        text=f"Notes: {notes}",
                        theme_text_color="Secondary",
                        font_style="Body2",
                    )
                )

            card.add_widget(content)
            container.add_widget(card)
