from kivy.uix.screenmanager import Screen
from kivy.uix.label import Label
import requests
from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton

class PatientConsultationsScreen(Screen):
    def on_pre_enter(self, *args):
        self.ids.consultation_list.text = "Loading..."
        self.load_consultations()

    def show_popup(self, message, title='Info', button_text='OK'):
        """Show a styled dialog with the given message"""
        dialog = MDDialog(
            title=title,
            text=message,
            buttons=[
                MDFlatButton(
                    text=button_text,
                    theme_text_color="Custom",
                    text_color=MDApp.get_running_app().theme_cls.primary_color,
                    on_release=lambda x: dialog.dismiss()
                ),
            ],
        )
        dialog.open()

    def load_consultations(self):
        token = getattr(self.manager, "access_token", None)
        headers = {}
        if token:
            headers = {"Authorization": f"Bearer {token}"}

        try:
            resp = requests.get("http://127.0.0.1:8000/api/medical/consultations/my/", headers=headers, timeout=8)
            if resp.status_code == 200:
                data = resp.json()
                items = data if isinstance(data, list) else data.get("consultations") or data
                if not items:
                    self.ids.consultation_list.text = "No consultations yet."
                    return
                lines = []
                for c in items:
                    doc = c.get("doctor_name") or c.get("doctor", {}).get("full_name", "Doctor")
                    summary = c.get("summary") or c.get("diagnosis") or c.get("summary_text", "")
                    notes = c.get("notes", "")
                    date = c.get("date", "")
                    lines.append(f"Doctor: {doc}\nDate: {date}\nSummary: {summary}\nNotes: {notes}")
                self.ids.consultation_list.text = "\n\n".join(lines)
            else:
                self.ids.consultation_list.text = f"Failed to load: {resp.status_code}"
        except Exception as e:
            self.ids.consultation_list.text = f"Network error: {e}"