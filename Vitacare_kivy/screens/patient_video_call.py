from screens.video_call import VideoCallScreen


class PatientVideoCallScreen(VideoCallScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.default_back_screen = 'patient_home'
