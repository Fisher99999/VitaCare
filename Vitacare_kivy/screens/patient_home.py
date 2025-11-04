from kivy.uix.screenmanager import Screen
from kivy.uix.label import Label
from kivy.clock import Clock
import requests
import json
from kivy.properties import StringProperty, ObjectProperty
from pathlib import Path
from kivy.lang import Builder
from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton

class PatientHomeScreen(Screen):

    def on_pre_enter(self, *args):
        """Called when screen is about to be shown"""
        self.ids.welcome_label.text = "Welcome!"
        self.load_appointment()

    def show_logout_confirmation(self):
        """Show logout confirmation dialog"""
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        from kivymd.app import MDApp
        
        def logout_callback(instance):
            self.logout()
            dialog.dismiss()
        
        app = MDApp.get_running_app()
        dialog = MDDialog(
            title="Logout Confirmation",
            text="Are you sure you want to log out? This will end your current session.",
            buttons=[
                MDFlatButton(
                    text="CANCEL",
                    theme_text_color="Custom",
                    text_color=app.theme_cls.primary_color,
                    on_release=lambda x: dialog.dismiss()
                ),
                MDFlatButton(
                    text="LOGOUT",
                    theme_text_color="Custom",
                    text_color=(0.8, 0.2, 0.2, 1),
                    on_release=logout_callback
                ),
            ],
        )
        dialog.open()
    
    def show_home_confirmation(self):
        """Show confirmation dialog before going to home screen"""
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        from kivymd.app import MDApp
        
        def go_home_callback(instance):
            self.go_home()
            dialog.dismiss()
        
        app = MDApp.get_running_app()
        dialog = MDDialog(
            title="Leave Dashboard",
            text="Are you sure you want to leave the dashboard? Any unsaved changes will be lost.",
            buttons=[
                MDFlatButton(
                    text="CANCEL",
                    theme_text_color="Custom",
                    text_color=app.theme_cls.primary_color,
                    on_release=lambda x: dialog.dismiss()
                ),
                MDFlatButton(
                    text="LEAVE",
                    theme_text_color="Custom",
                    text_color=app.theme_cls.primary_color,
                    on_release=go_home_callback
                ),
            ],
        )
        dialog.open()
    
    def logout(self, *args):
        """Perform the actual logout process"""
        # Clear all tokens and user data
        for attr in ['access_token', 'refresh_token', 'user_id', 'patient_name', 'patient_email']:
            if hasattr(self.manager, attr):
                delattr(self.manager, attr)
        
        # Clear any stored credentials in the login screen
        if 'patient_login' in self.manager.screen_names:
            login_screen = self.manager.get_screen('patient_login')
            login_screen.clear_fields()
        
        # Clear the navigation stack and switch to login screen
        self.manager.transition.direction = 'right'
        self.manager.current = 'patient_login'
        
        # Clear any stored tokens in the app config
        from kivy.app import App
        app = App.get_running_app()
        if hasattr(app, 'config'):
            app.config.remove_section('auth')
            app.config.write()

    def go_home(self):
        """Return to welcome screen"""
        self.manager.current = 'welcome'

    def start_video_call(self):
        """Start video call with doctor"""
        from kivymd.app import MDApp
        app = MDApp.get_running_app()

        appointment_id = getattr(self.manager, 'current_appointment_id', None)
        if not appointment_id and isinstance(getattr(app, 'current_user', None), dict):
            appointment_id = app.current_user.get('current_appointment_id') or app.current_user.get('appointment_id')

        if not appointment_id:
            self.show_popup("You don't have an active appointment. Please book an appointment first.")
            return

        self.manager.current_appointment_id = appointment_id
        if isinstance(getattr(app, 'current_user', None), dict):
            app.current_user['current_appointment_id'] = appointment_id

        self.manager.video_previous = getattr(self.manager, 'current', 'patient_home')
        if hasattr(self.manager, 'current'):
            self.manager.current = 'patient_video_call'

    def view_chat(self):
        """Open the chat screen for the current appointment."""
        app = MDApp.get_running_app()

        appointment_id = getattr(self.manager, 'current_appointment_id', None)
        if not appointment_id:
            current_user = getattr(app, 'current_user', {}) or {}
            appointment_id = current_user.get('current_appointment_id') or current_user.get('appointment_id')

        if not appointment_id:
            self.show_popup("No active appointment found for chat. Please book or select an appointment first.")
            return

        target_screen = 'patient_chat'

        if 'chat_partner_name' not in self.manager.__dict__:
            self.manager.chat_partner_name = getattr(app.current_user, 'current_appointment_doctor', 'Doctor') if isinstance(app.current_user, dict) else 'Doctor'
        self.manager.chat_partner_role = 'doctor'

        if target_screen not in getattr(self.manager, 'screen_names', []):
            from screens.patient_chat import PatientChatScreen
            if not getattr(app, '_chat_kv_loaded', False):
                kv_path = Path(__file__).resolve().parent.parent / 'kv' / 'chat.kv'
                if kv_path.exists():
                    Builder.load_file(str(kv_path))
                app._chat_kv_loaded = True
            chat_screen = getattr(app, '_screens', {}).get(target_screen) if hasattr(app, '_screens') else None
            if chat_screen is None:
                chat_screen = PatientChatScreen(name=target_screen)
            if chat_screen not in self.manager.children:
                self.manager.add_widget(chat_screen)

        self.manager.current_appointment_id = appointment_id
        self.manager.chat_previous = getattr(self.manager, 'current', 'patient_home')
        if hasattr(self.manager, 'current'):
            self.manager.current = target_screen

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

    def load_appointment(self):
        """Fetch latest appointment for logged-in patient"""
        token = getattr(self.manager, 'access_token', None)
        if not token:
            self.ids.appointment_label.text = "You are not logged in."
            return

        headers = {"Authorization": f"Bearer {token}"}
        url = "http://127.0.0.1:8000/api/appointments/my-latest/"

        try:
            response = requests.get(url, headers=headers)
            if response.status_code == 200:
                data = response.json()
                doctor = data.get("doctor_name")
                date = data.get("date")

                # Store the appointment ID in the current_user dictionary
                from kivymd.app import MDApp
                app = MDApp.get_running_app()
                if hasattr(app, 'current_user') and isinstance(app.current_user, dict):
                    appointment_id = data.get("appointment_id") or data.get("id")
                    app.current_user['current_appointment_id'] = appointment_id
                    self.manager.current_appointment_id = appointment_id
                    app.current_user['current_appointment_doctor'] = doctor
                time = data.get("time")
                self.ids.appointment_label.text = f"You have an appointment with Dr. {doctor} on {date} at {time}"
            else:
                self.ids.appointment_label.text = "No appointments"
        except Exception as e:
            self.ids.appointment_label.text = f"Failed to load appointments: {str(e)}"