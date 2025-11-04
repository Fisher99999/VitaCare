from kivy.uix.screenmanager import Screen
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from datetime import datetime
from kivymd.uix.card import MDCard
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from pathlib import Path
from kivy.lang import Builder
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.menu import MDDropdownMenu
from kivymd.app import MDApp
import requests
import logging

logger = logging.getLogger(__name__)


class DoctorHomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        menu_items = [
            {
                "viewclass": "OneLineListItem",
                "text": "View All Appointments",
                "on_release": lambda x="doctor_view_appointments": self.menu_callback(
                    x
                ),
            },
            {
                "viewclass": "OneLineListItem",
                "text": "Add Prescription",
                "on_release": lambda x="doctor_add_prescription": self.menu_callback(x),
            },
            {
                "viewclass": "OneLineListItem",
                "text": "Add Consultation",
                "on_release": lambda x="doctor_add_consultation": self.menu_callback(x),
            },
            {
                "viewclass": "OneLineListItem",
                "text": "Start Video Consultation",
                "on_release": lambda x="doctor_video_call": self.menu_callback(x),
            },
        ]
        self.menu = MDDropdownMenu(
            items=menu_items,
            width_mult=4,
        )

    def open_menu(self, caller):
        self.menu.caller = caller
        self.menu.open()

    def menu_callback(self, screen_name):
        self.menu.dismiss()
        if screen_name == "doctor_video_call":
            self.start_video_consultation()
        elif screen_name == "doctor_add_prescription":
            self.add_prescription()
        else:
            self.manager.current = screen_name

    def on_pre_enter(self):
        # Set welcome message with doctor's name
        doctor_name = getattr(self.manager, "doctor_name", "Doctor")
        if hasattr(self.ids, 'welcome_label'):
            self.ids.welcome_label.text = f"Welcome, Dr. {doctor_name}"
        else:
            logger.warning("welcome_label not found in doctor home screen")

        # Clear previous appointment cards
        if hasattr(self.ids, 'appointment_container'):
            self.ids.appointment_container.clear_widgets()
            
            # Add loading indicator
            loading_label = MDLabel(
                text="Loading appointments...",
                halign="center",
                theme_text_color="Secondary",
                size_hint_y=None,
                height=dp(40)
            )
            self.ids.appointment_container.add_widget(loading_label)
            
            # Schedule appointment loading to prevent UI freeze
            Clock.schedule_once(lambda dt: self.load_appointments(), 0.1)
        Clock.schedule_once(lambda dt: self.load_appointments(), 0.1)

    def go_home(self):
        """Navigate to the home screen."""
        if hasattr(self.manager, 'current'):
            self.manager.current = 'doctor_home'

    def view_all_appointments(self):
        """Navigate to the view all appointments screen."""
        if hasattr(self.manager, 'current'):
            self.manager.current = 'doctor_view_appointments'

    def view_chat(self, appointment=None, *args):
        """Navigate to the chat screen, preserving appointment context."""
        try:
            if appointment:
                self.manager.current_appointment_id = appointment.get('appointment_id')
                self.manager.current_patient_id = appointment.get('patient_id')
                self.manager.current_patient_email = appointment.get('patient_email')
                partner_name = appointment.get('patient_name') or appointment.get('patient_email') or 'Patient'
                self.manager.chat_partner_name = partner_name
                self.manager.chat_partner_role = 'patient'

            target_screen = 'doctor_chat'

            if target_screen not in getattr(self.manager, 'screen_names', []):
                app = MDApp.get_running_app()
                chat_screen = getattr(app, '_screens', {}).get(target_screen) if hasattr(app, '_screens') else None
                if chat_screen is None:
                    if not getattr(app, '_chat_kv_loaded', False):
                        kv_path = Path(__file__).resolve().parent.parent / 'kv' / 'chat.kv'
                        if kv_path.exists():
                            Builder.load_file(str(kv_path))
                        app._chat_kv_loaded = True
                    from screens.doctor_chat import DoctorChatScreen
                    chat_screen = DoctorChatScreen(name=target_screen)
                if chat_screen not in self.manager.children:
                    self.manager.add_widget(chat_screen)

            if not getattr(self.manager, 'current_appointment_id', None):
                self.show_popup("Select an appointment first before opening the chat.")
                return
            self.manager.chat_previous = getattr(self.manager, 'current', 'doctor_home')
            if hasattr(self.manager, 'current'):
                self.manager.current = target_screen
        except Exception as exc:
            logger.error(f"Failed to open chat: {exc}")
            self.show_popup("Unable to open chat. Please try again.")

    def view_patient_records(self, *args):
        """Placeholder for patient records navigation."""
        self.show_popup("Patient records view coming soon.")

    def show_logout_confirmation(self, *args):
        """Display a confirmation dialog before logging out."""
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton

        def _do_logout(*_):
            dialog.dismiss()
            self.logout()

        dialog = MDDialog(
            title="Confirm Logout",
            text="Are you sure you want to log out?",
            buttons=[
                MDFlatButton(
                    text="Cancel",
                    on_release=lambda *_: dialog.dismiss()
                ),
                MDFlatButton(
                    text="Logout",
                    theme_text_color="Custom",
                    text_color=(0.8, 0.2, 0.2, 1),
                    on_release=_do_logout
                ),
            ],
        )
        dialog.open()

    def add_consultation(self, appointment_id=None, patient_id=None):
        """Navigate to add consultation screen with required context."""
        if not hasattr(self.manager, 'current'):
            return
            
        # If appointment_id and patient_id are provided, use them
        if appointment_id and patient_id:
            self.manager.current_appointment_id = appointment_id
            self.manager.current_patient_id = patient_id
            self.manager.current = 'doctor_add_consultation'
            return
            
        # Otherwise, try to get from today's appointments
        doctor_email = getattr(self.manager, 'doctor_email', None)
        if not doctor_email:
            self.show_popup("Doctor email not found. Please log in again.")
            return
            
        try:
            # Try to get today's appointments
            url = f"http://127.0.0.1:8000/api/appointments/doctor-list/?email={doctor_email}"
            token = getattr(self.manager, 'access_token', None)
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            
            response = requests.get(url, headers=headers, timeout=10)
            # If there is no content, don't try to parse JSON
            if response.status_code == 204:
                self.show_popup("No appointments found for today.")
                return
            response.raise_for_status()
            
            today = datetime.now().strftime("%Y-%m-%d")
            try:
                payload = response.json() or {}
            except ValueError:
                payload = {}
            appointments = [a for a in (payload.get('appointments', []) or [])
                            if a.get('date') == today]
            
            if not appointments:
                self.show_popup("No appointments found for today.")
                return
                
            # Use the first appointment by default
            appointment = appointments[0]
            
            # Set required context in the manager
            self.manager.current_appointment_id = appointment.get('appointment_id')
            self.manager.current_patient_id = appointment.get('patient_id')
            
            # Navigate to consultation screen
            self.manager.current = 'doctor_add_consultation'
            
        except requests.exceptions.RequestException as e:
            self.show_popup(f"Error fetching appointments: {str(e)}")
        except Exception as e:
            self.show_popup(f"An unexpected error occurred: {str(e)}")
            logger.exception("Error in add_consultation")

    def add_prescription(self, appointment_id=None, patient_id=None):
        """Navigate to add prescription screen with required context."""
        if not hasattr(self.manager, 'current'):
            return
            
        # If appointment_id and patient_id are provided, use them
        if appointment_id and patient_id:
            self.manager.current_appointment_id = appointment_id
            self.manager.current_patient_id = patient_id
            self.manager.current = 'doctor_add_prescription'
            return
            
        # Otherwise, try to get from today's appointments
        doctor_email = getattr(self.manager, 'doctor_email', None)
        if not doctor_email:
            self.show_popup("Doctor email not found. Please log in again.")
            return
            
        try:
            # Try to get today's appointments
            url = f"http://127.0.0.1:8000/api/appointments/doctor-list/?email={doctor_email}"
            token = getattr(self.manager, 'access_token', None)
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 204:
                self.show_popup("No appointments found for today.")
                return
            response.raise_for_status()
            
            today = datetime.now().strftime("%Y-%m-%d")
            try:
                payload = response.json() or {}
            except ValueError:
                payload = {}
            appointments = [a for a in (payload.get('appointments', []) or [])
                            if a.get('date') == today]
            
            if not appointments:
                self.show_popup("No appointments found for today.")
                return
                
            # Use the first appointment by default
            appointment = appointments[0]
            
            # Set required context in the manager
            self.manager.current_appointment_id = appointment.get('appointment_id')
            self.manager.current_patient_id = appointment.get('patient_id')
            
            # Navigate to prescription screen
            self.manager.current = 'doctor_add_prescription'
            
        except requests.RequestException as e:
            self.show_popup(f"Failed to load appointments: {str(e)}")
        except Exception as e:
            self.show_popup(f"An error occurred: {str(e)}")


    def _show_error(self, message):
        """Display an error message to the user.
        
        Args:
            message (str): The error message to display
        """
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        from kivy.metrics import dp
        
        # Create and show error dialog with a default blue color
        dialog = MDDialog(
            title="Error",
            text=message,
            size_hint=(0.8, None),
            height=dp(200),
            buttons=[
                MDFlatButton(
                    text="OK",
                    theme_text_color="Custom",
                    text_color=(0.1, 0.5, 0.8, 1),  # Default blue color
                    on_release=lambda *args: dialog.dismiss()
                )
            ]
        )
        dialog.open()
        
    def load_appointments(self):
        """Load today's appointments for the doctor."""
        try:
            # Get the doctor's email from the manager
            doctor_email = getattr(self.manager, 'doctor_email', None)
            if not doctor_email:
                logger.warning("Doctor email not found in manager")
                return

            # Make API request to get all appointments
            url = f"http://127.0.0.1:8000/api/appointments/doctor-list/?email={doctor_email}"
            token = getattr(self.manager, 'access_token', None)
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            
            response = requests.get(url, headers=headers, timeout=10)
            
            # Clear the container first
            if hasattr(self.ids, 'appointment_container'):
                self.ids.appointment_container.clear_widgets()
            
            # Handle 204 No Content response
            if response.status_code == 204:
                self._show_no_appointments("No appointments scheduled for today.")
                return
                
            response.raise_for_status()  # Raise an exception for other error status codes
            
            # Get today's date in the same format as the API response (YYYY-MM-DD)
            today = datetime.now().strftime("%Y-%m-%d")
            
            # Filter appointments for today
            all_appointments = response.json().get('appointments', [])
            appointments = [a for a in all_appointments if a.get('date') == today]
            
            if not appointments:
                self._show_no_appointments("No appointments scheduled for today.")
                return
            
            # Add each appointment as a card
            for appointment in appointments:
                self._add_appointment_card(appointment)
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error loading appointments: {e}")
            self._show_error("Failed to load appointments. Please check your connection.")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            self._show_error("An unexpected error occurred.")
    
    def _show_no_appointments(self, message):
        """Display a message when there are no appointments."""
        from kivymd.uix.label import MDLabel
        from kivy.metrics import dp
        
        if hasattr(self.ids, 'appointment_container'):
            no_appointments = MDLabel(
                text=message,
                theme_text_color="Secondary",
                halign='center',
                valign='middle',
                font_style="Body1",
                size_hint_y=None,
                height=dp(100),
                padding=[dp(20), dp(20)]
            )
            self.ids.appointment_container.add_widget(no_appointments)

    def _add_appointment_card(self, appointment):
        """Add an appointment card to the UI."""
        try:
            # Get patient name or email from the appointment data
            patient_name = appointment.get('patient_name') or f"Patient ({appointment.get('patient_email', 'N/A')})"
            
            card = MDCard(
                orientation='vertical',
                size_hint=(1, None),
                height=dp(160),
                padding=dp(15),
                spacing=dp(8),
                elevation=1,
                radius=[dp(8),],
                md_bg_color=(1, 1, 1, 1)
            )
            
            # Main content container
            content = MDBoxLayout(
                orientation='vertical',
                spacing=dp(8),
                size_hint_y=0.7
            )
            
            # Appointment time and patient name
            time_label = MDLabel(
                text=f"{appointment.get('time', '').split('.')[0]} - {patient_name}",  # Remove milliseconds if present
                theme_text_color="Primary",
                font_style="Subtitle1",
                bold=True,
                size_hint_y=None,
                height=dp(24),
                halign='left',
                valign='middle'
            )
            
            # Appointment date
            date_label = MDLabel(
                text=f"Date: {appointment.get('date', '')}",
                theme_text_color="Secondary",
                font_style="Body2",
                size_hint_y=None,
                height=dp(20),
                halign='left'
            )
            
            # Reason for visit
            reason = appointment.get('reason', 'No reason provided')
            reason_label = MDLabel(
                text=f"Reason: {reason}",
                theme_text_color="Secondary",
                font_style="Body2",
                size_hint_y=None,
                height=dp(40),
                halign='left',
                valign='top',
                text_size=(Window.width - dp(60), None)
            )
            
            content.add_widget(time_label)
            content.add_widget(date_label)
            content.add_widget(reason_label)
            
            # Add content to the card
            card.add_widget(content)
            
            # Action buttons (Details / Chat)
            actions = MDBoxLayout(
                orientation='horizontal',
                spacing=dp(10),
                size_hint_y=None,
                height=dp(44)
            )

            actions.add_widget(
                MDRaisedButton(
                    text="Details",
                    size_hint=(1, 1),
                    on_release=lambda x, appt=appointment: self.open_appointment_detail(
                        appt['appointment_id'],
                        appt.get('patient_id')
                    )
                )
            )

            actions.add_widget(
                MDRaisedButton(
                    text="Chat",
                    size_hint=(1, 1),
                    md_bg_color=(0.1, 0.5, 0.8, 1),
                    theme_text_color="Custom",
                    text_color=(1, 1, 1, 1),
                    on_release=lambda x, appt=appointment: self.view_chat(appt)
                )
            )

            card.add_widget(actions)

            # Add the card to the appointment container
            if hasattr(self.ids, 'appointment_container'):
                self.ids.appointment_container.add_widget(card)
                
        except Exception as e:
            logger.error(f"Error adding appointment card: {e}")
            if hasattr(self.ids, 'appointment_container'):
                self.ids.appointment_container.clear_widgets()
                error_label = MDLabel(
                    text=f"Error loading appointments: {str(e)}",
                    theme_text_color="Error",
                    halign='center',
                    valign='middle',
                    size_hint_y=None,
                    height=dp(40)
                )
                self.ids.appointment_container.add_widget(error_label)

    def view_all_appointments(self):
        """Navigate to the view all appointments screen."""
        if hasattr(self.manager, 'current'):
            self.manager.current = 'doctor_view_appointments'

    def start_consultation(self, *args):
        """Start a new consultation."""
        if hasattr(self.manager, 'current'):
            self.manager.current = 'doctor_add_consultation'

    def view_consultations(self, *args):
        """View all consultations for the doctor.
        
        Args:
            *args: Variable length argument list (for button callbacks)
        """
        try:
            token = getattr(self.manager, 'access_token', None)
            if not token:
                self.show_popup("Authentication error. Please log in again.")
                return
                
            headers = {"Authorization": f"Bearer {token}"}
            doctor_email = getattr(self.manager, 'doctor_email', None)
            params = {"email": doctor_email} if doctor_email else {}
            url = "http://127.0.0.1:8000/api/medical/consultations/doctor/"
            
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 204:
                consultations = []
            else:
                response.raise_for_status()
                try:
                    consultations = response.json() or []
                except ValueError:
                    consultations = []

            # Store consultations (even if empty) and navigate to list screen
            self.manager.consultations_list = consultations
            self.manager.current = 'doctor_view_consultations'
                
        except requests.RequestException as e:
            message = f"Network error: {str(e)}"
            self.show_popup(message)
            logger.error(message)
        except Exception as e:
            message = f"An error occurred: {str(e)}"
            self.show_popup(message)
            logger.exception("Error in view_consultations")

    def view_prescriptions(self, *args):
        """View all prescriptions created by the doctor.
        
        Args:
            *args: Variable length argument list (for button callbacks)
        """
        try:
            token = getattr(self.manager, 'access_token', None)
            if not token:
                self.show_popup("Authentication error. Please log in again.")
                return
                
            headers = {"Authorization": f"Bearer {token}"}
            doctor_email = getattr(self.manager, 'doctor_email', None)
            params = {"email": doctor_email} if doctor_email else {}
            url = "http://127.0.0.1:8000/api/medical/prescriptions/doctor/"
            
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 204:
                prescriptions = []
            else:
                response.raise_for_status()
                try:
                    prescriptions = response.json() or []
                except ValueError:
                    prescriptions = []

            # Store prescriptions (even if empty) and navigate to list screen
            self.manager.prescriptions_list = prescriptions
            self.manager.current = 'doctor_view_prescriptions'
                
        except requests.RequestException as e:
            message = f"Network error: {str(e)}"
            self.show_popup(message)
            logger.error(message)
        except Exception as e:
            message = f"An error occurred: {str(e)}"
            self.show_popup(message)
            logger.exception("Error in view_prescriptions")

    def logout(self, *args):
        """Log out the current user.
        
        Args:
            *args: Variable length argument list (for button callbacks)
        """
        if hasattr(self.manager, 'current'):
            self.manager.current = 'welcome'

    def go_home(self, *args):
        """Return to the home screen."""
        if hasattr(self.manager, 'current'):
            self.manager.current = 'doctor_home'

    def start_video_consultation(self, appointment=None):
        """Start a video consultation."""
        try:
            if appointment:
                self.manager.current_appointment_id = appointment.get('appointment_id')
            if not getattr(self.manager, 'current_appointment_id', None):
                self.show_popup("Select an appointment first before starting a video call.")
                return
            self.manager.video_previous = getattr(self.manager, 'current', 'doctor_home')
            if hasattr(self.manager, 'current'):
                self.manager.current = 'doctor_video_call'
        except Exception as exc:
            logger.error(f"Failed to start video consultation: {exc}")
            self.show_popup("Unable to start video call. Please try again.")

    def view_appointment_details(self, appointment):
        """View details of a specific appointment"""
        try:
            # Store appointment data in the screen manager
            self.manager.appointment_data = appointment
            self.manager.current = "appointment_detail"
        except Exception as e:
            self.show_error(f"Error viewing appointment: {str(e)}")

    def show_error(self, message):
        """Show error message in the appointments container"""
        appointment_container = self.ids.appointment_container
        appointment_container.clear_widgets()
        error_label = MDLabel(
            text=message,
            halign="center",
            theme_text_color="Error",
            size_hint_y=None,
            height=dp(48),
        )
        appointment_container.add_widget(error_label)

    def view_appointments(self):
        self.manager.current = "doctor_view_appointments"

    def start_consultation(self):
        self.manager.current = "doctor_add_consultation"

    def view_prescriptions(self):
        self.manager.current = "patient_prescriptions"

    def video_call_patient(self):
        self.start_video_consultation()

    def logout(self):
        self.manager.access_token = None
        self.manager.current = "doctor_login"

    def go_home(self):
        """Return to welcome screen"""
        self.manager.current = "welcome"

    def show_popup(self, message):
        popup = Popup(title="Info", content=Label(text=message), size_hint=(0.8, 0.4))
        popup.open()
