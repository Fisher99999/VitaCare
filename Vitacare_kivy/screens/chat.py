import requests
import json
import time
from datetime import datetime
from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.properties import StringProperty, NumericProperty, ListProperty
from kivy.animation import Animation
from kivymd.app import MDApp
from kivymd.uix.card import MDCard
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

class MessageBubble(BoxLayout):
    message = StringProperty('')
    sender = StringProperty('')
    time = StringProperty('')
    is_me = NumericProperty(0)
    me_bg_color = ListProperty([0.1, 0.5, 0.8, 1])
    me_text_color = ListProperty([1, 1, 1, 1])
    me_meta_color = ListProperty([1, 1, 1, 0.75])
    other_bg_color = ListProperty([0.94, 0.96, 0.98, 1])
    other_text_color = ListProperty([0.1, 0.1, 0.1, 1])
    other_meta_color = ListProperty([0.35, 0.35, 0.35, 1])
    
    def __init__(self, **kwargs):
        super(MessageBubble, self).__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint = (1, None)
        self.padding = [dp(4), dp(2), dp(4), dp(2)]
        self.spacing = dp(6)

        # Create bubble elements
        self.bubble = MDCard(
            orientation='vertical',
            padding=(dp(14), dp(10), dp(14), dp(8)),
            size_hint=(None, None),
            radius=[dp(16)],
            elevation=0,
        )
        self.bubble.theme_bg_color = "Custom"

        self.message_label = MDLabel(
            text=self.message,
            theme_text_color="Custom",
            text_color=(0.1, 0.1, 0.1, 1),
            halign='left',
            valign='middle',
            size_hint=(None, None),
        )
        self.message_label.bind(texture_size=lambda *_: self._recalculate_size())

        self.meta_label = MDLabel(
            text='',
            theme_text_color="Secondary",
            font_style="Caption",
            size_hint=(1, None),
            height=dp(16),
            halign='left',
        )

        self.bubble.add_widget(self.message_label)
        self.bubble.add_widget(self.meta_label)

        self.add_widget(self.bubble)
        self.add_widget(Widget(size_hint=(1, 1)))

        # Animation for appearance
        self.opacity = 0
        Animation(opacity=1, duration=0.3).start(self)

        # React to property changes
        self.bind(
            message=self._update_content,
            sender=self._update_content,
            time=self._update_content,
            is_me=self._update_layout,
        )
        Clock.schedule_once(lambda *_: self._recalculate_size(), 0)

    def _update_content(self, *args):
        self.message_label.text = self.message
        meta_parts = []
        if self.sender and not self.is_me:
            meta_parts.append(self.sender)
        if self.time:
            meta_parts.append(self.time)
        self.meta_label.text = " • ".join(meta_parts)
        self._recalculate_size()

    def _update_layout(self, *args):
        self.clear_widgets()
        spacer = Widget(size_hint=(1, 1))
        if self.is_me:
            self.bubble.md_bg_color = self.me_bg_color
            self.message_label.text_color = self.me_text_color
            self.message_label.halign = 'right'
            self.meta_label.text_color = self.me_meta_color
            self.meta_label.halign = 'right'
            self.add_widget(spacer)
            self.add_widget(self.bubble)
        else:
            self.bubble.md_bg_color = self.other_bg_color
            self.message_label.text_color = self.other_text_color
            self.message_label.halign = 'left'
            self.meta_label.text_color = self.other_meta_color
            self.meta_label.halign = 'left'
            self.add_widget(self.bubble)
            self.add_widget(spacer)
        self._recalculate_size()

    def _recalculate_size(self):
        max_width = min(Window.width * 0.7, dp(360))
        self.message_label.text_size = (max_width, None)
        self.message_label.texture_update()
        content_width, content_height = self.message_label.texture_size
        bubble_width = min(max_width, content_width) + dp(24)
        bubble_height = content_height + self.meta_label.height + dp(26)
        # Update internal label sizes so Kivy can render them properly
        self.message_label.size = (bubble_width - dp(24), content_height)
        self.meta_label.size = (bubble_width - dp(24), self.meta_label.height)
        self.bubble.width = max(bubble_width, dp(120))
        self.bubble.height = max(bubble_height, dp(48))
        self.height = self.bubble.height + dp(6)

class ChatScreen(Screen):
    FIREBASE_DB_URL = "https://vitacare-chat-default-rtdb.firebaseio.com/"
    POLL_INTERVAL = 3  # seconds
    last_message_count = 0
    is_empty = True
    default_back_screen = StringProperty('doctor_home')
    default_title = StringProperty('Chat')
    me_bg_color = ListProperty((0.1, 0.5, 0.8, 1))
    me_text_color = ListProperty((1, 1, 1, 1))
    me_meta_color = ListProperty((1, 1, 1, 0.75))
    other_bg_color = ListProperty((0.94, 0.96, 0.98, 1))
    other_text_color = ListProperty((0.1, 0.1, 0.1, 1))
    other_meta_color = ListProperty((0.35, 0.35, 0.35, 1))
    
    def on_pre_enter(self, *args):
        """Load messages when entering chat screen"""
        partner_name = getattr(self.manager, 'chat_partner_name', None)
        partner_role = getattr(self.manager, 'chat_partner_role', '')
        header = self.ids.get('chat_header')
        if header:
            if partner_name:
                header.title = f"Chat with {partner_name}"
            else:
                header.title = self.default_title
        self.last_message_count = 0
        self._ensure_user_context()
        self.load_messages()
        self.refresh_event = Clock.schedule_interval(
            lambda dt: self.load_messages(),
            self.POLL_INTERVAL,
        )

    def on_pre_leave(self, *args):
        """Stop polling when leaving the screen"""
        if hasattr(self, "refresh_event"):
            Clock.unschedule(self.refresh_event)

    def _get_app(self):
        return MDApp.get_running_app()

    def _ensure_user_context(self):
        """Ensure we have the sender display name cached on the app."""
        app = self._get_app()
        current_user = getattr(app, "current_user", None)
        if isinstance(current_user, dict):
            display_name = (
                current_user.get("name")
                or current_user.get("first_name")
                or current_user.get("email")
                or "User"
            )
            app.current_user_name = display_name
        else:
            # fallback to generic name
            app.current_user_name = getattr(app, "current_user_name", "User")

    def _get_appointment_id(self):
        """Resolve the appointment id for the active chat."""
        manager_appt = getattr(self.manager, "current_appointment_id", None)
        if manager_appt:
            return manager_appt

        app = self._get_app()
        user_info = getattr(app, "current_user", {}) or {}
        return user_info.get("current_appointment_id", "test")

    def get_chat_url(self):
        """Return Firebase path for current appointment"""
        appointment_id = self._get_appointment_id() or "test"
        return f"{self.FIREBASE_DB_URL}/chats/appointment_{appointment_id}/messages.json"

    def show_status(self, message, is_error=False):
        """Show status message in the status bar"""
        self.ids.status_label.text = message
        if is_error:
            self.ids.status_label.color = (0.8, 0.2, 0.2, 1)  # Red for errors
            Clock.schedule_once(lambda dt: self.clear_status(), 5)
        else:
            self.ids.status_label.color = (0.1, 0.5, 0.8, 1)  # Blue for info
            Clock.schedule_once(lambda dt: self.clear_status(), 3)
    
    def clear_status(self):
        """Clear the status message"""
        self.ids.status_label.text = ""

    def load_messages(self):
        """Fetch messages from Firebase"""
        try:
            url = self.get_chat_url()
            response = requests.get(f"{url}?orderBy=\"$key\"&limitToLast=50")
            
            if response.status_code == 200:
                messages = response.json() or {}
                self.is_empty = len(messages) == 0
                if len(messages) != self.last_message_count or self.is_empty:
                    self.last_message_count = len(messages)
                    self.display_messages(messages)
            
        except Exception as e:
            self.show_status(f"Error loading chat: {str(e)}", is_error=True)
    
    def display_messages(self, messages):
        """Display messages in the chat area"""
        container = self.ids.messages_container
        container.clear_widgets()
        
        # Get current user name to identify own messages
        app = self._get_app()
        current_user = getattr(app, "current_user_name", "")
        
        # Show empty state if no messages
        if self.is_empty:
            container.add_widget(
                MDLabel(
                    text="No messages yet. Start the conversation!",
                    theme_text_color="Secondary",
                    halign='center',
                    size_hint_y=None,
                    height=dp(50)
                )
            )
            return
        
        # Sort messages by timestamp
        sorted_msgs = sorted(messages.values(), key=lambda m: m.get('timestamp', 0))
        
        for msg in sorted_msgs:
            sender = msg.get('sender', 'Unknown')
            text = msg.get('message', '')
            timestamp = msg.get('timestamp', 0)
            is_me = sender == current_user
            
            # Create and add message bubble
            bubble = MessageBubble(
                message=text,
                sender=sender,
                time=self.format_timestamp(timestamp),
                is_me=1 if is_me else 0,
                me_bg_color=self.me_bg_color,
                me_text_color=self.me_text_color,
                me_meta_color=self.me_meta_color,
                other_bg_color=self.other_bg_color,
                other_text_color=self.other_text_color,
                other_meta_color=self.other_meta_color,
            )
            container.add_widget(bubble)
        
        # Scroll to bottom after adding messages
        Clock.schedule_once(self.scroll_to_bottom, 0.1)
    
    def format_timestamp(self, timestamp):
        """Format timestamp for display"""
        if not timestamp:
            return "Just now"
        if timestamp > 1e10:
            dt = datetime.fromtimestamp(timestamp / 1000)
        else:
            dt = datetime.fromtimestamp(timestamp)
        return dt.strftime("%H:%M")
    
    def scroll_to_bottom(self, *args):
        """Scroll the chat to the bottom"""
        scroll_view = self.ids.scroll_view
        if scroll_view.height < scroll_view.children[0].height:
            scroll_view.scroll_y = 0

    def send_message(self):
        """Send a message to Firebase"""
        message = self.ids.message_input.text.strip()
        if not message:
            return
            
        # Clear input immediately for better UX
        self.ids.message_input.text = ""
        
        # Get sender info
        app = self._get_app()
        current_user = getattr(app, "current_user_name", "Doctor")
        url = self.get_chat_url()
        
        # Prepare message data
        data = {
            "sender": current_user,
            "message": message,
            "timestamp": time.time()
        }
        
        try:
            # Send message to Firebase
            response = requests.post(url, data=json.dumps(data))
            if response.status_code != 200:
                self.show_status("Failed to send message. Please try again.", is_error=True)
                # Re-enable the message in the input field
                self.ids.message_input.text = message
        except Exception as e:
            self.show_status(f"Error: {str(e)}", is_error=True)
            # Re-enable the message in the input field
            self.ids.message_input.text = message

    def go_back(self):
        previous = getattr(self.manager, 'chat_previous', None)
        target = previous or self.default_back_screen
        if target in self.manager.screen_names:
            self.manager.current = target


class DoctorChatScreen(ChatScreen):
    default_back_screen = StringProperty('doctor_home')
    default_title = StringProperty('Chat with Patient')


class PatientChatScreen(ChatScreen):
    default_back_screen = StringProperty('patient_home')
    default_title = StringProperty('Chat with Doctor')
    me_bg_color = ListProperty([0.94, 0.96, 0.98, 1])
    me_text_color = ListProperty([0.1, 0.1, 0.1, 1])
    me_meta_color = ListProperty([0.35, 0.35, 0.35, 1])
    other_bg_color = ListProperty([0.1, 0.5, 0.8, 1])
    other_text_color = ListProperty([1, 1, 1, 1])
    other_meta_color = ListProperty([1, 1, 1, 0.75])