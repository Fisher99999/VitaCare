from kivy.uix.screenmanager import Screen
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.app import App
from kivy.properties import StringProperty
import webbrowser


class VideoCallScreen(Screen):
    default_back_screen = StringProperty('doctor_home')

    def _resolve_room(self):
        app = App.get_running_app()
        appt_id = getattr(self.manager, 'current_appointment_id', None) or getattr(app, 'current_appointment_id', None)
        if isinstance(getattr(app, 'current_user', None), dict) and not appt_id:
            appt_id = app.current_user.get('current_appointment_id') or app.current_user.get('appointment_id')
        return f"vitacare_{appt_id or 'room'}"

    def go_back(self):
        previous = getattr(self.manager, 'video_previous', None)
        target = previous or self.default_back_screen
        if target in self.manager.screen_names:
            self.manager.current = target

    def start_call(self):
        room = self._resolve_room()
        url = f"https://meet.jit.si/{room}"
        try:
            webbrowser.open(url)
            Popup(
                title="Video Call",
                content=Label(text=f"Opening room: {room}", color=(0, 0, 0, 1)),
                size_hint=(0.8, 0.4)
            ).open()
        except Exception as e:
            Popup(title="Error", content=Label(text=str(e), color=(0, 0, 0, 1)), size_hint=(0.8, 0.4)).open()