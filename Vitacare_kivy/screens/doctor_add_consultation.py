import logging

import requests
from kivy.clock import Clock
from kivy.uix.screenmanager import Screen
from kivymd.uix.button import MDFlatButton
from kivymd.uix.dialog import MDDialog

logger = logging.getLogger(__name__)


class DoctorAddConsultationScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._dialog = None

    def on_pre_enter(self):
        self._dismiss_dialog()
        self._clear_form()

    def _get_widget(self, widget_id):
        if not hasattr(self, "ids"):
            return None
        return self.ids.get(widget_id)

    def _clear_form(self):
        for field_id in ("diagnosis_input", "consult_notes", "followup_input"):
            widget = self._get_widget(field_id)
            if widget and hasattr(widget, "text"):
                widget.text = ""

    def _get_field_text(self, field_id):
        widget = self._get_widget(field_id)
        if widget and hasattr(widget, "text"):
            return widget.text.strip()
        logger.warning("Missing widget '%s' on doctor_add_consultation screen", field_id)
        return ""

    def _dismiss_dialog(self, *_):
        if getattr(self, "_dialog", None):
            self._dialog.dismiss()
            self._dialog = None

    def show_popup(self, message, title="Consultation"):
        self._dismiss_dialog()
        self._dialog = MDDialog(
            title=title,
            text=message,
            buttons=[MDFlatButton(text="Close", on_release=self._dismiss_dialog)],
        )
        self._dialog.open()

    def _navigate_back(self, target="doctor_home"):
        """Safely navigate back to the requested screen."""
        try:
            if hasattr(self, 'manager') and hasattr(self.manager, 'current'):
                self.manager.current = target
        except Exception as e:
            logger.exception("Error during navigation: %s", e)

    def cancel_submission(self):
        """Return to the appointment detail screen without saving."""
        self._dismiss_dialog()
        self._navigate_back(target='appointment_detail')

    def add_consultation(self):
        try:
            # Get authentication and appointment details
            token = getattr(self.manager, "access_token", None)
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Authorization"] = f"Bearer {token}"

            appointment_id = getattr(self.manager, "current_appointment_id", None)
            doctor_email = getattr(self.manager, "doctor_email", None)
            patient_id = getattr(self.manager, "current_patient_id", None)

            # Get form data
            diagnosis = self._get_field_text("diagnosis_input")
            notes = self._get_field_text("consult_notes")
            follow_up = self._get_field_text("followup_input")

            # Validate required fields
            if not diagnosis:
                self.show_popup("Diagnosis is required.", title="Missing Information")
                return

            missing_fields = [
                field
                for field, value in (
                    ("appointment details", appointment_id),
                    ("doctor details", doctor_email),
                    ("patient details", patient_id),
                )
                if not value
            ]

            if missing_fields:
                error_msg = (
                    "Missing required information. Please reopen the consultation "
                    "from the appointment details screen.\n"
                    f"Missing: {', '.join(missing_fields)}"
                )
                self.show_popup(error_msg, title="Missing Context")
                return

            # Prepare request data
            data = {
                "appointment_id": appointment_id,
                "doctor_email": doctor_email,
                "patient_id": patient_id,
                "summary": diagnosis,
                "follow_up": follow_up,
            }
            if notes:
                data["notes"] = notes

            logger.debug(
                "Submitting consultation | appointment=%s doctor=%s patient=%s",
                appointment_id,
                doctor_email,
                patient_id,
            )

            # Make the API request
            url = "http://127.0.0.1:8000/api/medical/consultations/create/"
            try:
                resp = requests.post(url, json=data, headers=headers, timeout=10)
                # Handle successful response
                if resp.status_code in (200, 201):
                    try:
                        self._clear_form()
                        self.show_popup(
                            "Consultation saved successfully!",
                            title="Success",
                        )
                        # Navigate back to home screen after a short delay
                        Clock.schedule_once(lambda *_: self._navigate_back(), 1.2)
                        return
                    except Exception as e:
                        logger.exception("Error during post-submit handling: %s", e)
                        # Still try to navigate back even if something went wrong with cleanup
                        if hasattr(self.manager, 'current'):
                            self.manager.current = 'doctor_home'
                # Handle error responses
                error_msg = self._format_error_response(resp)
                self.show_popup(error_msg, title="Error")

            except requests.exceptions.Timeout:
                self.show_popup(
                    "Request timed out. Please check your connection and try again.",
                    title="Network Error",
                )
            except requests.exceptions.ConnectionError:
                self.show_popup(
                    "Connection error. Please verify your internet connection.",
                    title="Network Error",
                )
            except requests.exceptions.RequestException as e:
                logger.exception("RequestException while saving consultation: %s", e)
                self.show_popup(
                    f"Network error: {str(e)}",
                    title="Network Error",
                )
            except Exception as e:
                logger.exception("Unexpected error while saving consultation: %s", e)
                self.show_popup(
                    f"An unexpected error occurred: {str(e)}",
                    title="Error",
                )

        except Exception as e:
            logger.exception("Failed to submit consultation: %s", e)
            error_msg = (
                f"Failed to submit consultation: {str(e)}\n\n"
                "Please check the logs for more details."
            )
            self.show_popup(error_msg, title="Error")

    def _format_error_response(self, response):
        base_message = f"Unable to save consultation (status: {response.status_code})"
        try:
            payload = response.json()
        except ValueError:
            snippet = response.text[:200] if response.text else "No response body"
            return f"{base_message}\n\nResponse: {snippet}"

        details = []
        if isinstance(payload, dict):
            general_detail = payload.get("detail")
            if general_detail:
                details.append(str(general_detail))

            general_error = payload.get("error")
            if general_error:
                details.append(str(general_error))

            for field, value in payload.items():
                if field in {"detail", "error"}:
                    continue
                if isinstance(value, (list, tuple)):
                    details.append(f"{field}: {', '.join(map(str, value))}")
                else:
                    details.append(f"{field}: {value}")
        else:
            details.append(str(payload))

        if not details:
            snippet = response.text[:200] if response.text else "No additional information"
            details.append(snippet)

        return f"{base_message}\n\n" + "\n".join(details)