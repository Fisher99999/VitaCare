from kivy.uix.screenmanager import Screen
from kivy.uix.label import Label
import requests
from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton

class PatientPrescriptionsScreen(Screen):
    def on_pre_enter(self, *args):
        self.ids.prescription_list.text = "Loading..."
        self.load_prescriptions()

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

    def load_prescriptions(self):
        token = getattr(self.manager, "access_token", None)
        headers = {}
        if token:
            headers = {"Authorization": f"Bearer {token}"}
        try:
            resp = requests.get("http://127.0.0.1:8000/api/medical/prescriptions/my/", headers=headers, timeout=8)
            if resp.status_code == 200:
                data = resp.json()
                items = data if isinstance(data, list) else data.get("prescriptions") or data
                if not items:
                    self.ids.prescription_list.text = "No prescriptions yet."
                    return
                lines = []
                for p in items:
                    doctor = p.get("doctor_name") or p.get("doctor", {}).get("full_name", "Doctor")
                    med = p.get("medication") or p.get("medicine") or p.get("medication_name", "N/A")
                    dosage = p.get("dosage", "N/A")
                    notes = p.get("notes", "")
                    date = p.get("date_issued") or p.get("date", "")
                    lines.append(f"Doctor: {doctor}\nMedicine: {med}\nDosage: {dosage}\nDate: {date}\nNotes: {notes}")
                self.ids.prescription_list.text = "\n\n".join(lines)
            else:
                self.ids.prescription_list.text = f"Failed to load: {resp.status_code}"
        except Exception as e:
            self.ids.prescription_list.text = f"Network error: {e}"